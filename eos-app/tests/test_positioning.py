"""The Positioning Moderator's mechanical parts (D110), checked against the Positioning Moderator page's rules."""
import datetime as dt

import pytest

from eos_app.positioning import (BIBLE, CONFLICT, CONFLICT_OPTIONS, COMP_PROFILE, DISTANCE, FIT_STATUSES, HIERARCHY,
                                 LABELS, PUBLISHER_FIT, SIGNALS, SLOP, TIERS, UPSTREAM, GateRefused, approve,
                                 check_bible, check_equation, check_hierarchy, check_publisher_fit, detect_conflicts,
                                 distance, export_query, propagate, recency, require_upstream, slop, statement,
                                 tier_comp, why_this_comp)
from eos_app import positioning_bible
from eos_app.workflow import check_order, load_components

TODAY = dt.date(2026, 12, 12)


def comp(**kw):
    c = {k: "" for k in COMP_PROFILE} | {
        "title": "The Dalvo Ledger", "author": "Person A", "publication_year": 2024, "imprint": "Imprint One",
        "genre": "fantasy", "structural_similarity": "dual timeline heist", "tonal_similarity": "wry, cold",
        "primary_similarity": "a dual-timeline heist told with wry distance",
        "meaningful_differences": "this manuscript is more literary and ends on the moral turn",
        "positioning_value": "signals an adult literary-commercial heist shelf to agents", "comp_type": ["structural"],
        "tier": "Primary", "confidence": "B"}
    c.update(kw)
    return c


def pub(**kw):
    p = {k: "" for k in PUBLISHER_FIT} | {"publisher": "House One", "imprint": "Imprint One", "fit_status": "GOOD FIT",
                                          "strongest_evidence": ["three 2025 adult heist acquisitions"],
                                          "recent_relevant_titles": ["The Dalvo Ledger"], "contradictions": []}
    p.update(kw)
    return p


def bible(**kw):
    b = {k: [] for k in BIBLE} | {"book": "Tovren", "positioning_equation": "The Dalvo Ledger meets Quiet Harbour in space",
                                  "positioning_statement": "", "positioning_distance": 2, "primary_category": "Adult Fantasy",
                                  "secondary_categories": ["Heist"], "primary_audience": "Adult", "secondary_audience": "",
                                  "core_reader_promise": "", "market_position": "", "literary_position": "",
                                  "commercial_position": "", "title_positioning": {}, "confidence": "B",
                                  "last_verified": "2026-12-12", "author_approved": False,
                                  "primary_comps": [comp()], "secondary_comps": [comp(title="Quiet Harbour", tier="Secondary")],
                                  "publisher_targets": [pub()],
                                  "evidence": [{"source": "catalog", "date_checked": "2026-12-12",
                                                "fact_or_inference": "FACT", "confidence": "A"}]}
    b.update(kw)
    return b


def test_the_row_sits_first_in_sales_and_gates_everything_after_it():
    W = load_components()
    c = W.by_step["NEW-51"]
    assert c.code == list(LABELS) + list(positioning_bible.LABELS) and c.needs == list(UPSTREAM) and c.flow_order == 127 and c.phase == "N"
    assert c.gate_after.startswith("Author approves the Positioning Bible")
    assert c.candidates["primary"].startswith("GPT-6.2 Sol") and c.candidates["comparable"] == "Gemini 4 Neon"
    for step in ("NEW-49", "40", "NEW-09", "NEW-10"):
        assert "NEW-51" in W.by_step[step].needs
    assert check_order(W) == [] and W.by_step["NEW-48"].flow_order < c.flow_order < W.by_step["NEW-49"].flow_order
    assert len(SIGNALS) == 17 and len(TIERS) == 5 and len(SLOP) == 8 and len(FIT_STATUSES) == 6
    require_upstream(UPSTREAM)
    with pytest.raises(GateRefused):
        require_upstream(("NEW-48",))
    assert check_hierarchy(HIERARCHY) == []
    assert check_hierarchy(("Marketing", "Positioning", "Story"))[0]["check"] == "authorial_primacy"


def test_why_this_comp_recency_and_tiers():
    assert why_this_comp(comp()) == [] and recency(2024, TODAY) == []
    assert "utility" in why_this_comp(comp(positioning_value=""))[0]["description"]
    assert "8 years ago" in recency(2018, TODAY)[0]["description"]
    assert tier_comp(comp(), TODAY)["tier"] == "Primary"
    weak = tier_comp(comp(positioning_value=""), TODAY)
    assert weak["tier"] == "Rejected" and any("utility" in r for r in weak["rejected_because"])
    assert tier_comp(comp(publication_year=2015), TODAY)["tier"] == "Rejected"      # stale cannot be Primary
    assert tier_comp(comp(publication_year=2015, tier="Secondary"), TODAY)["tier"] == "Secondary"
    aspire = tier_comp(comp(comp_type=["aspirational"], tier="Primary"), TODAY)
    assert aspire["tier"] == "Rejected" and "never treated as a market comp" in aspire["rejected_because"][0]
    assert tier_comp(comp(comp_type=["aspirational"], tier="Aspirational"), TODAY)["tier"] == "Aspirational"


def test_the_anti_slop_bans():
    assert slop(comp()) == []
    assert "fans of" in slop(comp(positioning_value="fans of it will love this"))[0]["description"]
    assert "mega-hit" in slop(comp(title="Fourth Wing"))[0]["description"]
    genre_only = comp(structural_similarity="", tonal_similarity="", primary_similarity="both are fantasy")
    assert slop(genre_only)[0]["description"] == "genre-only comparison"
    surface = comp(structural_similarity="", tonal_similarity="", world_similarity="a port city")
    assert "surface (setting) similarity" in slop(surface)[0]["description"]
    theme = comp(structural_similarity="", tonal_similarity="", thematic_similarity="grief")
    assert "theme-only" in slop(theme)[0]["description"]
    assert "prestige inflation" in slop(comp(prestige=True))[0]["description"]


def test_publisher_fit_distance_and_conflicts():
    assert check_publisher_fit(pub()) == []
    assert "numeric score" in check_publisher_fit(pub(fit_status=87))[0]["description"]
    assert "never reputation alone" in check_publisher_fit(pub(strongest_evidence=[]))[0]["description"]
    assert check_publisher_fit(pub(fit_status="UNKNOWN", strongest_evidence=[], recent_relevant_titles=[])) == []
    assert distance(0) == "Category conventional" and distance(5) == "Deliberately category-defying" and len(DISTANCE) == 6
    with pytest.raises(ValueError):
        distance(6)
    assert detect_conflicts({"genre": "Adult", "audience": "Adult", "prose": "Adult"}) is None
    c = detect_conflicts({"genre": "Adult", "audience": "Adult", "prose": "Adult", "comps": "YA", "imprint": "YA",
                          "title": "YA"})
    assert c["verdict"] == CONFLICT and c["clashing"] == ["comps", "imprint", "title"]
    assert c["options"] == list(CONFLICT_OPTIONS) and c["chosen"] is None             # the Author chooses


def test_statement_hook_and_bible():
    s = statement(reader="adult heist readers", title="Tovren", category="literary fantasy heist",
                  promise="a con that costs a conscience", distinctive="a dual timeline",
                  comp_territory="the cold-eyed heist shelf", distinction="its moral reversal")
    assert s.startswith("For adult heist readers, Tovren is a literary fantasy heist")
    with pytest.raises(GateRefused):
        statement(reader="x", title="y")
    passing = [comp(), comp(title="Quiet Harbour", tier="Secondary")]
    assert check_equation("The Dalvo Ledger meets Quiet Harbour in space", passing) == []
    assert "has not passed" in check_equation("The Dalvo Ledger meets Fourth Wing", passing)[0]["description"]
    assert check_bible(bible()) == []
    bad = bible(positioning_distance=9, rejected_comps=[comp(tier="Primary")],
                evidence=[{"source": "x", "date_checked": "", "fact_or_inference": "FACT", "confidence": "A"}])
    found = [f["description"] for f in check_bible(bad)]
    assert any("0 to 5" in d for d in found) and any("rejected_comps" in d for d in found)
    assert any("SOURCE | DATE CHECKED" in d for d in found)


def test_nothing_propagates_before_the_author_approves():
    b = bible(positioning_conflicts=[{"verdict": CONFLICT}])
    with pytest.raises(GateRefused, match="only after author_approved"):
        propagate(b)
    with pytest.raises(GateRefused, match="wait for the Author"):
        approve(b, "Person A")
    b["positioning_conflicts"][0]["resolved_by"] = "Person A"
    with pytest.raises(GateRefused):
        approve(b, "")
    out = propagate(approve(b, "Person A"))
    assert out == export_query(b) and set(out) == {"manuscript_title", "positioning_equation", "target_market",
                                                   "comparative_titles", "publisher_imprint_targets",
                                                   "positioning_risks"}
    assert out["comparative_titles"][0]["book_title"] == "The Dalvo Ledger"
    assert out["publisher_imprint_targets"][0]["imprint_name"] == "Imprint One"

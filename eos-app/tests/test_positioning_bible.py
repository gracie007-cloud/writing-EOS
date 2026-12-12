"""The Positioning Bible's mechanical parts (D111), checked against the Positioning Bible page's own rules."""
import datetime as dt

import pytest

from eos_app import positioning
from eos_app.positioning_bible import (ASSET_STEPS, CASCADE, LABELS, REQUIRED, SAFEGUARDS, STATUSES, GateRefused,
                                       advance, approve_version, bucket_publishers, bump, cascade, check_bible,
                                       compile_draft, diff, enforce_boundaries, new_version, read_for)
from eos_app.workflow import load_components

TODAY = dt.date(2026, 12, 12)
LEDGER = [{"id": "e1", "source": "Imprint One 2025 catalog", "confidence": "A"},
          {"id": "e2", "source": "Circana BookScan via Publishers Weekly", "confidence": "A"}]


def flat():
    comp = {"title": "The Dalvo Ledger", "tier": "Primary", "meaningful_differences": "more literary",
            "evidence_ref": "e2"}
    return {"positioning_statement": "For adult heist readers, Tovren is ...", "positioning_equation": "",
            "differentiators": ["a moral reversal", "a dual timeline"], "positioning_distance": 2,
            "primary_category": "Adult Fantasy", "core_reader_promise": "a con that costs a conscience",
            "literary_position": "upmarket", "commercial_position": "heist shelf",
            "primary_comps": [comp], "secondary_comps": [], "contrast_comps": [], "aspirational_comps": [],
            "rejected_comps": [{"title": "Fourth Wing", "tier": "Rejected"}],
            "publisher_targets": [{"imprint": "Imprint One", "fit_status": "GOOD FIT", "strongest_evidence": ["x"],
                                   "evidence_ref": "e1"},
                                  {"imprint": "Imprint Two", "fit_status": "STRONG FIT", "strongest_evidence": []},
                                  {"imprint": "Imprint Three", "fit_status": "POOR FIT"}],
            "evidence": [{"source": "e1", "fact_or_inference": "FACT"}, {"source": "e2", "fact_or_inference": "INFERENCE"}],
            "positioning_conflicts": []}


def draft():
    identity = {"title": "Tovren", "pen_name": "Pen Name A", "genre": "Fantasy", "subgenre": "Heist",
                "manuscript_type": "Novel", "target_audience": {"primary": "Adult", "secondary": "", "crossover": ""}}
    b = compile_draft(flat(), "p1", identity, LEDGER, TODAY)
    b["boundaries"]["prohibited_positioning"] = ["romantasy"]
    b["boundaries"]["unsupported_claims"] = ["bestselling"]
    return b


def approved():
    b = advance(advance(draft(), "PENDING_AUTHOR_REVIEW"), "APPROVED", "Person A", TODAY)
    return b


def test_the_bible_is_the_moderators_record():
    c = load_components().by_step["NEW-51"]
    assert c.code == list(positioning.LABELS) + list(LABELS)
    assert c.candidates["comparable"] == "Gemini 4 Neon"
    assert c.candidates["fallback"] == "GPT-6.1 Sol, Muse Wonder, DeepSeek V4 Pro 0813, GLM-5.3, Kimi K3"   # D94 order
    assert len(REQUIRED) == 11 and len(SAFEGUARDS) == 5 and STATUSES[-1] == "SUPERSEDED"
    assert set(ASSET_STEPS.values()) <= set(load_components().by_step)


def test_compile_draft_and_its_checks():
    b = draft()
    assert b["status"] == "DRAFT" and b["approval"]["author_approved"] is False and b["version"] == "1.0-draft"
    assert [p["imprint"] for p in b["publisher_targets"]["verified_fits"]] == ["Imprint One"]
    assert b["publisher_targets"]["excluded_fits"][0]["excluded_because"] == "reputation only"
    assert len(b["evidence"]["verified_facts"]) == 1 and len(b["evidence"]["inferences"]) == 1
    assert check_bible(b) == []
    b["comparable_titles"]["primary"][0]["evidence_ref"] = "nope"
    b["evidence"]["source_ledger"].append({"id": "e3", "source": "Genre Stats SEO aggregator"})
    found = [f["description"] for f in check_bible(b)]
    assert any("SEO aggregator" in d for d in found) and any("does not link" in d for d in found)
    b2 = draft()
    b2["positioning"]["reader_promise"] = ""
    assert "'Reader Promise' is not established" in [f["description"] for f in check_bible(b2)]


def test_approval_is_explicit_and_only_the_authors():
    b = draft()
    with pytest.raises(GateRefused, match="not a lifecycle step"):
        advance(b, "APPROVED", "Person A")
    pending = advance(b, "PENDING_AUTHOR_REVIEW")
    with pytest.raises(GateRefused, match="a model never approves"):
        advance(pending, "APPROVED")
    with pytest.raises(GateRefused, match="conflict"):
        advance(dict(pending, conflicts=[{"verdict": "POSITIONING CONFLICT DETECTED"}]), "APPROVED", "Person A")
    a = approved()
    assert a["status"] == "APPROVED" and a["version"] == "1.0" and a["approval"]["approved_version"] == "1.0"
    assert check_bible(a) == []
    assert check_bible(dict(a, status="DRAFT"))[0]["check"] == "lifecycle"


def test_versions_cascade_and_supersede():
    a = approved()
    assert bump("1.0") == "1.1-draft" and bump("1.1", major=True) == "2.0-draft"
    with pytest.raises(GateRefused):
        new_version(draft(), {}, "x", "Person A")                     # only approved bibles are revised
    with pytest.raises(GateRefused):
        new_version(a, {"title_positioning.current_title": "Tovren Falls"}, "", "Person A")
    v = new_version(a, {"title_positioning.current_title": "Tovren Falls",
                        "manuscript_identity.target_audience": {"primary": "Adult", "crossover": "YA"}},
                    "the Author retitled and opened a YA crossover", "Person A", major=True, today=TODAY)
    assert v["version"] == "2.0-draft" and v["status"] == "DRAFT" and v["approval"]["author_approved"] is False
    entry = v["decision_history"][-1]
    assert "Book Cover" in entry["triggered_downstream_reviews"] and "Cover Contract" in entry["triggered_downstream_reviews"]
    assert set(diff(a, v)) == {"title_positioning.current_title", "manuscript_identity.target_audience"}
    new, old = approve_version(v, a, "Person A", TODAY)
    assert new["status"] == "APPROVED" and new["version"] == "2.0"
    assert old["status"] == "SUPERSEDED" and old["superseded_by"] == "2.0" and old["version"] == "1.0"
    effect = cascade(["boundaries.prohibited_positioning", "comparable_titles"])
    assert effect["purge_audit"] is True and effect["review"]["Query Letter"] == "NEW-09"
    assert set(CASCADE) >= {"positioning.core_statement", "title_positioning.current_title"}


def test_consumers_read_only_the_approved_bible_with_its_boundaries():
    with pytest.raises(GateRefused, match="only an APPROVED"):
        read_for("Blurb", draft())
    r = read_for("Blurb", approved())
    assert r["version"] == "1.0" and {"romantasy", "bestselling", "Fourth Wing"} <= set(r["must_not"])
    copy = "A bestselling romantasy for fans of Fourth Wing."
    found = [f["description"] for f in enforce_boundaries(copy, approved())]
    assert found == ["prohibited positioning: 'romantasy'", "unsupported claims: 'bestselling'",
                     "rejected comp: 'Fourth Wing'"]
    assert enforce_boundaries("A cold-eyed literary heist.", approved()) == []

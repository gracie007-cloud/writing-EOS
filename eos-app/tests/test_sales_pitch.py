"""The Book Sales Pitch Generator's mechanical parts (D112), checked against the page's own rules."""
import datetime as dt

import pytest

from eos_app import positioning_bible as pb
from eos_app.sales_pitch import (AUDITED_MODES, INPUTS, LABELS, LOCKS, MODES, STALE, GateRefused, approve, audit,
                                 build_packet, flag_stale, require_inputs, sentences)
from eos_app.workflow import check_order, load_components

TODAY = dt.date(2026, 12, 12)
MANIFEST = {"word_count": 98500, "format": "Novel"}
LEDGER = [{"id": "e1", "source": "Imprint One 2025 catalog"}, {"id": "e2", "source": "Circana BookScan"}]


def bible():
    flat = {"positioning_statement": "For adult heist readers ...", "differentiators": ["a moral reversal"],
            "primary_category": "Adult Fantasy", "core_reader_promise": "a con that costs a conscience",
            "primary_comps": [{"title": "The Dalvo Ledger", "year": 2024, "evidence_ref": "e2"}],
            "secondary_comps": [], "contrast_comps": [{"title": "Quiet Harbour", "year": 2016, "evidence_ref": "e2"}],
            "aspirational_comps": [], "rejected_comps": [{"title": "Fourth Wing"}], "publisher_targets": [],
            "evidence": [], "positioning_conflicts": []}
    identity = {"title": "Tovren", "pen_name": "Pen Name A", "genre": "Fantasy", "subgenre": "Heist",
                "manuscript_type": "Novel", "target_audience": {"primary": "Adult", "secondary": "", "crossover": ""}}
    b = pb.compile_draft(flat, "p1", identity, LEDGER, TODAY)
    b["title_positioning"]["current_title"] = "Tovren"
    b["boundaries"].update(prohibited_positioning=["romantasy"], unsupported_claims=[])
    return pb.advance(pb.advance(b, "PENDING_AUTHOR_REVIEW"), "APPROVED", "Person A", TODAY)


def agent_packet(b, copy="A forger must rob the vault she built before the guild buries her brother.",
                 comps=("The Dalvo Ledger",)):
    p = build_packet("AGENT_EDITOR", b, MANIFEST, "p1", "Literary Agent — Adult Fantasy")
    p["components"].update(hook=copy, category="Adult Fantasy", word_count="98,500 words",
                           distinctive_qualities="a moral reversal", comps=", ".join(comps))
    p["pitch_deliverables"].update(elevator_hook=copy, primary_pitch_copy=copy,
                                   comp_positioning_line="For readers of " + ", ".join(comps),
                                   call_to_action="May I send the full manuscript?")
    p["comps_used"] = list(comps)
    return p


def test_the_row_is_the_sales_pitch():
    c = load_components().by_step["NEW-09"]
    assert c.name == "Sales Pitch" and c.code == list(LABELS) and c.runs == "on_demand"
    assert c.candidates["comparable"] == "Gemini 4 Neon"
    assert c.candidates["fallback"] == "GPT-6.1 Sol, Claude Sonnet 5.5, Kimi K3"           # D94 order
    assert {"NEW-51", "11", "NEW-48", "4.1", "NEW-13.2"} <= set(c.needs) and c.gate_after and c.gate_when_run
    assert check_order(load_components()) == []
    assert len(MODES) == 5 and len(INPUTS) == 7 and len(LOCKS) == 5 and set(AUDITED_MODES) < set(MODES)


def test_it_runs_only_on_an_approved_bible():
    b = bible()
    draft = dict(b, status="DRAFT")
    with pytest.raises(GateRefused, match="only an APPROVED"):
        require_inputs(draft, MANIFEST, "synopsis")
    with pytest.raises(GateRefused, match="word count"):
        require_inputs(b, {}, "synopsis")
    assert "Fourth Wing" in require_inputs(b, MANIFEST, "synopsis")["must_not"]
    with pytest.raises(GateRefused, match="unknown pitch mode"):
        build_packet("BLURB", b, MANIFEST, "p1")
    p = build_packet("ELEVATOR", b, MANIFEST, "p1")
    assert p["positioning_bible_version"] == "1.0" and p["manuscript_metadata"]["word_count"] == 98500
    assert p["author_approved"] is False


def test_a_clean_agent_pitch_passes_and_is_approved_by_the_author():
    b = bible()
    p = agent_packet(b)
    r = audit(p, b, MANIFEST, 2026)
    assert r["findings"] == [] and r["claim_audit"] is False
    assert p["evidence_and_boundary_audit"]["fabricated_claims_count"] == 0
    assert p["anti_hype_self_check"]["specificity_test_passed"] is True
    with pytest.raises(GateRefused, match="Author signs off"):
        approve(p, r["findings"], None)
    assert approve(p, r["findings"], "Person A")["author_approved"] is True


def test_fabricated_claims_hype_boundaries_and_spoilers_are_caught():
    b = bible()
    copy = ("A gripping romantasy, already optioned, from an award-winning debut. "
            "In the end the brother was the guild master all along.")
    p = agent_packet(b, copy, comps=("Fourth Wing", "Quiet Harbour"))
    r = audit(p, b, MANIFEST, 2026, act_three=["the brother was the guild master"])
    checks = [f["check"] for f in r["findings"]]
    assert p["evidence_and_boundary_audit"]["fabricated_claims_count"] == 2          # optioned, award
    assert {"fabrication", "boundary", "specificity", "synopsis", "comps"} <= set(checks)
    assert any("older than 5 years" in f["description"] for f in r["findings"])
    assert p["evidence_and_boundary_audit"]["boundaries_honored"] is False
    with pytest.raises(GateRefused, match="fabricated_claims_count 2"):
        approve(p, r["findings"], "Person A")


def test_a_traced_claim_is_allowed_and_modes_hold_their_shape():
    b = bible()
    p = build_packet("BOOKSELLER_LIBRARY", b, MANIFEST, "p1")
    p["components"].update(reader_appeal="a heist with a conscience", shelf_placement="FIC009020",
                           hand_sell_reason="for readers who want the con to cost something")
    p["pitch_deliverables"]["primary_pitch_copy"] = "The comp title sold 40,000 copies sold in print."
    p["evidence_and_boundary_audit"]["verified_claims_used"] = [
        {"claim": "the comp title sold 40,000 copies sold in print", "source_ref": "e2", "confidence_grade": "A"},
        {"claim": "library holds rose, a sales signal", "source_ref": "e2", "confidence_grade": "B",
         "evidence_type": "Library Proxy"}]
    r = audit(p, b, MANIFEST, 2026)
    assert r["claim_audit"] is True and p["evidence_and_boundary_audit"]["fabricated_claims_count"] == 0
    assert [f["check"] for f in r["findings"]] == ["mode"]                           # proxy labelled as sales
    e = build_packet("ELEVATOR", b, MANIFEST, "p1")
    e["pitch_deliverables"]["elevator_hook"] = "One. Two. Three."
    assert sentences("One. Two. Three.") == 3
    assert any("past 2 sentences" in f["description"] for f in audit(e, b, MANIFEST, 2026)["findings"])


def test_a_new_bible_version_makes_every_pitch_stale():
    b = bible()
    p = agent_packet(b)
    p = approve(p, audit(p, b, MANIFEST, 2026)["findings"], "Person A")
    v2 = pb.new_version(b, {"comparable_titles.primary": [{"title": "The Dalvo Ledger", "year": 2025}]},
                        "comps refreshed", "Person A", today=TODAY)
    v2, _ = pb.approve_version(v2, b, "Person A", TODAY)
    [stale] = flag_stale([p], v2)
    assert stale["status"] == STALE and stale["author_approved"] is False
    assert any(f["check"] == "version" for f in audit(agent_packet(b), v2, MANIFEST, 2026)["findings"])

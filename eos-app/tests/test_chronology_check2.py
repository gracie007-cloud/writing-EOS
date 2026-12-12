"""Chronology Check 2's blind pass and Conflict Merger (D105). Fixtures use invented tokens only (D10)."""
import pytest

from eos_app.chronology_check2 import (FIX, LABEL, OUTCOMES, GateRefused, canonical, check_ticket, discrepancy_log,
                                       merge, review, step_a)
from eos_app.registry import load_models
from eos_app.router import experts
from eos_app.workflow import load_components


def ticket(n=42, **kw):
    t = {"issue_id": f"C-{n:03d}", "type": "Information", "severity": "HIGH", "merger_status": "NEW FINDING",
         "evidence": {"scene_a": {"location_in_text": "Chapter 11, paragraph 4", "quote": "she knew the toll was forged",
                                  "claim": "Person A knows the Tovren toll is forged"},
                      "scene_b": {"location_in_text": "Chapter 14, paragraph 7",
                                  "established_fact": "Person A first learns of the forgery"}},
         "conflict_summary": "knowledge three chapters before its discovery", "classification": "PROBABLE",
         "evidential_confidence": 0.94, "required_author_decision": "foreshadowing, omniscient narration or a leak?",
         "non_destructive_fix_note": "strip the early reference without altering voice", "automatic_fix": FIX}
    t.update(kw)
    return t


def test_check_two_runs_on_another_model_family_and_carries_the_merger():
    W, R = load_components(), load_models()
    assert LABEL in W.by_step["33"].code
    one, two = experts(W.by_step["30"], R)[0][1], experts(W.by_step["33"], R)[0][1]
    assert one.name.startswith("GPT") and two.name.startswith("Gemini")   # anti-rubber-stamp: different families
    assert canonical("probable") == "PROBABLE ERROR" and canonical("INTENTIONAL DEVICE") == "INTENTIONAL DEVICE"
    with pytest.raises(ValueError):
        canonical("LIKELY")


def test_step_a_is_blind_to_check_one():
    ok = step_a({"manuscript": "chapters", "canonical_timeline": "ledger", "story_bible": "bible"})
    assert ok["blind"]
    with pytest.raises(GateRefused, match="blind"):
        step_a({"manuscript": "chapters", "canonical_timeline": "ledger", "check1_results": ["C-001"]})
    with pytest.raises(GateRefused, match="needs"):
        step_a({"manuscript": "chapters"})
    with pytest.raises(GateRefused, match="takes only"):
        step_a({"manuscript": "chapters", "canonical_timeline": "ledger", "hints": "x"})


def test_tickets_are_grounded_in_both_scenes_and_never_fix():
    assert check_ticket(ticket()) == []
    assert check_ticket(ticket(evidence={**ticket()["evidence"], "scene_b": {
        "location_in_text": "Master Timeline, Day 14", "established_fact": "first learned"}})) == []
    bad = ticket(evidential_confidence=1.4, automatic_fix="ALLOWED", type="Mood", classification="LIKELY",
                 evidence={"scene_a": {"location_in_text": "somewhere", "claim": "x"}, "scene_b": {}})
    checks = [f["check"] for f in check_ticket(bad)]
    assert checks.count("evidence") == 2 and "grounding" in checks and "no fix" in checks
    assert checks.count("ticket") == 2                                    # unknown type, unknown class
    state = ticket(type="Character State", state="mood")
    assert [f["check"] for f in check_ticket(state)] == ["ticket"]
    assert check_ticket(ticket(type="Character State", state="physical condition")) == []


def test_the_conflict_merger_gives_each_finding_one_of_five_outcomes():
    c1 = [{"id": "A1", "subject": "Person A's arm", "scenes": ["8.1", "13.2"], "classification": "CONFIRMED ERROR",
           "cause": "injury ignored"},
          {"id": "A2", "subject": "the ferry", "scenes": ["4.1", "4.3"], "classification": "PROBABLE ERROR"},
          {"id": "A3", "subject": "the bell", "scenes": ["6.1"], "classification": "PROBABLE ERROR"},
          {"id": "A4", "subject": "the fair", "scenes": ["2.2"], "classification": "AMBIGUITY"}]
    c2 = [{"id": "B1", "subject": "person a's arm", "scenes": ["13.2", "8.1"], "classification": "CONFIRMED",
           "cause": "Injury ignored"},
          {"id": "B2", "subject": "the ferry", "scenes": ["4.1", "4.3"], "classification": "INTENTIONAL"},
          {"id": "B3", "subject": "the forged toll", "scenes": ["11.4", "14.7"], "classification": "PROBABLE"},
          {"id": "B4", "disproves": ["A3"], "quote": "the bell rang twice that night", "classification": "INTENTIONAL"},
          {"id": "B5", "subject": "the fair", "scenes": ["2.2"], "classification": "AMBIGUOUS"}]
    m = merge(c1, c2)
    got = {(x["check1"], x["check2"]): x["outcome"] for x in m}
    assert got == {("A1", "B1"): "AGREEMENT", ("A2", "B2"): "DISAGREEMENT", (None, "B3"): "NEW FINDING",
                   ("A3", "B4"): "FALSE POSITIVE", ("A4", "B5"): "UNRESOLVED"}
    assert [x["outcome"] for x in m][0] == "AGREEMENT" and m[0]["priority"] == "Critical"
    assert m[-1]["outcome"] == "FALSE POSITIVE" and m[-1]["priority"] == "Low"
    assert set(got.values()) == set(OUTCOMES)
    # a disproof with no quote does not close a Check 1 alert
    unquoted = merge([c1[2]], [{"id": "B9", "disproves": ["A3"], "classification": "INTENTIONAL"}])
    assert unquoted == [{"check1": "A3", "check2": None, "outcome": "UNRESOLVED", "priority": "Author ruling"}]


def test_review_sends_open_items_to_the_author_and_approved_errors_to_the_rewrite():
    merged = merge([], [{"id": "B3", "subject": "the forged toll", "scenes": ["11.4"], "classification": "PROBABLE"}])
    r = review(merged, [ticket()])
    assert r["author"] == merged and r["rewrite_after_approval"] == ["C-042"] and r["to"] == "35"
    assert r["automatic_fix"] == FIX
    assert review([], [ticket(classification="INTENTIONAL", severity="LOW")])["to"] is None
    with pytest.raises(GateRefused):
        review(merged, [ticket(automatic_fix="ALLOWED")])
    row = discrepancy_log([ticket()])[0]
    assert row["Location in Text"] == "Chapter 11, paragraph 4 vs. Chapter 14, paragraph 7"
    assert row["Issue Type"] == "Information (HIGH)" and row["Applied"] is False

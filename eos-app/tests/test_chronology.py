"""The Chronology Checker's ledger and tickets (D104). Fixtures use invented tokens only (D10)."""
import pytest

from eos_app.canon_math import LABEL as MATH
from eos_app.chronology import (CLASSES, DOMAINS, LABEL, REWRITE, GateRefused, audit, check_assertion, check_report,
                                decide, integrity_ratio, resolve, route, status)
from eos_app.workflow import load_components


def assertion(scene, day, time="", **kw):
    a = {"event": f"event in {scene}", "date": day, "time": time, "duration": "", "relative_position": "",
         "character": "Person A", "location": "Dalvo quay", "source_scene": scene, "confidence": "Explicit"}
    a.update(kw)
    return a


def issue(n=1, **kw):
    i = {"issue_id": f"C-{n:03d}", "domain": "Character", "severity": "HIGH", "temporal_confidence": "PROBABLE ERROR",
         "chapter_or_scene": "14.2", "established_canon": "A was 17 at the Tovren fair",
         "current_scene_claim": "A says 19", "conflict_delta": "+2 years", "classification": "LIKELY CONTINUITY ERROR",
         "automatic_rewrite": REWRITE}
    i.update(kw)
    return i


def report(issues=(), **kw):
    r = {"status": status(list(issues)), "timeline_integrity_ratio": "100%", "reconstructed_linear_timeline": [],
         "issues": list(issues)}
    r.update(kw)
    return r


def test_both_passes_carry_the_ledger_and_the_sums():
    W = load_components()
    assert W.by_step["30"].code == [MATH, LABEL]
    assert W.by_step["33"].code[:2] == [MATH, LABEL]      # plus the D105 merger label
    assert {"22.5", "NEW-04"} <= set(W.by_step["30"].needs)
    assert {"30", "NEW-04", "NEW-45"} <= set(W.by_step["33"].needs)
    assert "33" in W.by_step["NEW-48"].needs
    assert len(DOMAINS) == 8 and len(CLASSES) == 5


def test_assertions_have_their_nine_fields():
    assert check_assertion(assertion("3.1", "Day 1", "08:00")) == []
    bad = assertion("3.2", "Day 1", "dawn", confidence="Sure")
    bad.pop("event")
    bad["mood"] = "x"
    assert [f["check"] for f in check_assertion(bad)] == ["assertion"] * 3   # unknown field, no event, bad confidence
    assert check_assertion(assertion("3.3", "Day 1", "dawn", confidence="Inferred")) == []   # an implicit cue
    assert [f["check"] for f in check_assertion(assertion("3.4", "Day 1", "dawn"))] == ["assertion"]   # Explicit: HH:MM


def test_the_resolver_keeps_story_order_apart_from_narrative_order():
    told = [assertion("1.1", "Day 2", "07:30"), assertion("1.2", "Day 5", "22:00"),
            assertion("2.1", "Day 1", "08:00"),            # a flashback: told third, happens first
            assertion("2.2", "Day 1", "14:00"), assertion("2.3", "", confidence="Ambiguous")]
    r = resolve(told)
    assert [e["source_scene"] for e in r["ledger"]] == ["2.1", "2.2", "1.1", "1.2"]
    assert r["ledger"][0]["story_order_index"] == 1 and r["ledger"][0]["narrative_index"] == 3
    assert r["narrative_divergence"] == ["2.1", "2.2"] and r["unplaced"] == ["2.3"]
    iso = resolve([assertion("9.1", "1402-03-02"), assertion("9.2", "1402-03-01")])
    assert [e["source_scene"] for e in iso["ledger"]] == ["9.2", "9.1"]


def test_code_finds_object_knowledge_causal_and_two_place_conflicts():
    ev = [
        {"kind": "object", "object": "the toll ledger", "state": "destruction", "at": (8, 600), "scene": "8.2"},
        {"kind": "object", "object": "the toll ledger", "state": "possession", "at": (19, 600), "scene": "19.1"},
        {"kind": "learns", "character": "Person A", "fact": "the records were forged", "at": (14, 0), "scene": "14.1"},
        {"kind": "knows", "character": "Person A", "fact": "the records were forged", "at": (11, 0), "scene": "11.3"},
        {"id": "e20", "caused_by": "e17", "at": (20, 0), "scene": "20.1"},
        {"id": "e17", "at": (21, 0), "scene": "17.4"},
        {"character": "Person B", "location": "Dalvo quay", "at": (3, 1200), "scene": "3.2"},
        {"character": "Person B", "location": "the Tovren road", "at": (3, 1200), "scene": "24.1"},
    ]
    assert [f["check"] for f in audit(ev)] == ["Object", "Knowledge", "Causal", "Travel-Time"]
    fine = [{"kind": "object", "object": "a key", "state": "creation", "at": (1, 0), "scene": "1.1"},
            {"kind": "object", "object": "a key", "state": "transfer", "at": (2, 0), "scene": "2.1"},
            {"kind": "learns", "character": "Person C", "fact": "the bell", "at": (1, 0), "scene": "1.1"},
            {"kind": "knows", "character": "Person C", "fact": "the bell", "at": (2, 0), "scene": "2.1"}]
    assert audit(fine) == []


def test_the_report_maps_classes_to_severities_and_never_rewrites():
    assert integrity_ratio(50, 3) == "94%"
    with pytest.raises(ValueError):
        integrity_ratio(0, 0)
    assert check_report(report([issue()])) == []
    assert status([issue(temporal_confidence="INTENTIONAL DEVICE", severity="LOW", domain="Flashback")]) == "PASS"
    assert status([issue(temporal_confidence="AMBIGUITY", severity="LOW")]) == "WARNING"
    assert status([issue(temporal_confidence="CONFIRMED ERROR")]) == "ERROR"
    bad = report([issue(1, temporal_confidence="AMBIGUITY", severity="HIGH"), issue(1, automatic_rewrite="OK"),
                  issue(3, issue_id="C-3"), issue(4, domain="Flashback", temporal_confidence="PROBABLE ERROR")],
                 status="ERROR")
    checks = [f["check"] for f in check_report(bad)]
    assert checks == ["severity", "issue", "no rewrite", "issue", "flashback"]
    assert [f["check"] for f in check_report(report([issue()], status="PASS"))] == ["status"]


def test_routing_by_stage_and_the_author_decision_gate():
    r = report([issue(1), issue(2, temporal_confidence="UNRESOLVED", severity="MEDIUM"),
                issue(3, domain="Flashback", temporal_confidence="INTENTIONAL DEVICE", severity="LOW")])
    pre = route(r, "pre_draft")
    assert pre["to"] == ["31"] and pre["fix"] == ["C-001"] and pre["author"] == ["C-002"] and pre["ledger_to"] is None
    post = route(r, "post_draft")
    assert post["to"] == ["35"] and post["ledger_to"] == "NEW-48" and post["automatic_rewrite"] == REWRITE
    assert route(report([]), "post_draft")["to"] == []
    with pytest.raises(GateRefused):
        route(report([issue()], status="PASS"), "pre_draft")
    with pytest.raises(ValueError):
        route(r, "midway")
    kept = decide(issue(2, temporal_confidence="UNRESOLVED", severity="MEDIUM"), "Deliberately Concealed")
    assert (kept["temporal_confidence"], kept["severity"]) == ("INTENTIONAL DEVICE", "LOW")
    assert decide(issue(), "Erroneous")["temporal_confidence"] == "CONFIRMED ERROR"
    with pytest.raises(ValueError):
        decide(issue(), "Fix it")

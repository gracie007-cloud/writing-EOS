"""The Voice and Style Check's mechanical parts (D103). Fixtures use invented tokens only (D10)."""
import pytest

from eos_app.book_constructor import hand_off
from eos_app.style_check import (AXES, DOMAINS, LABELS, REWRITE, GateRefused, check_report, check_spec, drift_vector,
                                 line_scan, route, take_escalation, verdict)
from eos_app.workflow import load_components


def flat(v=5):
    return {a: v for a in AXES}


def report(**kw):
    vec = drift_vector(flat(), flat())
    r = {"overall_conformance": "HIGH", "routing_verdict": "PASS", "intentional_scene_overrides": [],
         "drift_vector": vec, "domain_summary": {d: "Consistent" for d in DOMAINS}, "findings": []}
    r.update(kw)
    return r


def finding(n=1, **kw):
    f = {"finding_id": f"S-{n:03d}", "domain": "Diction", "severity": "Low", "evidence": "the Dalvo quay paragraph",
         "reference": "Layer B exemplar 2", "observation": "register rises above the project baseline",
         "automatic_rewrite": REWRITE}
    f.update(kw)
    return f


def test_the_labels_match_the_component_and_the_spec_is_exemplar_first():
    c = [c for c in load_components().components if c.step == "34"][0]
    assert tuple(c.code) == LABELS
    ok = {"layers": {"A": "pen name voice", "B": "project spec", "C": []},
          "exemplars": [{"approved": True}] * 3}
    assert check_spec(ok) == []
    few = dict(ok, exemplars=[{"approved": True}, {"approved": False}, {"approved": True}])
    assert [f["check"] for f in check_spec(few)] == ["exemplars"]
    assert [f["check"] for f in check_spec(dict(ok, exemplars=[{"approved": True}] * 11))] == ["exemplars"]
    bad = {"layers": {"B": "project spec", "D": "x"}, "exemplars": [{"approved": True}] * 4,
           "genre_convention_as_style": True}
    assert [f["check"] for f in check_spec(bad)] == ["reference hierarchy", "reference hierarchy", "style vs genre"]


def test_the_drift_vector_flags_a_gap_of_two_and_exempts_layer_c_overrides():
    obs = flat()
    obs.update(humor=6, formality=7, dialogue_density=2)
    v = {a["axis"]: a for a in drift_vector(flat(), obs, overrides=("dialogue_density",))}
    assert not v["humor"]["drift_flag"]                       # 1 is tolerance
    assert v["formality"]["drift_flag"] and v["formality"]["delta"] == 2
    assert v["dialogue_density"]["exempt"] and not v["dialogue_density"]["drift_flag"]
    with pytest.raises(ValueError):
        drift_vector(flat(), dict(flat(), humor=11))
    with pytest.raises(ValueError):
        drift_vector({}, flat())


def test_the_verdict_follows_the_counts():
    ds = {d: "Consistent" for d in DOMAINS}
    calm = drift_vector(flat(), flat())
    assert verdict(calm, ds, []) == "PASS"
    assert verdict(calm, ds, [finding(severity="Medium")]) == "MINOR DRIFT"
    assert verdict(calm, dict(ds, Diction="Drift Detected"), []) == "MINOR DRIFT"
    assert verdict(calm, dict(ds, Dialogue="Violation"), []) == "MAJOR DRIFT"
    assert verdict(calm, ds, [finding(severity="High")]) == "MAJOR DRIFT"
    three = dict(flat(), humor=8, formality=8, sensory_detail=2)
    assert verdict(drift_vector(flat(), three), ds, []) == "MAJOR DRIFT"


def test_the_report_has_its_shape_never_rewrites_and_never_faults_an_override():
    assert check_report(report()) == []
    assert check_report(report(routing_verdict="MINOR DRIFT", findings=[finding(severity="Medium")])) == []
    bad = report(overall_conformance="GOOD", findings=[
        finding(1, automatic_rewrite="ALLOWED"), finding(1), finding(3, finding_id="S-3"),
        finding(4, axis="humor", severity="Severe")],
        intentional_scene_overrides=[{"axis": "humor", "layer": "C"}])
    checks = [f["check"] for f in check_report(bad)]
    assert checks.count("no rewrite") == 1 and "intentional override" in checks
    assert "report" in checks and sum(1 for c in checks if c == "finding") == 3   # duplicate, bad id, bad severity
    assert [f["check"] for f in check_report(report(routing_verdict="MAJOR DRIFT"))] == ["verdict"]
    short = report()
    short["domain_summary"].pop("Imagery")
    assert [f["check"] for f in check_report(short)] == ["domains"]
    assert check_report({"routing_verdict": "PASS"})[0]["check"] == "report"


def test_the_line_scan_names_filter_words_monotony_starters_and_stock_phrasing():
    text = ("She saw the ferry. She felt the cold. She heard the bell. "
            "When the Tovren toll came due, Person A let out a breath, eyes widening at the ledger.")
    checks = [f["check"] for f in line_scan(text)]
    assert checks.count("filter word") == 3
    assert "rhythm monotony" in checks and "repeated starter" in checks
    assert checks.count("stock phrasing") == 2
    varied = ("The ferry left at dawn, low in the water. Person A counted the coins twice. "
              "Somewhere past the quay, a bell answered the tide.")
    assert line_scan(varied) == []


def test_routing_blocks_major_drift_once_then_goes_to_the_author():
    p = route(report())
    assert p["verdict"] == "PASS" and not p["blocks"] and p["to"] == []
    m = route(report(routing_verdict="MINOR DRIFT", findings=[finding(severity="Medium")]))
    assert m["author"] and m["tickets"] == ["S-001"] and not m["blocks"]
    major = report(routing_verdict="MAJOR DRIFT", findings=[finding(severity="High")])
    first = route(major)
    assert first["blocks"] and first["to"] == ["35", "34"] and first["automatic_rewrite"] == REWRITE
    second = route(major, recheck=True)
    assert second["blocks"] and second["author"] and second["to"] == []
    with pytest.raises(GateRefused):
        route(report(routing_verdict="MAJOR DRIFT"))
    esc = take_escalation(hand_off([{"check": "assembly drift", "description": "repetitive chapter openings"}]))
    assert esc["scope"] == "manuscript" and esc["then"] == ["35"]
    with pytest.raises(GateRefused):
        take_escalation(hand_off([]))
    with pytest.raises(GateRefused):
        take_escalation(dict(hand_off([{"check": "x", "description": "y"}]), rewrite_by_constructor=True))

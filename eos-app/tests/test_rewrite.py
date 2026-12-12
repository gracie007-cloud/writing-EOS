"""The Rewrite's mechanical parts (D106). Fixtures use invented tokens only (D10)."""
import pytest

from eos_app.rewrite import (DELTA_AXES, FIDELITY, HIERARCHY, IMPROVEMENT, INPUT_STACK, LABEL, MODES, PROTECTED,
                             REAUDIT, GateRefused, check_delta, check_envelope, check_inputs, check_packet, fidelity,
                             length_check, prompt_envelope, route)
from eos_app.workflow import load_components


def envelope(**kw):
    e = {"scene_id": "17.3", "rewrite_mode": "SUBTEXT", "improve": ["subtext"],
         "preserve": ["Person A's suspicion", "her composure", "Person B's evasiveness", "the Dalvo key", "the ending"],
         "reduce": ["explicit emotional labelling", "explanatory dialogue"],
         "do_not": ["add a revelation", "change the ending", "introduce romance"]}
    e.update(kw)
    return e


def delta(**kw):
    d = {"plot_events": "0%", "character_behavior": "2%", "information_state": "0%", "chronology": "0%",
         "worldbuilding": "0%", "emotional_trajectory": "1%", "sentence_structure": "63%", "vocabulary": "41%",
         "imagery": "28%", "rhythm": "47%"}
    d.update(kw)
    return d


ORIGINAL = "Person A watched the Tovren clerk and felt afraid, so afraid, of the key he held. " * 4


def packet(**kw):
    p = {"scene_id": "17.3", "rewrite_mode": "SUBTEXT",
         "structural_shift_summary": ["Turned stated fear into physical micro-actions.",
                                      "Tightened the clerk's explanation into deflection."],
         "rewritten_prose": "Person A kept her hands flat on the Tovren counter while the clerk turned the key. " * 4,
         "creative_delta": delta(), "fidelity_check": {k: True for k in FIDELITY}, "unrequested_creative_changes": 0}
    p.update(kw)
    return p


def test_the_label_the_hierarchy_and_the_modes():
    assert LABEL in load_components().by_step["35"].code
    assert len(HIERARCHY) == 12 and HIERARCHY[:7] == PROTECTED and HIERARCHY[7:] == IMPROVEMENT
    assert MODES[-1] == "STRUCTURAL" and len(MODES) == 7 and len(INPUT_STACK) == 8
    assert len(DELTA_AXES) == 10 and len(FIDELITY) == 10
    assert set(REAUDIT) == set(MODES) and REAUDIT["STRUCTURAL"] == ["NEW-44", "33"]


def test_the_envelope_is_bounded_and_structural_needs_the_author():
    assert check_envelope(envelope()) == []
    assert {f["check"] for f in check_envelope(envelope(improve=["make this better"]))} == {"generic"}
    assert {f["check"] for f in check_envelope(envelope(preserve=[], reduce=[]))} == {"envelope"}
    assert check_envelope(envelope(rewrite_mode="FAITHFUL", reduce=[])) == []      # only subtractive modes reduce
    assert {f["check"] for f in check_envelope(envelope(rewrite_mode="ULTRA"))} == {"mode"}
    assert {f["check"] for f in check_envelope(envelope(rewrite_mode="STRUCTURAL"))} == {"structural"}
    assert check_envelope(envelope(rewrite_mode="STRUCTURAL"), author_authorized=True) == []
    text = prompt_envelope(envelope())
    assert text.startswith("REWRITE — SUBTEXT: improve subtext while preserving") and "already work" in text
    with pytest.raises(GateRefused):
        prompt_envelope(envelope(do_not=[]))


def test_the_original_prose_is_always_read():
    full = {k: "x" for k in INPUT_STACK}
    assert check_inputs(full) == []
    brief_only = dict(full, original_prose="", scene_brief="the brief")
    assert {f["check"] for f in check_inputs(brief_only)} == {"input stack", "original prose"}


def test_the_protected_delta_holds_unless_structural():
    assert check_delta(delta(), "SUBTEXT") == []                                   # the page's own worked packet
    assert [f["check"] for f in check_delta(delta(plot_events="12%"), "DEEP")] == ["protected axis"]
    assert check_delta(delta(plot_events="12%"), "STRUCTURAL") == []
    bad = check_delta(dict(delta(rhythm="lots"), tone="5%"), "VOICE")
    assert [f["check"] for f in bad] == ["creative delta", "creative delta"]


def test_the_fidelity_gate_rejects_any_unrequested_change():
    ok = {k: True for k in FIDELITY}
    assert fidelity(ok, 0, "VOICE") == {"verdict": "PASS", "failed": [], "unrequested_creative_changes": 0,
                                        "regenerate": False}
    assert fidelity(ok, 1, "VOICE")["verdict"] == "REJECT_AND_REGENERATE"
    events = dict(ok, scene_events=False)
    assert fidelity(events, 0, "DEEP")["failed"] == ["scene_events"]
    assert fidelity(events, 0, "STRUCTURAL", author_authorized=True)["verdict"] == "PASS"
    assert fidelity(events, 0, "STRUCTURAL")["regenerate"]                          # unauthorized: no exemption
    assert fidelity(dict(ok, ending=False), 0, "STRUCTURAL", author_authorized=True)["failed"] == ["ending"]


def test_length_discipline_the_packet_and_the_routing():
    assert length_check(ORIGINAL, ORIGINAL + ORIGINAL, "VOICE")[0]["check"] == "length"
    assert length_check(ORIGINAL, ORIGINAL + ORIGINAL, "PACING") == []
    assert length_check(ORIGINAL, "word " * 50, "FAITHFUL", budget=50) == []
    assert check_packet(packet(), ORIGINAL) == []
    one = packet(structural_shift_summary=["only one"])
    assert [f["check"] for f in check_packet(one)] == ["shift summary"]
    leak = packet(unrequested_creative_changes=1)
    findings = check_packet(leak)
    assert [f["check"] for f in findings] == ["fidelity"]
    assert route(leak, findings) == {"action": "regenerate", "to": ["35"], "findings": findings,
                                     "replaces_draft": False}
    assert route(packet(), []) == {"action": "reaudit", "to": ["NEW-47"], "then": "NEW-48", "full_reaudit": False,
                                   "replaces_draft": False}
    structural = route(packet(rewrite_mode="STRUCTURAL"), [])
    assert structural["to"] == ["NEW-44", "33"] and structural["full_reaudit"]
    assert route(packet(rewrite_mode="HUMANIZE"), [])["to"] == ["34"]

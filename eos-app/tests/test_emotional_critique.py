"""The Chapter Emotional Critique's mechanical parts (D100). Fixtures use invented tokens only (D10)."""
import pytest

from eos_app.emotional_critique import (CLASSIFICATIONS, DIMENSIONS, LABELS, MATRIX, GateRefused, arc_check,
                                        check_matrix, classifications, hand_off, needs_arc_scan, repetition,
                                        scan_overwriting)


def matrix(**kw):
    m = {"scene_or_chapter": "Scene 17.3", "diagnostic_classification": "PARTIALLY EARNED",
         "authorial_intent_override": "", "intended_emotional_effect": "Person A admits needing Person B",
         "actual_emotional_trajectory": "deflection to irritation to an almost-admission",
         "character_emotional_state": {"beginning": "guarded", "turning_point": "the Tovren receipt", "end": "exposed"},
         "emotional_causality": "the unpaid toll exposes the lie A built the season on",
         "emotional_credibility": "fits A's arc milestone; the belief that asking is weakness still holds",
         "subtext": {"what_is_being_said": "Fine.", "what_is_actually_meant": "Don't go."},
         "vulnerability": "A almost asks B to stay and withholds it", "escalation": "qualitative, one skipped turn",
         "contradiction": "relief and shame together", "behavioral_expression": "A lets go of the drawer",
         "relational_effect": "B now holds the power", "character_state_delta": "A stops hiding the ledger",
         "reader_invitation": "the withheld request invites the reader to supply it",
         "emotional_payoff": "partly paid: the setup is two chapters thin",
         "diagnostics": {"emotional_weaknesses": ["the recognition turn is skipped"], "emotional_overstatements": [],
                         "emotional_gaps": ["no breather after the receipt"], "repetition_flags": []},
         "recommended_interventions": ["add a recognition beat before the receipt lands"]}
    m.update(kw)
    return m


def checks(found):
    return {f["check"] for f in found}


def test_labels_constants_and_a_clean_matrix():
    assert LABELS == ("critique matrix and diagnostic classifications", "repetition, restraint and scope checks")
    assert len(DIMENSIONS) == 8 and len(CLASSIFICATIONS) == 8 and len(MATRIX) == 19
    assert check_matrix(matrix()) == []
    assert classifications(matrix(diagnostic_classification=["ARC-DEPENDENT", "EARNED"])) == ["ARC-DEPENDENT", "EARNED"]
    assert needs_arc_scan(matrix(diagnostic_classification=["ARC-DEPENDENT", "EARNED"]))
    assert not needs_arc_scan(matrix())


def test_no_scores_no_reader_predictions_and_canonical_tags_only():
    bad = matrix(diagnostic_classification=["MOVING"], emotional_payoff="Emotional Impact: 8.7/10",
                 reader_invitation="The reader will definitely cry here", vulnerability="")
    del bad["subtext"]
    found = check_matrix(bad)
    text = " ".join(f["description"] for f in found)
    assert checks(found) >= {"classification", "no-score", "reader", "matrix"}
    assert "'8.7/10'" in text and "no subtext" in text and "no vulnerability" in text
    assert checks(check_matrix(matrix(escalation="about 80% of the way there"))) == {"no-score"}


def test_intended_restraint_is_judged_against_the_intent():
    restrained = matrix(authorial_intent_override="INTENDED RESTRAINT", diagnostic_classification="EMOTIONALLY FLAT",
                        diagnostics={"emotional_weaknesses": ["the scene lacks emotion"], "emotional_overstatements": [],
                                     "emotional_gaps": [], "repetition_flags": []})
    found = [f for f in check_matrix(restrained) if f["check"] == "override"]
    assert len(found) == 2
    ok = matrix(authorial_intent_override="INTENDED RESTRAINT", diagnostic_classification="INTENTIONALLY RESTRAINED",
                recommended_interventions=[], diagnostics={k: [] for k in ("emotional_weaknesses",
                                                                          "emotional_overstatements",
                                                                          "emotional_gaps", "repetition_flags")})
    assert check_matrix(ok) == []
    # outside an override, a flatness complaint is an ordinary diagnosis
    assert "override" not in checks(check_matrix(matrix(diagnostic_classification="EMOTIONALLY FLAT")))


def test_interventions_scope_and_consequence():
    assert checks(check_matrix(matrix(recommended_interventions=[]))) == {"interventions"}
    assert checks(check_matrix(matrix(recommended_interventions=["fix the comma splice in paragraph 3"]))) == {"scope"}
    ornamental = matrix(diagnostic_classification="EARNED", character_state_delta="unchanged")
    assert checks(check_matrix(ornamental)) == {"consequence"}
    same = matrix(diagnostic_classification="EARNED",
                  character_emotional_state={"beginning": "guarded", "turning_point": "x", "end": "Guarded"})
    assert checks(check_matrix(same)) == {"consequence"}
    assert arc_check(False, False) is None
    assert arc_check(True, False) == "INCONSISTENT" and arc_check(True, True) == "INTENTIONAL DRAMATIC RUPTURE"


def test_overwriting_scan_repetition_and_the_rewrite_handoff():
    calm = "Person A set the cup down and did not look at the door. " * 20
    assert scan_overwriting(calm) == []
    wet = ("She was utterly devastated. Tears ran. She sobbed and wept, crying into the tears. "
           "She felt devastated. It was heartbreaking. ") * 2
    found = scan_overwriting(wet)
    text = " ".join(f["description"] for f in found)
    assert len(found) == 4 and "crying words" in text and "declarations" in text
    assert "intensity ladder" in text and "authorial telling" in text
    beats = [{"chapter": n, "motif": "Dalvo's leaving", "shift": ""} for n in (4, 5, 6)]
    assert [f["check"] for f in repetition(beats)] == ["repetition"]
    assert "chapters 4, 5, 6" in repetition(beats)[0]["description"]
    beats[1]["shift"] = "A now blames herself"
    assert repetition(beats) == []
    assert repetition(beats[:2]) == []
    done = hand_off(matrix())
    assert done["recommended_interventions"] == ["add a recognition beat before the receipt lands"]
    assert done["classifications"] == ["PARTIALLY EARNED"] and done["arc_scan"] is False
    with pytest.raises(GateRefused, match="no intervention"):
        hand_off(matrix(recommended_interventions=[]))

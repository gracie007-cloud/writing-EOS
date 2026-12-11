import pytest

from eos_app import personality_state as ps
from eos_app.workflow import load_components


def exam():
    return {
        "exam_id": "cpse-0001", "character_id": "A", "character_name": "Person A",
        "location": {"chapter": "17", "scene": "3", "timestamp": "night"},
        "baseline_and_prior": {"baseline_personality_ref": "PT-A", "baseline_emotional_tone": "controlled",
                               "dominant_ta_ego_state": "Adult", "previous_state": "composed"},
        "current_state_diagnosis": {
            "current_state": "CONTROL-SEEKING / THREAT-ACTIVATED", "state_classification": "stress_activated",
            "state_vs_trait_verdict": "state", "triggering_event": "B disappears",
            "character_interpretation": "I failed to protect them", "emotional_activation": "guilt + uncertainty",
            "psychological_pressure": "no information", "active_defense_mechanisms": ["Control", "Intellectualization"],
            "stress_level_1_to_10": 8, "cognitive_dissonance_0_to_1": 0.6},
        "multidimensional_state_vector": {d: {f: "x" for f in fs} for d, fs in ps.DOMAINS.items()},
        "mask_and_relational_expression": {
            "internal_authentic_state": "terrified", "desired_presentation_mask": "composed",
            "actual_external_presentation": "excessively precise", "subtext_vs_surface_action": "x",
            "relationship_specific_variations": [{"counterpart_id": "C", "activated_state": "authoritative"}]},
        "continuity_and_coherence": {
            "state_transition_chain": "controlled -> guilt -> hypervigilant -> investigates obsessively",
            "traits_unchanged": ["analytical"], "traits_under_pressure": ["independence"],
            "beliefs_reinforced_or_challenged": [], "regression_or_adaptation_note": "",
            "is_state_change_justified": True, "examiner_coherence_notes": "", "arc_relevance": "",
            "evidence": ["'I'll check the logs again.'"], "confidence": "MODERATE", "ambiguities": [],
            "author_decisions_required": []},
    }


def test_character_state_is_wired_to_the_cpse_page():
    c = load_components().by_step["27.5"]
    assert (c.runs, c.swarm, c.needs, c.code) == ("per_chapter", "full", ["24", "27", "CD-03b", "CD-03a"],
                                                  list(ps.LABELS))
    assert len(ps.DOMAINS) == 7 and len(ps.TRIGGERS) == 18 and len(ps.VERDICTS) == 7
    assert ps.check_exam(exam()) == []


def test_the_exam_is_a_causal_state_never_a_bare_label():
    e = exam()
    d = e["current_state_diagnosis"]
    d["current_state"] = "INTJ"
    d["character_interpretation"] = ""
    d["active_defense_mechanisms"] = ["Sulking"]
    d["stress_level_1_to_10"] = 11
    e["multidimensional_state_vector"]["moral"].pop("shame")
    e["mask_and_relational_expression"]["actual_external_presentation"] = ""
    assert [f["check"] for f in ps.check_exam(e)] == [
        "bare label", "causal chain", "defense", "stress", "state vector", "mask"]


def test_one_crisis_never_becomes_a_trait():
    assert ps.classify(1, temporary_cause=True) == "state"
    assert ps.classify(1) == "state_deviation"
    assert ps.classify(2) == "behavioral_pattern"
    assert ps.classify(4, stable_anchors=3) == "potential_trait_modification"
    assert ps.classify(5, pages_spanned=220) == "developmental_change"
    assert ps.classify(1, worldview_revelation=True) == "belief_state_change"
    assert ps.classify(1, restructuring=True) == "arc_level_change"
    assert [ps.stress_expression(t) for t in ("Analytical", "Protective")] == ["Controlling", "Possessive"]
    with pytest.raises(ValueError):
        ps.stress_expression("Cheerful")


def test_trait_and_arc_change_go_to_the_author_with_three_anchors():
    e = exam()
    e["current_state_diagnosis"]["state_vs_trait_verdict"] = "arc_level_change"
    assert [f["check"] for f in ps.check_exam(e)] == ["escalation", "escalation"]
    e["continuity_and_coherence"]["author_decisions_required"] = ["Author + Arc Developer: restructuring?"]
    assert ps.check_exam(e) == []
    e["current_state_diagnosis"]["state_vs_trait_verdict"] = "potential_trait_modification"
    ledger = [{"chapter": str(n), "state": "distrustful", "pattern": "distrust", "anchor": True} for n in (18, 20)]
    assert [f["check"] for f in ps.check_verdict(e, ledger, "distrust")] == ["anchors"]
    ledger.append({"chapter": "22", "state": "distrustful", "pattern": "distrust", "anchor": True})
    assert ps.check_verdict(e, ledger, "distrust") == []


def test_the_ledger_is_append_only_and_catches_continuity_breaks():
    ledger = ps.append([], {"chapter": "17", "state": "traumatised", "stress": 9, "drift": "Temporary deviation"})
    ledger = ps.append(ledger, {"chapter": "18", "state": "calm", "stress": 2})
    with pytest.raises(ps.LedgerIsAppendOnly):
        ps.append(ledger, {"chapter": "17", "state": "rewritten"})
    with pytest.raises(ValueError):
        ps.append(ledger, {"chapter": "19", "state": "x", "drift": "Vibes"})
    assert ps.continuity_breaks(ledger) == ["Ch. 18: stress 9 -> 2 after Ch. 17 with no justified transition"]
    ledger[1]["transition"] = "a night of sleep and B found alive"
    assert ps.continuity_breaks(ledger) == []

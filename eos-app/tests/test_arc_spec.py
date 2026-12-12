import pytest

from eos_app.arc_spec import LABEL, ArcLocked, check_spec, lock, revise
from eos_app.workflow import load_components

BEATS = [  # (plot, stakes, adaptation, belief, relapse)
    ("Exposition", "Secure", "Protection", "Lie", False),
    ("Inciting Incident", "Threatened", "Disruption", "Threat", False),
    ("Rising Action", "Threatened", "Negotiation", "Want", False),
    ("Midpoint", "Threatened", "Resistance", "Need", True),       # suppresses the proof: back before forward
    ("Pre-Climax", "Unmet", "Collapse", "Reckoning", False),
    ("Climax", "Unmet", "Acceptance", "Truth", False),
    ("Denouement", "Restored", "Integration", "New Self", False),
]


def spec(**over):
    s = {"arc_spec_id": "ARC-1", "project_id": "P", "character_id": "Person A", "canon_status": "PROVISIONAL",
         "arc_type": "Positive", "gant_2_outcome": "Bittersweet",
         "origin_and_spine": {"beat_0_ghost_unmet_pillar": "Belonging went Unmet when the parent left",
                              "lie_protective_strategy": "loyalty is protection", "want_visibly_threatened_pillar":
                              "keep the family whole", "need_true_midpoint_pillar": "separation is not betrayal",
                              "core_fear": "abandonment", "cost_of_transformation_or_refusal": "Person B's trust"},
         "four_ring_progression": [
             {"beat_number": i + 1, "plot_ring": p, "stakes_ring_pillar_state": st, "adaptation_ring": a,
              "belief_ring": b, "is_backward_oscillation_relapse": r,
              "causal_trigger_making_old_state_unsustainable": f"trigger {i + 1}",
              "proof_scene_refs": [f"CH{i + 1:02d}_SC01"]} for i, (p, st, a, b, r) in enumerate(BEATS)],
         "state_delta_summary": {d: {"beginning": f"{d} before", "end": f"{d} after"} for d in
                                 ("belief", "desire", "fear", "self_image", "relationships", "agency", "knowledge")},
         "gant_2_validation_metrics": {"passed_through_collapse": True, "adaptation_oscillation_count": 1,
                                       "midpoint_shifted_pillar": True, "residual_unmet_pillar_next_ghost": ""}}
    s.update(over)
    return s


def test_a_causal_arc_with_a_relapse_before_collapse_passes():
    assert check_spec(spec()) == []


def test_the_arc_type_must_permit_the_outcome():
    found = check_spec(spec(arc_type="Corruption", gant_2_outcome="Triumph"))
    assert [f["check"] for f in found] == ["outcome"]


def test_every_beat_needs_a_cause_and_a_proof_scene():
    s = spec()
    s["four_ring_progression"][2]["causal_trigger_making_old_state_unsustainable"] = ""
    s["four_ring_progression"][5]["proof_scene_refs"] = []
    assert {f["check"] for f in check_spec(s)} == {"causality", "evidence"}


def test_no_relapse_before_collapse_and_metrics_that_disagree_are_caught():
    s = spec()
    s["four_ring_progression"][3].update(adaptation_ring="Negotiation", is_backward_oscillation_relapse=False)
    text = " | ".join(f["description"] for f in check_spec(s))
    assert "no backward oscillation (relapse) before Collapse" in text
    assert "oscillation count says 1; the beats loop back 0 times" in text
    s = spec()
    s["four_ring_progression"][3]["is_backward_oscillation_relapse"] = False
    assert any("not marked as a relapse" in f["description"] for f in check_spec(s))
    s = spec()
    s["four_ring_progression"][4]["plot_ring"] = "Rising Action"
    assert any("Plot Ring moves backward" in f["description"] for f in check_spec(s))


def test_a_changing_arc_must_change_belief_and_a_locked_spec_is_canon():
    s = spec()
    s["state_delta_summary"]["belief"] = {"beginning": "loyalty is protection", "end": "loyalty is protection"}
    assert any("ends with the belief it began with" in f["description"] for f in check_spec(s))
    with pytest.raises(ValueError):
        lock(s)
    locked = lock(spec())
    assert locked["canon_status"] == "APPROVED_IMMUTABLE" and spec()["canon_status"] == "PROVISIONAL"
    with pytest.raises(ArcLocked):
        revise(locked, {"arc_type": "Tragic"})
    with pytest.raises(ArcLocked):
        lock(locked)
    arc = load_components().by_step["13"]
    assert LABEL in arc.code and arc.needs == ["8", "CD-03a"]

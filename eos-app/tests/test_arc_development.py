import pytest

from eos_app.arc_development import LABEL, MapLocked, check_map, lock, revise, unsupported
from eos_app.workflow import load_components

LEDGER = [  # (chapter, movement)
    ("CH01", "reinforced"), ("CH04", "resistance"), ("CH08", "relapse"),
    ("CH12", "break"), ("CH16", "development"), ("CH20", "transformation"),
]
CHAPTERS = [f"CH{i:02d}" for i in range(1, 21)]


def dmap(**over):
    m = {"development_map_id": "DM-1", "project_id": "P", "character_id": "Person A", "source_arc_spec_ref": "ARC-1",
         "canon_status": "PROVISIONAL",
         "arc_classification": {"primary_arc_type": "Positive", "granular_mode": "Full"},
         "initial_state": {"worldview_and_false_belief": "control keeps people safe", "desire_vs_need": "safety vs trust",
                           "fear_and_wound": "loss after a hidden truth", "coping_strategy": "conceal",
                           "identity_and_moral_position": "the protector"},
         "target_and_final_state": {"worldview_and_belief": "trust keeps people whole", "coping_strategy": "disclose",
                                    "identity_and_moral_position": "a partner", "unresolved_residue": []},
         "chapter_development_ledger": [
             {"chapter_id": ch, "scene_refs": [f"{ch}_SC01"], "entering_psychological_state": "state",
              "pressures": {"external": "loss", "relational": "Person B's distrust", "internal": ""},
              "contradiction_and_interpretation": "" if mv == "reinforced" else "control failed here",
              "choice_and_behavior": "chooses", "consequence_and_plot_impact": "the plot turns",
              "movement_type": mv, "four_dimension_delta": {d: f"{d} shift" for d in
                                                             ("psychological", "behavioral", "relational", "identity")}}
             for ch, mv in LEDGER],
         "integrity_audit_9_points": {"causal_test_passed": True, "resistance_and_false_resolution_present": True,
                                      "evidence_and_behavioral_proof_verified": True,
                                      "cost_and_consequence_verified": True, "plot_and_relationship_coupled": True,
                                      "removal_test_verdict": "ESSENTIALLY_COUPLED", "unsupported_arc_transitions": []}}
    m.update(over)
    return m


def test_a_causal_ledger_with_a_relapse_and_a_break_passes():
    assert check_map(dmap(), CHAPTERS) == []


def test_a_movement_without_a_proof_scene_is_an_unsupported_transition_the_audit_must_name():
    m = dmap()
    m["chapter_development_ledger"][2]["scene_refs"] = []
    assert unsupported(m) == ["CH08"]
    found = check_map(m)
    assert any("UNSUPPORTED ARC TRANSITION: chapter CH08" in f["description"] for f in found)
    assert any("audit misses unsupported transitions in chapters CH08" in f["description"] for f in found)
    m["integrity_audit_9_points"]["unsupported_arc_transitions"] = ["CH08"]
    assert [f["check"] for f in check_map(m)] == ["evidence"]


def test_no_instant_epiphany_and_no_change_without_resistance():
    m = dmap()
    for e in m["chapter_development_ledger"]:
        e["movement_type"] = {"relapse": "development", "resistance": "transformation"}.get(e["movement_type"],
                                                                                            e["movement_type"])
    checks = {f["check"] for f in check_map(m)}
    assert {"epiphany", "resistance"} <= checks
    m = dmap()
    m["target_and_final_state"]["worldview_and_belief"] = "control keeps people safe"
    assert any("ends with the worldview it began with" in f["description"] for f in check_map(m))


def test_the_ledger_follows_the_outline_and_every_chapter_is_causal():
    m = dmap()
    led = m["chapter_development_ledger"]
    led[1], led[2] = led[2], led[1]
    led[0]["pressures"] = {"external": "", "relational": "", "internal": ""}
    led[3]["four_dimension_delta"].pop("identity")
    text = " | ".join(f["description"] for f in check_map(m, CHAPTERS))
    assert "not in the outline's chapter order" in text
    assert "chapter CH01 names no pressure" in text and "chapter CH12: no identity change recorded" in text
    assert any("not in the outline" in f["description"] for f in check_map(dmap(), CHAPTERS[:10]))


def test_decoupling_goes_to_the_author_and_an_approved_map_is_canon():
    m = dmap()
    m["integrity_audit_9_points"]["removal_test_verdict"] = "ARC_PLOT_DECOUPLING_FLAG"
    assert [f["check"] for f in check_map(m)] == ["decoupling"]
    with pytest.raises(ValueError):
        lock(m)
    locked = lock(m, CHAPTERS, ornamental_arc_intended=True)
    assert locked["canon_status"] == "APPROVED" and locked["author_confirmed_ornamental_arc"]
    assert m["canon_status"] == "PROVISIONAL"
    with pytest.raises(MapLocked):
        revise(locked, {"source_arc_spec_ref": "ARC-2"})
    with pytest.raises(MapLocked):
        lock(locked)
    beats = load_components().by_step["20.1"]
    assert LABEL in beats.code and beats.needs == ["NEW-32", "13", "13.4"]

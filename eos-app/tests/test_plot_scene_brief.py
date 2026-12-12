"""Plot Scene Brief checks (D94): schema, provenance quarantine, Scene Contract, boundary lock, handoff."""
import pytest

from eos_app import plot_scene_brief as psb
from eos_app.workflow import load_components


def T(text, tag):
    return {"text": text, "provenance": tag}


def brief():
    return {
        "scene_id": "17.3", "pov": "Person A", "location": "the old pump house", "time": "23:40",
        "target_word_count": 2200,
        "dramatic_purpose": {"primary": T("Person A learns the ledger was altered on purpose", "DERIVED"),
                             "secondary": [T("plant the second signature for Act III", "INHERITED")]},
        "core_conflict": {"scene_objective": T("make the keeper name who altered the ledger", "DERIVED"),
                          "opposing_force": T("the keeper fears for his family", "PROPOSED"),
                          "immediate_stakes": T("one hour before the ledger burns", "INHERITED")},
        "conflict_progression": [T("arrival and questioning", "DERIVED"), T("the keeper refuses", "DERIVED"),
                                 T("Person A finds a contradiction", "DERIVED"),
                                 T("partial confession", "DERIVED")],
        "information_architecture": {"revelation": T("the drainage was not ordered for the flood", "INHERITED"),
                                     "foreshadowing": T("a second signature on the burned page", "PROPOSED"),
                                     "information_withheld": ["who ordered the alteration"]},
        "value_and_state_shifts": {"character_movement": "Certainty → Suspicion",
                                   "relationship_movement": "trust in Person B falls; understanding rises"},
        "ending_beat": T("the keeper hands over the archive key", "PROPOSED"),
        "sibling_brief_hooks": {"setting_and_sensory_hooks": ["wet iron", "one bulb swinging"],
                                "subtext_and_unspoken_motives": ["the keeper protects his own"]},
        "continuity_dependencies": [{"constraint": "the drainage date holds", "source": "Story Bible"}],
        "proposed_canon_items": ["the keeper fears for his family", "a second signature on the burned page",
                                 "the keeper hands over the archive key"],
    }


def test_labels_match_scene_plan_code():
    assert set(psb.LABELS) == set(load_components().by_step["27"].code)
    assert psb.COUNTED + psb.JUDGED == (1, 3, 5, 2, 4)


def test_a_complete_brief_passes_and_every_proposed_item_is_quarantined():
    assert psb.check_brief(brief()) == []
    b = brief()
    b["proposed_canon_items"] = b["proposed_canon_items"][:1] + ["a ghost train"]
    checks = [f["description"] for f in psb.check_brief(b) if f["check"] == "quarantine"]
    assert len(checks) == 3 and any("a ghost train" in c for c in checks)
    b = brief()
    b["conflict_progression"][0]["provenance"] = "CANON"
    assert [f["check"] for f in psb.check_brief(b)] == ["provenance"]


def test_scene_contract_catches_leaks_repeats_static_state_and_thin_beats():
    b = brief()
    b["conflict_progression"].append(T("the keeper names who ordered the alteration", "DERIVED"))
    assert "must_not_leak" in {f["check"] for f in psb.check_brief(b)}
    assert {f["check"] for f in psb.check_brief(brief(), locked=["burned page"])} == set()   # a plant, not a leak
    assert {f["check"] for f in psb.check_brief(brief(), locked=["archive key"])} == {"must_not_leak"}
    rep = psb.check_brief(brief(), delivered=["The drainage was not ordered for the flood."])
    assert [f["check"] for f in rep] == ["must_not_repeat"]
    b = brief()
    b["value_and_state_shifts"]["character_movement"] = "Certainty → certainty"
    b["conflict_progression"] = b["conflict_progression"][:2]
    b["continuity_dependencies"][0]["source"] = ""
    assert {f["check"] for f in psb.check_brief(b)} == {"must_change_state", "beats", "continuity_source"}


def test_boundary_lock_and_mechanical_risks():
    b = brief()
    b["conflict_progression"][1]["text"] = 'He says, "Your brother was never supposed to leave this town alive."'
    assert [f["check"] for f in psb.check_brief(b)] == ["boundary_lock"]
    b = brief()
    b["dramatic_purpose"]["secondary"] = []
    b["information_architecture"]["information_withheld"] = []
    b["ending_beat"] = T("", "DERIVED")
    b["proposed_canon_items"] = b["proposed_canon_items"][:2]
    checks = {f["check"] for f in psb.check_brief(b)}
    assert {"risk_1", "risk_3", "risk_5"} <= checks


def test_only_the_author_promotes_canon_and_the_brief_hands_off_to_the_prose_contract():
    b = brief()
    with pytest.raises(psb.GateRefused):
        psb.approve_canon(b, "the keeper fears for his family", "Logic Check")
    done = psb.approve_canon(b, "the keeper fears for his family", "Author")
    assert done["core_conflict"]["opposing_force"]["provenance"] == "INHERITED"
    assert "the keeper fears for his family" not in done["proposed_canon_items"]
    assert b["core_conflict"]["opposing_force"]["provenance"] == "PROPOSED"            # input unchanged
    assert psb.check_brief(done) == []
    pc = psb.to_prose_contract(b)
    assert (pc["opening_state"], pc["closing_state"]) == ("Certainty", "Suspicion")
    assert pc["forbidden_changes"] == ["who ordered the alteration"]
    assert pc["world_requirements"] == ["wet iron", "one bulb swinging"]
    assert pc["required_revelations"] == ["the drainage was not ordered for the flood"]

from eos_app.direction import LABEL, author_decisions, check_brief, latest_approved_delta, needs_author
from eos_app.workflow import load_components


def delta(rid, who, status="APPROVED"):
    return {"delta_record_id": rid, "canon_status": status, "event_identification": {"character_id": who}}


DELTAS = [delta("D-1", "Person A"), delta("D-2", "Person B"), delta("D-3", "Person A"),
          delta("D-4", "Person A", "PROVISIONAL")]


def brief(**over):
    b = {"direction_brief_id": "B-1", "project_id": "P", "character_id": "Person A", "chapter_and_scene_id": "CH09_SC02",
         "inherited_delta_ref": "D-3",
         "entering_character_state": {"psychological_and_emotional": "guarded trust", "cognitive_and_knowledge": [],
                                      "relational_baseline": {}},
         "scene_objectives": {"surface_objective": "get the ledger", "hidden_or_conflicting_objectives": [],
                              "behavioral_strategy": "flatter, then wait"},
         "emotional_and_psychological_direction": {
             "openly_expressed": ["impatience"], "suppressed_or_displaced": ["fear"],
             "active_psychological_contradiction": "needs B, distrusts B",
             "relational_modulations": [{"counterpart_character_id": "Person B", "power_and_trust_dynamic": "even",
                                         "behavioral_shift": "shorter sentences"}]},
         "voice_and_embodiment": {"idiolect_and_cadence_cues": ["clipped"]},
         "canon_constraints": ["must not mention the forged seal"],
         "direction_notes": {"mandatory_beats": ["A hesitates at the door"], "permissible_variations": [],
                             "author_decisions": []}}
    b.update(over)
    return b


def test_a_clean_brief_inherits_the_latest_approved_delta():
    assert latest_approved_delta(DELTAS, "Person A") == "D-3"          # the provisional D-4 is not inherited
    assert latest_approved_delta(DELTAS, "Person C") is None
    assert check_brief(brief(), DELTAS, {"not_yet": ["the forged seal"]}) == []   # constraints may name it
    assert not needs_author(brief())


def test_the_checks():
    checks = lambda b, ks=None: [f["check"] for f in check_brief(b, DELTAS, ks)]
    assert checks(brief(inherited_delta_ref="D-1")) == ["delta inheritance"]
    assert checks(brief(inherited_delta_ref="D-4")) == ["delta inheritance"]
    leak = brief(scene_objectives={"surface_objective": "confront B about the forged seal",
                                   "behavioral_strategy": "accuse"})
    assert checks(leak, {"not_yet": ["the Forged Seal"]}) == ["knowledge leak"]
    e = brief()["emotional_and_psychological_direction"]
    twice = dict(e, relational_modulations=e["relational_modulations"] * 2 + [{"counterpart_character_id": "Person A"}])
    assert checks(brief(emotional_and_psychological_direction=twice)) == ["relationship dynamics"] * 2
    assert checks(brief(scene_objectives={"surface_objective": " ", "behavioral_strategy": "x"})) == ["schema"]
    assert checks({"direction_brief_id": "x"})[0] == "schema"


def test_author_decision_flags_send_the_brief_to_the_author():
    b = brief(direction_notes={"mandatory_beats": ["AUTHOR DECISION: does A forgive B here?"],
                               "permissible_variations": [], "author_decisions": ["A's age at the fire"]})
    assert len(author_decisions(b)) == 2 and needs_author(b)


def test_the_code_part_is_on_character_direction():
    w = load_components()
    assert w.by_step["NEW-42"].code == [LABEL]
    assert "NEW-42" in w.by_step["28"].needs and "NEW-42" in w.by_step["30"].judges

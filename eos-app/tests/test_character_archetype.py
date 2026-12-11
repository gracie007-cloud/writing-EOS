from eos_app import character_archetype as ca
from eos_app.workflow import load_components


def profile():
    return {
        "character_id": "A",
        "character_name": "Person A",
        "character_type_classifier_ref": "",          # Character Type (CD-05) runs after and references this profile
        "archetype_stack": {
            "primary_archetype": "The Seeker", "secondary_archetypes": ["The Outcast", "The Trickster"],
            "psychological_archetype": "The Caregiver", "narrative_archetype": "The Seeker",
            "relational_archetypes": [{"target_character": "B", "archetype": "Protector"}],
            "symbolic_archetype": "The Witness", "shadow_archetype": "The Destroyer", "counter_archetype": "",
            "situational_archetype_under_pressure": "The Warrior",
            "archetype_signature": "THE SEEKER + THE OUTCAST + SHADOW CAREGIVER",
        },
        "distance_and_mode": {"archetype_distance_0_to_5": 4, "expression_mode": "Inverted",
                              "subversion_or_inversion_analysis": "seeks knowledge to avoid a moral choice",
                              "character_arc_relationship": "compulsive seeking -> deliberate refusal"},
        "psychological_anchors": {"core_desire": "certainty", "core_fear": "choosing wrong", "central_value": "truth",
                                  "wound": "a choice that cost a sibling", "defense": "endless inquiry",
                                  "repeated_behavioral_pattern": "defers decisions by investigating"},
        "evidence_and_confidence": {"confidence_label": "HIGH", "confidence_score": 0.82,
                                    "evidence_quotes": ["'One more source, then I'll decide.'"], "unknowns": []},
        "ensemble_diagnostics": {"archetype_overdependence_flag": False, "cliche_risk_notes": "",
                                 "archetype_collision_flags": [], "constellation_pairings": ["Seeker <-> Shadow"]},
        "author_decisions_required": [],
    }


def test_archetype_check_is_wired_to_the_detector_page():
    c = load_components().by_step["CD-04"]
    assert (c.needs, c.judges, c.is_evaluation) == (["CD-03b"], ["CD-03a"], True)
    assert c.code == list(ca.LABELS)
    assert len(ca.DIMENSIONS) == 15 and len(ca.EVIDENCE_HIERARCHY) == 12 and len(ca.MODES) == 7
    assert ca.check_profile(profile()) == []


def test_planes_distance_mode_and_boundary_are_enforced():
    p = profile()
    p["archetype_stack"]["symbolic_archetype"] = ""
    p["archetype_stack"]["situational_archetype_under_pressure"] = "Deuteragonist"
    p["distance_and_mode"]["expression_mode"] = "Conventional"
    p["psychological_anchors"]["wound"] = ""
    p["evidence_and_confidence"]["confidence_score"] = 1.4
    assert [f["check"] for f in ca.check_profile(p)] == ["planes", "boundary", "mode", "anchors", "confidence"]
    p = profile()
    p["distance_and_mode"] = {"archetype_distance_0_to_5": 3.5, "expression_mode": "Evolving",
                              "subversion_or_inversion_analysis": "x", "character_arc_relationship": "Innocent"}
    assert [f["check"] for f in ca.check_profile(p)] == ["distance", "arc"]
    p["distance_and_mode"].update(archetype_distance_0_to_5=3, character_arc_relationship="Innocent → Rebel → Ruler")
    assert ca.check_profile(p) == []


def test_inference_rests_on_behaviour_not_adjectives():
    assert [f["check"] for f in ca.check_inference([{"tier": "explicit_description", "text": "she is kind"}])] == [
        "resemblance"]
    assert ca.check_inference([{"tier": "choices_under_pressure", "text": "takes the blame in ch. 4"},
                               {"tier": "explicit_description", "text": "she is kind"}]) == []
    assert [f["check"] for f in ca.check_inference([{"tier": "vibes", "text": "x"},
                                                    {"tier": "repeated_behavior", "text": ""}])] == [
        "evidence tier", "evidence tier"]


def test_overdependence_hands_off_and_collisions_go_to_the_author():
    assert ca.overdependence("The Mentor", []) and not ca.overdependence("The Mentor", ["learns from the student"])
    assert not ca.overdependence("The Seeker", [])
    p = profile()
    p["ensemble_diagnostics"].update(archetype_overdependence_flag=True, archetype_collision_flags=["four Rebels"])
    assert [f["check"] for f in ca.check_profile(p)] == ["overdependence", "handoff", "author review"]
    p["ensemble_diagnostics"]["cliche_risk_notes"] = "nothing unlike the Mentor"
    p["author_decisions_required"] = ["Hand to the Fictional Character Refiner", "Collision: differentiate the Rebels"]
    assert ca.check_profile(p) == []


def test_collision_and_constellation_are_computed_across_the_cast():
    same = dict(motivation="freedom", morals="ends justify means", method="sabotage", relationships="loner",
                worldview="cynic", wound="betrayal")
    cast = [{"character_id": "A", "primary_archetype": "The Rebel", **same},
            {"character_id": "B", "primary_archetype": "Rebel", **same, "wound": "exile"},
            {"character_id": "C", "primary_archetype": "The Ruler", **same}]
    assert ca.collision(cast) == ["A and B are both Rebel and share motivation, morals, method, relationships, "
                                  "worldview"]
    assert ca.collision(cast, shared_limit=6) == []
    assert ca.constellation(cast) == ["Rebel <-> Ruler (A, C)", "Rebel <-> Ruler (B, C)"]

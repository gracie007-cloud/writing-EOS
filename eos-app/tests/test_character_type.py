import copy

import pytest

from eos_app import character_type as ct
from eos_app.workflow import load_components


def profile():
    return {
        "character_id": "B",
        "character_name": "Person B",
        "chapter_range": "CH01-CH32",
        "archetype_detector_ref": "ARCH-B",
        "taxonomy_stack": {
            "narrative_position": {"primary": "Deuteragonist", "secondary": []},
            "dramatic_function": {"primary": "Foil", "secondary": ["Catalyst"]},
            "agency_type": "Strategist",
            "moral_behavioral_type": "Antihero",
            "relationship_types": [{"target_character": "A", "relation_type": "Rival"},
                                   {"target_character": "C", "relation_type": "Protector"}],
            "genre_character_types": ["Unreliable Ally"],
            "social_type": "Disgraced Aristocrat",
        },
        "layered_classification": {
            "is_composite_hybrid": True, "primary_type": "Deuteragonist / Foil", "secondary_types": ["Catalyst"],
            "conditional_types": ["Ally — after Chapter 17"], "former_types": ["Suspect"], "emergent_types": [],
            "type_signature": "Strategist antihero foil", "type_distance": "HIGH",
            "type_distance_rationale": "rejects the conventional redemption trajectory",
        },
        "character_type_trajectory": [
            {"chapter_or_phase": "Ch. 1", "active_type": "Unknown Outsider", "shift_trigger": ""},
            {"chapter_or_phase": "Ch. 5", "active_type": "Suspect", "shift_trigger": "found at the scene"},
        ],
        "evidence_and_confidence": {"confidence": "HIGH", "type_evidence": ["lies to A to protect C"],
                                    "contradictory_evidence": []},
        "diagnostics": {"type_behavior_conflicts": [], "type_redundancy_flags": [],
                        "type_drift_detected": {"has_drift": False}},
        "author_decisions_required": [],
    }


def test_character_type_is_wired_to_the_classifier_page():
    c = load_components().by_step["CD-05"]
    assert c.needs == ["CD-04"]
    assert c.code == list(ct.LABELS)
    assert ct.check_profile(profile()) == []


def test_the_six_axes_layers_and_evidence_are_enforced():
    p = profile()
    p["taxonomy_stack"]["archetype"] = "The Trickster"
    p["taxonomy_stack"]["agency_type"] = "Hero"
    p["taxonomy_stack"]["relationship_types"].append({"target_character": "B", "relation_type": "Friend"})
    p["layered_classification"]["conditional_types"] = ["Ally"]
    p["layered_classification"]["type_distance_rationale"] = ""
    p["character_type_trajectory"][1]["shift_trigger"] = ""
    p["evidence_and_confidence"]["type_evidence"] = []
    checks = [f["check"] for f in ct.check_profile(p)]
    assert checks == ["boundary", "agency", "relationship", "layers", "type distance", "trajectory", "evidence"]
    p = profile()
    p["evidence_and_confidence"] = {"confidence": "UNRESOLVED", "type_evidence": []}
    assert ct.check_profile(p) == []
    assert [f["check"] for f in ct.check_evidence_chain({"observed_behavior": "x"})] == ["evidence chain"] * 4


def test_conflict_drift_and_redundancy_go_to_the_author():
    p = profile()
    p["diagnostics"]["type_behavior_conflicts"] = ["stated Confidant withholds and helps the antagonist"]
    p["diagnostics"]["type_drift_detected"] = {"has_drift": True, "original_type": "Supporting character",
                                               "current_demonstrated_type": "Deuteragonist", "evidence": ["POV x3"]}
    p["diagnostics"]["type_redundancy_flags"] = ["four Confidants"]
    assert [f["description"] for f in ct.check_profile(p)] == [
        "type drift requires Author review", "a type conflict goes to the Author",
        "a type redundancy goes to the Author"]
    p["author_decisions_required"] = ["Drift: promote?", "Conflict: false ally?", "Redundancy: merge?"]
    assert ct.check_profile(p) == []


def test_drift_and_redundancy_are_detected_from_the_cast():
    scenes = [{"pov": True}, {"independent_objective": True}, {"climax_control": True, "pov": True}]
    d = ct.detect_drift("Supporting character", scenes)
    assert d["has_drift"] and d["current_demonstrated_type"] == "Deuteragonist" and d["author_review_required"]
    assert d["evidence"][0] == "pov in 2 scene(s)"
    assert not ct.detect_drift("Supporting character", scenes[:2])["has_drift"]
    assert not ct.detect_drift("Protagonist", scenes)["has_drift"]
    cast = [{"character_id": "A", "dramatic_function": "Confidant", "utilities": ["information", "emotional"]},
            {"character_id": "C", "dramatic_function": "Confidant", "utilities": ["emotional"]},
            {"character_id": "D", "dramatic_function": "Mentor", "utilities": []}]
    assert ct.redundancy(cast) == ["C is one of 2 Confidants and carries no utility of its own"]
    with pytest.raises(ValueError):
        ct.redundancy([{"character_id": "A", "dramatic_function": "Ally", "utilities": ["vibes"]}])


def test_the_profile_is_descriptive_and_never_updates_canon_unapproved():
    canon = {"A": {"character_id": "A"}}
    with pytest.raises(ct.CanonLocked):
        ct.apply_to_canon(profile(), canon)
    bad = copy.deepcopy(profile())
    bad["archetype_detector_ref"] = ""
    with pytest.raises(ValueError):
        ct.apply_to_canon(bad, canon, author_approved=True)
    out = ct.apply_to_canon(profile(), canon, author_approved=True)
    assert out["B"]["character_name"] == "Person B" and "B" not in canon

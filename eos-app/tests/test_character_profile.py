import pytest

from eos_app import character_profile as cp
from eos_app.workflow import load_components
from tests.test_character_archetype import profile as archetype_profile
from tests.test_character_type import profile as type_profile
from tests.test_personality_type import profile as personality_profile
from tests.test_psychological_structure import dna


def profile():
    return {
        "character_profile_id": "CP-A", "project_id": "P1",
        "character_snapshot": "Person A reads dependence as danger and solves problems so as never to need anyone.",
        "character_dna": {
            "core": "Autonomy", "wound": "Abandonment", "desire": "Control", "need": "Interdependence",
            "fear": "Dependency", "misbelief": "needing is weakness", "defense": "Intellectualization",
            "mask": "Competence", "shadow": "Desperation", "contradiction": "craves intimacy / rejects dependence",
            "archetype": "Seeker", "type": "Deuteragonist / Foil", "personality": "INTJ-like",
            "arc_summary": "Control -> collapse -> vulnerability -> integration"},
        "layers": {
            "01_identity": {"name": "Person A", "aliases": [], "age": "UNKNOWN", "pronouns": "she/her",
                            "physical_description": "tall", "occupation_and_social_position": "engineer",
                            "cultural_context_and_location": "harbour city"},
            "02_psychological_core": {"core_desire": "control", "core_need": "interdependence",
                                      "core_fear": "dependence", "the_lie_misbelief": "needing is weakness",
                                      "the_truth_needed": "being known requires need",
                                      "moral_line": "never abandon a child", "values_and_worldview": "self-reliance",
                                      "wound_shame_and_secrets": ["left alone at nine"]},
            "03_personality_imported": {"personality_identifier_ref": "PT-A", "type_and_traits": "INTJ (Ni-Te), 5w6",
                                        "stress_profile_summary": "tightens control"},
            "04_narrative_and_archetype_imported": {"narrative_position": "Deuteragonist", "dramatic_function": "Foil",
                                                    "agency_type": "Strategist", "genre_role": "investigator",
                                                    "archetype_primary_secondary_shadow":
                                                        "Seeker / Outcast / shadow Destroyer"},
            "05_behavioral_rules": {"under_uncertainty": "gathers information before acting",
                                    "when_threatened": "takes procedural control",
                                    "when_emotionally_exposed": "intellectualizes the feeling",
                                    "when_angry_or_ashamed": "goes unusually quiet, then withdraws",
                                    "when_powerless_or_powerful": "seeks a rule she can enforce"},
            "06_emotional_system": {"baseline_and_triggers": ["flat baseline", "being comforted"],
                                    "emotion_to_behavior_map": {"fear": "info gathering", "shame": "withdrawal"}},
            "07_relationship_profiles": [{"counterpart_id": "B", "wants": "respect", "fears": "being needed",
                                          "trust_and_power": "superior, distrustful", "hides": "the wound"}],
            "08_voice_and_mannerisms": {"diction_and_syntax": "short, exact", "verbal_tics_and_forbidden_phrases": [],
                                        "interior_voice_style": "analytical", "physical_behavior_cues": "still hands",
                                        "dialogue_sample": "Show me the numbers. Then we talk. Not before."},
            "09_causal_history": [{"event": "father died", "interpretation": "dependence is dangerous",
                                   "adaptation": "radical self-reliance", "behavioral_consequence": "refuses help",
                                   "arc_relevance": "obstacle to vulnerability"}],
            "10_contradiction_matrix": ["Believes in honesty BUT conceals information",
                                        "Values independence BUT secretly craves care"],
            "11_arc_documented": {"current_state": "UNKNOWN", "intended_arc_target": "", "primary_resistance": "",
                                  "climax_choice": ""},
            "12_canon_and_evidence": {
                "field_status_register": cp.register({"01_identity.name": "CANON", "01_identity.age": "UNKNOWN",
                                                      "02_psychological_core.values_and_worldview": "INFERRED"}),
                "source_references": ["CH01 p.4"], "continuity_risks": []},
        },
    }


def test_character_profile_is_wired_to_the_profile_builder_page():
    c = load_components().by_step["CD-08"]
    assert (c.needs, c.swarm, c.code) == (["CD-05", "CD-03a", "CD-03b", "CD-04"], "full", list(cp.LABELS))
    assert len(cp.LAYERS) == 12 and len(cp.DNA_FIELDS) == 14 and len(cp.STATUSES) == 8
    assert cp.check_profile(profile()) == []


def test_flat_adjectives_bare_facts_and_missing_contradictions_are_flagged():
    p = profile()
    p["layers"]["05_behavioral_rules"]["when_threatened"] = "controlling"
    p["layers"]["09_causal_history"][0]["interpretation"] = ""
    p["layers"]["10_contradiction_matrix"] = ["Is honest and guarded"]
    p["character_dna"]["shadow"] = ""
    checks = {f["check"] for f in cp.check_profile(p)}
    assert checks == {"behaviour", "causal history", "contradictions", "character dna"}
    p["layers"]["10_contradiction_matrix"] = []
    assert any("mandatory" in f["description"] for f in cp.check_profile(p))


def test_do_not_invent_keeps_unknown_fields_unknown():
    p = profile()
    p["layers"]["01_identity"]["age"] = "34"            # filled in to make the profile feel complete
    assert [f["check"] for f in cp.check_profile(p)] == ["do not invent"]
    reg = cp.register({"a": "OPTION", "b": "CONTRADICTORY", "c": "AUTHOR DECISION REQUIRED"})
    assert reg["provisional_or_inferred"] == ["a"] and reg["author_decisions_required"] == ["b", "c"]
    with pytest.raises(ValueError):
        cp.register({"a": "PROBABLY"})
    p = profile()
    p["layers"]["12_canon_and_evidence"]["source_references"] = []
    assert [f["check"] for f in cp.check_profile(p)] == ["evidence"]


def test_imported_layers_must_match_the_upstream_analyses():
    t = type_profile()
    assert cp.agrees_with_upstream(profile(), dna=dna(), personality=personality_profile(), type_profile=t,
                                   archetype=archetype_profile()) == []
    p = profile()
    p["character_dna"]["defense"] = "Denial"
    p["character_dna"]["personality"] = "ENFP-like"
    p["layers"]["04_narrative_and_archetype_imported"]["narrative_position"] = "Protagonist"
    p["character_dna"]["archetype"] = "Ruler"
    checks = [f["check"] for f in cp.agrees_with_upstream(p, dna=dna(), personality=personality_profile(),
                                                          type_profile=t, archetype=archetype_profile())]
    assert checks == ["inner life", "personality type", "character type", "archetype"]


def test_dna_block_and_arc_layer():
    block = cp.render_dna(profile()["character_dna"]).splitlines()
    assert len(block) == 4 and block[0].startswith("CORE: Autonomy") and block[3].endswith("integration")
    assert "SHADOW: UNKNOWN" in cp.render_dna({})
    p = profile()
    p["layers"]["11_arc_documented"].update(current_state="control", intended_arc_target="control")
    assert [f["check"] for f in cp.check_profile(p)] == ["arc"]

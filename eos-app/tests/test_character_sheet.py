import copy
import json

import pytest

from eos_app import character_sheet as cs
from eos_app.workflow import load_components
from tests.test_character_profile import profile


def sheet(name="Person A", version="v1.0_ActI", previous=""):
    return {
        "versioning": {"character_id": "A", "version": version, "created": "2026-12-11T00:00:00Z",
                       "last_updated": "2026-12-11T00:00:00Z", "canonical_state": "approved profile CP-A",
                       "current_narrative_state": "Act I", "previous_version_ref": previous,
                       "changed_since_last_version": [], "approved_changes": [], "unresolved_changes": [],
                       "author_decisions_required": ["why she left home at 17"]},
        "layer_1_quick_snapshot": {
            "character_name": name, "aliases_or_titles": [], "age_and_pronouns": "UNKNOWN, she/her",
            "story_role": "Deuteragonist", "occupation_location_era": "engineer, harbour city, present day",
            "one_sentence_identity": f"{name} treats dependence as a loss of autonomy and offers help more readily "
                                     "than she accepts it.",
            "defining_contradiction": "craves care yet refuses every offer of it",
            "personality_signature": "INTJ-like controlled analyst", "archetype_and_type": "Seeker / Foil",
            "narrative_function": "mirrors the lead's need for control", "current_arc": "control -> collapse",
            "signature_trait_behavior_object": ["counts exits", "re-reads contracts", "a cracked watch"],
            "voice_signature": "short, exact, never apologises"},
        "layer_2_human_dossier": {
            "identity_fields": {"education": "UNKNOWN"},
            "physical_dossier": {"identifying_features": ["scar on left hand"], "attire_and_style": "grey wool",
                                 "sensory_markers": "smells of machine oil"},
            "psychological_profile": {"core_desire": "control", "core_need": "interdependence",
                                      "core_fear": "dependence", "the_ghost_wound": "left alone at nine",
                                      "the_lie_they_believe": "needing is weakness",
                                      "moral_code": "never abandon a child",
                                      "contradictions_and_defenses": ["performs certainty most strongly when her "
                                                                      "competence is questioned"]},
            "behavioral_triggers_by_condition": {"typical": "gathers information before acting",
                                                 "under_pressure": "takes procedural control",
                                                 "when_angry_afraid_ashamed": "goes quiet, then withdraws",
                                                 "when_powerless_or_victorious": "reaches for a rule she can enforce",
                                                 "when_alone": "rehearses the conversation she avoided"}},
        "layer_3_relationship_and_narrative": {
            "relationships": [{"counterpart_id": "B", "wants_fears_believes_conceals": "wants respect, hides the wound",
                               "trust_power_dependency": "superior, distrustful", "unspoken_contract": "neither asks",
                               "current_state": "cold truce"}],
            "narrative_dependencies": {"plot_and_arc_dependencies": ["the Act II audit"],
                                       "thematic_function": "the cost of self-reliance"}},
        "layer_4_writers_performance_sheet": {
            "voice": {"speech_cadence": "clipped", "frequently_used_vocabulary": ["exactly"],
                      "forbidden_phrases": ["I need you"], "silence_and_evasion": "answers a question with a question",
                      "dialogue_sample": "Show me the numbers.\nThen we talk."},
            "dialogue_by_state": {k: f"{k}: shorter sentences" for k in cs.DIALOGUE_STATES},
            "physical_and_interior_cues": {"non_verbal_tics_and_posture": ["still hands"],
                                           "what_they_notice_vs_ignore": "exits, not faces",
                                           "what_they_rationalize_and_cannot_admit": "that she is lonely"}},
        "epistemic_field_statuses": {"canon": ["01_identity.name"], "established": [],
                                     "provisional_or_inferred": ["02_psychological_core.values_and_worldview"],
                                     "unknown": ["01_identity.age"]},
        "distinctiveness_test": {"passes_distinctiveness_check": True, "unique_differentiators": ["counts exits"]},
    }


def test_character_sheet_is_wired_to_the_sheet_generator_page():
    c = load_components().by_step["CD-09"]
    assert (c.needs, c.swarm, c.code) == (["CD-08"], "light", list(cs.LABELS))
    assert len(cs.QUICK) == 13 and len(cs.DIALOGUE_STATES) == 7 and len(cs.STATUSES) == 8
    assert cs.check_sheet(sheet()) == [] and cs.promoted(sheet(), profile()) == []


def test_adjective_lists_are_rejected_for_behaviour():
    assert cs.is_generic("She is intelligent, independent, loyal, and determined.")
    assert cs.is_generic("He is confident but insecure.")
    assert not cs.is_generic("She treats dependence as a loss of autonomy and therefore offers help more readily "
                             "than she accepts it.")
    assert not cs.is_generic("He performs certainty most strongly when his competence is being questioned.")
    s = sheet()
    s["layer_1_quick_snapshot"]["one_sentence_identity"] = "She is intelligent, independent, loyal, and determined."
    s["layer_2_human_dossier"]["behavioral_triggers_by_condition"]["when_alone"] = ""
    s["layer_4_writers_performance_sheet"]["voice"]["dialogue_sample"] = "Fine."
    assert [f["check"] for f in cs.check_sheet(s)] == ["behaviour", "dialogue", "anti-generic"]


def test_no_inference_is_converted_into_fact():
    s = sheet()
    s["epistemic_field_statuses"]["canon"].append("02_psychological_core.values_and_worldview")
    s["epistemic_field_statuses"]["established"].append("01_identity.age")
    assert [f["description"].split()[0] for f in cs.promoted(s, profile())] == [
        "02_psychological_core.values_and_worldview", "01_identity.age"]


def test_two_characters_with_the_same_description_fail_distinctiveness():
    a, b = sheet("Person A"), sheet("Person B")
    b["layer_1_quick_snapshot"].update(one_sentence_identity="watches every exit", personality_signature="warm fixer",
                                       voice_signature="long, looping, apologetic")
    assert [f["description"].split(" share the same ")[1].split(";")[0] for f in cs.distinctiveness([a, b])] == [
        "defining_contradiction"]
    b["layer_1_quick_snapshot"]["defining_contradiction"] = "trusts strangers, not family"
    assert cs.distinctiveness([a, b]) == []


def test_three_views_and_non_destructive_versioning():
    v = cs.views(sheet())
    assert v["quick"]["character_name"] == "Person A" and set(v["writers"]) == {
        "layer_2_human_dossier", "layer_3_relationship_and_narrative", "layer_4_writers_performance_sheet"}
    assert json.loads(v["machine"])["versioning"]["version"] == "v1.0_ActI"
    act1 = sheet()
    history = cs.revise([], act1)
    act3 = copy.deepcopy(act1)
    act3["versioning"].update(version="v2.0_ActIII", previous_version_ref="v1.0_ActI",
                              current_narrative_state="Act III", changed_since_last_version=["accepts help"])
    act3["layer_1_quick_snapshot"]["current_arc"] = "vulnerability -> integration"
    history = cs.revise(history, act3)
    assert [h["layer_1_quick_snapshot"]["current_arc"] for h in history] == ["control -> collapse",
                                                                            "vulnerability -> integration"]
    act1["layer_1_quick_snapshot"]["current_arc"] = "edited in place"
    assert history[0]["layer_1_quick_snapshot"]["current_arc"] == "control -> collapse"
    with pytest.raises(cs.SheetHistoryIsAppendOnly):
        cs.revise(history, act3)
    stray = copy.deepcopy(act3)
    stray["versioning"].update(version="v3.0", previous_version_ref="v1.0_ActI")
    with pytest.raises(cs.SheetHistoryIsAppendOnly):
        cs.revise(history, stray)

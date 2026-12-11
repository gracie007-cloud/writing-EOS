"""Worldbuilding Scene Brief checks (D95): causality, anchors, six tests, lore locks, sync, quarantine, handoff."""
import pytest

from eos_app import world_scene_brief as wsb
from eos_app.workflow import load_components
from tests.test_plot_scene_brief import brief as plot_brief


def T(text, tag):
    return {"text": text, "provenance": tag}


def brief():
    return {
        "scene_id": "17.3", "location": "the old pump house", "time": "23:40",
        "physical_environment_and_layout": {
            "spatial_boundaries_and_geometry": "one door, a flooded pit, the north gallery unsafe",
            "weather_climate_lighting": "rain, no mains power",
            "environmental_state": [T("the east bank has breached", "CANON"),
                                    T("power cut for eleven days", "DERIVED")],
            "environmental_variables": ["water rising in the pit"]},
        "sensory_texture": [{"channel": "smell", "anchor": "diesel on wet brick", "provenance": "DERIVED"},
                            {"channel": "sound", "anchor": "the pump's dead float knocking", "provenance": "DERIVED"},
                            {"channel": "tactile", "anchor": "ration-lamp tin warm on one side", "provenance": "NEW"}],
        "systemic_and_social_architecture": {
            "relevant_world_rules": [{"rule": "drainage ledgers are sealed after thirty days",
                                      "why_it_matters_here": "any change Person A finds is a crime",
                                      "provenance": "INHERITED"}],
            "active_institutions": [{"institution": "the Water Board",
                                     "authority_in_scene": "its seal makes the ledger evidence",
                                     "provenance": "INHERITED"}],
            "local_cultural_behavior": [T("no one names the drowned in flood season", "PROPOSED")]},
        "material_and_lore_anchors": {"material_details": ["water-marked ledger", "brass key"],
                                      "lore_and_history_anchors": ["the Board's old crest, chiselled off"]},
        "world_revelation_and_impact": {
            "worldbuilding_revelation": T("ledgers are kept in duplicate", "PROPOSED"),
            "world_consequence": T("someone with Board access altered both", "DERIVED"),
            "scene_world_interaction": ["Person A", "the ledger", "the sealing rule", "an inside hand"]},
        "reader_scope_and_locks": {"reader_needs_to_know": ["ledgers are sealed after thirty days"],
                                   "do_not_explain": ["the Board's founding charter"],
                                   "withholding_constraints": ["who ordered the alteration"]},
        "six_tests": {t: "answered" for t in wsb.TESTS},
        "proposed_world_additions": ["ration-lamp tin warm on one side", "no one names the drowned in flood season",
                                     "ledgers are kept in duplicate"],
    }


def test_labels_and_one_taxonomy_with_the_plot_brief():
    plan = load_components().by_step["29"]
    assert set(wsb.LABELS) == set(plan.code) and "27" in plan.needs
    assert wsb.tag("CANON") == "INHERITED" and wsb.tag("NEW") == "PROPOSED" and wsb.tag("DERIVED") == "DERIVED"


def test_a_complete_brief_passes_and_stays_in_sync_with_the_plot_brief():
    assert wsb.check_brief(brief(), plot=plot_brief()) == []
    b = brief()
    b["time"] = "02:00"
    b["reader_scope_and_locks"]["withholding_constraints"] = []
    assert [f["check"] for f in wsb.check_brief(b, plot=plot_brief())] == ["sync", "sync"]


def test_world_must_act_on_the_scene_with_three_specific_anchors():
    b = brief()
    b["systemic_and_social_architecture"]["relevant_world_rules"][0]["why_it_matters_here"] = ""
    b["sensory_texture"][0]["anchor"] = "an eerie silence"
    b["sensory_texture"][1]["channel"] = "taste"
    b["sensory_texture"].pop()
    b["proposed_world_additions"].remove("ration-lamp tin warm on one side")
    checks = [f["check"] for f in wsb.check_brief(b)]
    assert sorted(checks) == ["generic_anchor", "sensory_anchors", "sensory_channel", "world_to_story"]


def test_six_tests_lore_locks_and_the_quarantine():
    b = brief()
    del b["six_tests"]["continuity"]
    b["reader_scope_and_locks"]["reader_needs_to_know"].append("the Board's founding charter")
    b["material_and_lore_anchors"]["lore_and_history_anchors"] = []
    b["proposed_world_additions"].pop()
    checks = {f["check"] for f in wsb.check_brief(b)}
    assert checks == {"six_tests", "lore_dump", "lore_anchors", "quarantine"}
    b = brief()
    b["physical_environment_and_layout"]["environmental_state"][0]["provenance"] = "LORE"
    assert [f["check"] for f in wsb.check_brief(b)] == ["provenance"]


def test_only_the_author_promotes_and_the_brief_hands_off_its_world_fields():
    b = brief()
    with pytest.raises(wsb.GateRefused):
        wsb.approve_addition(b, "ledgers are kept in duplicate", "Gemini 4 Carbon")
    done = wsb.approve_addition(b, "ledgers are kept in duplicate", "Author")
    assert done["world_revelation_and_impact"]["worldbuilding_revelation"]["provenance"] == "INHERITED"
    assert wsb.check_brief(done) == [] and b["proposed_world_additions"][-1] == "ledgers are kept in duplicate"
    pc = wsb.to_prose_contract(b)
    assert "diesel on wet brick" in pc["world_requirements"]
    assert pc["forbidden_inventions"] == ["the Board's founding charter"]
    assert pc["dialogue_requirements"] == ["no one names the drowned in flood season"]

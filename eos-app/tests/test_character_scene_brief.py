import pytest

from eos_app import character_scene_brief as csb
from eos_app.workflow import load_components


def brief():
    """The page's gold-standard example, with Person A in the POV and Person B as the official she questions."""
    return {
        "character_scene_brief_id": "CSB-17-3-A", "project_id": "P1", "scene_id": "CH17_SC03",
        "character_id": "person-a", "is_pov_character": True,
        "states": {"current_emotional_state": "controlled suspicion", "desired_external_mask": "apparent cooperation",
                   "underlying_state": "fear that her brother is implicated"},
        "objectives_and_tension": {
            "conscious_scene_objective": "obtain the key without revealing she knows the records were altered",
            "hidden_emotional_objective": "confirmation that someone she loves is still trustworthy",
            "active_false_belief": "enough evidence spares her choosing between loyalty and truth",
            "activated_fear": "the betrayal was intentional",
            "emotional_contradiction": "wants the truth while hoping it proves her wrong",
            "internal_pressure": "every evasive answer sharpens certainty and desperation"},
        "causal_progression_and_tells": {
            "causal_chain_steps": [
                {"stimulus": "Person B answers the timeline question too quickly",
                 "character_interpretation": "a rehearsed answer", "emotion_activated": "suspicion",
                 "behavioral_response": "asks narrower questions", "consequence": "Person B grows guarded"},
                {"stimulus": "Person B will not say her brother's name",
                 "character_interpretation": "an innocent man would defend himself",
                 "emotion_activated": "dread", "behavioral_response": "turns formal",
                 "consequence": "she stops asking about her brother"},
                {"stimulus": "Person B hands over the key",
                 "character_interpretation": "he wants her gone before she asks more",
                 "emotion_activated": "confirmation, then controlled denial",
                 "behavioral_response": "thanks him and leaves", "consequence": "she knows who altered the records"}],
            "defense_breaking_trigger": "the refusal to say her brother's name",
            "emotional_trajectory": ["CONTROL -> SUSPICION -> DREAD -> CONFIRMATION -> CONTROLLED DENIAL"],
            "sensory_and_physical_tells": ["asks increasingly specific questions", "avoids her brother's name",
                                           "touches the burned edge of the ledger", "grows formal when threatened"],
            "vocal_filter_and_avoidances": "procedural; never names her brother",
            "spoken_vs_actual_meaning": [
                {"spoken_subtext_cue": "I'm only trying to establish the timeline.",
                 "actual_internal_meaning": "Tell me my brother didn't do this."},
                {"spoken_subtext_cue": "That's all I needed.",
                 "actual_internal_meaning": "You've just confirmed my suspicion."}]},
        "character_state_delta_required": {
            "belief": {"before": "my brother abandoned us", "after": "my brother deliberately left"},
            "knowledge": {"before": "suspects the records were falsified", "after": "knows who falsified them"},
            "emotion": {"before": "anger", "after": "fear"},
            "desire": {"before": "find her brother", "after": "find out why he disappeared"},
            "relationship": {"before": "protective loyalty", "after": "loyalty complicated by suspicion"}},
        "pass_2_structural_audit": {
            "auditor_model": "GPT-6.2 Sol", "contradicts_plot": False, "progression_earned": True,
            "knowledge_boundary_clean": True, "contradicts_prior_scenes": False, "advances_character_arc": True,
            "premature_realization_flag": False, "psychology_driven_not_plot_puppet": True, "audit_notes": [],
            "leader_qa_gate_status": "PENDING"},
    }


def test_character_scene_brief_is_wired_to_the_scene_brief_page():
    c = load_components().by_step["28"]
    assert (c.database_name, c.runs, c.swarm) == ("Character Scene Brief", "per_chapter", "light")
    assert c.needs == ["27.5", "NEW-42", "27", "CD-09", "13"] and c.code == list(csb.LABELS)
    assert len(csb.AUDIT) == 7 and len(csb.DELTA) == 5 and len(csb.CAUSAL_STEP) == 5
    assert csb.check_brief(brief()) == [] and csb.audit(brief()) == []


def test_no_emotion_without_its_cause():
    b = brief()
    b["causal_progression_and_tells"]["emotional_trajectory"] = ["CONTROL -> SUSPICION -> RAGE"]
    assert csb.uncaused_emotions(b) == ["RAGE"]
    b["causal_progression_and_tells"]["causal_chain_steps"][0]["character_interpretation"] = ""
    found = {f["description"] for f in csb.check_brief(b)}
    assert "'RAGE' has no cause: no causal step activates it" in found
    assert "causal step 1 has no character_interpretation" in found
    b["causal_progression_and_tells"]["emotional_trajectory"] = ["ANGER"]      # "Person A becomes angry."
    assert any("starting and an ending state" in f["description"] for f in csb.check_brief(b))


def test_delta_subtext_tells_and_knowledge_boundary():
    b = brief()
    for k in csb.DELTA:
        d = b["character_state_delta_required"][k]
        d["after"] = d["before"]
    b["character_state_delta_required"]["desire"]["after"] = ""
    b["causal_progression_and_tells"]["sensory_and_physical_tells"] = ["touches the ledger"]
    b["causal_progression_and_tells"]["spoken_vs_actual_meaning"][1]["actual_internal_meaning"] = "That's all I needed."
    found = {f["check"] for f in csb.check_brief(b)}
    assert {"state delta", "tells", "subtext"} <= found
    b = brief()
    leak = csb.check_brief(b, {"not_yet": ["knows who falsified them"]})
    assert leak == []                                  # learned in the scene: the after is allowed to hold it
    b["objectives_and_tension"]["internal_pressure"] = "she knows who falsified them and wants a confession"
    assert [f["check"] for f in csb.check_brief(b, {"not_yet": ["knows who falsified them"]})] == ["knowledge boundary"]


def test_a_brief_starts_where_the_previous_scene_ended():
    prev, b = brief(), brief()
    for k in csb.DELTA:
        b["character_state_delta_required"][k]["before"] = prev["character_state_delta_required"][k]["after"]
        b["character_state_delta_required"][k]["after"] = prev["character_state_delta_required"][k]["after"] + "."
    assert csb.continuity(prev, b) == []
    b["character_state_delta_required"]["emotion"]["before"] = "anger"
    assert [f["description"] for f in csb.continuity(prev, b)] == [
        "emotion starts at 'anger'; the previous scene ended at 'fear'"]
    other = brief()
    other["character_id"] = "person-b"
    assert csb.continuity(other, b)[0]["check"] == "continuity"


def test_the_leader_gate_approves_only_a_brief_that_passes_the_seven_checks():
    b = brief()
    approved = csb.gate(b, approve=True)
    assert csb.ready_for_handoff(approved) and not csb.ready_for_handoff(b)       # the input is not changed
    b["pass_2_structural_audit"].update(premature_realization_flag=True, psychology_driven_not_plot_puppet=False,
                                        auditor_model="Claude Fable 5.2")
    assert {f["description"] for f in csb.audit(b)} == {
        "the proposed realization is premature",
        "the character acts because the plot needs it, not because its psychology demands it",
        "Pass 2 ran on 'Claude Fable 5.2', not on the THINK line"}
    with pytest.raises(csb.GateRefused):
        csb.gate(b, approve=True)
    sent_back = csb.gate(b, approve=False)
    assert sent_back["pass_2_structural_audit"]["leader_qa_gate_status"] == "REVISE"
    assert not csb.ready_for_handoff(sent_back)

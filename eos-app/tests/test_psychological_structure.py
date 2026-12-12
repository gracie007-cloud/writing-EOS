import pytest

from eos_app import psychological_structure as ps
from eos_app.workflow import load_components


def dna():
    return {
        "character_id": "A", "project_id": "P1", "canon_status": "PROVISIONAL",
        "psychological_foundation": {
            "core_identity_and_self_concept": "the one who never needs anyone",
            "attachment_tendency": "Dismissive-Avoidant",
            "central_wound_beat_0_ghost": "left alone at nine after asking for help",
            "governing_belief_and_worldview": "people leave when you need them",
            "core_misbelief_the_lie": "needing is weakness",
            "the_truth_resisted": "being known requires being seen in need",
            "primary_defense": {"mechanism": "Intellectualization", "threat_protected_against": "intimacy",
                                "immediate_benefit": "emotional control", "long_term_cost": "zero vulnerability"},
            "secondary_defenses": ["Withdrawal", "Humor"],
        },
        "motivational_and_contradiction_matrix": {
            "external_want": "independence", "internal_need": "attachment", "core_fear": "dependence",
            "core_value_conflict": "Security vs. Autonomy", "moral_line_in_the_sand": "never abandon a child",
            "central_psychological_contradiction": "wants intimacy while reading intimacy as loss of autonomy",
            "self_sabotage_pattern": "leaves first"},
        "cognitive_and_emotional_profile": {
            "emotional_regulation_and_baseline": "flat, suppressed, slow recovery",
            "behavioral_triggers": [{"trigger": "being comforted", "internal_fear_activated": "dependence",
                                     "maladaptive_response": "a joke, then exit",
                                     "healthy_post_arc_target": "stays in the room"}]},
        "self_architecture": {"public_self": "competent", "private_self": "uncertain", "ideal_self": "incorruptible",
                              "shadow_self": "controlling", "feared_self": "powerless", "desired_future_self": "free"},
        "relational_psychology": [{"counterpart_id": "B", "power_and_trust_position": "superior, distrustful",
                                   "projection_and_concealment": "hides the wound",
                                   "unspoken_contract": "neither asks"}],
        "psychological_state_ledger": [],
        "qa_continuity_gate": {"per_arc_audit_passed": False, "full_series_audit_passed": False,
                               "clinical_pathologizing_check": "CLEAN_MECHANISMS_ONLY"},
    }


def test_inner_life_is_wired_to_the_cpsa_page():
    c = load_components().by_step["CD-03a"]
    assert (c.needs, c.swarm, c.code) == (["CD-02"], "full", list(ps.LABELS))
    assert len(ps.LAYERS) == 10 and len(ps.FORCES) == 16 and len(ps.DEFENSES) == 16 and len(ps.SELVES) == 11
    assert ps.check_dna(dna()) == []
    assert ps.approve(dna())["canon_status"] == "APPROVED"


def test_the_dna_is_a_system_not_a_description():
    d = dna()
    d["psychological_foundation"]["attachment_tendency"] = "Clingy"
    d["psychological_foundation"]["the_truth_resisted"] = "needing is weakness"
    d["psychological_foundation"]["primary_defense"]["long_term_cost"] = ""
    d["motivational_and_contradiction_matrix"]["central_psychological_contradiction"] = ""
    d["cognitive_and_emotional_profile"]["behavioral_triggers"][0]["healthy_post_arc_target"] = ""
    d["self_architecture"]["private_self"] = "competent"
    d["relational_psychology"][0]["counterpart_id"] = "A"
    assert [f["check"] for f in ps.check_dna(d)] == [
        "attachment", "belief", "defense", "contradiction", "triggers", "selves", "relational"]
    with pytest.raises(ValueError):
        ps.approve(d)


def test_mechanisms_never_diagnoses_unless_the_author_grounds_them():
    d = dna()
    d["cognitive_and_emotional_profile"]["emotional_regulation_and_baseline"] = "classic PTSD flashbacks"
    assert [f["check"] for f in ps.check_dna(d)] == ["clinical"]
    d["clinical_grounding"] = {"authorial_intent": "the Author's veteran storyline", "research": "clinical sources"}
    assert ps.check_dna(d) == []
    d = dna()
    d["qa_continuity_gate"]["clinical_pathologizing_check"] = "PATHOLOGIZED"
    assert [f["check"] for f in ps.check_dna(d)] == ["clinical"]


def test_emotion_defense_and_pressure_are_causal_chains():
    assert ps.check_emotion_chain(["angry"]) and not ps.check_emotion_chain(
        ["perceived betrayal", "interpreted as abandonment", "shame", "anger", "withdrawal"])
    assert [f["description"] for f in ps.check_defense_chain(
        {"threat": "intimacy", "defense": "Sulking", "benefit": "control", "cost": "", "consequence": "x"})] == [
        "the defense chain is missing its cost", "'Sulking' is not one of the sixteen defenses"]
    trace = [{"step": s, "text": s} for s in ps.PRESSURE_MODEL]
    assert ps.check_pressure_trace(trace) == []
    assert ps.check_pressure_trace(trace[::-1]) and ps.check_pressure_trace(trace[:-1])
    with pytest.raises(ps.NotApproved):
        ps.extract({"leader_approved": False, "dna": dna()})
    assert ps.extract({"leader_approved": True, "dna": dna()})["character_id"] == "A"


def test_the_qa_gate_blocks_continuity_breaks_and_never_rewrites():
    d = dna()
    events = [{"event_ref": "ch12-s3", "contradicts": ["core_fear"]}, {"event_ref": "ch13-s1"}]
    with pytest.raises(ps.ReleaseBlocked, match="ch12-s3 breaks the established core fear"):
        ps.qa_gate(d, "per_arc", events)
    d["psychological_state_ledger"] = [{"event_ref": "ch12-s3", "trigger_and_interpretation": "x",
                                        "emotional_and_defense_response": "x", "belief_reinforced_or_challenged": "x",
                                        "new_psychological_state": "asks for help once"}]
    out = ps.qa_gate(d, "per_arc", events)
    assert out["qa_continuity_gate"]["per_arc_audit_passed"] and out["psychological_foundation"] == \
        d["psychological_foundation"]
    with pytest.raises(ValueError):
        ps.qa_gate(d, "per_chapter", events)
    with pytest.raises(ValueError):
        ps.continuity(d, [{"event_ref": "x", "contradicts": ["mood"]}])

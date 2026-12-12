import pytest

from eos_app import personality_type as pt
from eos_app.workflow import load_components
from tests.test_psychological_structure import dna


def profile():
    return {
        "character_id": "A", "character_name": "Person A", "cpsa_psychological_dna_ref": "DNA-A",
        "personality_signature": {
            "primary_pattern": "controlled analyst", "secondary_pattern": "dry protector",
            "core_personality_contradiction": "highly independent yet terrified of abandonment",
            "shadow_pattern": "controlling", "stress_pattern": "tightens control, cuts disclosure",
            "relational_pattern": "distances when cared for"},
        "probabilistic_framework_mappings": {
            "mbti": {"strong_fit": "INTJ", "plausible_alternative": "INFJ", "dominant_and_auxiliary": "Ni-Te",
                     "confidence": "MODERATE_HIGH",
                     "primary_ambiguity": "analytical at work, values-driven in intimacy",
                     "evidence_quotes": ["'Show me the numbers, then we'll talk.'"]},
            "big_five_ocean": {t: {"score": s, "evidence": ["x"]} for t, s in
                               zip(pt.OCEAN, (0.8, 0.9, 0.2, 0.3, 0.6))},
            "enneagram": {"core_type": 5, "wing": "5w6", "core_fear": "incompetence",
                          "core_desire": "mastery", "confidence": "MODERATE"},
            "temperament": "Melancholic", "attachment_orientation": "Avoidant",
            "motivational_orientation": ["Autonomy", "Mastery"]},
        "mask_vs_core": {"core_personality": "watchful", "public_social_persona": "confident",
                         "private_self": "insecure", "defensive_personality": "dismissive",
                         "ideal_self": "unshakeable", "shadow_behavior": "controls others"},
        "stress_personality_profile": {s: f"{s} behaviour" for s in pt.STRESS_STATES},
        "behavioral_and_relational_dynamics": {"behavioral_triggers": ["being comforted"],
                                               "conflict_and_decision_style": "analytical",
                                               "emotional_regulation_and_social_energy": "suppresses",
                                               "interpersonal_pairings": [{"counterpart_id": "B",
                                                                           "dynamic": "Pursuer <-> Distancer"}]},
        "diagnostics_and_longitudinal_tracking": {"personality_type_distance": "HIGH",
                                                  "personality_stereotype_risk_flags": [],
                                                  "trait_vs_state_notes": "", "uncertainties": [],
                                                  "author_decisions_required": []},
    }


def test_personality_type_is_wired_to_the_identifier_page():
    c = load_components().by_step["CD-03b"]
    assert (c.needs, c.code) == (["CD-03a"], list(pt.LABELS))
    assert len(pt.LENSES) == 6 and len(pt.STRESS_STATES) == 10 and len(pt.CONDITIONS) == 5
    assert pt.check_profile(profile()) == []


def test_typing_is_probabilistic_across_six_lenses():
    p = profile()
    fw = p["probabilistic_framework_mappings"]
    fw["mbti"]["plausible_alternative"] = "INTJ"
    fw["big_five_ocean"]["neuroticism"]["score"] = 1.4
    fw["enneagram"]["wing"] = "5w8"
    fw["attachment_orientation"] = "Clingy"
    fw["motivational_orientation"] = ["Vibes"]
    assert [f["check"] for f in pt.check_profile(p)] == [
        "probabilistic", "big five", "enneagram", "attachment", "motivation"]
    assert pt.wing_ok(9, "9w1") and pt.wing_ok(1, "1w9") and not pt.wing_ok(5, "4w5")


def test_the_four_mandatory_outputs_are_enforced():
    p = profile()
    p["personality_signature"]["core_personality_contradiction"] = ""
    p["mask_vs_core"]["private_self"] = "confident"
    p["stress_personality_profile"]["grieving"] = ""
    p["diagnostics_and_longitudinal_tracking"]["personality_stereotype_risk_flags"] = ["INTJ mastermind"]
    assert [f["check"] for f in pt.check_profile(p)] == ["contradiction", "mask", "stress", "author review"]
    assert pt.stereotype_risk("INTJ", "An emotionless mastermind who plans everything") == [
        "INTJ: emotionless mastermind cliché"]
    assert pt.stereotype_risk("INTJ", "a mastermind who cries at weddings") == []


def test_a_single_crisis_never_types_the_character():
    obs = [{"pattern": "withdraws", "condition": c} for c in ("baseline", "conflict", "intimacy")] + [
        {"pattern": "rages", "condition": "crisis"}, {"pattern": "jokes", "condition": "baseline"}]
    assert pt.trait_or_state(obs) == {"withdraws": "TRAIT", "rages": "STATE", "jokes": "UNSETTLED"}
    assert [f["description"] for f in pt.check_conditions(obs)] == ["no observation under the pressure condition"]
    with pytest.raises(ValueError):
        pt.trait_or_state([{"pattern": "x", "condition": "Tuesday"}])


def test_personality_describes_the_dna_and_never_dictates_it():
    assert pt.agrees_with_dna(profile(), dna()) == []            # Dismissive-Avoidant -> Avoidant
    p = profile()
    p["probabilistic_framework_mappings"]["attachment_orientation"] = "Anxious"
    assert [f["check"] for f in pt.agrees_with_dna(p, dna())] == ["bidirectional"]
    a = {"id": "A", "attachment": "Avoidant", "motivations": ["Autonomy"]}
    b = {"id": "B", "attachment": "Anxious", "motivations": ["Belonging"]}
    assert pt.relational_pairing(a, b) == pt.relational_pairing(b, a) == "B pursues <-> A distances"
    assert pt.relational_pairing(a, a) is None

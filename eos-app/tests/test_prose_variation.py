from eos_app import prose_variation as pv
from eos_app.workflow import load_components

PASSAGE = ("Every morning she set out two mugs. The second stayed on the counter until the steam stopped, and the "
           "kitchen filled with the small sounds of a house that had not yet learned how quiet it was. She rinsed it. "
           "Across the yard the neighbour's dog barked at nothing.")


def audit(**over):
    a = {
        "prose_audit_id": "PA-1", "project_id": "P1", "scene_id": "s1", "style_dna_ref": "dna-1",
        "passage_under_review": PASSAGE,
        "seven_levels_evaluation": {
            "level_1_grammar_control": "PASS",
            "level_2_adverb_and_verb_precision": {"status": "PASS", "flagged_instances": []},
            "level_3_syntactic_variation": {"sentence_length_distribution": pv.lengths(PASSAGE),
                                            "monotony_detected": False, "three_in_a_row_openings_flagged": [],
                                            "loose_vs_periodic_balance": "loose, one long accumulation"},
            "level_4_originality_and_cliche_twist": {"stale_cliches_detected": [], "twisted_idiom_successes": []},
            "level_5_narrator_and_story_truth_baseline": {"voice_integrity": "PASS", "pacing_fit": "slow, domestic"},
            "level_6_emotional_infusion_budget": {"tacit_triggers_present": ["two mugs"],
                                                  "labeled_emotions_to_cut": [], "earned_level_6_jump": True},
            "level_7_sublime_emergence": {"present": False, "purple_prose_risk": False}},
        "syntactic_claim_audit": [
            {"sentence_text": "She rinsed it.", "syntactic_structure": "fragment", "claimed_experience": "shock",
             "is_claim_truthful": True, "revision_recommendation": ""}],
        "downstream_controlled_revision_handoff": {"requires_revision": False, "target_mode": "Rhythm",
                                                   "specific_instructions": []},
    }
    a.update(over)
    return a


def test_polish_is_wired_to_the_prose_variation_page():
    c = load_components().by_step["37"]
    assert (c.name, c.runs, c.needs) == ("Polish", "per_chapter", ["33", "34", "NEW-44", "NEW-47"])
    assert c.code == ["auto-fail checks", "craft measures", "facts unchanged", *pv.LABELS]
    assert len(pv.LEVELS) == 7 and len(pv.LEVERS) == 7 and len(pv.REVISION_MODES) == 5
    assert pv.lengths(PASSAGE) == [7, 30, 3, 9]
    assert pv.check_audit(audit()) == []


def test_the_measures_catch_monotony_staccato_and_the_march():
    assert pv.monotony([14, 15, 13, 16, 14, 30]) == [0]
    assert pv.monotony([4, 30, 6, 22, 9]) == []
    assert pv.staccato([3] * 10 + [20]) == [(0, 10)] and pv.staccato([3] * 9) == []
    march = "He drove to the coast. He parked by the wall. He watched the grey water. Then the rain came."
    assert pv.three_in_a_row(march) == ["sentences 1-3 all open with 'he'"]
    assert pv.weak_modifiers('"Go," he said angrily. She replied early.') == ["said angrily"]
    assert pv.labelled_emotions("She felt grief. He was so angry. The joy of it.") == ["felt grief", "was so angry"]
    assert pv.limp_endings("The door was locked. It was what he had hoped for. She left quietly.") == [
        "It was what he had hoped for.", "She left quietly."]
    m = pv.metrics(PASSAGE)
    assert m["sentence_length_distribution"] == [7, 30, 3, 9] and m["monotony_windows"] == []


def test_the_audit_may_not_contradict_the_measures():
    text = "She felt grief. He said angrily that it was over. He left. He did not look back. He was gone."
    a = audit(passage_under_review=text)
    found = {f["description"] for f in pv.check_audit(a)}
    assert {f"the sentence lengths are {pv.lengths(text)}, not [7, 30, 3, 9]",
            "not flagged: sentences 3-5 all open with 'he'", "weak modifiers passed: said angrily",
            "the label 'felt grief' fails the emotion-word deletion test but is not marked to cut"} <= found


def test_a_lying_structure_goes_to_the_controlled_revision_under_a_mode():
    a = audit()
    a["syntactic_claim_audit"][0].update(is_claim_truthful=False, claimed_experience="weight")
    a["seven_levels_evaluation"]["level_7_sublime_emergence"] = {"present": True, "purple_prose_risk": True}
    found = {f["description"] for f in pv.check_audit(a)}
    assert {"'She rinsed it.' lies about its experience and has no recommendation",
            "the audit found failures but hands nothing to the Controlled Revision",
            "Level 7 claimed with a purple-prose risk: the sublime was not earned"} <= found
    a["downstream_controlled_revision_handoff"] = {"requires_revision": True, "target_mode": "Make it better",
                                                   "specific_instructions": []}
    found = {f["description"] for f in pv.check_audit(a)}
    assert "the revision has no specific instructions: it would not be a contract" in found
    assert any(d.startswith("revision mode 'Make it better'") for d in found)


def test_the_operating_budget_holds_level_5_and_spends_the_peaks():
    scenes = [{"scene_id": "s1", "level": 5}, {"scene_id": "s2", "level": 6, "turn": True},
              {"scene_id": "s3", "level": 7, "climax": True}]
    assert pv.budget(scenes) == []
    scenes += [{"scene_id": "s4", "level": 7, "climax": True}, {"scene_id": "s5", "level": 4},
               {"scene_id": "s6", "level": 6}, {"scene_id": "s7", "level": 7}]
    assert [f["description"] for f in pv.budget(scenes)] == [
        "s4: two Level 7 scenes in a row camp at the peak", "s5 falls below the Level 5 baseline (Level 4)",
        "s6 spends Level 6 away from a turn", "s7 reaches for Level 7 without an earned climax"]

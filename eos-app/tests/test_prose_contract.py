from eos_app.prose_contract import LABEL, check_contract, check_draft, flagged, target_range, word_count
from eos_app.workflow import load_components

PROSE = ("Person A set the cup down without drinking. Person B watched the steam thin out and said nothing about the "
         "letter in her coat.")


def pc(contract=None, **draft):
    c = {"narrative_purpose": "Person B decides not to tell", "opening_state": "they share a table",
         "closing_state_required": "the letter stays hidden", "character_direction_refs": ["CD-CH09-B"],
         "structural_requirements": {"required_events_and_turns": ["B chooses silence"],
                                     "optional_execution_choices": []},
         "narrative_voice": {"style_dna_ref": "SD-1", "pov_and_tense": "close third, past",
                             "narrative_distance": "close", "banned_style_anti_patterns": ["suddenly", "a wave of"],
                             "exemplar_excerpts": []},
         "emotional_trajectory": {"entering_condition": "wary", "pressure_and_shifts": ["the cup"],
                                  "exiting_condition": "resolved"},
         "information_control": {"reader_learns": ["there is a letter"], "character_knows_and_conceals": {},
                                 "strictly_prohibited_spoilers": ["the letter is from her father"]},
         "target_word_count_range": "15-40"}
    c.update(contract or {})
    d = {"prose_text": PROSE, "word_count": word_count(PROSE),
         "self_assessment_7_gates": {g: "PASS" for g in ("fidelity", "voice", "dramatic_realization", "subtext",
                                                         "emotional_credibility", "prose_integrity", "continuity")}}
    d.update(draft)
    return {"prose_contract_id": "PC-1", "project_id": "P", "scene_id": "CH09_SC02", "routed_prose_model": "m",
            "contract": c, "draft_output": d}


def test_a_draft_inside_its_contract_has_no_findings():
    assert check_draft(pc()) == []
    assert target_range("1,800 – 2,400 words") == (1800, 2400)
    assert target_range("about two thousand") is None


def test_the_contract_must_be_complete_and_well_formed():
    found = {f["description"] for f in check_contract(pc({"character_direction_refs": []})["contract"])}
    assert found == {"the contract has no character_direction_refs"}
    bad = pc({"narrative_voice": {"style_dna_ref": "SD-1", "pov_and_tense": "first, present",
                                  "narrative_distance": "far"}, "target_word_count_range": "long"})["contract"]
    found = " | ".join(f["description"] for f in check_contract(bad))
    assert "narrative distance 'far'" in found and "is not a range" in found


def test_length_is_counted_not_taken_from_the_writer():
    f = check_draft(pc({"target_word_count_range": "100-200"}, word_count=150))
    checks = [x["description"] for x in f if x["check"] == "length"]
    assert any("reports 150 words" in d for d in checks) and any("outside the contract's 100-200" in d for d in checks)


def test_banned_patterns_and_prohibited_spoilers_are_caught_in_the_prose():
    leaky = PROSE + " Suddenly she knew the letter is from her father."
    found = {x["check"] for x in check_draft(pc(prose_text=leaky, word_count=None))}
    assert {"anti-pattern", "spoiler"} <= found


def test_flagged_gates_go_to_the_checkers_and_a_pass_never_replaces_them():
    gates = {g: "PASS" for g in ("fidelity", "voice", "dramatic_realization", "subtext", "emotional_credibility",
                                 "prose_integrity", "continuity")}
    gates.update(subtext="FLAG", continuity="FLAG")
    p = pc(self_assessment_7_gates=gates)
    assert flagged(p) == ["subtext", "continuity"]
    assert any("no note for the checkers" in x["description"] for x in check_draft(p))
    gates["notes_for_independent_auditors"] = ["the cup beat may read as on the nose"]
    assert check_draft(pc(self_assessment_7_gates=gates)) == []
    comps = load_components().by_step
    assert LABEL in comps["32"].code and "NEW-42" in comps["32"].needs
    assert "32" in comps["33"].judges and "32" in comps["34"].judges

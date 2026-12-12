"""The Chapter Brief's mechanical parts (D102). Fixtures use invented tokens only (D10)."""
import copy

import pytest

from eos_app.chapter_generator import (CHAPTER, CROSS_LAYERS, DIALOGUE_BEAT, GATES, LABELS, LAYERS, LOSSES,
                                       PROHIBITIONS, REDUNDANT, STATE_CHANGES, STATE_DELTA, STORY_BEAT, GateRefused,
                                       advance, check_chapter, check_dialogue_beat, check_state_delta,
                                       check_story_beat, formula_scan, removal)


def story_beat(**kw):
    b = {"event": "Person A finds the forged Tovren toll", "cause": "the ferry is stopped at the Dalvo quay",
         "consequence": "A cannot pay the crossing", "characters_involved": ["Person A"], "stakes": "the archive",
         "information_change": "A knows the toll is forged", "state_change": "A stops trusting the harbour watch",
         "setup": "the toll ledger", "payoff": "", "provenance": "DERIVED"}
    b.update(kw)
    return b


def dialogue_beat(**kw):
    d = {"speaker": "Person B", "conscious_objective": "get A onto the ferry", "hidden_objective": "hide the forgery",
         "emotional_state": "brittle calm", "conversational_strategy": "deflect with logistics",
         "information_withheld": ["who forged the toll"], "information_revealed": ["the ferry leaves at dawn"],
         "subtext": "B is buying time", "power_shift": "A takes control of the timetable",
         "misunderstanding": "A thinks B fears the watch", "interruption": "the bell", "silence": "after the price",
         "turning_point": "A names the forger's mark", "resulting_state_change": "B owes A a favour"}
    d.update(kw)
    return d


def delta(**kw):
    d = {k: {"before": "x", "after": "x"} for k in STATE_DELTA}
    d["protagonist"] = {"before": "trusts the watch", "after": "suspects the watch"}
    d["unresolved_questions"] = {"added": ["who forged the toll?"], "resolved": []}
    d.update(kw)
    return d


def chapter(**kw):
    c = {"id": "ch7", "title": "The Toll", "sequence": "Act 2A, sequence 3", "chapter_number": 7,
         "narrative_purpose": "turn A against the watch", "story_position": "midpoint approach",
         "opening_state": "A waits at the quay with one coin", "closing_state": "A crosses on B's favour",
         "chapter_question": "will A cross tonight?", "chapter_objective": "reach the far bank",
         "story_sequence": {"previous_state": "the bridge closed", "current_function": "complication",
                            "next_state": "A in the archive district"},
         "structural_beats": ["Entry Hook", "Complication", "Decision", "THEREFORE Exit Hook"],
         "story_beats": [story_beat()],
         "scenes": [{"scene_id": "7.1", "purpose": "trap A at the quay", "objective": "buy passage",
                     "conflict": "B stalls", "stakes": "the dawn deadline", "story_beats": [story_beat()],
                     "scene_beats": ["State A to State B: refused, then bargaining"],
                     "dialogue_beats": [dialogue_beat()], "character_state_delta": {}, "information_delta": {},
                     "relationship_delta": {}, "world_delta": {}, "ending_beat": "A accepts B's terms"}],
         "chapter_state_delta": delta(), "setup_payoff": {"setups": ["the toll ledger"], "payoffs": []},
         "thematic_movement": "debt as leverage", "pacing_profile": "slow burn, one spike",
         "continuity_dependencies": ["ch6 bridge closure"], "canon_constraints": ["the watch keeps the ledger"],
         "forbidden_deviations": ["no tension rises filler"],
         "chapter_removal_test": {"verdict": "ESSENTIAL", "rationale": "A's break with the watch disappears"}}
    c.update(kw)
    return c


def checks(found):
    return {f["check"] for f in found}


PASSED = {g: True for g in GATES}


def test_labels_and_the_page_counts():
    assert LABELS == ("chapter architecture and state delta", "quality gates, removal test and anti-formula lock")
    assert len(LAYERS) == 5 and len(CROSS_LAYERS) == 2 and len(STATE_CHANGES) == 11
    assert len(STORY_BEAT) == 10 and len(DIALOGUE_BEAT) == 14 and len(STATE_DELTA) == 8
    assert len(CHAPTER) == 22 and len(GATES) == 10 and len(LOSSES) == 7 and len(PROHIBITIONS) == 10


def test_a_clean_chapter_and_its_beats():
    assert check_chapter(chapter(), previous_closing="A waits at the quay with one coin") == []
    assert check_story_beat(story_beat()) == []
    assert checks(check_story_beat(story_beat(state_change="", provenance="GUESSED"))) == {"state integrity",
                                                                                           "provenance"}
    assert checks(check_story_beat(story_beat(cause=" "))) == {"causal integrity"}
    assert check_dialogue_beat(dialogue_beat()) == []
    spoken = dialogue_beat(turning_point='A says "I know exactly whose mark is on that toll, B."')
    assert checks(check_dialogue_beat(spoken)) == {"zero finished speech"}
    short = {k: v for k, v in dialogue_beat().items() if k != "silence"}
    assert "silence is missing" in check_dialogue_beat(short)[0]["description"]


def test_every_chapter_must_end_differently_from_how_it_began():
    still = delta(protagonist={"before": "x", "after": "x"}, unresolved_questions={"added": [], "resolved": []})
    assert checks(check_state_delta(still)) == {"state integrity"}
    assert check_state_delta(delta(protagonist={"before": "x", "after": "x"})) == []    # a new question is a change
    assert checks(check_state_delta({"protagonist": {"before": "a"}})) == {"chapter_state_delta"}
    same = chapter(closing_state="A waits at the quay with one coin")
    assert checks(check_chapter(same)) == {"state integrity"}
    assert checks(check_chapter(chapter(), previous_closing="A asleep in the archive")) == {"boundary lock"}


def test_canon_scenes_placeholders_and_the_removal_test():
    proposed = story_beat(event="the watch keeps the ledger", provenance="PROPOSED")
    assert checks(check_chapter(chapter(story_beats=[proposed]))) == {"canon integrity"}
    bad_scene = copy.deepcopy(chapter())
    bad_scene["scenes"][0].update(scene_id="8.1", ending_beat="")
    assert checks(check_chapter(bad_scene)) == {"scene"}
    filler = chapter(chapter_objective="tension rises until something unexpected happens")
    assert [f["check"] for f in check_chapter(filler)] == ["anti-AI outline"]
    assert check_chapter(chapter(forbidden_deviations=["tension rises filler"])) == []   # naming the ban is fine
    assert checks(check_chapter(chapter(chapter_removal_test={"verdict": "MAYBE"}))) == {"chapter removal test"}
    weak = chapter(chapter_removal_test={"verdict": REDUNDANT, "rationale": "nothing essential is lost"})
    flag = removal(weak)
    assert flag["flag"] == REDUNDANT and flag["auto_delete"] is False and flag["options"] == ["cut", "merge", "sharpen"]
    assert removal(chapter()) is None


def test_gates_release_the_chapter_and_the_formula_scan():
    out = advance(chapter(), PASSED, previous_closing="A waits at the quay with one coin")
    assert out["to"] == ["27", "28", "29", "NEW-45"] and out["redundancy"] is None
    with pytest.raises(GateRefused, match="payoff, state"):
        advance(chapter(), {**PASSED, "payoff": False, "state": None})
    with pytest.raises(GateRefused, match="boundary|inherit"):
        advance(chapter(), PASSED, previous_closing="A asleep in the archive")
    same = [chapter(chapter_number=n, structural_beats=["Hook", "Reversal", "Cliffhanger"]) for n in (1, 2, 3, 4)]
    for c in same:
        c["scenes"][0]["ending_beat"] = "A discovers the forger"
    assert checks(formula_scan(same)) == {"identical beat structures", "mandatory cliffhangers",
                                          "every chapter ending with a revelation", "arbitrary scene counts"}
    varied = [chapter(chapter_number=1), chapter(chapter_number=2, structural_beats=["Observation", "Recognition"]),
              chapter(chapter_number=3)]
    assert formula_scan(varied) == []

"""The Scene Excerpt Composer's mechanical parts (D99). Fixtures use invented tokens only (D10)."""
from copy import deepcopy

import pytest

from eos_app.excerpt_composer import (CONTRACT, FIDELITY, LABELS, MODES, REASONING, VERSIONS, GateRefused, approve,
                                      budget, check_contract, check_delta, check_output, check_passage, failed_gates)


def contract(**kw):
    c = {"project_id": "p1", "story_id": "s1", "chapter_id": "c17", "scene_id": "17.3", "excerpt_id": "x1",
         "composition_mode": "CONFRONTATION", "multi_version": False,
         "narrative_function": "Person B forces the ledger into the open",
         "excerpt_scope": "confrontation beat, 80 words", "start_state": "guarded", "end_state": "exposed",
         "pov": "Person A", "narrative_distance": "close", "tense": "past",
         "characters_present": ["Person A", "Person B"],
         "character_objectives": {"Person A": "keep the Tovren ledger hidden", "Person B": "find the ledger"},
         "hidden_objectives": {"Person A": "be asked to stay"},
         "emotional_state": "guarded", "emotional_trajectory": "baseline to exposure", "conflict": "hide or hunt",
         "stakes": "a lost season",
         "information": {"known_to_pov": ["the second key"], "known_to_other_characters": {},
                         "known_to_reader": [], "must_remain_hidden": ["Dalvo signed it"]},
         "required_events": ["B finds the drawer"], "required_actions": [], "required_revelations": ["toll went unpaid"],
         "required_subtext": [], "world_constraints": [], "continuity_constraints": [],
         "style_dna": "spare, concrete", "voice_fingerprint": "clipped clauses", "sensory_requirements": [],
         "dialogue_requirements": [], "thematic_requirements": [], "forbidden_changes": [],
         "forbidden_inventions": ["a second ledger"], "authorial_non_negotiables": []}
    c.update(kw)
    return c


PASSAGE = ("Person A kept a hand on the drawer and watched the lamp, not the door. The brass pull was cold. "
           "Person B set the receipt down between them and waited. \"Say it,\" B said. A looked at the stamp, "
           "the gap where the seal should be, and said nothing for a long time. Then: \"The toll went unpaid. "
           "Every season since the bridge.\" B did not move. The lamp ticked as it cooled, and A let go of the "
           "drawer. Neither of them reached for it.")


def delta(**kw):
    d = {"excerpt_id": "x1",
         "character": {"emotional": "exposed", "psychological": "cornered", "behavioral": "lets go of the drawer",
                       "knowledge": "unchanged", "belief": "B already knew", "desire": "unchanged"},
         "relationships": {"changed": ["A and B"], "strengthened": [], "weakened": ["trust"]},
         "information": {"revealed": ["the toll went unpaid"], "concealed": ["the second key"],
                         "recontextualized": []},
         "plot": {"event": "A admits the toll", "consequence": "B holds the receipt"},
         "world": {"changed": []}, "theme": {"movement": "silence costs"},
         "setup_payoff": {"setup": ["the drawer"], "payoff": []}, "unresolved": ["the second key"]}
    d.update(kw)
    return d


def checks(findings):
    return {f["check"] for f in findings}


def test_labels_constants_and_a_clean_contract():
    assert LABELS == ("excerpt contract and composition mode", "excerpt state delta and fidelity test")
    assert len(CONTRACT) == 36 and len(MODES) == 13 and len(REASONING) == 11 and REASONING[-1] == "prose_realization"
    assert len(FIDELITY) == 10 and set(VERSIONS) == {"A", "B", "C"}
    assert check_contract(contract()) == []
    assert budget("opening 600 words") == 600 and budget("query sample, 1,200 words") == 1200 and budget("beat 2") is None


def test_the_contract_blocks_redesign_before_composing():
    c = contract(composition_mode="NOIR", end_state="guarded", narrative_function="",
                 character_objectives={"Person C": "take the key"}, required_revelations=["Dalvo signed it"])
    del c["tense"]
    found = check_contract(c)
    text = " ".join(f["description"] for f in found)
    assert checks(found) >= {"mode", "state", "contract", "cast", "information"}
    assert "no tense" in text and "no narrative_function" in text and "'Person C'" in text
    assert "both a required revelation and must remain hidden" in text
    assert check_contract(contract(multi_version="yes"))[0]["description"] == "multi_version is not true or false"


def test_the_passage_realizes_the_scene_without_inventing_or_leaking():
    assert check_passage(contract(), PASSAGE) == []
    line = {"speaker": "Person B", "line": "Say it,"}
    assert check_passage(contract(), PASSAGE, [line]) == []
    assert checks(check_passage(contract(), PASSAGE, [{"speaker": "Person B", "line": "Tell me now."}])) == {"dialogue"}
    bad = ("Here is the excerpt.\n\n" + PASSAGE.replace("The toll went unpaid.", "Dalvo signed it.") +
           " She felt increasingly anxious. It was a testament to the night. A second ledger lay under it. "
           "Not fear. Not anger. But something older.")
    found = check_passage(contract(), bad)
    assert checks(found) >= {"output", "revelation", "information", "invention", "anti-ai"}
    assert sum(f["check"] == "anti-ai" for f in found) == 3
    assert checks(check_passage(contract(), PASSAGE + " " + PASSAGE)) == {"length"}
    dashed = PASSAGE.replace(". ", "— ", 4)
    assert "anti-ai" in checks(check_passage(contract(), dashed))
    assert check_passage(contract(), "  ") == [{"check": "passage", "description": "the excerpt has no prose"}]


def test_multi_version_and_the_state_delta():
    one = {"passage": PASSAGE, "excerpt_state_delta": delta(), "fidelity_self_check": {g: "PASS" for g, _ in FIDELITY}}
    assert check_output(contract(), one) == []
    three = {"versions": {"A": PASSAGE, "B": PASSAGE, "C": PASSAGE.replace("The toll went unpaid.", "Nothing.")},
             "excerpt_state_delta": delta(), "fidelity_self_check": {}}
    found = check_output(contract(multi_version=True), three)
    text = [f["description"] for f in found]
    assert any(t.startswith("Version C (Cinematic): the required revelation") for t in text)
    assert sum(f["check"] == "fidelity" for f in found) == 10
    assert checks(check_output(contract(multi_version=True), {**one, "versions": None})) >= {"versions"}
    assert checks(check_output(contract(), {**one, "versions": {"A": PASSAGE}})) >= {"versions"}
    assert check_delta(contract(), delta()) == []
    broken = delta(excerpt_id="x2", plot={"event": "", "consequence": "B holds it"},
                   information={"revealed": ["Dalvo signed it"], "concealed": [], "recontextualized": []})
    del broken["theme"]
    text = " ".join(f["description"] for f in check_delta(contract(), broken))
    for want in ("names excerpt 'x2'", "plot.event is blank", "no theme", "required revelation 'toll went unpaid'",
                 "reveals 'Dalvo signed it'"):
        assert want in text
    assert check_delta(contract(), None) == [{"check": "delta", "description": "the excerpt emits no state delta"}]


def test_only_the_author_approves_after_all_ten_gates_pass():
    passed = {g: "PASS" for g, _ in FIDELITY}
    out = {"versions": dict.fromkeys(VERSIONS, PASSAGE), "excerpt_state_delta": delta()}
    with pytest.raises(GateRefused, match="invention"):
        approve(out, passed | {"invention": "FAIL"}, "Author", "B")
    with pytest.raises(GateRefused, match="only the Author"):
        approve(out, passed, "Style Check", "B")
    with pytest.raises(GateRefused, match="Version A, B or C"):
        approve(out, passed, "Author")
    done = approve(out, passed, "Author", "B")
    assert done["status"] == "approved" and done["version"] == "B" and done["excerpt_id"] == "x1"
    single = {"passage": PASSAGE, "excerpt_state_delta": delta()}
    with pytest.raises(GateRefused, match="no version"):
        approve(single, passed, "Author", "A")
    kept = deepcopy(single)
    assert approve(single, passed, "Author")["passage"] == PASSAGE and single == kept
    assert failed_gates({}) == [g for g, _ in FIDELITY]

"""The Dialogue Generator's mechanical parts (D98). Fixtures use invented tokens only (D10)."""
from copy import deepcopy

import pytest

from eos_app.dialogue import (AUDIT, DIMENSIONS, LABELS, GateRefused, check_contract, check_exchange, failing_lines,
                              hand_off)
from eos_app.first_draft import check_draft

A = {"vocabulary": "ordinary", "sentence_length": "clipped", "syntax": "fragmented", "directness": "evasive",
     "emotional_disclosure": "concealed", "humor": "dry", "questions": "rhetorical", "silence": "strategic",
     "conflict_style": "retreat", "metaphor": "none", "self_correction": "rare", "profanity": "restrained",
     "verbal_tic": "answers a question with a question", "status_behavior": "defer"}
B = A | {"vocabulary": "technical", "sentence_length": "expansive", "directness": "blunt", "conflict_style": "attack",
         "status_behavior": "dominate", "verbal_tic": "names the time"}


def person(cid, fp, **kw):
    p = {"character_id": cid, "conscious_objective": f"{cid} wants the ledger", "hidden_objective": "be asked to stay",
         "emotional_state": "guarded", "fear": "being left", "false_belief": "the toll was paid", "knowledge_state": [],
         "secrets": [], "conversational_strategy": "deflecting", "speech_fingerprint": dict(fp),
         "things_they_would_never_say": []}
    p.update(kw)
    return p


def contract():
    return {"scene_id": "17.3",
            "participants": [person("Person A", A, conscious_objective="keep the Tovren ledger hidden",
                                    secrets=["the second key"], things_they_would_never_say=["I need you"]),
                             person("Person B", B, conscious_objective="find the Tovren ledger",
                                    knowledge_state=["the toll went unpaid"])],
            "scene_frame": {"scene_objective": "the ledger", "scene_conflict": "one hides, one hunts",
                            "scene_stakes": "a lost season"},
            "relational_and_subtext_dynamics": {"relationship_state": "old partners", "power_dynamic": "B leads",
                                                "subtext": "who left first", "unsaid_information": []},
            "information_and_arc_locks": {"required_revelations": ["toll went unpaid"],
                                          "forbidden_revelations": ["Dalvo signed it"], "emotional_start": "guarded",
                                          "emotional_end": "exposed", "dialogue_turning_points": ["A slips"],
                                          "silence_beats": ["after the toll"], "interruption_points": []},
            "constraints_and_anchors": {"pov_constraints": "close on A", "period_language_constraints": "",
                                        "world_constraints": [], "voice_exemplars": [], "canon_dialogue": []}}


EXCHANGE = [{"speaker": "Person B", "line": "You came."},
            {"beat": "Person A sets the lamp down."},
            {"speaker": "Person A", "line": "Somebody had to bring the boat back."},
            {"speaker": "Person B", "line": "The toll went unpaid. Twice."},
            {"silence": "Person A does not answer."},
            {"speaker": "Person A", "line": "Then the pilot can count."}]


def audit(*fails):
    return [{"line": x["line"], "answers": {s: s not in fails for s in AUDIT}} for x in EXCHANGE if "line" in x]


def test_the_contract_is_complete_and_its_speakers_asymmetric():
    assert LABELS == ("dialogue contract and speech fingerprints", "exchange leak checks and line audit")
    assert len(DIMENSIONS) == 14 and len(AUDIT) == 9
    assert check_contract(contract()) == []
    c = contract()
    c["participants"][1]["speech_fingerprint"] = dict(A)                 # everyone sounds the same
    c["participants"][1]["conscious_objective"] = "keep the Tovren ledger hidden"
    c["information_and_arc_locks"]["emotional_end"] = "Guarded"
    checks = {f["check"] for f in check_contract(c)}
    assert {"asymmetry", "objectives", "delta"} <= checks
    c = contract()
    c["participants"][0]["speech_fingerprint"]["humor"] = "zany"
    del c["participants"][0]["speech_fingerprint"]["status_behavior"]
    del c["participants"][1]["fear"]
    c["information_and_arc_locks"]["forbidden_revelations"] = ["Toll went unpaid"]
    found = {f["description"] for f in check_contract(c)}
    assert {"Person A's humor 'zany' is not one of dry, defensive, playful, absent",
            "Person A has no status_behavior", "Person B has no fear",
            "'toll went unpaid' is both a required and a forbidden revelation"} <= found
    solo = contract()
    solo["participants"] = solo["participants"][:1]
    assert any(f["description"] == "a dialogue needs at least two participants" for f in check_contract(solo))


def test_the_exchange_keeps_its_locks_and_knowledge():
    assert check_exchange(contract(), EXCHANGE) == []
    bad = EXCHANGE + [{"speaker": "Person A", "line": "Fine. I need you."},
                      {"speaker": "Person B", "line": "Dalvo signed it, and you kept the second key."},
                      {"speaker": "Person C", "line": "Enough."},
                      {"speaker": "Person B", "line": "I'm angry because you left."}]
    checks = [f["check"] for f in check_exchange(contract(), bad)]
    assert {"voice", "knowledge", "speaker", "on-the-nose", "revelation"} <= set(checks)
    told = contract()
    told["participants"][1]["knowledge_state"].append("A kept the second key")
    leak = EXCHANGE + [{"speaker": "Person B", "line": "You kept the second key."}]
    assert check_exchange(told, leak) == []                               # B knows it, so B may say it
    quiet = [x for x in EXCHANGE if "line" in x and "toll" not in x["line"]]
    assert {f["check"] for f in check_exchange(contract(), quiet)} == {"revelation", "talking heads"}


def test_a_contest_of_objectives_is_not_an_interview():
    qa = [{"beat": "rain"}]
    for q, a in (("Where were you?", "Out."), ("With whom?", "Nobody."), ("Why lie?", "I'm not."),
                 ("The toll went unpaid?", "It did.")):
        qa += [{"speaker": "Person B", "line": q}, {"speaker": "Person A", "line": a}]
    assert [f["check"] for f in check_exchange(contract(), qa)] == ["interview"]
    contest = qa[:5] + [{"speaker": "Person A", "line": "Why do you care?"}] + qa[5:]
    assert check_exchange(contract(), contest) == []                      # A answers with a question: tactics change


def test_lines_that_fail_two_audit_steps_are_rewritten():
    assert failing_lines(audit()) == []
    assert failing_lines(audit("carries_subtext")) == []                  # one No is tolerated
    assert len(failing_lines(audit("knows_it", "changes_state"))) == 4
    partial = audit()
    del partial[0]["answers"]["fits_status"]
    assert failing_lines(partial) == ["You came."]


def test_only_a_clean_exchange_reaches_first_draft_word_for_word():
    lines = hand_off(contract(), EXCHANGE, audit())
    assert [x["speaker"] for x in lines] == ["Person B", "Person A", "Person B", "Person A"]
    with pytest.raises(GateRefused, match="rewrite the line"):
        hand_off(contract(), EXCHANGE, audit("fits_relationship", "fits_status"))
    with pytest.raises(GateRefused, match="forbidden revelation"):
        hand_off(contract(), EXCHANGE + [{"speaker": "Person B", "line": "Dalvo signed it."}], audit())
    packet = {"dialogue_mode": "integrated", "required_revelations": [], "required_withholdings": [],
              "banned_patterns": [], "target_word_count": None}
    prose = ('"You came," Person B said. Person A set the lamp down. "Somebody had to bring the boat back." '
             '"The toll went unpaid. Twice." Nothing. "Then the pilot can count."')
    assert check_draft(packet, prose, lines) == []                        # D97 integrated mode accepts the handoff
    changed = deepcopy(lines)
    changed[-1]["line"] = "Then the pilot should count."
    assert [f["check"] for f in check_draft(packet, prose, changed)] == ["dialogue"]

"""The First Draft's mechanical parts (D97). Fixtures use invented tokens only (D10)."""
import pytest

from eos_app.first_draft import (AUDIT_GATES, LABELS, PACKET, RUBRIC, WEIGHTS, GateRefused, check_draft, check_layers,
                                 check_packet, enter_manuscript, failed_gates, score)

LINES = [{"speaker": "Person A", "line": "The ferry runs late on market days."},
         {"speaker": "Person B", "line": "Then we wait."}]


def packet(**kw):
    p = {"scene_id": "17.3", "chapter": "17", "pov": "close third, past", "pov_character": "Person A",
         "target_word_count": 120, "plot_contract": {"beats": ["arrive", "argue", "leave"]},
         "character_contract": {"want": "passage"}, "world_contract": {"rules": ["tolls in salt"]},
         "dialogue_mode": "integrated", "scene_objective": "board the Tovren ferry",
         "hidden_objective": "learn who paid the toll", "conflict": "the pilot refuses", "stakes": "a lost day",
         "emotional_state": "impatient", "character_state_delta": "certainty to suspicion",
         "required_revelations": ["salt ledger"], "required_withholdings": ["Dalvo signed it"],
         "world_rules": ["tolls in salt"], "chronology_constraints": ["dusk"], "continuity_constraints": [],
         "opening_condition": "on the pier", "ending_condition": "the ferry leaves without them",
         "voice_profile": "spare, wry", "style_rules": ["short beats under tension"], "banned_patterns": ["suddenly"]}
    p.update(kw)
    return p


def prose(words=120):
    body = ('Person A counted the gulls on the pier. "The ferry runs late on market days." The pilot shrugged and '
            'tapped the salt ledger. "Then we wait." Dusk came in over the water and the ferry left without them. ')
    base = body.split()
    return " ".join((base * (words // len(base) + 1))[:words])


def test_the_packet_is_complete_and_its_dialogue_mode_holds():
    assert len(PACKET) == 25 and len(set(PACKET)) == 25
    assert LABELS == ("scene packet and dialogue mode", "realization rubric and manuscript gate")
    assert check_packet(packet(), LINES) == []
    bad = packet(target_word_count=0, dialogue_mode="freeform", stakes=" ", style_rules="short")
    del bad["opening_condition"]
    found = {f["description"] for f in check_packet(bad, LINES)}
    assert {"the scene packet has no opening_condition", "the scene packet has no stakes", "style_rules is not a list",
            "target_word_count 0 is not a positive whole number",
            "dialogue mode 'freeform' is not integrated or direct"} <= found
    assert [f["check"] for f in check_packet(packet(), ())] == ["dialogue"]          # integrated needs approved lines
    assert check_packet(packet(dialogue_mode="direct"), ()) == []
    assert [f["check"] for f in check_packet(packet(dialogue_mode="direct"), LINES)] == ["dialogue"]
    clash = packet(required_withholdings=["Salt ledger"])
    assert any("both a required revelation" in f["description"] for f in check_packet(clash, LINES))


def test_the_draft_lands_revelations_keeps_withholdings_and_approved_lines():
    assert check_draft(packet(), prose(), LINES) == []
    leaked = prose() + " Dalvo signed it, suddenly. She let out a breath she didn't know she was holding."
    checks = {f["check"] for f in check_draft(packet(), leaked, LINES)}
    assert {"withholding", "anti-pattern", "trope"} <= checks
    missing = prose().replace("salt ledger", "ledger")
    assert [f["check"] for f in check_draft(packet(), missing, LINES)] == ["revelation"]
    reworded = prose().replace("Then we wait.", "We wait, then.")
    assert [f["check"] for f in check_draft(packet(), reworded, LINES)] == ["dialogue"]
    assert check_draft(packet(dialogue_mode="direct"), reworded, ()) == []         # direct mode writes its own lines
    assert check_draft(packet(), "  ", LINES)[0]["check"] == "draft"


def test_the_output_is_the_scene_only_and_near_its_budget():
    wrapped = "Here is the scene.\n\n" + prose() + "\n\nIn this scene, Person A learns patience. (120 words)"
    assert [f["check"] for f in check_draft(packet(), wrapped, LINES)].count("output") == 3
    assert [f["check"] for f in check_draft(packet(), prose(60), LINES)] == ["length"]
    assert [f["check"] for f in check_draft(packet(), prose(160), LINES)] == ["length"]
    assert check_draft(packet(), prose(132), LINES) == []                            # inside 15%


def test_the_rubric_adds_to_100_and_fidelity_outweighs_ornament():
    assert sum(w for _, w, _ in RUBRIC) == 100 and len(RUBRIC) == 8
    assert WEIGHTS["scene_contract_fidelity"] + WEIGHTS["character_authenticity"] == 40
    assert WEIGHTS["sentence_craft"] == 5
    assert score({d: 100 for d in WEIGHTS}) == 100
    lopsided = {d: 100 for d in WEIGHTS} | {"scene_contract_fidelity": 0}
    pretty = {d: 100 for d in WEIGHTS} | {"sentence_craft": 0}
    assert score(lopsided) == 80 and score(pretty) == 95
    with pytest.raises(ValueError):
        score({"scene_contract_fidelity": 90})
    with pytest.raises(ValueError):
        score({d: 101 for d in WEIGHTS})


def test_only_a_scene_through_layer_3_and_the_author_enters_the_manuscript():
    assert check_layers(["scene_draft", "scene_refinement", "continuity_audit"]) == []
    assert check_layers(["scene_draft", "continuity_audit"])[0]["check"] == "layers"
    assert len(AUDIT_GATES) == 7
    audit = {g: "PASS" for g, _ in AUDIT_GATES}
    scene = {"scene_id": "17.3", "prose": prose()}
    out = enter_manuscript(scene, audit, "Author")
    assert out["status"] == "manuscript" and "status" not in scene
    with pytest.raises(GateRefused, match="only the Author"):
        enter_manuscript(scene, audit, "Logic Check")
    audit["character_knowledge"] = "FAIL"
    del audit["setup_payoff"]
    assert failed_gates(audit) == ["character_knowledge", "setup_payoff"]
    with pytest.raises(GateRefused, match="character_knowledge, setup_payoff"):
        enter_manuscript(scene, audit, "Author")

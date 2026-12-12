"""Scene Brief Rewrite checks (D96): mutability contract, 10-point diff, embellishment locks, the gate and route."""
import pytest

from eos_app import scene_brief_rewrite as sbr
from eos_app.workflow import load_components

SOURCE = {
    "scene_id": "17.3", "pov": "Person A", "time": "23:40", "target_word_count": 2200,
    "cast": ["Person A", "Person B"],
    "dramatic_function": "Person A learns the ledger was altered",
    "character_objective": "get the keeper to say who changed it",
    "opposition": "the keeper refuses",
    "world_rules": "ledgers are sealed after thirty days",
    "required_revelation": "the ledger was altered on purpose",
    "required_non_revelation": "who ordered the alteration",
    "ending_beat": "the keeper hands over the archive key",
    "character_state_change": "suspicion -> informed suspicion",
    "escalation_beats": ["questioning", "refusal", "contradiction", "partial confession"],
    "provenance": {"the keeper fears for his family": "PROPOSED"},
}


def packet():
    rb = {k: v for k, v in SOURCE.items() if k not in ("scene_id", "cast")}
    rb.update({"dramatic_function": "Person A's search crosses a threshold: the ledger was altered by someone "
                                    "with authority",
               "opposition": "the keeper withholds what he knows because telling would endanger his family",
               "provenance_status_preserved": True,
               "sensory_and_subtext_upgrades": [{"kind": "subtext", "text": "his evasions grow more specific"}]})
    return {"scene_id": "17.3", "brief_type": "Plot",
            "changelog_summary": ["sharpened the threshold", "grounded the refusal in fear"],
            "revised_scene_brief": rb,
            "rewrite_fidelity_check": {**{p: "Preserved" for p, _ in sbr.FIDELITY}, "unrequested_changes": 0}}


def test_labels_and_needs_match_scene_plan_fix():
    fix = load_components().by_step["31"]
    assert set(sbr.LABELS) == set(fix.code) and fix.needs == ["30", "27", "28", "29"]
    assert len(sbr.FIDELITY) == 10 and len(sbr.EMBELLISHMENTS) == 10


def test_an_editorial_pass_passes_the_gate_and_goes_straight_to_drafting():
    assert sbr.check_packet(packet(), SOURCE, enhancements=["subtext"]) == []
    assert sbr.gate(packet(), SOURCE, enhancements=["subtext"]) == "draft"
    found = [f["check"] for f in sbr.check_packet(packet(), SOURCE)]          # subtext not authorized this run
    assert found == ["enhancement"]


def test_an_unrequested_canon_change_fails_the_diff_and_the_record():
    p = packet()
    p["revised_scene_brief"]["required_non_revelation"] = "the stranger's name"
    p["revised_scene_brief"]["character_state_change"] = "suspicion -> certainty"
    checks = [f["check"] for f in sbr.check_packet(p, SOURCE, enhancements=["subtext"])]
    assert checks.count("unrequested_change") == 2
    assert "fidelity_record" in checks                       # recorded Preserved, and the count says 0
    with pytest.raises(sbr.GateRefused):
        sbr.gate(p, SOURCE, enhancements=["subtext"])


def test_an_authorized_revision_is_accepted_and_routes_back_to_audit():
    p = packet()
    p["revised_scene_brief"]["ending_beat"] = "the keeper burns the key in front of Person A"
    p["revised_scene_brief"]["required_revelation"] = "the ledger was altered twice"
    p["rewrite_fidelity_check"]["required_revelation"] = "Authorized Revision"
    assert sbr.gate(p, SOURCE, authorized=["required_revelation"], enhancements=["subtext"]) == "re-audit"
    p["rewrite_fidelity_check"]["chronology"] = "Authorized Revision"
    checks = [f["description"] for f in sbr.check_packet(p, SOURCE, authorized=["required_revelation"],
                                                         enhancements=["subtext"])]
    assert checks == ["chronology claims an Author authorization the notes do not give"]


def test_embellishments_and_silent_promotion_are_refused():
    p = packet()
    rb = p["revised_scene_brief"]
    rb["escalation_beats"] = SOURCE["escalation_beats"] + ["a chase on the platform"]
    rb["opposition"] = "the keeper refuses while his deputy Tovren watches"
    rb["provenance"] = {"the keeper fears for his family": "INHERITED"}
    rb["provenance_status_preserved"] = False
    checks = [f["check"] for f in sbr.check_packet(p, SOURCE, enhancements=["subtext"])]
    assert checks.count("embellishment") == 2 and checks.count("silent_promotion") == 2
    q = packet()
    q["changelog_summary"] = ["one"]
    q["revised_scene_brief"]["ending_beat"] = 'He says, "Your brother was never supposed to leave this town."'
    found = {f["check"] for f in sbr.check_packet(q, SOURCE, enhancements=["subtext"])}
    assert {"changelog", "boundary_lock"} <= found
    assert SOURCE["provenance"]["the keeper fears for his family"] == "PROPOSED"   # source untouched

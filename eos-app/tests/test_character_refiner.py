import pytest

from eos_app import character_refiner as cr
from eos_app.workflow import load_components

LOCKS = ("estranged from her father", "works nights as a locksmith")


def refinement():
    """A refinement of Person A: refined, never replaced; one new canon item waits for the Author."""
    return {
        "refinement_case_id": "RC-1", "project_id": "P1", "character_id": "person-a",
        "canon_status": "PENDING_AUTHOR_APPROVAL",
        "refusals_and_redirects": ["Refused: make her more sympathetic. Her coldness is installed canon."],
        "psychological_refinement": {
            "coherence_chain": ["lost her brother at nine", "believes attachment is a liability",
                                "wants control", "fears being needed", "keeps everyone at a transaction"],
            "want": "to be indispensable at work", "fear": "being needed by someone she cannot save",
            "need": "to let one person matter without earning it", "false_belief": "usefulness is safety",
            "core_contradiction_poles": {"pole_a": "wants intimacy", "pole_b": "distrusts people",
                                         "collision_behavior": "fixes a friend's lock, then refuses the thanks"},
            "want_need_gap": "the job rewards the very distance the need asks her to give up"},
        "behavioral_and_distinctiveness": {
            "trait_to_behavior_table": [
                {"trait": "anxious", "ordinary": "arrives twenty minutes early",
                 "under_stress": "memorizes every exit", "unobserved": "rereads her own texts"}],
            "removal_test_behaviors": ["returns lost objects to strangers", "never sits with her back to a door",
                                       "pays for everything in exact change", "gets funnier when frightened",
                                       "hums while picking a lock"],
            "distinctiveness_signature_10_parts": {k: f"{k} marker" for k in cr.SIGNATURE}},
        "voice_and_relational": {"registers_rhythm_syntax_tics": {}, "evasions_denials_and_lying_tells": {},
                                 "banned_constructions": [], "misattribution_test_lines": [], "relational_selves": []},
        "pressure_test_dilemmas": [
            {"dilemma_name": "the spare key", "want_cost": "a client's trust", "need_cost": "admitting she cares",
             "arc_start_choice": "keeps the key", "arc_end_choice": "hands it back and stays"},
            {"dilemma_name": "the night call", "want_cost": "a lost contract", "need_cost": "being seen afraid",
             "arc_start_choice": "lets it ring", "arc_end_choice": "answers"}],
        "verification_lane_reports": {
            "narrative_function_audit_subagent_5": "GPT-6.2 Sol — FUNCTION INTACT",
            "canon_delta_audit_subagent_6": "Gemini 4 Carbon — 0 BLOCKING",
            "adversarial_stress_test_subagent_7": "GPT-6.2 Sol — HOLDS"},
        "canon_delta_ledger": [
            {"row_id": 1, "item": "estranged from her father", "source": "profile", "status": "UNCHANGED",
             "rationale": ""},
            {"row_id": 2, "item": "works nights as a locksmith", "source": "profile", "status": "UNCHANGED",
             "rationale": ""},
            {"row_id": 3, "item": "anxious", "source": "profile", "status": "REFINED",
             "rationale": "the adjective becomes three observable habits"},
            {"row_id": 4, "item": "returns lost objects", "source": "refiner", "status": "REQUIRES AUTHOR APPROVAL",
             "rationale": "roots the specificity in the lost brother"}],
        "author_approval_items": ["returns lost objects"],
    }


def test_character_polish_is_wired_to_the_refiner_page():
    c = load_components().by_step["CD-11"]
    assert (c.needs, c.swarm, c.gate_after) == (["CD-10", "CD-08"], "full", "G5 · roster and canon promotion")
    assert c.code == ["pool write", *cr.LABELS]
    assert len(cr.DIMENSIONS) == 9 and len(cr.SIGNATURE) == 10
    r = refinement()
    assert cr.check_refinement(r, ["make her more sympathetic"]) == [] and cr.check_ledger(r, LOCKS) == []
    assert cr.verdicts(r) == []
    assert cr.delta_counts(r) == {"UNCHANGED": 2, "REFINED": 1, "NEW": 0, "REQUIRES AUTHOR APPROVAL": 1, "BLOCKING": 0}


def test_generic_traits_must_become_behavior():
    assert cr.generic_phrases("He is haunted by his past and doesn’t trust easily") == [
        "haunted by his past", "doesn't trust easily"]
    r = refinement()
    r["behavioral_and_distinctiveness"]["trait_to_behavior_table"][0].update(
        under_stress="secretly cares deeply", unobserved="")
    r["behavioral_and_distinctiveness"]["removal_test_behaviors"] = ["has a dry sense of humor"]
    del r["behavioral_and_distinctiveness"]["distinctiveness_signature_10_parts"]["moral"]
    found = {f["description"] for f in cr.check_refinement(r)}
    assert "'anxious' has no unobserved behavior" in found
    assert "'anxious' (under_stress) is still a placeholder: 'secretly cares deeply'" in found
    assert "1 of 5 camera-visible behaviors" in found
    assert "removal test behavior is a placeholder: 'dry sense of humor'" in found
    assert "the signature has no moral part" in found


def test_contradiction_dilemmas_and_the_anti_likability_rule():
    r = refinement()
    r["psychological_refinement"]["core_contradiction_poles"]["pole_b"] = "Wants intimacy"
    r["psychological_refinement"]["need"] = "to be indispensable at work"
    r["pressure_test_dilemmas"][1]["arc_end_choice"] = "lets it ring"
    r["pressure_test_dilemmas"].append(dict(r["pressure_test_dilemmas"][0]))
    r["refusals_and_redirects"] = []
    found = {f["description"] for f in cr.check_refinement(r, ["make her more relatable", "sharpen her voice"])}
    assert {"the two poles are the same: the contradiction is flattened",
            "want and need are the same: there is no gap to dramatize",
            "the night call: the arc-end choice is the arc-start choice", "3 dilemmas; the page asks for 2",
            "the likability request 'make her more relatable' was carried out, not refused"} <= found
    assert cr.likability_requests(["sharpen her voice"]) == []


def test_the_canon_delta_keeps_locks_and_holds_new_canon_for_the_author():
    r = refinement()
    r["canon_delta_ledger"][0]["status"] = "REFINED"
    r["canon_delta_ledger"][3]["status"] = "NEW"
    r["canon_delta_ledger"].append({"row_id": 5, "item": "a twin sister", "source": "refiner", "status": "BLOCKING",
                                    "rationale": "contradicts the Story Bible"})
    found = {f["description"] for f in cr.check_ledger(r, LOCKS + ("left-handed",))}
    assert {"the lock 'estranged from her father' is REFINED", "the lock 'left-handed' is not in the ledger",
            "'returns lost objects' is new canon: it waits as REQUIRES AUTHOR APPROVAL", "'a twin sister' is BLOCKING",
            "'returns lost objects' is in author_approval_items but not filed for approval",
            "'estranged from her father' changed without a rationale"} <= found
    r = refinement()
    r["verification_lane_reports"].update(narrative_function_audit_subagent_5="GPT-6.2 Sol — DRIFTED",
                                          canon_delta_audit_subagent_6="Gemini 4 Carbon — 2 BLOCKING",
                                          adversarial_stress_test_subagent_7="")
    assert [f["description"] for f in cr.verdicts(r)] == [
        "narrative_function_audit_subagent_5: DRIFTED", "canon_delta_audit_subagent_6: 2 BLOCKING",
        "adversarial_stress_test_subagent_7 has no verdict"]


def test_the_author_rules_item_by_item_before_canon_promotion():
    r = refinement()
    with pytest.raises(cr.GateRefused, match="no ruling on 'returns lost objects'"):
        cr.gate(r, {}, LOCKS)
    approved = cr.gate(r, {"returns lost objects": True}, LOCKS)
    assert approved["canon_status"] == "APPROVED" and approved["author_approval_items"] == []
    assert approved["canon_delta_ledger"][3]["status"] == "REFINED"
    assert r["canon_status"] == "PENDING_AUTHOR_APPROVAL"                       # the input is not changed
    rejected = cr.gate(r, {"returns lost objects": False}, LOCKS)
    assert [row["item"] for row in rejected["canon_delta_ledger"]] == [
        "estranged from her father", "works nights as a locksmith", "anxious"]
    r["verification_lane_reports"]["adversarial_stress_test_subagent_7"] = "GPT-6.2 Sol — FAILS"
    with pytest.raises(cr.GateRefused):
        cr.gate(r, {"returns lost objects": True}, LOCKS)

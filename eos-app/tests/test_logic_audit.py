import pytest

from eos_app.logic_audit import LABELS, check_audit, decide, resource_math
from eos_app.workflow import load_components


def finding(**over):
    f = {"finding_id": "L1", "claim_or_event": "Person B confronts Person A about the basement",
         "location": "CH11_SC03", "story_state_at_location": "Person B has not been told and saw nothing",
         "logic_domain": "information_flow", "expected_logic": "a pathway: told, observed, document, overheard",
         "actual_logic_in_text": "Person B says 'I know you were in the basement'",
         "supporting_evidence": "CH11_SC03 P2; Story Bible knowledge states, Person B: UNKNOWN",
         "contradiction_or_gap": "no information pathway establishes the knowledge",
         "decision_nuance_check": "N/A", "severity": "MAJOR", "status": "CONTRADICTED",
         "causal_necessity_removal_impact": "", "downstream_consequences": [],
         "possible_explanations": ["someone told Person B", "Person B inferred it", "unintentional error"],
         "author_decision_required": True}
    f.update(over)
    return f


def audit(*findings, **over):
    a = {"logic_audit_id": "LA1", "project_id": "P", "story_bible_version": "SB-4", "pass_1_auditor": "GPT-6.2 Sol",
         "pass_2_challenger": "Gemini 4 Carbon",
         "constraint_ledger_checked": [{"constraint_id": "C1", "rule": "12 hours of oxygen", "status": "HELD"}],
         "findings": list(findings) or [finding()]}
    a.update(over)
    return a


def test_an_evidence_grounded_audit_with_a_cross_family_challenge_passes():
    assert check_audit(audit()) == []
    ok = finding(finding_id="L2", status="VALID", severity="MINOR", possible_explanations=[],
                 author_decision_required=False)
    assert check_audit(audit(finding(), ok)) == []


def test_the_two_passes_are_independent_and_pass_1_never_grades_its_own_work():
    assert [f["check"] for f in check_audit(audit(pass_2_challenger="GPT-6.2 Sol"))] == ["passes"]
    assert any("Primary of the work it audits" in f["description"]
               for f in check_audit(audit(), writer_primary="GPT-6.2 Sol"))
    assert check_audit(audit(pass_1_auditor="DeepSeek V4 Pro 0813"), writer_primary="GPT-6.2 Sol") == []


def test_an_imagined_explanation_never_closes_a_gap():
    a = audit(finding(possible_explanations=[], author_decision_required=False))
    assert [f["check"] for f in check_audit(a)] == ["author", "author"]
    a = audit(finding(status="PLAUSIBLE", severity="CRITICAL"))
    assert [f["check"] for f in check_audit(a)] == ["severity"]


def test_each_domain_carries_what_it_needs_and_the_ledger_must_agree():
    found = check_audit(audit(finding(logic_domain="character_decision"),
                              finding(finding_id="L2", logic_domain="counterfactual"),
                              finding(finding_id="L3", logic_domain="consequence"),
                              finding(finding_id="L4", logic_domain="hunch")))
    text = " | ".join(f["description"] for f in found)
    assert "bad, psychologically irrational or an unexplained logic error" in text
    assert "what breaks if the event is removed" in text and "name the fallout" in text
    assert "logic_domain 'hunch'" in text
    a = audit(constraint_ledger_checked=[{"constraint_id": "C1", "rule": "one entrance", "status": "HAND_WAVED"}])
    assert [f["check"] for f in check_audit(a)] == ["ledger"]
    assert resource_math({"oxygen_hours": {"start": 12, "events": [
        {"location": "CH03", "delta": -5}, {"location": "CH05", "delta": -6}, {"location": "CH07", "delta": -2}]},
        "money": {"start": 40, "events": [{"location": "CH02", "delta": -30}, {"location": "CH04", "delta": 10}]}}) \
        == [{"check": "constraint", "description": "oxygen_hours runs out at CH07: balance -1"}]


def test_the_author_decides_every_gap_and_nothing_is_patched_silently():
    a = audit(finding(), finding(finding_id="L2"), finding(finding_id="L3"), finding(finding_id="L4"),
              finding(finding_id="L5", status="VALID", severity="MINOR", possible_explanations=[],
                      author_decision_required=False))
    out = decide(a, {"L1": ("canon_fix", "Person B overheard it in CH09"), "L2": "revise", "L3": "intentional"})
    assert out["canon_fixes"] == [{"finding_id": "L1", "location": "CH11_SC03", "fix": "Person B overheard it in CH09"}]
    assert [i["finding_id"] for i in out["revision_items"]] == ["L2"]
    assert [i["finding_id"] for i in out["intentional"]] == ["L3"] and out["pending"] == ["L4"]
    with pytest.raises(ValueError):
        decide(a, {"L1": "canon_fix"})          # a fix is the Author's own words, never a picked explanation
    with pytest.raises(ValueError):
        decide(a, {"L5": "revise"})             # a sound chain is not a gap
    logic = load_components().by_step["18"]
    assert all(label in logic.code for label in LABELS)

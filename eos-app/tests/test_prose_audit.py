import pytest

from eos_app.prose_audit import LABELS, check_report, decide, metrics
from eos_app.workflow import load_components

DRAFT = ("Person A closed the door. The hall was dark. She waited.\n\n"
         "\"You came back,\" Person B said. \"I said I would.\"\n\n"
         "The hall was dark. She had already noticed the hall was dark, and the dark was the point.")


def finding(**over):
    f = {"finding_id": "F1", "location": "CH07_SC02_P03", "finding": "the darkness is restated",
         "evidence": "\"The hall was dark.\" appears twice", "classification": "Redundancy", "severity": "Minor",
         "reader_impact": "repetition", "narrative_impact": "dilutes the opening image",
         "intentional_style_check": "CONFIRMED_STRUCTURAL_ISSUE",
         "recommendation_smallest_effective_intervention": "cut the second statement or give it new information",
         "confidence": "Probable", "approval_status": "DIAGNOSTIC_ONLY_PENDING_AUTHOR"}
    f.update(over)
    return f


def report(*findings, **over):
    r = {"audit_id": "A1", "project_id": "P", "scope": "chapter", "auditor_mode": "READ_ONLY_DIAGNOSTIC",
         "style_dna_ref": "STYLE-1", "findings": list(findings) or [finding()],
         "macro_pacing_summary": {"sagging_or_rushed_zones": [], "redundant_passages_flagged": ["CH07_SC02_P03"],
                                  "deterministic_metrics": dict((k, v) for k, v in metrics(DRAFT).items()
                                                                if k in ("avg_sentence_length",
                                                                         "dialogue_to_narration_ratio"))},
         "handoff_if_approved": "Controlled Revision Contract (Claude Fable 5.2)"}
    r.update(over)
    return r


def test_metrics_are_measured_not_judged():
    m = metrics(DRAFT)
    assert (m["paragraphs"], m["sentences"]) == (3, 7)
    assert m["dialogue_to_narration_ratio"] == "18:82"      # 7 of 39 words are spoken
    assert m["avg_sentence_length"] == round(39 / 7, 1)


def test_a_read_only_report_with_real_evidence_passes():
    assert check_report(report(), DRAFT) == []


def test_evidence_must_be_in_the_draft_and_a_recommendation_may_not_rewrite():
    r = report(finding(evidence="\"The corridor was black.\"",
                       recommendation_smallest_effective_intervention="replace it with \"Shadows pooled.\""))
    assert {f["check"] for f in check_report(r, DRAFT)} == {"evidence", "rewrite"}
    r = report(auditor_mode="REVISE", handoff_if_approved="")
    assert [f["check"] for f in check_report(r)] == ["read-only", "read-only"]
    bad = report()
    bad["macro_pacing_summary"]["deterministic_metrics"]["dialogue_to_narration_ratio"] = "50:50"
    assert [f["check"] for f in check_report(bad, DRAFT)] == ["metrics"]


def test_style_is_not_a_defect_by_default():
    r = report(finding(intentional_style_check="POSSIBLE_INTENTIONAL_STYLE_VERIFY_WITH_FABLE", confidence="Confirmed"))
    assert any("cannot be a Confirmed defect" in f["description"] for f in check_report(r))
    assert any("approved authorial style exception" in f["description"]
               for f in check_report(report(), exceptions=[("CH07_SC02_P03", "Redundancy")]))
    r = report(finding(severity="Taste", approval_status="APPROVED"))
    assert {f["check"] for f in check_report(r)} == {"shape", "read-only"}


def test_only_the_authors_accepted_findings_reach_controlled_revision():
    r = report(finding(), finding(finding_id="F2", classification="Pacing", location="CH07_SC03"),
               finding(finding_id="F3", location="CH07_SC04"), finding(finding_id="F4", severity="Observation"),
               finding(finding_id="F5"))
    out = decide(r, {"F1": "accept", "F2": ("modify", "move the reveal one beat later"), "F3": "intentional",
                     "F4": "reject"})
    assert [(c["finding_id"], c["objective"]) for c in out["contract_items"]] == [
        ("F1", "cut the second statement or give it new information"), ("F2", "move the reveal one beat later")]
    assert out["style_exceptions"] == [{"finding_id": "F3", "location": "CH07_SC04", "classification": "Redundancy"}]
    assert (out["rejected"], out["pending"]) == (["F4"], ["F5"])
    with pytest.raises(ValueError):
        decide(r, {"F4": "accept"})
    with pytest.raises(ValueError):
        decide(r, {"F9": "accept"})
    with pytest.raises(ValueError):
        decide(report(auditor_mode="REVISE"), {})
    W = load_components()
    audit = W.by_step["NEW-44"]
    assert all(label in audit.code for label in LABELS) and audit.needs == ["32", "15", "27", "19"]
    assert all("NEW-44" in W.by_step[s].needs for s in ("35", "37"))

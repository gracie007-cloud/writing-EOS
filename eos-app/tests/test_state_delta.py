import pytest

from eos_app.state_delta import LABEL, approve, check_record, needs_author, pending_canon_updates
from eos_app.workflow import load_components


def record(**over):
    r = {
        "delta_record_id": "D-1", "project_id": "P", "canon_status": "PROVISIONAL",
        "event_identification": {"character_id": "Person A", "chapter_id": "C7", "scene_id": "S3",
                                 "responsible_event_or_decision": "Person B keeps the secret"},
        "before_state": {"beliefs_and_knowledge": ["Person B lies"], "emotional_and_motivational_state": "wary",
                         "relationship_status": {"Person B": "distrust"}, "goals_defenses_and_strategy": "test B",
                         "physical_and_situational_state": "unhurt"},
        "state_changes": [{"dimension": "relational", "previous_state": "cautious skepticism",
                           "new_state": "guarded trust", "magnitude": "moderate", "change_type": "persistent",
                           "epistemic_label": "VERIFIED_IN_TEXT", "textual_evidence": "\"I'll take your word. Once.\""}],
        "causal_explanation": {"triggering_event": "Person B covers for A", "character_interpretation": "B chose A",
                               "response_and_decision": "A shares the map", "consequence_reinforcing_change": "B keeps it"},
        "after_state": {"updated_character_state": "guarded trust", "unchanged_traits_and_immutable_facts": ["left-handed"],
                        "new_commitments_fears_or_vulnerabilities": ["fears being wrong about B"],
                        "inheritance_implications_for_next_scenes": ["A no longer checks B's story"]},
        "integrity_checks": {"psychologically_plausible": True, "plausibility_audit_notes": "",
                             "transition_sufficiently_earned": True, "planned_but_unearned_flags": [],
                             "contradicts_existing_canon": False, "inconsistency_type": "NONE",
                             "next_scene_inherits_correct_state": True, "author_resolution_required": False}}
    r.update(over)
    return r


def change(**over):
    c = dict(record()["state_changes"][0]); c.update(over)
    return c


def test_a_clean_record_passes_and_its_lasting_change_waits_for_the_author():
    r = record()
    assert check_record(r) == []
    assert pending_canon_updates([r]) == [{"delta_record_id": "D-1", "character_id": "Person A", "scene_id": "S3",
                                           "dimension": "relational", "new_state": "guarded trust"}]
    assert needs_author(r)
    done = approve(r)
    assert done["canon_status"] == "APPROVED" and r["canon_status"] == "PROVISIONAL"
    assert pending_canon_updates([done]) == [] and not needs_author(done)
    assert check_record(done, emitted=False) == [] and check_record(done) != []     # never emitted as APPROVED


def test_the_six_safeguards():
    safeguards = lambda r: [f["safeguard"] for f in check_record(r)]
    # no invented change: a lasting change must be verified in text; one emotional reaction is never permanent
    assert safeguards(record(state_changes=[change(epistemic_label="INFERRED")])) == ["no invented change"]
    assert safeguards(record(state_changes=[change(dimension="emotional")])) == ["no invented change"]
    # causal traceability
    assert safeguards(record(state_changes=[change(textual_evidence=" ")])) == ["causal traceability"]
    assert safeguards(record(causal_explanation={"triggering_event": ""})) == ["causal traceability"]
    # stable identity protection
    assert safeguards(record(state_changes=[change(previous_state="left-handed")])) == ["stable identity protection"]
    # contradiction detection
    ic = dict(record()["integrity_checks"], contradicts_existing_canon=True)
    assert safeguards(record(integrity_checks=ic)) == ["contradiction detection"]
    ic = dict(ic, inconsistency_type="UNEXPLAINED_NARRATIVE_ERROR")
    assert safeguards(record(integrity_checks=ic)) == ["contradiction detection"]
    # uncertainty preservation: an open question needs no evidence and goes to the Author
    r = record(state_changes=[change(change_type="unresolved", epistemic_label="AUTHOR_DECISION_REQUIRED",
                                     textual_evidence="")])
    assert check_record(r) == [] and needs_author(r)
    # schema
    assert safeguards(record(state_changes=[change(magnitude="huge")])) == ["schema"]
    assert safeguards({"delta_record_id": "x"})[0] == "schema"


def test_a_flagged_record_cannot_be_approved():
    with pytest.raises(ValueError, match="Level 1 canon"):
        approve(record(state_changes=[change(previous_state="left-handed")]))


def test_the_code_part_is_on_the_character_changes_log():
    assert load_components().by_step["36"].code == [LABEL]

import pytest

from eos_app.character_constellation import (DIMENSIONS, LABELS, CastLocked, approve, check_constellation, revise,
                                             score)
from eos_app.workflow import load_components

POOL = ["Person A", "Person B", "Person C", "Person D"]


def member(who, role):
    return {"character_id": who, "constellation_role": role,
            "why_necessary_indispensability_test": f"without {who} the inheritance dispute has no one to force it",
            "six_function_audit": {k: f"{who} {k}" for k in ("narrative", "psychological", "thematic", "relational",
                                                             "conflict", "arc_potential")},
            "core_contradiction_or_anti_likability_edge": "genuinely good but catastrophically wrong"}


def constellation(**over):
    c = {"constellation_id": "K1", "project_id": "P", "canon_status": "PROVISIONAL",
         "selected_constellation": [member("Person A", "PROTAGONIST"), member("Person B", "ANTAGONISTIC_FORCE"),
                                    member("Person C", "FOIL")],
         "relational_tension_map": [
             {"character_a": "Person A", "character_b": "Person B", "tension_axis": "mutual need vs distrust",
              "chemistry_rating": "HIGH"},
             {"character_a": "Person C", "character_b": "Person A", "tension_axis": "loyalty vs truth",
              "chemistry_rating": "MODERATE"}],
         "removed_candidates": [{"candidate_name": "Person D", "reason_removed": "duplicates Person C's foil work"}],
         "structural_cross_check_stage_3": {"auditor_model": "GPT-6.2 Sol", "sustains_proposed_plot": True,
                                            "post_act_2_drop_offs": [], "functional_duplications": [],
                                            "missing_dramatic_functions": ["None"]}}
    c.update(over)
    return c


def test_an_auditable_constellation_passes():
    assert check_constellation(constellation(), POOL, selector_model="Claude Fable 5.2") == []


def test_scores_come_with_their_breakdown_and_weigh_chemistry_over_prose():
    flat = {d: 3 for d in DIMENSIONS}
    s = score(flat)
    assert s["breakdown"]["chemistry"] == 9.0 and s["breakdown"]["prose_quality"] == 1.5
    assert s["total"] == round(sum(s["breakdown"].values()), 2)
    with pytest.raises(ValueError):
        score({**flat, "likability": 5})
    with pytest.raises(ValueError):
        score({**flat, "novelty": 7})


def test_every_candidate_is_accounted_for_and_no_one_is_a_solo_star():
    c = constellation(removed_candidates=[])
    assert [f["check"] for f in check_constellation(c, POOL)] == ["removed"]
    c = constellation(relational_tension_map=[{"character_a": "Person A", "character_b": "Person B",
                                               "tension_axis": "need vs distrust", "chemistry_rating": "HIGH"}])
    assert any("solo stars, in no tension pair: Person C" in f["description"] for f in check_constellation(c))
    c = constellation()
    c["selected_constellation"][1]["six_function_audit"]["conflict"] = ""
    c["selected_constellation"][2]["why_necessary_indispensability_test"] = ""
    assert {f["check"] for f in check_constellation(c)} == {"functions", "indispensable"}


def test_stage_3_is_the_think_co_leaders_and_its_problems_go_to_the_author():
    c = constellation(structural_cross_check_stage_3={
        "auditor_model": "Claude Fable 5.2", "sustains_proposed_plot": False,
        "post_act_2_drop_offs": ["Person C has no causal role after Act II"],
        "functional_duplications": ["Person B and Person C both supply the inside information"],
        "missing_dramatic_functions": []})
    text = " | ".join(f["description"] for f in check_constellation(c))
    assert "not GPT-6.2 Sol or DeepSeek V4 Pro 0813" in text and "does not sustain the proposed plot" in text
    assert "Act II drop-off: Person C" in text and "functional duplication: Person B and Person C" in text


def test_the_author_approves_the_cast_and_approved_casting_is_canon():
    with pytest.raises(ValueError):
        approve(constellation(removed_candidates=[]), POOL)
    ok = approve(constellation(), POOL)
    assert ok["canon_status"] == "APPROVED" and constellation()["canon_status"] == "PROVISIONAL"
    with pytest.raises(CastLocked):
        revise(ok, {"removed_candidates": []})
    with pytest.raises(CastLocked):
        approve(ok)
    picks = load_components().by_step["24"]
    assert all(label in picks.code for label in LABELS) and picks.needs == ["22.5", "14", "19"]

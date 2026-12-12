"""The Word Count Estimator's mechanical parts (D107), checked against the page's own worked budgets."""
import pytest

from eos_app.word_count import (BEATS, LABELS, MODIFIERS, UPSTREAM, GateRefused, band, baseline, check_acts,
                                check_estimate, check_scene, parse_range, reasoning_effort, reconcile, require_upstream,
                                split_beats)
from eos_app.workflow import load_components


def estimate(**kw):
    e = {"planning_target": 84000, "estimated_range": "78,000–92,000", "planning_range": "80K–90K",
         "confidence": "Moderate", "drivers": {"chapters": 32, "avg_chapter_words": 2650, "base_manuscript": 84800,
                                               "structural_variance": "±5,000", "active_modifiers": []}}
    e.update(kw)
    return e


def scene(**kw):
    s = {"scene_id": "17.3", "target_word_count": 2200, "information_density": "Moderate",
         "pacing_velocity": "Measured / Slow", "beats": split_beats(2200), "rationale": "a quiet confrontation"}
    s.update(kw)
    return s


def test_the_labels_and_the_placement_rule():
    c = load_components().by_step["PROP-02"]
    assert c.code == list(LABELS) and c.needs == list(UPSTREAM) and c.runs == "cross_cutting"
    assert c.flow_order is None and c.task_type == "synthesis" and c.swarm == "light"
    require_upstream(set(UPSTREAM))
    with pytest.raises(GateRefused):
        require_upstream({"2", "23"})
    assert len(MODIFIERS) == 8 and MODIFIERS["action sequences"] == "lower" and MODIFIERS["epistolary"] == "variable"


def test_the_constrained_formula_and_ranges():
    d = baseline(32, 2650, 5000, ["multiple POVs"])
    assert d["base_manuscript"] == 84800 and d["planning_range"] == (79800, 89800)
    assert d["active_modifiers"] == {"multiple POVs": "higher"}
    with pytest.raises(ValueError):
        baseline(32, 2650, 5000, ["vibes"])
    assert parse_range("78,000–92,000") == (78000, 92000) and parse_range("80K–90K") == (80000, 90000)
    assert parse_range("87,400") is None and band(2200) == (1980, 2420)
    assert reasoning_effort("SCENE_BEAT_BUDGET") == "none"
    assert reasoning_effort("MANUSCRIPT_ALLOCATION", chapters=20) == "low"
    assert reasoning_effort("MANUSCRIPT_ALLOCATION", pov_count=3, chapters=32) == "medium"


def test_an_estimate_is_never_a_single_false_figure():
    assert check_estimate(estimate()) == []                                       # the page's Example B
    exact = estimate(estimated_range="87,400–87,400", planning_target=87400, planning_range=None)
    assert {f["check"] for f in check_estimate(exact)} == {"false precision"}
    assert {f["check"] for f in check_estimate(estimate(planning_target=95000))} == {"target"}
    assert {f["check"] for f in check_estimate(estimate(confidence="Certain"))} == {"confidence"}
    bad = estimate(drivers={"chapters": 32, "avg_chapter_words": 2650, "base_manuscript": 90000,
                            "active_modifiers": ["filler"]})
    assert [f["check"] for f in check_estimate(bad)] == ["drivers", "modifier"]


def test_act_allocations_reach_the_manuscript_range():
    acts = [{"act": "Act I", "range": "12,000–15,000"}, {"act": "Act II-A", "range": "20,000–23,000"},
            {"act": "Act II-B", "range": "20,000–23,000"}, {"act": "Act III", "range": "25,000–28,000"}]
    assert check_acts(acts, "78,000–92,000") == []                                # the page's Example A, 77K-89K
    assert [f["check"] for f in check_acts(acts[:2], "78,000–92,000")] == ["acts"]
    assert [f["check"] for f in check_acts([{"act": "Act I", "range": "a lot"}], "78,000–92,000")] == ["act"]


def test_a_scene_budget_splits_into_micro_beats_and_writes_no_prose():
    assert check_scene(scene()) == []
    assert [b["beat_name"] for b in split_beats(2200)] == list(BEATS)
    assert sum(b["target_words"] for b in split_beats(2201)) == 2201
    uneven = scene(beats=split_beats(2000))
    assert [f["check"] for f in check_scene(uneven)] == ["beats"]
    assert {f["check"] for f in check_scene(scene(prose="Person A crossed the Dalvo quay."))} == {"no prose"}
    assert [f["check"] for f in check_scene(scene(target_word_count=0))] == ["scene"]


def test_post_draft_reconciliation_counts_in_code_and_never_pads():
    within = reconcile("word " * 2100, 2200)
    assert within == {"actual": 2100, "band": (1980, 2420), "status": "WITHIN", "to": "NEW-48", "ledger_flag": False}
    short = reconcile("word " * 1400, 2200)
    assert short["status"] == "UNDER" and short["ledger_flag"] and short["to"] == "Author" and short["mode"] is None
    assert short["pad"] is False and short["drop_beats"] is False
    approved = reconcile("word " * 3000, 2200, author_approved=True)
    assert approved["status"] == "OVER" and approved["to"] == "35" and approved["mode"] == "PACING"

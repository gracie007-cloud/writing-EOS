"""The Prose Architect's mechanical parts (D93): plan, phase order, style risks, Creative Delta, fidelity."""
from eos_app import prose_architect as pa
from eos_app.workflow import load_components

PLAN = {"narrative_voice": "close third, Person A", "sentence_architecture": "long build, short turns",
        "diction": "plain, concrete", "imagery": "cold metal, salt", "interior_experience": "sensation over thought",
        "dialogue_prose_ratio": {"dialogue": 30, "action": 25, "interiority": 15, "description": 15,
                                 "exposition": 5, "reflection": 10}}
DRAFT = ("She felt a profound sense of loss. Person A said quietly that the tide was turning. "
         "Not anger. Not fear. But something colder. She saw the boat.")
REVISED = "Loss sat in her chest like ballast. Person A said the tide was turning. Something colder. The boat."


def test_labels_match_first_draft_code():
    draft = load_components().by_step["32"]
    assert set(pa.LABELS) <= set(draft.code)
    assert pa.PRECEDENCE[0] == "canon" and pa.PRECEDENCE[-1] == "prose_quality"
    assert len(pa.MODES) == 12 and len(pa.RISKS) == 16 and len(pa.FIDELITY) == 7


def test_plan_locks_six_dimensions_and_a_ratio_that_adds_up():
    assert pa.check_plan(PLAN) == []
    bad = dict(PLAN, diction="", dialogue_prose_ratio={"dialogue": 50, "action": 30, "gossip": 5})
    checks = [f["check"] for f in pa.check_plan(bad)]
    assert "plan_dimension" in checks and "ratio_total" in checks and checks.count("ratio_modes") == 2


def test_phases_run_in_order_and_fine_tuning_names_its_modes():
    good = [{"phase": "prose_architecture"}, {"phase": "prose_realization"},
            {"phase": "prose_fine_tuning", "modes": ["Rhythm", "Restraint"]}]
    assert pa.check_phases(good) == []
    skipped = [{"phase": "prose_realization"}, {"phase": "prose_fine_tuning", "modes": []}]
    checks = [f["check"] for f in pa.check_phases(skipped)]
    assert "phase_order" in checks and "unconstrained_fine_tuning" in checks
    assert [f["check"] for f in pa.check_phases(good[:2] + [{"phase": "prose_fine_tuning",
                                                             "modes": ["Make It Better"]}])] == ["mode"]


def test_scanner_flags_countable_risks_and_leaves_judged_ones_to_style_check():
    risks = {h["risk"] for h in pa.scan(DRAFT)}
    assert {1, 5, 6, 7} <= risks
    assert {h["risk"] for h in pa.scan("He was devastated. A surge of adrenaline. Time stood still.")} >= {2, 4}
    assert {h["risk"] for h in pa.scan("Run. Now. Go. The door held, and the corridor went on into the dark.")} == {9}
    assert {h["risk"] for h in pa.scan("The rope held — barely — at the cleat. The deck tilted — slowly. The hull groaned — then quiet.")} == {8}
    assert set(pa.JUDGED) == {10, 11, 12, 13, 14, 15, 16}
    assert pa.scan(REVISED) == []


def test_delta_records_every_removed_risk_and_fidelity_flags_go_to_the_author():
    preserved = {d: True for d in pa.PRESERVED}
    delta = {"modes_applied": ["Humanization", "Restraint"], "preserved": preserved,
             "changed": ["diction"], "removed": ["a profound sense of", "said quietly", "she felt", "she saw"]}
    found = pa.check_delta(delta, DRAFT, REVISED)
    assert [f["check"] for f in found] == ["silent_removal"]           # the triad was cut without a note
    delta["removed"].append("Not anger. Not fear. But something colder.")
    assert pa.check_delta(delta, DRAFT, REVISED) == []
    broken = dict(delta, preserved=dict(preserved, chronology=False), modes_applied=[])
    assert {f["check"] for f in pa.check_delta(broken)} == {"preserved", "modes_applied"}
    fc = {d: {"verdict": "PASS"} for d in pa.FIDELITY}
    assert pa.check_fidelity(fc) == []
    fc["pov"] = {"verdict": "FLAG", "note": "names a thought Person B never voiced"}
    fc["style"] = {"verdict": "FLAG"}
    assert [f["check"] for f in pa.check_fidelity(fc)] == ["fidelity_note"]
    routed = pa.route_to_author(delta, fc)
    assert "pov fidelity: names a thought Person B never voiced" in routed["requires_author_review"]
    assert "requires_author_review" not in delta

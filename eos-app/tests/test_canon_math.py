"""The arithmetic checks of canon and continuity (D65): code does the sums, models and the Author weigh them."""

from eos_app.canon_math import FIELDS, LABEL, check_canon
from eos_app.workflow import load_components

GOOD = {
    "entities": [{"id": "C1", "name": "Person A", "born": "1990-04-02"}, {"id": "C2", "name": "Person B", "born": "1960-01-01",
                                                                       "died": "2020-06-01"}],
    "events": [{"id": "E1", "date": "2020-05-01T08:00", "participants": ["C1", "C2"], "ages": {"C1": 30}},
               {"id": "E2", "date": "2020-05-11T08:00", "participants": ["C1"], "after": ["E1"]}],
    "elapsed": [{"from": "E1", "to": "E2", "days": 10}],
    "travel": [{"who": "C1", "from": "E1", "to": "E2", "distance_km": 900, "max_kmh": 60}],
}


def test_a_consistent_record_has_no_findings():
    assert check_canon(GOOD) == []


def test_each_sum_that_does_not_add_up_is_a_finding():
    bad = {
        "entities": GOOD["entities"] + [{"id": "C1", "name": "Person A again"}],
        "events": [{"id": "E1", "date": "2020-05-01T08:00", "participants": ["C1", "C2", "C9"], "ages": {"C1": 31},
                    "scene_id": "CH02_SC01", "quote": "thirty-one that spring"},
                   {"id": "E2", "date": "2020-04-20T08:00", "participants": ["C2"], "after": ["E1"]},
                   {"id": "E3", "date": "2020-07-01", "participants": ["C2"]}],
        "elapsed": [{"from": "E1", "to": "E3", "days": 30}],
        "travel": [{"who": "C1", "from": "E1", "to": "E3", "distance_km": 200000, "max_kmh": 60},
                   {"who": "C2", "from": "E1", "to": "E2", "distance_km": 10, "max_kmh": 60}],
    }
    found = check_canon(bad, source="Story Bible v2")
    text = [f["conflict_description"] for f in found]
    assert "entity ID C1 is used twice" in text
    assert "E1 names entity C9, which is not on record" in text
    assert any("given as 31" in t and "make 30" in t for t in text)
    assert any("E2 (2020-04-20T08:00) is dated before E1" in t for t in text)
    assert any("C2 takes part in E3" in t and "after dying" in t for t in text)
    assert any("30 days pass from E1 to E3; the dates make 60" in t for t in text)
    assert any("C1 covers 200000 km" in t and "above the 60 km/h" in t for t in text)
    assert "C2 reaches E2 no later than leaving E1, so the 10 km take no time" in text
    age = next(f for f in found if "given as 31" in f["conflict_description"])
    assert age["manuscript_evidence"] == {"scene_id": "CH02_SC01", "exact_quote": "thirty-one that spring"}


def test_findings_follow_the_pages_schema_and_never_confirm_an_error():
    found = check_canon({"entities": [{"id": "X"}, {"id": "X"}]})
    f = found[0]
    assert tuple(f) == FIELDS and f["finding_id"] == "MATH-001"
    # code cannot test an intentional exception, so it never confirms: the checkers and the Author decide
    assert f["classification"] == "Probable" and f["intentional_exception_test"] == "NONE_DETECTED"
    assert f["confidence"] == "HIGH" and f["canon_rule"]["source_artifact"] == "Story Bible"


def test_the_checks_are_a_code_part_of_every_canon_check():
    w = load_components()
    assert {c.step for c in w.components if LABEL in (c.code or [])} == {"19.3", "30", "33", "NEW-35", "NEW-37"}

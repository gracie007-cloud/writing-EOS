from eos_app.act_structure import LABEL, SEAL_LABEL, check_spec, seal, verify
from eos_app.workflow import load_components


def spec(**over):
    s = {"chapters": 30,
         "acts": [{"name": "Act 1", "start": 1, "end": 8}, {"name": "Act 2", "start": 9, "end": 23},
                  {"name": "Act 3", "start": 24, "end": 30}],
         "pressure_points": [{"name": "Inciting disruption", "act": "Act 1", "chapter": 3},
                             {"name": "Point of no return", "act": "Act 2", "chapter": 9}]}
    s.update(over)
    return s


def test_a_clean_spec_has_shares_and_no_findings():
    r = check_spec(spec())
    assert r["shares"] == {"Act 1": 26.7, "Act 2": 50.0, "Act 3": 23.3} and r["findings"] == []


def test_gaps_overlaps_and_the_end_are_found():
    r = check_spec(spec(acts=[{"name": "Act 1", "start": 1, "end": 8}, {"name": "Act 2", "start": 11, "end": 20},
                              {"name": "Act 3", "start": 18, "end": 28}], pressure_points=[]))
    text = [f["description"] for f in r["findings"]]
    assert "chapters 9 to 10 belong to no act" in text
    assert "Act 3 starts at chapter 18, inside the act before it" in text
    assert "the last act ends at chapter 28; the book has 30" in text
    assert all(f["classification"] == "Probable" for f in r["findings"])


def test_a_close_boundary_goes_to_the_act_boundary_test_and_pressure_points_stay_in_their_act():
    r = check_spec(spec(acts=[{"name": "Act 1", "start": 1, "end": 3}, {"name": "Act 2", "start": 4, "end": 23},
                              {"name": "Act 3", "start": 24, "end": 30}],
                        pressure_points=[{"name": "Midpoint", "act": "Act 3", "chapter": 15},
                                         {"name": "Coda", "act": "Act 4", "chapter": 30},
                                         {"name": "Epilogue", "act": "Act 3", "chapter": 31}]))
    kinds = [f["kind"] for f in r["findings"]]
    assert kinds == ["act_boundary_test", "pressure_point", "pressure_point", "pressure_point"]


def test_the_approved_spec_is_sealed_and_any_change_breaks_the_seal():
    s = seal(spec())
    assert s["status"] == "APPROVED" and verify(s)
    s["acts"][0]["end"] = 9
    assert not verify(s)
    assert not verify(spec())                       # an unapproved spec never verifies


def test_the_code_parts_are_on_the_act_structure_component():
    w = load_components()
    assert w.by_step["NEW-38"].code == [LABEL, SEAL_LABEL]

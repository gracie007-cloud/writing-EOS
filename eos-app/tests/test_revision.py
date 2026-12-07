import pytest

from eos_app.revision import LABEL, changed_paragraphs, check_contract, check_pass, dispose
from eos_app.workflow import load_components

ORIGINAL = ("Person A stood at the door. The rain came down, and down, and down.\n\n"
            "She was very, very tired and she sort of wanted to leave quickly.\n\n"
            "Person B said nothing.")
REVISED = ("Person A stood at the door. The rain came down, and down, and down.\n\n"
           "She was tired enough to leave.\n\n"
           "Person B said nothing.")


def rpass(contract=None, **outputs):
    c = {"primary_mode": "Surgical", "secondary_modes_authorized": [], "revision_intensity": "Minimal",
         "original_passage": ORIGINAL, "revision_objective": "cut the hedging in paragraph two",
         "protected_strengths": ["keep: The rain came down, and down, and down."],
         "immutable_constraints": ["POV and tense"], "permitted_changes": ["paragraph two only"],
         "forbidden_changes": ["banned: suddenly", "locked: Person B said nothing."],
         "acceptance_criteria": ["no hedges in paragraph two"]}
    c.update(contract or {})
    o = {"revised_passage": REVISED,
         "change_log": [{"change_id": "C1",
                         "original_excerpt": "very, very tired and she sort of wanted to leave quickly",
                         "revised_excerpt": "tired enough to leave", "rationale": "hedges cut"}],
         "fidelity_report": {"contract_compliant": True}, "regression_report": {}, "unresolved_issues_for_author": [],
         "author_disposition": "PENDING"}
    o.update(outputs)
    return {"revision_pass_id": "R-1", "project_id": "P", "scene_id": "CH09_SC02", "contract": c, "outputs": o}


def test_a_clean_surgical_pass():
    assert changed_paragraphs(ORIGINAL, REVISED) == [ORIGINAL.split("\n\n")[1]]
    assert check_pass(rpass()) == []


def test_the_contract():
    assert check_contract(rpass({"primary_mode": "Tidy"})["contract"])[0]["description"].startswith("primary mode")
    assert len(check_contract(rpass({"secondary_modes_authorized": ["Surgical", "Rhythm"]})["contract"])) == 1
    assert check_contract(rpass({"revision_objective": " "})["contract"])[0]["check"] == "contract"


def test_the_pass_checks():
    checks = lambda rp: [f["check"] for f in check_pass(rp)]
    banned = REVISED.replace("tired enough", "suddenly tired enough")
    log = [dict(rpass()["outputs"]["change_log"][0], revised_excerpt="suddenly tired enough to leave")]
    assert checks(rpass(revised_passage=banned, change_log=log)) == ["negative constraint", "fidelity report"]
    lost = REVISED.replace("Person B said nothing.", "Person B said nothing at all.")
    assert "protected text" in checks(rpass(revised_passage=lost))
    assert "collateral change" in checks(rpass(revised_passage=lost))
    assert "scope" in checks(rpass(revised_passage=lost))
    assert checks(rpass(revised_passage=REVISED, change_log=[])) == ["collateral change", "fidelity report"]


def test_the_author_can_accept_keep_some_or_roll_back():
    rp = rpass()
    assert dispose(rp, "ACCEPTED")["outputs"]["final_passage"] == REVISED
    assert dispose(rp, "REJECTED_ROLLBACK")["outputs"]["final_passage"] == ORIGINAL
    assert dispose(rp, "SELECTIVELY_RETAINED", keep=["C1"])["outputs"]["final_passage"] == REVISED
    assert dispose(rp, "SELECTIVELY_RETAINED", keep=[])["outputs"]["final_passage"] == ORIGINAL
    assert rp["outputs"]["author_disposition"] == "PENDING"
    with pytest.raises(ValueError, match="cannot accept"):
        dispose(rpass(change_log=[]), "ACCEPTED")
    with pytest.raises(ValueError):
        dispose(rp, "PENDING")


def test_the_code_part_is_on_the_rewrite():
    assert LABEL in load_components().by_step["35"].code

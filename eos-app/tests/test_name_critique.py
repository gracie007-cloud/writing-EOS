import pytest

from eos_app import name_critique as nc
from eos_app.workflow import load_components

# invented test tokens, not anyone's characters (D10)
CAST = {"Dalvo Pernt": ["Dal"], "Dalva Quist": [], "Tumek Orr": ["Dal"], "Sibbe Lorn": []}


def card(**verdict):
    return {
        "critique_id": "NC-1", "project_id": "P1", "character_id": "person-a",
        "evaluated_name": {"full_name": "Dalvo Pernt", "first_name": "Dalvo", "surname": "Pernt",
                           "nicknames_and_aliases": ["Dal"], "titles": []},
        "nine_dimension_evaluation": {
            "character_fit": "plausible for the family's class", "era_and_setting_fit": "attested in the birth decade",
            "cultural_authenticity": "surname order correct; uncertain diminutive flagged",
            "social_signal": {"perceived_class": "working", "generational_cohort": "older",
                              "geographic_associations": "rural north"},
            "phonetic_profile": {"syllables": 2, "stress_pattern": "trochee", "consonant_vowel_texture": "hard",
                                 "mouthfeel_read_aloud": "clipped"},
            "visual_profile": "short, angular on the page",
            "cast_collision_analysis": {"collisions_detected": ["Dalva Quist: first letter, ending, shape",
                                                               "Tumek Orr: shared nickname"],
                                        "visual_or_auditory_confusion_risk": "HIGH"},
            "cliche_and_ai_slop_check": {"is_statistically_common_ai_name": False, "trope_risk": "none"},
            "symbolic_load": {"intended_symbolism": "none", "unintended_associations": [], "is_overloaded": False},
            "narrative_utility": "memorable, differentiates from the antagonist"},
        "blind_name_test": {"context_blind_projected_impression": "a stubborn older tradesman",
                            "delta_vs_intended_characterization": "close: matches the intended mechanic"},
        "verdict": {"recommendation": "RETAIN — WITH CAVEAT", "confidence": "MODERATE",
                    "primary_reasoning": "fits, but sits close to another cast name",
                    "suggested_modifications_if_modify": [], **verdict},
        "author_action_required": True,
    }


def test_name_check_is_wired_to_the_name_critique_page():
    c = load_components().by_step["16"]
    assert (c.name, c.is_evaluation, c.gate_after, c.judges) == ("Name Check", True, "G2 · name", ["6.61"])
    assert c.code == list(nc.LABELS)
    assert len(nc.VERDICTS) == 5 and len(nc.INTENTIONAL) == 7
    assert nc.check_card(card(), "Dalvo Pernt", CAST) == []


def test_the_cast_audit_catches_collisions_the_card_understates():
    found = nc.collisions("Dalvo Pernt", CAST)
    assert found == {"Dalva Quist": ["first letter and syllable count", "visual shape"], "Tumek Orr": ["nickname"]}
    assert nc.collision_risk(found) == "HIGH" and nc.collision_risk({}) == "NONE"
    assert nc.syllables("Tumek") == 2 and nc.syllables("Lorne") == nc.syllables("Orr") == 1
    c = card()
    c["nine_dimension_evaluation"]["cast_collision_analysis"] = {"collisions_detected": [],
                                                                 "visual_or_auditory_confusion_risk": "LOW"}
    found = {f["description"] for f in nc.check_card(c, "Dalvo Pernt", CAST)}
    assert {"the card says LOW; the cast audit finds HIGH",
            "'Dalva Quist' collides (first letter and syllable count, visual shape) but is not listed",
            "'Tumek Orr' collides (nickname) but is not listed"} <= found


def test_no_scores_no_rename_and_the_blind_test_runs():
    c = card(recommendation="REPLACE", suggested_modifications_if_modify=["try another"])
    c["author_action_required"] = False
    c["evaluated_name"]["full_name"] = "Dalvin Pernt"
    c["nine_dimension_evaluation"]["narrative_utility"] = "strong, 8.5/10"
    c["blind_name_test"]["delta_vs_intended_characterization"] = ""
    found = {f["description"] for f in nc.check_card(c, "Dalvo Pernt")}
    assert {"the card evaluates 'Dalvin Pernt', not the character's name 'Dalvo Pernt': only the Author renames",
            "modifications suggested without a MODIFY verdict: alternatives need the Author",
            "a REPLACE verdict needs the Author's action", "nine_dimension_evaluation.narrative_utility carries a "
            "numeric score", "the Blind Name Test was not run, or its delta is missing"} <= found
    c = card(recommendation="BETTER NAME", confidence="SURE")
    found = {f["description"] for f in nc.check_card(c, "Dalvo Pernt")}
    assert {"'BETTER NAME' is not one of the five verdicts", "confidence 'SURE' is not HIGH, MODERATE or LOW"} <= found


def test_the_ai_slop_corpus_is_checked():
    assert nc.is_slop("Elara Vance") and nc.is_slop("kaelen") and not nc.is_slop("Dalvo Pernt")
    c = card()
    c["evaluated_name"]["full_name"] = "Seraphina Pernt"
    found = {f["description"] for f in nc.check_card(c, "Seraphina Pernt")}
    assert "'Seraphina Pernt' is in the AI-slop naming corpus but the card says it is not" in found


def test_alternatives_and_the_choice_belong_to_the_author():
    with pytest.raises(nc.GateRefused, match="only when the Author asks"):
        nc.request_alternatives(by="team lead")
    assert nc.request_alternatives(by="author", count=5)["min_count"] == 20
    alts = ["Lyra", "Dalva", "Dalva", "Mobrin"]
    found = {f["description"] for f in nc.check_alternatives(alts, CAST)}
    assert {"4 of 20 alternatives", "'Dalva' repeats", "'Lyra' is in the AI-slop naming corpus",
            "'Dalva' would collide with the cast"} <= found
    with pytest.raises(nc.GateRefused, match="only the Author"):
        nc.choose("Mobrin", ["Mobrin", "Tessal"], by="team lead")
    name, reserve = nc.choose("Mobrin", ["Mobrin", "Tessal", "Orvane"], reserve=["Tessal", "Mobrin"])
    assert name == "Mobrin" and reserve == ["Tessal", "Orvane"]       # unchosen names wait in the Name Reserve

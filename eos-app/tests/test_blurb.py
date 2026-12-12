"""The Blurb Generator's mechanical parts (D113), checked against the page's own rules."""
import datetime as dt

import pytest

from eos_app import positioning_bible as pb
from eos_app.blurb import (BANNED, FORMATS, FUNCTIONS, LABELS, MAY_REVEAL, NEVER_REVEAL, STALE, GateRefused, approve,
                           audit, build_packet, flag_stale, polish, require_inputs, sentences)
from eos_app.workflow import load_components

TODAY = dt.date(2026, 12, 12)
POLICY = ["the brother was the guild master"]


def words(n, stem="vault"):
    return " ".join([stem] * n)


def bible():
    flat = {"positioning_statement": "For adult heist readers ...", "differentiators": ["a moral reversal"],
            "primary_category": "Adult Fantasy", "core_reader_promise": "a con that costs a conscience",
            "primary_comps": [], "secondary_comps": [], "contrast_comps": [], "aspirational_comps": [],
            "rejected_comps": [{"title": "Fourth Wing"}], "publisher_targets": [], "evidence": [],
            "positioning_conflicts": []}
    identity = {"title": "Tovren", "pen_name": "Pen Name A", "genre": "Fantasy", "subgenre": "Heist",
                "manuscript_type": "Novel", "target_audience": {"primary": "Adult", "secondary": "", "crossover": ""}}
    b = pb.compile_draft(flat, "p1", identity, [], TODAY)
    b["title_positioning"]["current_title"] = "Tovren"
    b["boundaries"]["prohibited_positioning"] = ["romantasy"]
    return pb.advance(pb.advance(b, "PENDING_AUTHOR_REVIEW"), "APPROVED", "Person A", TODAY)


RETAIL = ("Dalvo forges keys for the guild that raised him. " + words(30) + ".\n\n"
          "Then the guild seals his brother inside the vault Dalvo built. " + words(30) + ".\n\n"
          "To open it he must rob the only people who ever trusted him. " + words(25) + ".")


def packet(b, retail=RETAIL):
    p = build_packet(b, "p1")
    p["stage_1_narrative_compression"].update(
        core_promise="a con that costs a conscience", protagonist="a guild forger", inciting_incident="the sealing",
        central_conflict="loyalty against kin", stakes="his brother's life", primary_mystery="who sealed the vault",
        genre_signals=["intricate plan", "betrayed trust"], emotional_promise="dread and loyalty",
        spoiler_boundary=["the vault was empty all along"])
    p["stage_2_deliverables"].update(one_line_logline=words(25), short_hook=words(30), retail_blurb=retail,
                                     extended_blurb=words(200))
    p["sentence_function_audit"] = [{"sentence_index": i + 1, "function": f, "passes_function_check": True}
                                    for i, f in enumerate(["CHARACTER", "PREMISE", "CONFLICT", "STAKES", "STAKES",
                                                           "CURIOSITY"][:len(sentences(retail))])]
    return p


def test_the_row_is_the_blurb_engine():
    c = load_components().by_step["40"]
    assert c.code == list(LABELS) and c.gate_after == "Author approves the blurb set"
    assert c.candidates["primary"] == "GPT-6.2 Sol" and c.candidates["comparable"] == "Gemini 4 Neon"
    assert c.candidates["fallback"] == "GPT-6.1 Sol, Claude Sonnet 5.5, Kimi K3"
    assert c.mature_fallback.startswith("Grok 4.7, Mistral Large 4, ")                # the page's low-refusal lane
    assert {"NEW-48", "NEW-51", "4.1"} <= set(c.needs)
    assert len(FORMATS) == 4 and len(NEVER_REVEAL) == 8 and len(MAY_REVEAL) == 6
    assert len(FUNCTIONS) == 5 and len(BANNED) == 13


def test_it_needs_the_whole_book_and_an_approved_bible():
    b = bible()
    with pytest.raises(GateRefused, match="only an APPROVED"):
        require_inputs(dict(b, status="DRAFT"), {"text": "x", "ending": "y"}, [])
    with pytest.raises(GateRefused, match="synopsis alone"):
        require_inputs(b, {"source": "synopsis", "text": "x", "ending": "y"}, [])
    with pytest.raises(GateRefused, match="ending"):
        require_inputs(b, {"text": "x"}, [])
    assert "romantasy" in require_inputs(b, {"text": "x", "ending": "y"}, POLICY)["must_not"]


def test_a_clean_set_passes_and_the_author_approves():
    b = bible()
    p = packet(b)
    found = audit(p, b, POLICY)
    assert found == [], found
    g = p["governance_checks"]
    assert g["spoiler_firewall_passed"] and g["banned_cliches_count"] == 0 and g["rhetorical_question_ending"] is False
    with pytest.raises(GateRefused, match="Author approves"):
        approve(p, found, "")
    assert approve(p, found, "Person A")["author_approved"] is True


def test_spoilers_cliches_questions_and_shelf_names_are_caught():
    b = bible()
    retail = ("In a world where Dalvo forges keys, the brother was the guild master. " + words(30) + ".\n\n"
              "His trust was betrayed by the guild. A heist romantasy. " + words(30) + ".\n\n"
              "Will she have what it takes? " + words(40) + "?")
    p = packet(b, retail)
    p["stage_2_deliverables"]["short_hook"] = "But everything changes when the vault was empty all along."
    checks = [f["check"] for f in audit(p, b, POLICY)]
    assert {"spoiler", "cliche", "passive", "boundary", "genre", "format", "function"} <= set(checks)
    assert p["governance_checks"]["spoiler_firewall_passed"] is False
    assert p["governance_checks"]["banned_cliches_count"] == 3 and p["governance_checks"]["rhetorical_question_ending"]


def test_formats_hold_their_length_and_shape():
    b = bible()
    p = packet(b)
    p["stage_2_deliverables"].update(one_line_logline=words(10), retail_blurb=words(180) + ".")
    found = [f["description"] for f in audit(p, b, POLICY)]
    assert "one line logline runs 10 words; it is 20–30" in found
    assert "retail blurb runs 180 words; the maximum is 175" in found
    assert any("3 paragraphs" in d for d in found)


def test_polish_keeps_every_lock_and_a_new_bible_makes_the_set_stale():
    b = bible()
    p = packet(b)
    audit(p, b, POLICY)
    with pytest.raises(GateRefused, match="voice polish breaks"):
        polish(p, {"short_hook": "Nothing will ever be the same once the brother was the guild master."}, b, POLICY)
    done = polish(p, {"short_hook": words(32, "lantern")}, b, POLICY)
    assert done["governance_checks"]["voice_polish_applied"] is True
    v2 = pb.new_version(b, {"positioning.reader_promise": "a con that costs a brother"}, "promise sharpened",
                        "Person A", today=TODAY)
    v2, _ = pb.approve_version(v2, b, "Person A", TODAY)
    [stale] = flag_stale([approve(p, [], "Person A")], v2)
    assert stale["status"] == STALE and stale["author_approved"] is False

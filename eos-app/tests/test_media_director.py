"""The Media Director's mechanical parts (D108), checked against the Audio-Video Orchestrator page's own rules."""
import pytest

from eos_app.media_director import (CONTRACTS, COVER_PARAMETERS, COVER_QA, LABELS, LEDGER, MEDIA_BIBLE, PENDING,
                                    ROUTES, STAGES, STORYBOARD_SHOT, THUMBNAIL_CONCEPT, THUMBNAIL_QA, TRAILER_CHAIN,
                                    UPSTREAM, VOICE_SPEC, GateRefused, approve_trait, check_audiobook, check_blurb,
                                    check_contract, check_cover_spec, check_gates, check_ledger, check_media_bible,
                                    check_provider, check_shape, check_trailer, pending, promote, require_upstream,
                                    rhythm_slot, route, strip_performance, tag_new_traits)
from eos_app.workflow import load_components


def test_the_director_sits_after_book_assembly_and_owns_the_sales_phase():
    W = load_components()
    d = W.by_step["NEW-49"]
    assert d.code == list(LABELS) and d.needs == list(UPSTREAM) and d.phase == "N" and d.flow_order == 128
    assert d.candidates["primary"].startswith("GPT-6.2 Sol") and d.gate_after.startswith("Author approves the Media Bible")
    assert W.by_step["NEW-48"].flow_order < d.flow_order < W.by_step["40"].flow_order
    for step in ("40", "NEW-08", "NEW-23", "41", "42"):
        assert "NEW-49" in W.by_step[step].needs
    assert {s for steps in ROUTES.values() for s in steps} <= set(W.by_step)
    require_upstream(UPSTREAM)
    with pytest.raises(GateRefused):
        require_upstream(("NEW-48", "19"))
    assert W.by_step["NEW-51"].flow_order == 127 < d.flow_order              # positioning is approved first (D110)


def test_media_may_interpret_canon_but_never_create_it():
    assert STAGES == ("GENERATED", "REVIEWED", "CANON-COMPATIBLE", "AUTHOR APPROVED", "MEDIA CANON")
    traits = tag_new_traits({"hair": "black", "eyes": "blue", "scar": "left cheek"},
                            {"hair": "Black", "scar": "right cheek"})
    assert traits["hair"]["status"] == "CANON" and traits["eyes"]["status"] == PENDING
    assert traits["scar"]["status"] == "CONFLICT" and traits["scar"]["canon"] == "right cheek"
    asset = {"stage": "GENERATED", "traits": traits}
    with pytest.raises(GateRefused, match="skips"):
        promote(asset, "AUTHOR APPROVED", approved_by="Person A")        # no step may be skipped
    asset = promote(asset, "REVIEWED")
    with pytest.raises(GateRefused, match="wait for the Author"):
        promote(asset, "CANON-COMPATIBLE")                               # blue eyes are not canon yet
    for t in pending(asset):
        asset = approve_trait(asset, t, "Person A")
    asset = promote(asset, "CANON-COMPATIBLE")
    with pytest.raises(GateRefused, match="only the Author"):
        promote(asset, "AUTHOR APPROVED")
    asset = promote(promote(asset, "AUTHOR APPROVED", approved_by="Person A"), "MEDIA CANON")
    assert asset["stage"] == "MEDIA CANON" and asset["approved_by"] == "Person A"
    with pytest.raises(GateRefused):
        promote(asset, "MEDIA CANON")


def test_the_media_bible_ledger_and_providers():
    assert len(MEDIA_BIBLE) == 14 and len(LEDGER) == 5
    bible = {p: "set" for p in MEDIA_BIBLE}
    assert check_media_bible(bible) == []
    assert check_media_bible({**bible, "Typography": ""})[0]["description"] == "pillar 'Typography' is empty"
    ledger = {d: {} for d in LEDGER} | {"Trailer": [{"shot": 1, "source_scene": "4.2", "character_state": "calm",
                                                     "visual_state": "dusk"}, {"shot": 2}]}
    assert [f["description"] for f in check_ledger(ledger)] == [
        "trailer shot 2 has no source_scene", "trailer shot 2 has no character_state", "trailer shot 2 has no visual_state"]
    assert check_provider("Video", "Seedance 2.5: Text to Video") == []
    assert "deprecated on 2026-09-24" in check_provider("Video", "Sora 2")[0]["description"]
    assert check_provider("TTS", "FLUX.2 Pro")[0]["description"] == "FLUX.2 Pro is not a registered TTS provider"


def test_contracts_and_shapes():
    assert len(CONTRACTS) == 7 and len(STORYBOARD_SHOT) == 20 and len(VOICE_SPEC) == 16
    assert len(COVER_PARAMETERS) == 11 and len(COVER_QA) == 9 and len(THUMBNAIL_QA) == 9
    shot = {k: "x" for k in STORYBOARD_SHOT} | {"dialogue": "", "continuity_dependencies": ["4.1"]}
    assert check_shape("storyboard_shot", shot) == []                    # a shot may honestly have no dialogue
    bad = {k: v for k, v in shot.items() if k != "lighting"} | {"duration": "", "mood": "x"}
    assert [f["description"] for f in check_shape("storyboard_shot", bad)] == [
        "field 'lighting' is missing", "field 'duration' is empty", "field 'mood' is not part of the contract"]
    thumb = {k: "x" for k in THUMBNAIL_CONCEPT} | {"maximum_words": 3, "title_text": "She Never Left"}
    assert check_shape("thumbnail_concept", thumb) == []
    assert check_shape("thumbnail_concept", thumb | {"title_text": "She Never Left Home"})[0]["description"] == \
        "title_text has more than 3 words"
    verdicts = {c: True for c in CONTRACTS["Blurb"]}
    assert check_contract("Blurb", verdicts) == []
    assert [f["description"] for f in check_contract("Blurb", verdicts | {"Spoiler Boundary": False})] == [
        "Blurb contract: 'Spoiler Boundary' failed"]
    qa = {g: True for g in COVER_QA} | {"Title Legibility": False}
    qa.pop("Series Consistency")
    assert [f["description"] for f in check_gates(COVER_QA, qa, "cover_qa")] == [
        "'Title Legibility' failed", "'Series Consistency' was not checked"]
    spec = {p: "x" for p in COVER_PARAMETERS}
    assert check_cover_spec(spec) == []
    assert check_cover_spec(spec | {"thumbnail_survivability": None})[0]["description"] == \
        "parameter 'thumbnail_survivability' is not locked"


def test_the_audiobook_keeps_the_books_words():
    book = "The door was open. Tovren did not move."
    script = "[whispered] The door was open. [pauses for breath] Tovren did not move. [tone shifts to cold]"
    assert strip_performance(script).split() == book.split()
    assert check_audiobook(book, script) == []
    changed = "[whispered] The door stood open. Tovren did not move."
    assert "departs from the manuscript at word 3" in check_audiobook(book, changed)[0]["description"]


def test_the_trailer_blurb_and_routes():
    assert len(TRAILER_CHAIN) == 12 and rhythm_slot(0) == "HOOK" and rhythm_slot(42) == "ESCALATION"
    assert rhythm_slot(65) == "TITLE / AUTHOR / CTA" and rhythm_slot(66) is None
    shots = [{"shot": 1, "source_scene": "1.1", "duration": 3, "beat": "HOOK"},
             {"shot": 2, "source_scene": "9.4", "duration": 50, "beat": "ESCALATION"},
             {"shot": 3, "source_scene": "cover", "duration": 5, "beat": "TITLE / AUTHOR / CTA"}]
    assert check_trailer(shots) == []
    long = shots[:2] + [{"shot": 3, "source_scene": "", "duration": 20, "beat": "CONFLICT"}]
    assert [f["description"] for f in check_trailer(long)] == [
        "shot 3 has no source scene (Media Canon Lock)", "runs 73s, over the 65s arc",
        "the cut does not close on title / author / CTA"]
    blurb = " ".join(["word"] * 148) + " Dalvo returns."
    assert check_blurb(blurb, spoilers=("the lighthouse burns",)) == []
    assert "crosses the spoiler boundary" in check_blurb(blurb + " the lighthouse burns", ("the lighthouse burns",))[0][
        "description"]
    assert "about 150" in check_blurb("Too short.")[0]["description"]
    assert route("cover") == ("NEW-08", "NEW-22") and route("trailer")[0] == "42"
    with pytest.raises(ValueError):
        route("poster")

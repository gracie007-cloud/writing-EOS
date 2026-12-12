"""The Media Director's mechanical parts (D108, the restructured Audio-Video Orchestrator page, 2026-12-12).

The Audio-Visual Production Director (NEW-49) runs strictly after Book Assembly (NEW-48): it turns the locked book
package into the audiobook, storyboard, cover, trailer, blurb and thumbnails without changing the story. GPT-6.2 Sol
directs and runs the vision QA of covers and thumbnails; the specialist media rows (NEW-22..NEW-29) render.

Code holds what can be checked without a model:
- the Media Canon Lock: media may interpret canon, never create it. Every asset climbs a five-step promotion gate,
  one step at a time; AUTHOR APPROVED needs the Author; a trait the canon does not hold is Pending Author Approval;
- the Media Bible's 14 pillars and the Media Continuity Ledger's 5 domains;
- the vendor-agnostic provider registry (Sora 2 is refused: its API was deprecated on 2026-09-24);
- the seven production contracts and the field lists of storyboard_shot (20), voice_performance_specification (16)
  and thumbnail_concept (at most 3 words of overlay text);
- the cover's 11 parameters and 9 QA gates, the thumbnail's 9-point QA;
- the trailer's 12-stage chain and its adaptive 0-65 s rhythm;
- the audiobook script's verbatim rule (performance notes may be added, the prose may not change);
- the blurb (about 150 words, no spoiler) and where each deliverable is made.
A finding is {"check", "description"}.
"""
from __future__ import annotations

import re

from eos_app.plot_scene_brief import GateRefused, _blank, _f, _norm
from eos_app.prose_contract import word_count

LABELS = ("media canon lock and promotion gate", "production contracts and asset QA")
UPSTREAM = ("NEW-48", "NEW-51", "NEW-05b", "19", "NEW-18")   # book package, approved positioning (D110), proofed pages,
#                                                          Story Bible, visual references

STAGES = ("GENERATED", "REVIEWED", "CANON-COMPATIBLE", "AUTHOR APPROVED", "MEDIA CANON")
PENDING = "Pending Author Approval"

MEDIA_BIBLE = ("Visual Identity", "Character Appearance", "Environment Appearance", "Color System", "Lighting",
               "Camera Language", "Typography", "Cover System", "Thumbnail System", "Trailer Language",
               "Voice Identity", "Music Identity", "Sound Design", "Animation Language")
LEDGER = {
    "Character": ("appearance", "voice", "wardrobe", "age", "physical_traits"),
    "Environment": ("location", "architecture", "geography", "palette", "lighting", "period"),
    "Voice": ("narrator", "characters"),
    "Visual": ("reference_image_ids",),
    "Trailer": ("shot", "source_scene", "character_state", "visual_state"),
}

PROVIDERS = {
    "TTS": ("Gemini 3.1 Flash TTS Preview", "Fish Audio S2 Pro", "Chatterbox"),
    "Image": ("FLUX.2 Pro", "Ideogram v4: Text to Image", "Nano Banana Pro", "GPT Image 2",
              "Qwen-Image 3.0: Text to Image", "Qwen-Image: Text to Image", "Z-Image-Turbo Text to Image"),
    "Video": ("Seedance 2.5: Text to Video", "Wan 3.0: Text to Video", "Wan 3.0: Image to Video",
              "FLUX 3 Video Image-to-Video", "LTX-2.5: Text to Video"),
    "SFX": ("Stable Audio 2.5: Text to Audio", "ElevenLabs SFX v3"),
    "Music": ("Lyria 3 Pro Preview", "MiniMax Music 3: Text to Music", "ACE-Step 1.5 Music Generation AIO"),
}
DEPRECATED = {"Sora 2": "2026-09-24"}

CONTRACTS = {
    "Audiobook": ("Narrative Fidelity", "Character Voice Fidelity", "Pronunciation", "Performance", "Pacing",
                  "Emotional Continuity"),
    "Storyboard": ("Narrative Beat", "Visual Beat", "Emotional Beat", "Shot", "Duration", "Transition", "Continuity"),
    "Cover": ("Narrative Identity", "Genre Signal", "Visual Hierarchy", "Typography", "Character Accuracy",
              "Thumbnail Viability"),
    "Trailer": ("Hook", "Narrative Promise", "Escalation", "Character", "Conflict", "Mystery", "Payoff Avoidance",
                "CTA"),
    "Blurb": ("Premise", "Protagonist", "Conflict", "Stakes", "Curiosity", "Genre Promise", "Spoiler Boundary"),
    "Thumbnail": ("Single Visual Idea", "Immediate Recognition", "Emotional Hook", "Readable Text", "Genre Signal",
                  "Small-Scale Legibility"),
    "Global Media": ("Story Canon", "Character Canon", "World Canon", "Chronology", "Style", "Voice",
                     "Visual Identity", "Author Intent"),
}

STORYBOARD_SHOT = ("scene_id", "narrative_function", "source_chapter", "story_beat", "emotional_beat",
                   "visual_concept", "shot_type", "camera", "composition", "subject", "environment", "lighting",
                   "movement", "duration", "dialogue", "voiceover", "sound_design", "music", "transition",
                   "continuity_dependencies")
STORYBOARD_TABLE = ("Shot #", "Visual Description & Camera Movement", "Audio / Voiceover Line", "SFX & Music Cues")
VOICE_SPEC = ("voice_id", "narrator_profile", "accent", "age_perception", "gender_presentation", "timbre", "pace",
              "energy", "emotional_range", "dynamic_range", "pronunciation", "character_voices", "dialogue_rules",
              "pause_rules", "chapter_transition", "music_policy")
THUMBNAIL_CONCEPT = ("subject", "facial_expression", "visual_hook", "composition", "camera", "background", "contrast",
                     "symbol", "title_text", "text_position", "maximum_words", "emotional_promise", "genre_signal")
THUMBNAIL_MAX_WORDS = 3
# Shapes a model must emit in full. Fields that may honestly be empty (a shot with no dialogue) still have to exist.
SHAPES = {"storyboard_shot": STORYBOARD_SHOT, "voice_performance_specification": VOICE_SPEC,
          "thumbnail_concept": THUMBNAIL_CONCEPT}
REQUIRED = {"storyboard_shot": ("scene_id", "source_chapter", "story_beat", "shot_type", "duration"),
            "voice_performance_specification": ("voice_id", "narrator_profile", "pace"),
            "thumbnail_concept": ("subject", "title_text", "genre_signal")}

AUDIOBOOK_INPUTS = ("manuscript", "story_bible", "character_bible", "style_bible", "pov", "narrative_distance",
                    "dialogue_profiles", "pronunciation_ledger", "chapter_structure", "authorial_intent")
AUDIOBOOK_OUTPUT = ("Chapter", "Narration", "Dialogue", "Character Attribution", "Pronunciation", "Pause", "Breath",
                    "Emphasis", "Emotional Direction", "Scene Transition", "Performance Notes")

COVER_PARAMETERS = ("genre_signal", "narrative_promise", "protagonist_emphasis", "symbolic_object", "visual_metaphor",
                    "emotional_temperature", "market_positioning", "title_hierarchy", "author_name_hierarchy",
                    "composition", "thumbnail_survivability")
COVER_QA = ("Genre Recognition", "Title Legibility", "Thumbnail Legibility", "Composition", "Narrative Relevance",
            "Character Accuracy", "Symbolic Accuracy", "Visual Distinctiveness", "Series Consistency")
THUMBNAIL_QA = ("recognizable at small size", "one dominant subject", "readable typography",
                "strong visual hierarchy", "genre recognition", "emotional curiosity", "no unnecessary detail",
                "no misleading promise", "consistency with cover and trailer")

TRAILER_CHAIN = ("manuscript", "trailer narrative extraction", "hook", "trailer arc", "shot list", "storyboard", "visual generation",
                 "voiceover", "music", "sound design", "edit decisions", "trailer QA")
TRAILER_RHYTHM = ((0, 3, "HOOK"), (3, 10, "WORLD / PREMISE"), (10, 20, "CHARACTER"), (20, 35, "CONFLICT"),
                  (35, 50, "ESCALATION"), (50, 60, "UNANSWERED QUESTION"), (60, 65, "TITLE / AUTHOR / CTA"))
TRAILER_MAX_SECONDS = 65

BLURB_WORDS, BLURB_TOLERANCE = 150, 0.20

# Which component makes each deliverable; the Director (NEW-49) writes the contract and runs the QA for all of them.
ROUTES = {
    "blurb": ("40",),
    "cover": ("NEW-08", "NEW-22"),
    "thumbnail": ("NEW-23",),
    "audiobook": ("41", "NEW-24", "NEW-25"),
    "storyboard": ("42",),
    "trailer": ("42", "NEW-26", "NEW-27", "NEW-28", "NEW-29"),
    "voiceover": ("NEW-24",),
}

_NOTE = re.compile(r"\[[^\]]*\]")


def require_upstream(locked) -> None:
    """The Director builds only from a locked book: Book Assembly, proofed pages, the Story Bible, visual references."""
    missing = [s for s in UPSTREAM if s not in set(locked)]
    if missing:
        raise GateRefused(f"the Media Director runs after the locked book package; not locked yet: {missing}")


# ---- the Media Canon Lock -------------------------------------------------------------------------------------------

def promote(asset: dict, to: str, approved_by: str | None = None) -> dict:
    """One step up the promotion gate. No step may be skipped; AUTHOR APPROVED needs the Author's name, and a
    CANON-COMPATIBLE verdict is refused while the asset still carries a trait the canon does not hold."""
    if to not in STAGES:
        raise ValueError(f"unknown stage {to!r}")
    cur = asset.get("stage", STAGES[0])
    if STAGES.index(to) != STAGES.index(cur) + 1:
        raise GateRefused(f"{cur} → {to} skips the promotion gate; next is "
                          f"{STAGES[STAGES.index(cur) + 1] if cur != STAGES[-1] else 'nothing'}")
    if to == "CANON-COMPATIBLE" and pending(asset):
        raise GateRefused(f"traits not in canon wait for the Author: {pending(asset)}")
    if to == "AUTHOR APPROVED" and _blank(approved_by):
        raise GateRefused("only the Author approves an asset into Media Canon")
    out = dict(asset, stage=to)
    if to == "AUTHOR APPROVED":
        out["approved_by"] = approved_by
    return out


def tag_new_traits(asset_traits: dict, canon: dict) -> dict:
    """Every trait the asset shows that the canon does not establish is tagged Pending Author Approval; a trait that
    contradicts canon is tagged a conflict. Media may interpret canon, never create it."""
    out = {}
    for k, v in asset_traits.items():
        if k not in canon or _blank(canon.get(k)):
            out[k] = {"value": v, "status": PENDING}
        elif _norm(canon[k]) != _norm(v):
            out[k] = {"value": v, "status": "CONFLICT", "canon": canon[k]}
        else:
            out[k] = {"value": v, "status": "CANON"}
    return out


def pending(asset: dict) -> list:
    return [k for k, t in (asset.get("traits") or {}).items() if t.get("status") in (PENDING, "CONFLICT")]


def approve_trait(asset: dict, trait: str, approved_by: str) -> dict:
    if _blank(approved_by):
        raise GateRefused("only the Author approves a new trait")
    traits = dict(asset.get("traits") or {})
    traits[trait] = dict(traits[trait], status="CANON", approved_by=approved_by)
    return dict(asset, traits=traits)


# ---- the Media Bible, the Ledger and the providers ------------------------------------------------------------------

def check_media_bible(bible: dict) -> list:
    return [_f("media_bible", f"pillar '{p}' is empty") for p in MEDIA_BIBLE if _blank(bible.get(p))]


def check_ledger(ledger: dict) -> list:
    out = [_f("ledger", f"domain '{d}' is missing") for d in LEDGER if d not in ledger]
    for shot in (ledger.get("Trailer") or []):
        for k in LEDGER["Trailer"]:
            if _blank(shot.get(k)):
                out.append(_f("ledger", f"trailer shot {shot.get('shot', '?')} has no {k}"))
    return out


def check_provider(kind: str, model: str) -> list:
    for dead, when in DEPRECATED.items():
        if _norm(dead) in _norm(model):
            return [_f("provider", f"{model} is refused: its API was deprecated on {when}")]
    if kind not in PROVIDERS:
        return [_f("provider", f"unknown provider kind {kind!r}")]
    if model not in PROVIDERS[kind]:
        return [_f("provider", f"{model} is not a registered {kind} provider")]
    return []


# ---- the contracts and shapes ---------------------------------------------------------------------------------------

def check_shape(name: str, obj: dict) -> list:
    out = [_f(name, f"field '{k}' is missing") for k in SHAPES[name] if k not in obj]
    out += [_f(name, f"field '{k}' is empty") for k in REQUIRED[name] if k in obj and _blank(obj[k])]
    out += [_f(name, f"field '{k}' is not part of the contract") for k in obj if k not in SHAPES[name]]
    if name == "thumbnail_concept":
        if obj.get("maximum_words") != THUMBNAIL_MAX_WORDS:
            out.append(_f(name, f"maximum_words must be {THUMBNAIL_MAX_WORDS}"))
        if word_count(str(obj.get("title_text") or "")) > THUMBNAIL_MAX_WORDS:
            out.append(_f(name, f"title_text has more than {THUMBNAIL_MAX_WORDS} words"))
    if name == "storyboard_shot" and not isinstance(obj.get("continuity_dependencies", []), list):
        out.append(_f(name, "continuity_dependencies must be a list"))
    return out


def check_contract(name: str, verdicts: dict) -> list:
    """Every criterion of the named contract must be judged and passed."""
    out = []
    for c in CONTRACTS[name]:
        if c not in verdicts:
            out.append(_f("contract", f"{name} contract: '{c}' was not judged"))
        elif verdicts[c] is not True:
            out.append(_f("contract", f"{name} contract: '{c}' failed"))
    return out


def check_gates(gates, results: dict, what: str) -> list:
    return [_f(what, f"'{g}' " + ("was not checked" if g not in results else "failed"))
            for g in gates if results.get(g) is not True]


def check_cover_spec(spec: dict) -> list:
    """Stage 1 locks all 11 parameters before any image model is called: the image model never decides the meaning."""
    return [_f("cover_spec", f"parameter '{p}' is not locked") for p in COVER_PARAMETERS if _blank(spec.get(p))]


# ---- the audiobook, the trailer and the blurb -----------------------------------------------------------------------

def strip_performance(script: str) -> str:
    """The script without its bracketed performance notes ([whispered], [pauses for breath])."""
    return _NOTE.sub(" ", script)


def check_audiobook(manuscript: str, script: str) -> list:
    """Never rewrite the novel because it sounds better aloud: with the notes taken out, the words must be the book's."""
    if _norm(strip_performance(script)) == _norm(manuscript):
        return []
    a, b = _norm(manuscript).split(), _norm(strip_performance(script)).split()
    i = next((n for n, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    return [_f("audiobook", f"the script departs from the manuscript at word {i + 1} "
                            f"({' '.join(a[i:i + 5]) or 'end'!s} → {' '.join(b[i:i + 5]) or 'end'!s})")]


def rhythm_slot(second: float) -> str | None:
    for lo, hi, label in TRAILER_RHYTHM:
        if lo <= second < hi or (second == hi == TRAILER_MAX_SECONDS):
            return label
    return None


def check_trailer(shots: list) -> list:
    """Shots in order; the cut ends by 65 s and closes on title / author / CTA; every shot names its source scene."""
    out, t = [], 0.0
    for s in shots:
        if _blank(s.get("source_scene")):
            out.append(_f("trailer", f"shot {s.get('shot', '?')} has no source scene (Media Canon Lock)"))
        d = s.get("duration")
        if not isinstance(d, (int, float)) or d <= 0:
            out.append(_f("trailer", f"shot {s.get('shot', '?')} has no duration"))
            continue
        t += d
    if t > TRAILER_MAX_SECONDS:
        out.append(_f("trailer", f"runs {t:g}s, over the {TRAILER_MAX_SECONDS}s arc"))
    if shots and shots[-1].get("beat") != TRAILER_RHYTHM[-1][2]:
        out.append(_f("trailer", "the cut does not close on title / author / CTA"))
    return out


def check_blurb(text: str, spoilers=()) -> list:
    out = []
    n = word_count(text)
    lo, hi = round(BLURB_WORDS * (1 - BLURB_TOLERANCE)), round(BLURB_WORDS * (1 + BLURB_TOLERANCE))
    if not lo <= n <= hi:
        out.append(_f("blurb", f"{n} words; the blurb is about {BLURB_WORDS} ({lo}–{hi})"))
    body = f" {_norm(text)} "
    for s in spoilers:
        if f" {_norm(s)} " in body:
            out.append(_f("blurb", f"crosses the spoiler boundary: '{s}'"))
    return out


def route(deliverable: str) -> tuple:
    if deliverable not in ROUTES:
        raise ValueError(f"unknown deliverable {deliverable!r}")
    return ROUTES[deliverable]

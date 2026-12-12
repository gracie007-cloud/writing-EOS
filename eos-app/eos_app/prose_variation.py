"""Seven-level prose audit and syntactic variation metrics (D92, the restructured Prose Variation Style & Technique
page).

Polish (37), the Prose Refinement (seven levels) component, works to one craft standard. The Master Honesty
Principle: every structural choice makes a claim about the experience it describes (a short sentence claims speed
or shock, a long one accumulation, inversion weight, parataxis flat observation, hypotaxis reasoning), and that
claim must be true. Variation is never pursued for its own sake. Level 5 (truthful to the narrator and the story) is
the baseline; Level 6 is spent at turns and Level 7 only at earned climaxes. The Structure Check (NEW-44) audits
Levels 1-3 read-only; Polish and the Controlled Revision repair under an explicit mode. This module holds the parts
that need no model:

* the measures the page gives to code: sentence-length distribution, monotony windows, staccato runs, three in a
  row (openings or lengths), weak adverbs, labelled emotions (the emotion-word deletion test) and limp terminal words;
* the audit schema, which may not contradict those measures;
* the syntactic claim audit and the Controlled Revision handoff;
* the Level 5/6/7 operating budget across a chapter.

A finding is {"check", "description"}.
"""

from __future__ import annotations

import re
import statistics

LABELS = ("seven-level prose audit", "syntactic variation metrics")
LEVELS = ("level_1_grammar_control", "level_2_adverb_and_verb_precision", "level_3_syntactic_variation",
          "level_4_originality_and_cliche_twist", "level_5_narrator_and_story_truth_baseline",
          "level_6_emotional_infusion_budget", "level_7_sublime_emergence")
SECTIONS = ("prose_audit_id", "project_id", "scene_id", "style_dna_ref", "passage_under_review",
            "seven_levels_evaluation", "syntactic_claim_audit", "downstream_controlled_revision_handoff")
LEVERS = ("length", "loose_vs_periodic", "parataxis_vs_hypotaxis", "entry_point", "emphasis_position",
          "punctuation_tempo", "fragments_and_repetition")
STRUCTURES = ("anastrophe", "parataxis", "hypotaxis", "periodic", "loose", "fragment")
CLAIMS = ("weight", "speed", "shock", "reasoning", "accumulation", "breath_pause")
REVISION_MODES = ("Rhythm", "Compression", "Clarity", "Line polish", "Emotional precision")
BASELINE = 5
MONOTONY_WINDOW, MONOTONY_SPREAD = 5, 3     # five sentences within three words of each other (14, 15, 13, 16, 14)
STACCATO_RUN, SHORT = 10, 6                 # ten short sentences in a row is a dull staccato
SPEECH = ("said", "asked", "replied", "whispered", "shouted", "muttered", "answered", "called", "cried", "snapped")
NOT_ADVERBS = {"only", "early", "family", "likely", "lonely", "lovely", "ugly", "holy", "silly", "jelly", "belly",
               "fly", "reply", "supply", "apply", "rely", "ally", "daily", "weekly", "monthly", "yearly", "friendly",
               "elderly", "costly", "deadly", "lively", "orderly", "kindly", "curly", "hilly", "chilly", "bully",
               "rally", "tally", "italy", "july", "emily", "molly", "sally", "lily", "holly", "billy", "dolly"}
EMOTIONS = ("grief", "grieved", "sorrow", "sad", "sadness", "terror", "terrified", "fear", "afraid", "scared",
            "rage", "angry", "anger", "furious", "love", "loved", "joy", "happy", "happiness", "despair", "devastated",
            "heartbroken", "lonely", "loneliness", "jealous", "jealousy", "shame", "ashamed", "guilt", "guilty",
            "anxious", "anxiety", "nervous", "hopeless", "elated", "miserable")
_LABEL = re.compile(r"\b(?:felt|feel|feels|feeling|was|were|is|am|became|grew)\s+(?:so\s+|very\s+|deeply\s+|"
                    r"utterly\s+|a\s+(?:wave\s+of\s+|surge\s+of\s+|pang\s+of\s+)?)?(" + "|".join(EMOTIONS) + r")\b",
                    re.I)
LIMP_ENDINGS = ("of", "to", "in", "on", "at", "with", "for", "from", "by", "about", "it", "there", "though", "then",
                "a", "an", "the", "very", "really", "somehow", "anyway")
_SENTENCE = re.compile(r'(?<=[.!?…])["”’)]*\s+')
_WORD = re.compile(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*")


def _blank(v) -> bool:
    return v is None or (isinstance(v, (str, list, dict)) and not v) or (isinstance(v, str) and not v.strip())


def _f(check, description):
    return {"check": check, "description": description}


def sentences(text: str) -> list:
    return [s.strip() for s in _SENTENCE.split(" ".join(str(text).split())) if _WORD.search(s)]


def lengths(text: str) -> list:
    """The page's margin numbers: the word count of every sentence."""
    return [len(_WORD.findall(s)) for s in sentences(text)]


def monotony(ls) -> list:
    """Each window of five sentences whose lengths sit within three words of one another, by starting index."""
    return [i for i in range(len(ls) - MONOTONY_WINDOW + 1)
            if max(ls[i:i + MONOTONY_WINDOW]) - min(ls[i:i + MONOTONY_WINDOW]) <= MONOTONY_SPREAD]


def staccato(ls) -> list:
    """Each run of ten or more short sentences, as (start, length)."""
    runs, start = [], None
    for i, n in enumerate(list(ls) + [SHORT + 1]):
        if n <= SHORT and start is None:
            start = i
        elif n > SHORT and start is not None:
            if i - start >= STACCATO_RUN:
                runs.append((start, i - start))
            start = None
    return runs


def three_in_a_row(text: str) -> list:
    """Three consecutive sentences with the same opening word or the same length: the mechanical march."""
    ss = sentences(text)
    out = []
    for i in range(len(ss) - 2):
        trio = ss[i:i + 3]
        first = [(_WORD.findall(s) or [""])[0].casefold() for s in trio]
        if first[0] and len(set(first)) == 1:
            out.append(f"sentences {i + 1}-{i + 3} all open with {first[0]!r}")
        elif len({len(_WORD.findall(s)) for s in trio}) == 1:
            out.append(f"sentences {i + 1}-{i + 3} are all {len(_WORD.findall(trio[0]))} words")
    return out


def weak_modifiers(text: str) -> list:
    """Level 2: a speech verb propped up by an adverb ("said angrily")."""
    pat = re.compile(r"\b(" + "|".join(SPEECH) + r")\s+([a-z]+ly)\b", re.I)
    return [f"{m.group(1)} {m.group(2)}" for m in pat.finditer(text) if m.group(2).casefold() not in NOT_ADVERBS]


def labelled_emotions(text: str) -> list:
    """The emotion-word deletion test: each place the passage names a feeling instead of triggering it."""
    return [m.group(0) for m in _LABEL.finditer(text)]


def limp_endings(text: str) -> list:
    """The terminal word sweep: sentences that land on a weak word."""
    out = []
    for s in sentences(text):
        words = _WORD.findall(s)
        last = words[-1].casefold() if words else ""
        if last in LIMP_ENDINGS or (last.endswith("ly") and last not in NOT_ADVERBS):
            out.append(s)
    return out


def metrics(text: str) -> dict:
    ls = lengths(text)
    words = _WORD.findall(text)
    ly = [w for w in words if w.casefold().endswith("ly") and w.casefold() not in NOT_ADVERBS]
    return {"sentence_length_distribution": ls, "mean": round(statistics.fmean(ls), 2) if ls else 0.0,
            "spread": round(statistics.pstdev(ls), 2) if len(ls) > 1 else 0.0,
            "monotony_windows": monotony(ls), "staccato_runs": staccato(ls),
            "adverb_ratio": round(len(ly) / len(words), 4) if words else 0.0}


def check_audit(a: dict, passage: str | None = None) -> list:
    """Every way the seven-level audit breaks the schema, contradicts the measures, or hands off wrongly."""
    out = [_f("schema", f"the audit has no {k}") for k in SECTIONS if k not in a]
    if out:
        return out
    lv = a["seven_levels_evaluation"]
    out += [_f("schema", f"the audit has no {k}") for k in LEVELS if k not in lv]
    if out:
        return out
    if lv["level_1_grammar_control"] not in ("PASS", "FAIL"):
        out.append(_f("level 1", "grammar control is not PASS or FAIL"))
    l2, l3, l5 = lv["level_2_adverb_and_verb_precision"], lv["level_3_syntactic_variation"], \
        lv["level_5_narrator_and_story_truth_baseline"]
    l6, l7 = lv["level_6_emotional_infusion_budget"], lv["level_7_sublime_emergence"]
    if l2.get("status") not in ("PASS", "FLAGGED_WEAK_MODIFIERS"):
        out.append(_f("level 2", f"status {l2.get('status')!r} is not PASS or FLAGGED_WEAK_MODIFIERS"))
    if l5.get("voice_integrity") not in ("PASS", "OUT_OF_CHARACTER_DRIFT"):
        out.append(_f("level 5", "voice integrity is not PASS or OUT_OF_CHARACTER_DRIFT"))
    if l7.get("present") and l7.get("purple_prose_risk"):
        out.append(_f("level 7", "Level 7 claimed with a purple-prose risk: the sublime was not earned"))
    text = a["passage_under_review"] if passage is None else passage
    if text:
        ls = lengths(text)
        if l3.get("sentence_length_distribution") != ls:
            out.append(_f("level 3", f"the sentence lengths are {ls}, not {l3.get('sentence_length_distribution')}"))
        mono = bool(monotony(ls) or staccato(ls))
        if bool(l3.get("monotony_detected")) != mono:
            out.append(_f("level 3", f"monotony_detected says {bool(l3.get('monotony_detected'))}; the lengths say "
                                     f"{mono}"))
        listed = " | ".join(l3.get("three_in_a_row_openings_flagged") or [])
        out += [_f("level 3", f"not flagged: {t}") for t in three_in_a_row(text) if t not in listed]
        weak = weak_modifiers(text)
        if weak and l2.get("status") == "PASS":
            out.append(_f("level 2", f"weak modifiers passed: {', '.join(weak)}"))
        cut = " | ".join(l6.get("labeled_emotions_to_cut") or []).casefold()
        out += [_f("level 6", f"the label {e!r} fails the emotion-word deletion test but is not marked to cut")
                for e in labelled_emotions(text) if e.casefold() not in cut]
    untrue = False
    for c in a["syntactic_claim_audit"]:
        if c.get("syntactic_structure") not in STRUCTURES:
            out.append(_f("claim audit", f"structure {c.get('syntactic_structure')!r} is not one of {STRUCTURES}"))
        if c.get("claimed_experience") not in CLAIMS:
            out.append(_f("claim audit", f"claim {c.get('claimed_experience')!r} is not one of {CLAIMS}"))
        if c.get("is_claim_truthful") is False:
            untrue = True
            if _blank(c.get("revision_recommendation")):
                out.append(_f("claim audit", f"{c.get('sentence_text')!r} lies about its experience and has no "
                                             "recommendation"))
    h = a["downstream_controlled_revision_handoff"]
    must = (untrue or lv["level_1_grammar_control"] == "FAIL" or l2.get("status") == "FLAGGED_WEAK_MODIFIERS"
            or bool(l3.get("monotony_detected")) or bool(l3.get("three_in_a_row_openings_flagged"))
            or bool(l4_stale(lv)) or bool(l6.get("labeled_emotions_to_cut"))
            or l5.get("voice_integrity") == "OUT_OF_CHARACTER_DRIFT")
    if must and not h.get("requires_revision"):
        out.append(_f("handoff", "the audit found failures but hands nothing to the Controlled Revision"))
    if h.get("requires_revision"):
        if h.get("target_mode") not in REVISION_MODES:
            out.append(_f("handoff", f"revision mode {h.get('target_mode')!r} is not one of {REVISION_MODES}"))
        if _blank(h.get("specific_instructions")):
            out.append(_f("handoff", "the revision has no specific instructions: it would not be a contract"))
    return out


def l4_stale(lv: dict) -> list:
    return (lv.get("level_4_originality_and_cliche_twist") or {}).get("stale_cliches_detected") or []


def budget(scenes) -> list:
    """The operating budget across a chapter or manuscript: every scene holds Level 5, Level 6 only at a turn,
    Level 7 only at an earned climax, and never two Level 7 scenes in a row. `scenes`: [{scene_id, level, turn,
    climax}]."""
    out, prev = [], None
    for s in scenes:
        lvl, sid = s.get("level"), s.get("scene_id")
        if not isinstance(lvl, int) or not 1 <= lvl <= 7:
            out.append(_f("budget", f"{sid}: level {lvl!r} is not 1 to 7"))
        elif lvl < BASELINE:
            out.append(_f("budget", f"{sid} falls below the Level 5 baseline (Level {lvl})"))
        elif lvl == 6 and not (s.get("turn") or s.get("climax")):
            out.append(_f("budget", f"{sid} spends Level 6 away from a turn"))
        elif lvl == 7 and not s.get("climax"):
            out.append(_f("budget", f"{sid} reaches for Level 7 without an earned climax"))
        if lvl == 7 and prev == 7:
            out.append(_f("budget", f"{sid}: two Level 7 scenes in a row camp at the peak"))
        prev = lvl
    return out

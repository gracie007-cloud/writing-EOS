"""The Chapter Brief's mechanical parts (D102, the restructured Chapter Generator page, 2026-12-12, the Author).

The Chapter Brief (22.5) is the Chapter Architecture & Beat Integration Engine: per chapter, after the outline is
approved, it compiles the outline into one integrated chapter architecture. It compiles; it does not improvise, and
it never writes prose or finished dialogue. Five core layers (Story Sequence, Structural Beats, Story Beats, Scene
Beats, Dialogue Beats) and two cross-layers (Character State, Information State) form one Chapter State Transition.
Its scenes feed the Scene Plan (27), Character Notes (28) and Setting Notes (29); its dialogue beats feed the
Dialogue (NEW-45); its chapter_state_delta, setup/payoff and pacing profile feed the Book Constructor (NEW-48).

Code holds what can be counted. The governing law: every chapter ends differently from how it began, which the
mandatory chapter_state_delta must prove. Every story beat names its cause, consequence and material state change
and carries an INHERITED, DERIVED or PROPOSED tag; a PROPOSED beat never stands in the canon constraints. A
dialogue beat fills all fourteen fields and holds no finished speech. The opening state inherits the previous
chapter's committed closing state. Scenes belong to their chapter and each one ends. The ten Chapter Quality Gates
must all pass before the chapter goes to the scene briefs. The Chapter Removal Test's POTENTIALLY REDUNDANT CHAPTER
verdict goes to the Author to cut, merge or sharpen, never to an automatic delete. Placeholder language ("tension
rises", "something unexpected happens") is refused, and across chapters a scan names identical beat structures,
a cliffhanger or a revelation at the end of every chapter, and one scene count for the whole book. Judgement on every gate stays
with the compiler's model (P8). A finding is {"check", "description"}.
"""
from __future__ import annotations

import re

from eos_app.plot_scene_brief import TAGS, GateRefused, _blank, _f, _norm

LABELS = ("chapter architecture and state delta", "quality gates, removal test and anti-formula lock")

LAYERS = ("story_sequence", "structural_beats", "story_beats", "scene_beats", "dialogue_beats")
CROSS_LAYERS = ("character_state", "information_state")
STATE_CHANGES = ("new information", "changed relationship", "changed belief", "new danger", "new objective",
                 "lost resource", "altered power relationship", "new commitment", "new uncertainty",
                 "emotional realization", "irreversible decision")
STRUCTURAL_BEATS = ("Entry Hook", "Orientation", "Inciting Pressure", "Complication", "Escalation", "Reversal",
                    "Revelation", "Decision", "Consequence", "Climax", "THEREFORE Exit Hook")

STORY_BEAT = ("event", "cause", "consequence", "characters_involved", "stakes", "information_change", "state_change",
              "setup", "payoff", "provenance")
STORY_BEAT_REQUIRED = ("event", "cause", "consequence", "state_change")
DIALOGUE_BEAT = ("speaker", "conscious_objective", "hidden_objective", "emotional_state", "conversational_strategy",
                 "information_withheld", "information_revealed", "subtext", "power_shift", "misunderstanding",
                 "interruption", "silence", "turning_point", "resulting_state_change")
DIALOGUE_REQUIRED = ("speaker", "conscious_objective", "subtext", "resulting_state_change")
STATE_DELTA = ("protagonist", "antagonist", "relationships", "knowledge", "conflict", "stakes", "world",
               "thematic_position")
CHAPTER = ("id", "title", "sequence", "chapter_number", "narrative_purpose", "story_position", "opening_state",
           "closing_state", "chapter_question", "chapter_objective", "story_sequence", "structural_beats",
           "story_beats", "scenes", "chapter_state_delta", "setup_payoff", "thematic_movement", "pacing_profile",
           "continuity_dependencies", "canon_constraints", "forbidden_deviations", "chapter_removal_test")
STORY_SEQUENCE = ("previous_state", "current_function", "next_state")
SCENE = ("scene_id", "purpose", "objective", "conflict", "stakes", "story_beats", "scene_beats", "dialogue_beats",
         "character_state_delta", "information_delta", "relationship_delta", "world_delta", "ending_beat")
SCENE_REQUIRED = ("purpose", "objective", "conflict", "stakes", "ending_beat")

GATES = ("causal", "character", "information", "chronological", "structural", "sequence", "payoff", "state",
         "dialogue", "canon")
ESSENTIAL, REDUNDANT = "ESSENTIAL", "POTENTIALLY REDUNDANT CHAPTER"
LOSSES = ("major plot transition", "character arc transition", "essential revelation", "relationship transformation",
          "thematic development", "setup", "payoff support")
PROHIBITIONS = ("identical beat structures across every chapter", "artificial three-act mini-arcs in every chapter",
                "mandatory cliffhangers", "generic 'tension rises' language", "manufactured reversals",
                "repetitive emotional beats", "arbitrary scene counts", "'something unexpected happens' placeholders",
                "dialogue whose sole purpose is exposition", "every chapter ending with a revelation")
FORMULA_RUN = 3             # three chapters in a row with the same shape is a template, not a story
SCENE_COUNT_MIN = 4         # one scene count across a whole book of four or more chapters is a template too

_I = re.IGNORECASE
_PLACEHOLDER = re.compile(r"\btension (?:rises|builds|mounts|escalates)\b|\bthings (?:escalate|heat up|get worse)\b|"
                          r"\bsomething (?:unexpected|surprising|shocking) happens\b|\b(?:a|some) twist occurs\b|"
                          r"\bstakes (?:are raised|rise)\b(?! by| when| because)", _I)
_SPEECH = re.compile(r'"[^"]{20,}"|“[^”]{20,}”')
_CLIFF = re.compile(r"\bcliff-?hanger\b", _I)
_REVEAL = re.compile(r"\breveal|\brevelation\b|\bdiscovers?\b|\blearns? the truth\b", _I)


def _strings(v):
    if isinstance(v, dict):
        for x in v.values():
            yield from _strings(x)
    elif isinstance(v, (list, tuple)):
        for x in v:
            yield from _strings(x)
    elif isinstance(v, str):
        yield v


def check_story_beat(beat: dict, where: str = "story beat") -> list:
    found = [_f("story beat", f"{where}: {k} is missing") for k in STORY_BEAT if k not in beat]
    for k in STORY_BEAT_REQUIRED:
        if k in beat and _blank(beat[k]):
            found.append(_f("causal integrity" if k != "state_change" else "state integrity",
                            f"{where}: {k} is blank (what changes because this beat happened?)"))
    if "provenance" in beat and beat["provenance"] not in TAGS:
        found.append(_f("provenance", f"{where}: provenance must be one of {', '.join(TAGS)}"))
    return found


def check_dialogue_beat(beat: dict, where: str = "dialogue beat") -> list:
    found = [_f("dialogue beat", f"{where}: {k} is missing") for k in DIALOGUE_BEAT if k not in beat]
    for k in DIALOGUE_REQUIRED:
        if k in beat and _blank(beat[k]):
            found.append(_f("dialogue integrity", f"{where}: {k} is blank"))
    if any(_SPEECH.search(s) for s in _strings(beat)):
        found.append(_f("zero finished speech", f"{where}: holds a finished line of dialogue; the beat is architecture "
                                                "for the Dialogue, which writes the speech"))
    return found


def check_state_delta(delta: dict) -> list:
    """The mandatory chapter_state_delta: every slot has before and after, and something changed."""
    found, changed = [], False
    for k in STATE_DELTA:
        slot = delta.get(k)
        if not isinstance(slot, dict) or "before" not in slot or "after" not in slot:
            found.append(_f("chapter_state_delta", f"{k} needs before and after"))
            continue
        changed = changed or _norm(slot["before"]) != _norm(slot["after"])
    q = delta.get("unresolved_questions")
    if not isinstance(q, dict) or "added" not in q or "resolved" not in q:
        found.append(_f("chapter_state_delta", "unresolved_questions needs added and resolved"))
    elif q["added"] or q["resolved"]:
        changed = True
    if not changed and not found:
        found.append(_f("state integrity", "the chapter ends as it began: nothing in chapter_state_delta changes"))
    return found


def check_chapter(ch: dict, previous_closing: str | None = None) -> list:
    """The master chapter architecture, with its scenes, beats, delta, boundary and removal test."""
    found = [_f("chapter", f"{k} is missing") for k in CHAPTER if k not in ch]
    for k in ("narrative_purpose", "opening_state", "closing_state", "chapter_question", "chapter_objective"):
        if k in ch and _blank(ch[k]):
            found.append(_f("chapter", f"{k} is blank"))
    seq = ch.get("story_sequence") or {}
    found += [_f("story sequence", f"{k} is missing") for k in STORY_SEQUENCE if _blank(seq.get(k))]
    if previous_closing is not None and _norm(previous_closing) != _norm(ch.get("opening_state", "")):
        found.append(_f("boundary lock", "opening_state does not inherit the previous chapter's closing state"))
    if "opening_state" in ch and "closing_state" in ch and not _blank(ch["opening_state"]) \
            and _norm(ch["opening_state"]) == _norm(ch["closing_state"]):
        found.append(_f("state integrity", "the closing state repeats the opening state"))
    for i, b in enumerate(ch.get("story_beats") or [], 1):
        found += check_story_beat(b, f"story beat {i}")
    scenes = ch.get("scenes") or []
    if "scenes" in ch and not scenes:
        found.append(_f("scene beats", "the chapter has no scenes"))
    number = ch.get("chapter_number")
    for s in scenes:
        sid = str(s.get("scene_id", ""))
        found += [_f("scene", f"scene {sid}: {k} is missing") for k in SCENE if k not in s]
        found += [_f("scene", f"scene {sid}: {k} is blank") for k in SCENE_REQUIRED if k in s and _blank(s[k])]
        if number is not None and sid.split(".")[0] != str(number):
            found.append(_f("scene", f"scene {sid} does not belong to chapter {number}"))
        for i, b in enumerate(s.get("story_beats") or [], 1):
            found += check_story_beat(b, f"scene {sid} story beat {i}")
        for i, d in enumerate(s.get("dialogue_beats") or [], 1):
            found += check_dialogue_beat(d, f"scene {sid} dialogue beat {i}")
    if "chapter_state_delta" in ch:
        found += check_state_delta(ch["chapter_state_delta"] or {})
    proposed = {_norm(b.get("event", "")) for b in _all_beats(ch) if b.get("provenance") == "PROPOSED"}
    for c in ch.get("canon_constraints") or []:
        if _norm(c) in proposed:
            found.append(_f("canon integrity", f"{c!r} is a PROPOSED beat standing as canon; it needs the Author's "
                                               "approval first"))
    test = ch.get("chapter_removal_test") or {}
    if "chapter_removal_test" in ch:
        if test.get("verdict") not in (ESSENTIAL, REDUNDANT):
            found.append(_f("chapter removal test", f"verdict must be {ESSENTIAL} or {REDUNDANT}"))
        elif _blank(test.get("rationale")):
            found.append(_f("chapter removal test", "name what would become impossible or weaker without the chapter"))
    for s in _strings({k: v for k, v in ch.items() if k != "forbidden_deviations"}):
        m = _PLACEHOLDER.search(s)
        if m:
            found.append(_f("anti-AI outline", f"placeholder {m.group(0)!r}: name the concrete obstacle, tactic and "
                                               "cost"))
    return found


def _all_beats(ch: dict) -> list:
    return list(ch.get("story_beats") or []) + [b for s in ch.get("scenes") or [] for b in s.get("story_beats") or []]


def removal(ch: dict) -> dict | None:
    """A POTENTIALLY REDUNDANT CHAPTER is escalated to the Author; it is never deleted automatically."""
    test = ch.get("chapter_removal_test") or {}
    if test.get("verdict") != REDUNDANT:
        return None
    return {"flag": REDUNDANT, "chapter": ch.get("chapter_number"), "rationale": test.get("rationale", ""),
            "options": ["cut", "merge", "sharpen"], "auto_delete": False, "author_decision_required": True}


def advance(ch: dict, gates: dict, previous_closing: str | None = None) -> dict:
    """Release the chapter architecture to the scene briefs only when all ten gates pass and nothing is found."""
    failed = [g for g in GATES if gates.get(g) is not True]
    if failed:
        raise GateRefused(f"chapter {ch.get('chapter_number')} has not passed the quality gates: {', '.join(failed)}")
    problems = check_chapter(ch, previous_closing)
    if problems:
        raise GateRefused(f"chapter {ch.get('chapter_number')}: " + "; ".join(p["description"] for p in problems))
    return {"chapter": ch.get("chapter_number"), "to": ["27", "28", "29", "NEW-45"], "redundancy": removal(ch)}


def formula_scan(chapters: list) -> list:
    """Across chapter architectures in order: the anti-'AI outline' patterns that only show over several chapters."""
    found = []

    def runs(keys, label, what):
        start = 0
        for i in range(1, len(keys) + 1):
            if i == len(keys) or keys[i] != keys[start] or keys[i] is None:
                if keys[start] is not None and i - start >= FORMULA_RUN:
                    found.append(_f(label, f"chapters {chapters[start].get('chapter_number')}–"
                                           f"{chapters[i - 1].get('chapter_number')} {what}"))
                start = i

    runs([tuple(_norm(b) for b in c.get("structural_beats") or []) or None for c in chapters],
         "identical beat structures", "share one structural beat sequence")
    runs([True if c.get("structural_beats") and _CLIFF.search(str(c["structural_beats"][-1])) else None
          for c in chapters], "mandatory cliffhangers", "all end on a cliffhanger")
    runs([True if _REVEAL.search(_ending(c)) else None for c in chapters],
         "every chapter ending with a revelation", "all end on a revelation")
    counts = {len(c.get("scenes") or []) for c in chapters}
    if len(chapters) >= SCENE_COUNT_MIN and len(counts) == 1 and 0 not in counts:
        found.append(_f("arbitrary scene counts", f"all {len(chapters)} chapters have {counts.pop()} scenes; derive "
                                                  "the count from the state transitions"))
    return found


def _ending(ch: dict) -> str:
    scenes = ch.get("scenes") or []
    return str(scenes[-1].get("ending_beat", "")) if scenes else ""

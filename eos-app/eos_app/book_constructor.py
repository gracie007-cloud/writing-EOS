"""The Book Constructor's mechanical parts (D101, the restructured Book Constructor page, 2026-12-12, the Author).

The Book Constructor (NEW-48, app name Book Assembly) is the late-stage systems-integration engine. It opens
Finishing: it assembles the approved, locked chapters into one continuous manuscript, propagates narrative state from
chapter to chapter, reconstructs the book-wide arcs and outputs the 14-artifact Book Package. The later finishing
passes and the code-only Assemble and Export step (PROP-01) work on what it built. Three rules govern it: assemble,
never reinvent; never improve the book by silently changing the story; diagnose before modifying.

It runs in two modes. INCREMENTAL_COMMIT takes the chapters in order: each must pass the eight Chapter Entry Gates and
open in exactly the state the previous chapter closed in, across the Character (9 fields), Plot (6), World (5) and
Information (5) domains, before its state is committed to the Narrative State Ledger. GLOBAL_RECONSTRUCTION reads
the assembled book against the eight Global Integrity Gates, the Global Pacing Ledger (11 metrics), the arc
trajectory (7 defects), the setup/payoff ledger (5 defects) and the 11-point Frankenstein Manuscript Test for
assembly drift.

Code holds what can be counted. A chapter's prose is placed exactly as approved (zero creative rewriting). A commit
is refused when a gate is missing or failed, when the chapter is out of sequence, or when its opening state differs
from the previous closing state. The book_manifest's counts and sequence add up. Every contradiction is a
conflict_detected ticket with a severity, its affected chapters and resolution options, automatic_correction
PROHIBITED and author_decision_required true; it is never fixed in the prose. Setup/payoff threads are classified
into the five defects, flagged and never edited. The pacing ledger is complete and long runs of peak intensity or
of still reflection are named. Arc trajectories that jump, flip or stall are named. On the assembled text, a scan
surfaces assembly-drift candidates (repeated openings and endings, recurring phrases across distant chapters,
artificial symmetry); remediation goes to the Voice and Style Check (34) and then the Rewrite (35), never to the
Constructor. Duplicated emotional beats belong to the Chapter Feel Check (NEW-47). Judgement on every gate stays with
the Constructor's model (P8). A finding is {"check", "description"}.
"""
from __future__ import annotations

import re

from eos_app.plot_scene_brief import GateRefused, _blank, _f, _norm

LABELS = ("state propagation and entry gates", "book package and conflict escalation")

MODES = ("INCREMENTAL_COMMIT", "GLOBAL_RECONSTRUCTION")
ENTRY_GATES = ("structural", "character", "plot", "canon", "chronology", "information", "voice", "transition")
GLOBAL_GATES = ("structural", "character", "chronology", "information", "theme", "pacing", "setup_payoff", "voice")

# State propagation (§3.1, responsibility 2): Chapter N closing state === Chapter N+1 opening state.
STATE_DOMAINS = {
    "character": ("location", "emotional_state", "knowledge", "goals", "relationships", "physical_condition",
                  "possessions", "commitments", "beliefs"),
    "plot": ("active_conflicts", "unresolved_problems", "threats", "objectives", "stakes", "resources"),
    "world": ("changed_conditions", "institutions", "factions", "locations", "consequences"),
    "information": ("character_known", "reader_known", "secrets", "discoveries", "misconceptions"),
}

PACING_METRICS = ("conflict_intensity", "revelation_density", "decision_density", "emotional_intensity",
                  "action_reflection_ratio", "character_movement", "subplot_movement", "chapter_length",
                  "scene_density", "payoff_frequency", "unanswered_questions")
PEAK = 0.8                  # metrics are on 0..1; at or above this a chapter runs at peak intensity
FATIGUE_RUN = 5             # five peak chapters in a row exhaust the reader (Ch. 1–5 all at peak)
STILL = 0.2                 # at or below this action/reflection ratio, with no character movement, a chapter is still
DEAD_ZONE_RUN = 4           # four still chapters in a row are a structural dead zone (Ch. 15–18)

ARC_STAGES = ("Initial State", "Pressure", "Resistance", "Contradiction", "Regression", "Break", "Transformation",
              "New State")
ARC_DEFECTS = ("missing arc transition", "sudden transformation", "unexplained regression", "stagnant character",
               "character disappears from own arc", "duplicated emotional beat", "premature resolution")
STAGNANT_RUN = 5            # one stage held across five appearances
ABSENCE_RUN = 6             # an arc unfinished and its character missing for six chapters

SETUP_STAGES = ("SETUP", "DEVELOPMENT", "COMPLICATION", "RECONTEXTUALIZATION", "PAYOFF")
SETUP_DEFECTS = ("Unpaid Setup", "Premature Payoff", "Orphaned Payoff", "Redundant Setup", "Accidental Setup")

CONTRACTS = ("story bible", "narrative blueprint", "act structure", "outline", "character arcs", "world rules",
             "chronology", "thematic architecture", "genre contract", "manuscript type", "authorial voice",
             "chapter contracts")

MANIFEST = ("book_id", "title", "author", "pen_name", "genre", "manuscript_type", "act_structure", "chapter_count",
            "word_count", "parts", "chapters", "global_arcs", "unresolved_threads", "completed_payoffs",
            "continuity_flags", "canon_status")
MANIFEST_CHAPTER = ("chapter_id", "sequence_position", "word_count", "opening_state", "closing_state",
                    "character_state_delta", "information_delta", "relationship_delta", "plot_delta", "setup_payoffs",
                    "continuity_dependencies")
GLOBAL_ARCS = ("character", "plot", "relationship", "thematic", "information")
CANON_STATUS = ("Locked", "Pending Author Review", "Conflict Flagged")

PACKAGE = ("Manuscript", "Book Manifest", "Chapter Ledger", "Narrative State Ledger", "Character Arc Ledger",
           "Relationship Ledger", "Chronology Ledger", "Information Ledger", "Setup-Payoff Ledger", "Theme Ledger",
           "Continuity Report", "Structural Integrity Report", "Voice Drift Report", "Unresolved Issues")

SEVERITIES = ("MINOR", "MAJOR", "CRITICAL")
CONFLICT = ("source", "conflict", "severity", "possible_explanations", "affected_chapters", "automatic_correction",
            "author_decision_required")

# The Frankenstein Manuscript Test (§4.3): MANUSCRIPT ASSEMBLY DRIFT, distinct from single-scene style drift.
DRIFT = ("repetitive chapter openings", "repetitive chapter transitions", "identical paragraph rhythms",
         "recurring favorite metaphors", "repeated emotional descriptions", "duplicated exposition",
         "character voice convergence", "inconsistent narrative distance", "inconsistent scene density",
         "formulaic chapter endings", "artificial chapter symmetry")
OPENING_WORDS = 3           # chapters that open on the same first three words
REPEAT_RUN = 3              # in three or more chapters
PHRASE_WORDS = 4            # a four-word phrase
DISTANT = 5                 # recurring in chapters at least five apart
SYMMETRY = 0.02             # every chapter within 2% of the mean length
SYMMETRY_MIN = 4
REMEDIATION = ("34", "35")  # Voice and Style Check, then Rewrite: the Constructor never rewrites prose

_SENTENCE = re.compile(r"[^.!?]+[.!?]+[\"'’”)]*|[^.!?]+$")


def _same(a, b) -> bool:
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_same(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple, set)) and isinstance(b, (list, tuple, set)):
        return sorted(_norm(x) for x in a) == sorted(_norm(x) for x in b)
    return _norm(a) == _norm(b)


def state_mismatches(closing: dict, opening: dict) -> list:
    """Chapter N's opening state against Chapter N-1's closing state, domain by domain.

    Character state is kept per character ({name: {field: value}}); the other domains are {field: value}.
    """
    found = []
    for domain, fields in STATE_DOMAINS.items():
        before, after = closing.get(domain) or {}, opening.get(domain) or {}
        if domain == "character":
            for who in sorted(set(before) | set(after)):
                if who not in after:
                    found.append(_f("state propagation", f"{who} closed the last chapter but is missing from this "
                                                         "chapter's opening state"))
                    continue
                if who not in before:
                    found.append(_f("state propagation", f"{who} opens this chapter without a closing state in the last"))
                    continue
                for field in fields:
                    if not _same(before[who].get(field), after[who].get(field)):
                        found.append(_f("state propagation",
                                        f"character {who}: {field} closed as {before[who].get(field)!r} but opens as "
                                        f"{after[who].get(field)!r}"))
            continue
        for field in fields:
            if not _same(before.get(field), after.get(field)):
                found.append(_f("state propagation", f"{domain}: {field} closed as {before.get(field)!r} but opens as "
                                                     f"{after.get(field)!r}"))
    return found


def check_state(state: dict) -> list:
    """A chapter_state snapshot names every field of every domain (an empty value is allowed, a missing key is not)."""
    found = []
    for domain, fields in STATE_DOMAINS.items():
        block = state.get(domain)
        if not isinstance(block, dict):
            found.append(_f("chapter_state", f"the {domain} domain is missing"))
            continue
        rows = block.values() if domain == "character" else [block]
        for i, row in enumerate(rows):
            missing = [f for f in fields if f not in (row or {})]
            if missing:
                who = f" ({list(block)[i]})" if domain == "character" else ""
                found.append(_f("chapter_state", f"{domain}{who} is missing {', '.join(missing)}"))
    return found


def faithful(approved: str, assembled: str) -> list:
    """The assembled chapter is the approved prose, word for word (zero creative rewriting)."""
    if " ".join(approved.split()) == " ".join(assembled.split()):
        return []
    return [_f("zero silent rewriting", "the assembled chapter differs from the approved prose; the Constructor "
                                        "places chapters, it never edits them")]


def commit(chapter: int, gates: dict, opening: dict, closing: dict, ledger: list) -> dict:
    """INCREMENTAL_COMMIT: commit Chapter N's state to the Narrative State Ledger, or refuse.

    `gates` maps each Chapter Entry Gate to True (passed); `ledger` is the committed snapshots so far, each
    {"chapter", "closing_state"}. Returns the new snapshot; the caller appends it.
    """
    last = ledger[-1]["chapter"] if ledger else 0
    if chapter != last + 1:
        raise GateRefused(f"chapter {chapter} is out of sequence: the ledger ends at chapter {last}")
    failed = [g for g in ENTRY_GATES if gates.get(g) is not True]
    if failed:
        raise GateRefused(f"chapter {chapter} has not passed the entry gates: {', '.join(failed)}")
    problems = check_state(opening) + check_state(closing)
    if ledger:
        problems += state_mismatches(ledger[-1]["closing_state"], opening)
    if problems:
        raise GateRefused(f"chapter {chapter} cannot be committed: " + "; ".join(p["description"] for p in problems))
    return {"chapter": chapter, "closing_state": closing}


def check_manifest(manifest: dict) -> list:
    found = [_f("book_manifest", f"{k} is missing") for k in MANIFEST if k not in manifest]
    chapters = manifest.get("chapters") or []
    for k in ("title", "genre", "manuscript_type", "act_structure"):
        if k in manifest and _blank(manifest[k]):
            found.append(_f("book_manifest", f"{k} is blank"))
    if manifest.get("canon_status") not in CANON_STATUS:
        found.append(_f("book_manifest", f"canon_status must be one of {', '.join(CANON_STATUS)}"))
    if manifest.get("chapter_count") != len(chapters):
        found.append(_f("book_manifest", f"chapter_count says {manifest.get('chapter_count')} but "
                                         f"{len(chapters)} chapters are listed"))
    total = sum(c.get("word_count") or 0 for c in chapters)
    if manifest.get("word_count") != total:
        found.append(_f("book_manifest", f"word_count says {manifest.get('word_count')} but the chapters add up "
                                         f"to {total}"))
    if [c.get("sequence_position") for c in chapters] != list(range(1, len(chapters) + 1)):
        found.append(_f("chapter assembly", "sequence positions must run 1 to N in order"))
    for c in chapters:
        miss = [k for k in MANIFEST_CHAPTER if k not in c]
        if miss:
            found.append(_f("book_manifest", f"chapter {c.get('chapter_id')!r} is missing {', '.join(miss)}"))
        for k in ("opening_state", "closing_state"):
            if k in c and _blank(c[k]):
                found.append(_f("chapter assembly", f"chapter {c.get('chapter_id')!r} has no {k}"))
    listed = [ch for p in manifest.get("parts") or [] for ch in p.get("chapters") or []]
    ids = [c.get("chapter_id") for c in chapters]
    if listed and listed != ids:
        found.append(_f("chapter assembly", "the parts list the chapters in a different order from the manifest"))
    arcs = manifest.get("global_arcs") or {}
    miss = [k for k in GLOBAL_ARCS if k not in arcs]
    if miss:
        found.append(_f("book_manifest", f"global_arcs is missing {', '.join(miss)}"))
    if manifest.get("continuity_flags") and manifest.get("canon_status") == "Locked":
        found.append(_f("book_manifest", "the canon cannot be Locked while continuity flags are open"))
    return found


def check_conflict(ticket: dict) -> list:
    """A conflict_detected ticket (§4.4). Contradictions are escalated to the Author, never fixed in the prose."""
    found = [_f("conflict_detected", f"{k} is missing") for k in CONFLICT if k not in ticket]
    for k in ("source", "conflict"):
        if k in ticket and _blank(ticket[k]):
            found.append(_f("conflict_detected", f"{k} is blank"))
    if "severity" in ticket and ticket["severity"] not in SEVERITIES:
        found.append(_f("conflict_detected", f"severity must be one of {', '.join(SEVERITIES)}"))
    if "possible_explanations" in ticket and not [x for x in ticket["possible_explanations"] or [] if not _blank(x)]:
        found.append(_f("conflict_detected", "name at least one way the Author could resolve it"))
    affected = ticket.get("affected_chapters")
    if "affected_chapters" in ticket and (not affected or not all(isinstance(n, int) and n > 0 for n in affected)):
        found.append(_f("conflict_detected", "affected_chapters must list the chapter numbers"))
    if "automatic_correction" in ticket and ticket["automatic_correction"] != "PROHIBITED":
        found.append(_f("zero silent rewriting", "automatic_correction must be PROHIBITED"))
    if "author_decision_required" in ticket and ticket["author_decision_required"] is not True:
        found.append(_f("zero silent rewriting", "author_decision_required must be true"))
    return found


def setup_payoff(threads: list) -> list:
    """Classify each promise thread into the five defects (flagged, never auto-edited).

    A thread is {"id", "promise", "stages": {stage: chapter}, "intended": bool}; stages use SETUP_STAGES.
    """
    found, seen = [], {}
    for t in threads:
        stages, tid = t.get("stages") or {}, t.get("id")
        setup, payoff = stages.get("SETUP"), stages.get("PAYOFF")
        middle = [stages[s] for s in SETUP_STAGES[1:4] if s in stages]
        if payoff is not None and setup is None:
            found.append(_f("Orphaned Payoff", f"{tid}: paid off in chapter {payoff} with no setup"))
        if setup is not None and not t.get("intended", True):
            found.append(_f("Accidental Setup", f"{tid}: chapter {setup} makes a promise the book never meant"))
        elif setup is not None and payoff is None:
            found.append(_f("Unpaid Setup", f"{tid}: set up in chapter {setup} and never paid off"))
        if setup is not None and payoff is not None:
            if payoff < setup:
                found.append(_f("Orphaned Payoff", f"{tid}: the payoff in chapter {payoff} comes before its setup"))
            elif not [m for m in middle if setup <= m <= payoff]:
                found.append(_f("Premature Payoff", f"{tid}: paid off in chapter {payoff} with no development "
                                                    f"since its setup in chapter {setup}"))
        key = _norm(t.get("promise", ""))
        if key and setup is not None:
            if key in seen:
                found.append(_f("Redundant Setup", f"{tid}: repeats the promise already set up by {seen[key]}"))
            else:
                seen[key] = tid
    return found


def _runs(flags: list, length: int) -> list:
    out, start = [], None
    for i, on in enumerate(flags + [False]):
        if on and start is None:
            start = i
        elif not on and start is not None:
            if i - start >= length:
                out.append((start, i - 1))
            start = None
    return out


def pacing(ledger: list) -> list:
    """The Global Pacing Ledger: one row per chapter in order, every metric on 0..1 (chapter_length in words)."""
    found = []
    for i, row in enumerate(ledger, 1):
        miss = [m for m in PACING_METRICS if m not in row]
        if miss:
            found.append(_f("pacing ledger", f"chapter {i} is missing {', '.join(miss)}"))
    peak = [(r.get("conflict_intensity") or 0) >= PEAK and (r.get("emotional_intensity") or 0) >= PEAK for r in ledger]
    still = [(r.get("action_reflection_ratio") or 0) <= STILL and not r.get("character_movement") for r in ledger]
    for a, b in _runs(peak, FATIGUE_RUN):
        found.append(_f("macro fatigue", f"chapters {a + 1}–{b + 1} all run at peak intensity"))
    for a, b in _runs(still, DEAD_ZONE_RUN):
        found.append(_f("structural dead zone", f"chapters {a + 1}–{b + 1} are all reflection with no movement"))
    return found


def arc_defects(arcs: dict, chapters: int) -> list:
    """Each character's trajectory, {name: [(chapter, stage), ...]} in chapter order, against ARC_STAGES."""
    found = []
    for who, path in arcs.items():
        bad = [s for _, s in path if s not in ARC_STAGES]
        if bad:
            found.append(_f("arc ledger", f"{who}: unknown stage {bad[0]!r}"))
            continue
        idx = [ARC_STAGES.index(s) for _, s in path]
        has_break, flagged = idx[0] == ARC_STAGES.index("Break"), False
        for k in range(1, len(path)):
            (ch, stage), i, prev = path[k], idx[k], idx[k - 1]
            if stage in ("Transformation", "New State") and not has_break:
                if not flagged:
                    found.append(_f("sudden transformation", f"{who}: reaches {stage} in chapter {ch} with no Break"))
                    flagged = True
            elif i - prev > 1:
                found.append(_f("missing arc transition", f"{who}: jumps from {ARC_STAGES[prev]} to {stage} "
                                                          f"in chapter {ch}"))
            elif i < prev and stage != "Regression":
                found.append(_f("unexplained regression", f"{who}: falls back from {ARC_STAGES[prev]} to {stage} in "
                                                          f"chapter {ch}"))
            has_break = has_break or stage == "Break"
        for a, b in _runs([i == j for i, j in zip(idx, idx[1:])], STAGNANT_RUN - 1):
            found.append(_f("stagnant character", f"{who}: holds {path[a][1]} from chapter {path[a][0]} to "
                                                  f"chapter {path[b + 1][0]}"))
        if idx and idx[-1] < ARC_STAGES.index("New State"):
            seen = [ch for ch, _ in path]
            gaps = [b - a for a, b in zip(seen, seen[1:] + [chapters + 1])]
            if max(gaps) - 1 >= ABSENCE_RUN:
                found.append(_f("character disappears from own arc", f"{who}: the arc is unfinished and the "
                                                                     f"character is absent for {max(gaps) - 1} chapters"))
    return found


def _sentences(text: str) -> list:
    return [s.strip() for s in _SENTENCE.findall(text) if s.strip()]


def drift_scan(chapters: list) -> list:
    """The Frankenstein Manuscript Test's countable indicators over the assembled chapters (texts in order).

    The rest of the eleven (paragraph rhythm, voice convergence, psychic distance, exposition, scene density) are
    read by the Constructor's model; every finding routes to the Voice and Style Check, then the Rewrite.
    """
    found = []

    def lead(s):
        return " ".join(_norm(s).split()[:OPENING_WORDS])
    for kind, pick in (("repetitive chapter openings", lambda t: (_sentences(t) or [""])[0]),
                       ("formulaic chapter endings", lambda t: (_sentences(t) or [""])[-1])):
        groups = {}
        for n, text in enumerate(chapters, 1):
            key = lead(pick(text))
            if key:
                groups.setdefault(key, []).append(n)
        for key, ns in groups.items():
            if len(ns) >= REPEAT_RUN:
                found.append(_f(kind, f"chapters {', '.join(map(str, ns))} all {'open' if 'open' in kind else 'end'} "
                                      f"on {key!r}"))
    where = {}
    for n, text in enumerate(chapters, 1):
        words = _norm(text).split()
        for gram in {" ".join(words[i:i + PHRASE_WORDS]) for i in range(len(words) - PHRASE_WORDS + 1)}:
            where.setdefault(gram, []).append(n)
    for gram, ns in sorted(where.items()):
        if len(ns) >= REPEAT_RUN and ns[-1] - ns[0] >= DISTANT:
            found.append(_f("recurring favorite metaphors", f"{gram!r} recurs in chapters {', '.join(map(str, ns))}"))
    lengths = [len(_norm(t).split()) for t in chapters]
    if len(lengths) >= SYMMETRY_MIN and all(lengths):
        mean = sum(lengths) / len(lengths)
        if all(abs(x - mean) <= SYMMETRY * mean for x in lengths):
            found.append(_f("artificial chapter symmetry", f"all {len(lengths)} chapters are within "
                                                           f"{SYMMETRY:.0%} of {round(mean)} words"))
    return found


def check_package(package: dict, conflicts: list, drift: list) -> list:
    """The 14-artifact Book Package: every artifact present, every open conflict escalated, drift reported."""
    found = [_f("book package", f"{a} is missing") for a in PACKAGE if _blank(package.get(a))]
    issues = package.get("Unresolved Issues") or []
    named = {_norm(i.get("conflict", "")) for i in issues if isinstance(i, dict)}
    for c in conflicts:
        if _norm(c.get("conflict", "")) not in named:
            found.append(_f("book package", f"the conflict from {c.get('source')} is not in Unresolved Issues"))
    if drift and _blank(package.get("Voice Drift Report")):
        found.append(_f("book package", "assembly drift was found but the Voice Drift Report is empty"))
    return found


def hand_off(drift: list) -> dict:
    """Assembly drift goes to the Voice and Style Check, then the Rewrite; the Constructor re-validates after."""
    return {"route": list(REMEDIATION) if drift else [], "findings": drift, "rewrite_by_constructor": False,
            "revalidate": bool(drift)}

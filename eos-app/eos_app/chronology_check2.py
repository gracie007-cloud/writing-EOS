"""Chronology Check 2's blind pass and Conflict Merger (D105, the restructured Chronology Check 2 page, 2026-12-12).

The Continuity Check (33) is the post-draft, independent, adversarial second pass: after rebuilding the chronology
from the draft and the canon, what did the first checker miss? It runs on a different model family from the Timeline
Check (30) on purpose, so the second pass is a real audit rather than the same reasoning twice.

Two steps keep it independent. In step A it reconstructs the chronology without the Timeline Check's verdicts; code
refuses step A any input that carries them. In step B a deterministic Conflict Merger lines up both passes'
findings and gives each one of five outcomes: AGREEMENT (both flagged it, the highest-confidence defect), NEW FINDING
(only Check 2 found it), DISAGREEMENT (they differ on whether, or why), FALSE POSITIVE (Check 2 disproved a Check 1
alert with a quote), UNRESOLVED (neither can settle it, so the Author rules).

Every ticket cites Scene A and Scene B verbatim (the Master Timeline may stand as Scene B), carries an evidential
confidence from 0 to 1 that measures textual grounding and is never a literary grade, names the decision the Author
must make, and may carry a non-destructive fix note that is never applied: automatic_fix is PROHIBITED. The page's
short tags (CONFIRMED, PROBABLE, AMBIGUOUS, INTENTIONAL) are aliases of eos_app.chronology's five classes.
Judgement on every finding stays with the checkers' models (P8). A finding is {"check", "description"}.
"""
from __future__ import annotations

import re

from eos_app.chronology import CLASSES, ISSUE_ID, SEVERITIES
from eos_app.plot_scene_brief import GateRefused, _blank, _f, _norm

LABEL = "blind reconstruction, conflict merger and evidence tickets"

TYPES = ("Hidden Contradiction", "Duration", "Character State", "Information", "Causal", "Implicit Cue")
CHARACTER_STATES = ("age", "location", "relationship status", "employment", "physical condition", "knowledge",
                    "possession", "legal status")
MICRO_AUDITS = ("implicit time indicators", "dialogue and memory references", "travel and action mechanics",
                "sequential micro-errors")
OUTCOMES = ("AGREEMENT", "DISAGREEMENT", "NEW FINDING", "FALSE POSITIVE", "UNRESOLVED")
PRIORITY = {"AGREEMENT": "Critical", "NEW FINDING": "High", "DISAGREEMENT": "High", "FALSE POSITIVE": "Low",
            "UNRESOLVED": "Author ruling"}
ALIASES = {"CONFIRMED": "CONFIRMED ERROR", "PROBABLE": "PROBABLE ERROR", "AMBIGUOUS": "AMBIGUITY",
           "INTENTIONAL": "INTENTIONAL DEVICE", "UNRESOLVED": "UNRESOLVED"}
FIX = "PROHIBITED"
TICKET = ("issue_id", "type", "severity", "merger_status", "evidence", "conflict_summary", "classification",
          "evidential_confidence", "required_author_decision", "automatic_fix")
STEP_A = ("manuscript", "canonical_timeline", "character_timelines", "world_timeline", "story_bible")
CHECK1_KEYS = ("check1_results", "check1_issues", "check1_verdicts")
_LOC = re.compile(r"\b(ch(apter)?\.?\s*\d+|master timeline)", re.I)


def canonical(tag: str) -> str:
    """A class or its short alias, as eos_app.chronology's canonical class."""
    t = (tag or "").strip().upper()
    if t in CLASSES:
        return t
    if t in ALIASES:
        return ALIASES[t]
    raise ValueError(f"{tag!r} is not a temporal confidence class or alias")


def step_a(inputs: dict) -> dict:
    """The blind reconstruction's inputs: the draft and the canon, never the first checker's verdicts."""
    leaked = [k for k in inputs if k in CHECK1_KEYS]
    if leaked:
        raise GateRefused(f"step A is blind: remove {', '.join(leaked)} until the Conflict Merger")
    missing = [k for k in ("manuscript", "canonical_timeline") if _blank(inputs.get(k))]
    if missing:
        raise GateRefused(f"step A needs {', '.join(missing)}")
    unknown = set(inputs) - set(STEP_A)
    if unknown:
        raise GateRefused(f"step A takes only {', '.join(STEP_A)}; got {', '.join(sorted(unknown))}")
    return {"inputs": dict(inputs), "blind": True}


def check_ticket(t: dict) -> list:
    """A chronology_check_2_ticket: its fields, both scenes cited verbatim, a 0-1 grounding, no automatic fix."""
    where = t.get("issue_id") or "a ticket"
    found = [_f("ticket", f"{where} is missing {k}") for k in TICKET if _blank(t.get(k)) and k != "evidential_confidence"]
    if t.get("issue_id") and not ISSUE_ID.match(t["issue_id"]):
        found.append(_f("ticket", f"{t['issue_id']} is not a C-### id"))
    if t.get("type") and t["type"] not in TYPES:
        found.append(_f("ticket", f"{where}: {t['type']!r} is not a hunt target"))
    if t.get("severity") and t["severity"] not in SEVERITIES:
        found.append(_f("ticket", f"{where}: severity {t['severity']!r} is not LOW, MEDIUM or HIGH"))
    if t.get("merger_status") and t["merger_status"] not in OUTCOMES:
        found.append(_f("ticket", f"{where}: {t['merger_status']!r} is not a merger outcome"))
    if t.get("classification"):
        try:
            canonical(t["classification"])
        except ValueError as e:
            found.append(_f("ticket", f"{where}: {e}"))
    c = t.get("evidential_confidence")
    if not isinstance(c, (int, float)) or isinstance(c, bool) or not 0 <= c <= 1:
        found.append(_f("grounding", f"{where}: evidential_confidence must be a number from 0 to 1"))
    ev = t.get("evidence") or {}
    for side, field in (("scene_a", "claim"), ("scene_b", "established_fact")):
        s = ev.get(side) or {}
        loc = s.get("location_in_text") or ""
        if _blank(s.get(field)) or not _LOC.search(loc) or (side == "scene_a" and not s.get("quote")):
            found.append(_f("evidence", f"{where}: {side} needs a chapter location"
                                        f"{' and a verbatim quote' if side == 'scene_a' else ''} and its {field}"))
    if t.get("automatic_fix") != FIX:
        found.append(_f("no fix", f"{where}: automatic_fix must be {FIX}"))
    if t.get("type") == "Character State" and (t.get("state") or "") not in CHARACTER_STATES:
        found.append(_f("ticket", f"{where}: a character-state ticket names one of the eight states"))
    return found


def _key(f: dict) -> tuple:
    return (_norm(f.get("subject") or ""), tuple(sorted(_norm(s) for s in f.get("scenes") or [])))


def merge(check1: list, check2: list) -> list:
    """The deterministic Conflict Merger: one outcome per finding of either pass.

    A finding is {id, subject, scenes, classification, cause?}; a Check 2 finding may name Check 1 ids it
    `disproves` (with a `quote`). Findings match on subject and scenes.
    """
    out = []
    by_key = {}
    for f in check1:
        by_key.setdefault(_key(f), f)
    disproved = {}
    for g in check2:
        for cid in g.get("disproves") or []:
            disproved[cid] = g
    matched = set()
    for g in check2:
        if g.get("disproves"):
            continue
        f = by_key.get(_key(g))
        gc = canonical(g["classification"])
        if f is None:
            status = "UNRESOLVED" if gc in ("AMBIGUITY", "UNRESOLVED") else "NEW FINDING"
            out.append({"check1": None, "check2": g["id"], "outcome": status})
            continue
        matched.add(f["id"])
        fc = canonical(f["classification"])
        if gc in ("AMBIGUITY", "UNRESOLVED") and fc in ("AMBIGUITY", "UNRESOLVED"):
            status = "UNRESOLVED"
        elif fc == gc and _norm(f.get("cause") or "") == _norm(g.get("cause") or ""):
            status = "AGREEMENT"
        else:
            status = "DISAGREEMENT"
        out.append({"check1": f["id"], "check2": g["id"], "outcome": status})
    for f in check1:
        if f["id"] in matched:
            continue
        g = disproved.get(f["id"])
        if g and g.get("quote"):
            out.append({"check1": f["id"], "check2": g["id"], "outcome": "FALSE POSITIVE"})
        else:
            out.append({"check1": f["id"], "check2": None, "outcome": "UNRESOLVED"})
    for m in out:
        m["priority"] = PRIORITY[m["outcome"]]
    order = {o: i for i, o in enumerate(("AGREEMENT", "NEW FINDING", "DISAGREEMENT", "UNRESOLVED", "FALSE POSITIVE"))}
    return sorted(out, key=lambda m: order[m["outcome"]])


def review(merged: list, tickets: list) -> dict:
    """What goes where after the merge: the Author sees every open item; nothing is fixed automatically.

    Confirmed or probable errors the Author approves go to the Rewrite (35); false positives are logged and closed.
    """
    problems = [p for t in tickets for p in check_ticket(t)]
    if problems:
        raise GateRefused("tickets: " + "; ".join(p["description"] for p in problems))
    author = [m for m in merged if m["outcome"] != "FALSE POSITIVE"]
    dismissed = [m for m in merged if m["outcome"] == "FALSE POSITIVE"]
    errors = [t["issue_id"] for t in tickets
              if canonical(t["classification"]) in ("CONFIRMED ERROR", "PROBABLE ERROR")]
    return {"author": author, "dismissed": dismissed, "rewrite_after_approval": errors, "to": "35" if errors else None,
            "automatic_fix": FIX}


def discrepancy_log(tickets: list) -> list:
    """The companion table: one row per ticket, with the fix note marked illustrative."""
    rows = []
    for t in tickets:
        ev = t.get("evidence") or {}
        rows.append({"Issue ID": t["issue_id"],
                     "Location in Text": f"{ev.get('scene_a', {}).get('location_in_text', '')} vs. "
                                         f"{ev.get('scene_b', {}).get('location_in_text', '')}",
                     "Issue Type": f"{t['type']} ({t['severity']})", "The Conflict": t["conflict_summary"],
                     "Non-Destructive Fix Note": t.get("non_destructive_fix_note") or "",
                     "Applied": False})
    return rows

"""The Chronology Checker's ledger and tickets (D104, the restructured Chronology Checker page, 2026-12-12, the Author).

The page splits chronology into two passes. Chronology Check 1 is the Timeline Check (30): before drafting, on the
scene briefs, it asks whether the temporal propositions can all be true at once; corrections go to the Scene Plan
Fix (31). Chronology Check 2 is the Continuity Check (33): after drafting, it checks the draft against the whole
manuscript and the Story Bible; errors go to the Rewrite (35) and its ledger goes to Book Assembly (NEW-48) as the
Chronology Gate and Chronology Ledger artifact.

The governing law: do not ask the model to remember the chronology. Code keeps it, and the model reasons over it.
This module is the deterministic part of the four-stage pipeline:
  1. temporal_assertion records (nine fields, confidence Explicit/Inferred/Ambiguous), read from the text by a model;
  2. the resolver: story order, kept apart from narrative order, so a flashback is a divergence, never an error;
  3. the audit checks code can do (object lifecycle, knowledge before discovery, cause after effect, one character in
     two places at once), the chronology_audit_report's shape and the timeline integrity ratio;
  4. the Author Decision Gate: Intentional, Erroneous, Deliberately Concealed or Unresolved.
The dates, ages, elapsed time and travel sums stay in eos_app.canon_math. The Author's chronology is canon: nothing
here repairs text (automatic_rewrite PROHIBITED), and judgement on every domain stays with the checkers' models (P8).
A finding is {"check", "description"}.
"""
from __future__ import annotations

import re
from datetime import date

from eos_app.plot_scene_brief import GateRefused, _blank, _f

LABEL = "temporal assertions, story-order ledger and audit tickets"

ASSERTION = ("event", "date", "time", "duration", "relative_position", "character", "location", "source_scene",
             "confidence")
ASSERTION_REQUIRED = ("event", "source_scene", "confidence")
CONFIDENCE = ("Explicit", "Inferred", "Ambiguous")
DOMAINS = ("Absolute", "Relative", "Character", "Object", "Knowledge", "Travel-Time", "Causal", "Flashback")
CHARACTER_ATTRIBUTES = ("age", "birth", "marriage", "death", "education", "employment", "relationships", "injuries",
                        "pregnancies", "travel", "imprisonment", "disappearances", "previous encounters")
OBJECT_STATES = ("creation", "possession", "transfer", "discovery", "destruction")
CLASSES = ("CONFIRMED ERROR", "PROBABLE ERROR", "AMBIGUITY", "INTENTIONAL DEVICE", "UNRESOLVED")
SEVERITIES = ("LOW", "MEDIUM", "HIGH")
SEVERITY_FOR = {"CONFIRMED ERROR": {"HIGH"}, "PROBABLE ERROR": {"MEDIUM", "HIGH"}, "AMBIGUITY": {"LOW"},
                "INTENTIONAL DEVICE": {"LOW"}, "UNRESOLVED": set(SEVERITIES)}
STATUS = ("PASS", "WARNING", "ERROR")
DECISIONS = {"Intentional": "INTENTIONAL DEVICE", "Erroneous": "CONFIRMED ERROR",
             "Deliberately Concealed": "INTENTIONAL DEVICE", "Unresolved": "UNRESOLVED"}
REWRITE = "PROHIBITED"
REPORT = ("status", "timeline_integrity_ratio", "reconstructed_linear_timeline", "issues")
ISSUE = ("issue_id", "domain", "severity", "temporal_confidence", "chapter_or_scene", "established_canon",
         "current_scene_claim", "conflict_delta", "classification", "automatic_rewrite")
ISSUE_ID = re.compile(r"^C-\d{3}$")
ROUTES = {"pre_draft": "31", "post_draft": "35"}
LEDGER_TO = "NEW-48"

_DAY = re.compile(r"^day\s+(\d+)$", re.I)
_TIME = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


def check_assertion(a: dict) -> list:
    """One temporal_assertion: its nine fields, the required ones filled, a known confidence."""
    where = a.get("source_scene") or "an assertion"
    found = [_f("assertion", f"{where}: unknown fields {', '.join(sorted(set(a) - set(ASSERTION)))}")] \
        if set(a) - set(ASSERTION) else []
    missing = [k for k in ASSERTION_REQUIRED if _blank(a.get(k))]
    if missing:
        found.append(_f("assertion", f"{where} is missing {', '.join(missing)}"))
    if a.get("confidence") and a["confidence"] not in CONFIDENCE:
        found.append(_f("assertion", f"{where}: confidence {a['confidence']!r} is not Explicit, Inferred or Ambiguous"))
    if a.get("time") and not _TIME.match(a["time"]) and a.get("confidence") == "Explicit":
        found.append(_f("assertion", f"{where}: an Explicit time must be HH:MM, got {a['time']!r}"))
    return found


def story_time(a: dict):
    """A sortable story time from the resolved date ('Day N' or YYYY-MM-DD) and an HH:MM time; None if unplaced."""
    d = (a.get("date") or "").strip()
    if not d:
        return None
    m = _DAY.match(d)
    day = int(m.group(1)) if m else date.fromisoformat(d).toordinal()
    t = _TIME.match(a.get("time") or "")
    return (day, int(t.group(1)) * 60 + int(t.group(2)) if t else -1)


def resolve(assertions: list) -> dict:
    """Stage 2: the Chronology Ledger in story order, apart from narrative order (the list's order).

    An assertion with no resolved date stays unplaced (for the Author), never guessed. A placed event that the text
    presents after an event later in story time is a narrative-order divergence: a flashback, not an error.
    """
    placed = [(story_time(a), n, a) for n, a in enumerate(assertions) if story_time(a) is not None]
    placed.sort(key=lambda x: (x[0], x[1]))
    ledger = [{"story_order_index": i + 1, "narrative_index": n + 1, "day_or_date": a.get("date"),
               "time": a.get("time") or "", "event": a.get("event"), "character": a.get("character") or "",
               "location": a.get("location") or "", "source_scene": a.get("source_scene")}
              for i, (_, n, a) in enumerate(placed)]
    divergent = []
    latest = None
    for st, n, a in sorted(placed, key=lambda x: x[1]):
        if latest is not None and st < latest:
            divergent.append(a.get("source_scene"))
        latest = st if latest is None or st > latest else latest
    return {"ledger": ledger, "unplaced": [a.get("source_scene") for a in assertions if story_time(a) is None],
            "narrative_divergence": divergent}


def audit(events: list) -> list:
    """The checks code can make on resolved events (each with a story `at` (day, minute) and a `scene`).

    kind 'object' (object, state), 'learns' / 'knows' (character, fact), 'caused_by' (id of the cause), and every
    event with a character and a location (one person, two places, one moment).
    """
    found = []
    order = sorted(events, key=lambda e: tuple(e["at"]))
    by_id = {e["id"]: e for e in events if e.get("id")}
    gone = {}
    for e in order:
        if e.get("kind") == "object":
            obj, state = e["object"], e["state"]
            if state not in OBJECT_STATES:
                found.append(_f("Object", f"{e['scene']}: {state!r} is not an object state"))
            elif state == "destruction":
                gone[obj] = e["scene"]
            elif state == "creation":
                gone.pop(obj, None)
            elif obj in gone:
                found.append(_f("Object", f"{e['scene']}: {obj} is in {state} after it was destroyed in {gone[obj]}"))
    learned = {}
    for e in order:
        if e.get("kind") == "learns":
            learned.setdefault((e["character"], e["fact"]), e)
    for e in order:
        if e.get("kind") == "knows":
            first = learned.get((e["character"], e["fact"]))
            if first is None or tuple(first["at"]) > tuple(e["at"]):
                when = f"first learned in {first['scene']}" if first else "never learned"
                found.append(_f("Knowledge", f"{e['scene']}: {e['character']} knows '{e['fact']}', {when}"))
    for e in order:
        cause = by_id.get(e.get("caused_by")) if e.get("caused_by") else None
        if e.get("caused_by") and cause is None:
            found.append(_f("Causal", f"{e['scene']}: its cause {e['caused_by']} is not in the ledger"))
        elif cause and tuple(cause["at"]) > tuple(e["at"]):
            found.append(_f("Causal", f"{e['scene']} is caused by {cause['scene']}, which happens later in story time"))
    where = {}
    for e in order:
        if e.get("character") and e.get("location") and e.get("kind") not in ("learns", "knows"):
            key = (e["character"], tuple(e["at"]))
            if key in where and where[key][0] != e["location"]:
                found.append(_f("Travel-Time", f"{e['character']} is at {where[key][0]} ({where[key][1]}) and "
                                               f"{e['location']} ({e['scene']}) at the same moment"))
            where.setdefault(key, (e["location"], e["scene"]))
    return found


def integrity_ratio(total: int, inconsistent: int) -> str:
    """Verified consistent assertions over all extracted assertions: a count, never a quality score."""
    if total <= 0 or not 0 <= inconsistent <= total:
        raise ValueError("the ratio needs at least one assertion and no more inconsistencies than assertions")
    return f"{round(100 * (total - inconsistent) / total)}%"


def status(issues: list) -> str:
    """ERROR on a confirmed error or a HIGH issue; WARNING while anything is open; otherwise PASS."""
    if any(i.get("temporal_confidence") == "CONFIRMED ERROR" or i.get("severity") == "HIGH" for i in issues):
        return "ERROR"
    if any(i.get("temporal_confidence") != "INTENTIONAL DEVICE" for i in issues):
        return "WARNING"
    return "PASS"


def check_report(report: dict) -> list:
    """The chronology_audit_report: shape, ids, the class-severity map, no rewrite, a status the issues support."""
    found = [_f("report", f"chronology_audit_report is missing {k}") for k in REPORT if k not in report]
    if found:
        return found
    seen = set()
    for i in report["issues"]:
        iid = i.get("issue_id")
        where = iid or "an issue"
        missing = [k for k in ISSUE if _blank(i.get(k))]
        if missing:
            found.append(_f("issue", f"{where} is missing {', '.join(missing)}"))
        if iid and not ISSUE_ID.match(iid):
            found.append(_f("issue", f"{iid} is not a C-### id"))
        if iid in seen:
            found.append(_f("issue", f"{iid} appears twice"))
        seen.add(iid)
        if i.get("domain") and i["domain"] not in DOMAINS:
            found.append(_f("issue", f"{where}: {i['domain']!r} is not one of the eight domains"))
        cls, sev = i.get("temporal_confidence"), i.get("severity")
        if cls and cls not in CLASSES:
            found.append(_f("issue", f"{where}: {cls!r} is not a temporal confidence class"))
        elif cls and sev and sev not in SEVERITY_FOR[cls]:
            found.append(_f("severity", f"{where}: {cls} cannot be {sev}"))
        if i.get("automatic_rewrite") != REWRITE:
            found.append(_f("no rewrite", f"{where}: automatic_rewrite must be {REWRITE}"))
        if i.get("domain") == "Flashback" and cls in ("CONFIRMED ERROR", "PROBABLE ERROR") and \
                _blank(i.get("underlying_conflict")):
            found.append(_f("flashback", f"{where} faults a flashback without naming the underlying story-order "
                                         "conflict"))
    if report["status"] not in STATUS:
        found.append(_f("report", f"status {report['status']!r} is not PASS, WARNING or ERROR"))
    elif not found and report["status"] != status(report["issues"]):
        found.append(_f("status", f"status {report['status']} does not match the issues ({status(report['issues'])})"))
    return found


def route(report: dict, stage: str) -> dict:
    """Errors go to the Scene Plan Fix before drafting or to the Rewrite after; open questions go to the Author."""
    if stage not in ROUTES:
        raise ValueError(f"stage must be one of {', '.join(ROUTES)}")
    problems = check_report(report)
    if problems:
        raise GateRefused("chronology_audit_report: " + "; ".join(p["description"] for p in problems))
    issues = report["issues"]
    errors = [i["issue_id"] for i in issues if i["temporal_confidence"] in ("CONFIRMED ERROR", "PROBABLE ERROR")]
    author = [i["issue_id"] for i in issues if i["temporal_confidence"] in ("AMBIGUITY", "UNRESOLVED")]
    return {"status": report["status"], "to": [ROUTES[stage]] if errors else [], "fix": errors, "author": author,
            "ledger_to": LEDGER_TO if stage == "post_draft" else None, "automatic_rewrite": REWRITE}


def decide(issue: dict, decision: str) -> dict:
    """Stage 4: the Author classifies a finding; the auditor never does it for them."""
    if decision not in DECISIONS:
        raise ValueError(f"the Author's decision must be one of {', '.join(DECISIONS)}")
    cls = DECISIONS[decision]
    sev = "HIGH" if cls == "CONFIRMED ERROR" else ("LOW" if cls == "INTENTIONAL DEVICE" else issue.get("severity"))
    return dict(issue, temporal_confidence=cls, severity=sev, author_decision=decision, automatic_rewrite=REWRITE)

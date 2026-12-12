"""The Voice and Style Check's mechanical parts (D103, the restructured Style Check & Drift Detector page, 2026-12-12).

The Voice and Style Check (34) is the custodian of voice. Per chapter, after First Draft, it asks one question: is
this the writing this project is supposed to sound like? It audits and never rewrites: automatic_rewrite is
PROHIBITED on every finding, and any minimal polish it shows is illustrative only. Authorial style is kept apart
from genre convention. The reference is a three-layer hierarchy (A pen name, B project, C scene); an intentional
Layer C override is exempt from drift, never a finding. The spec is exemplar-first: 3 to 10 approved exemplars.

Code holds what can be counted. Seven evaluation domains each get Consistent, Drift Detected or Violation. The
10-axis drift vector compares a 1-10 baseline with the observed value and flags drift at a gap of 2 or more (1 is
tolerance); the values are descriptive, never quality scores. The style_audit_report has a fixed shape: conformance
HIGH/MODERATE/LOW, a PASS/MINOR DRIFT/MAJOR DRIFT verdict, findings S-### with Low/Medium/High severity. The line
scan names filter words, three subject-verb-object sentences in a row, three sentences opening on one word, and
stock phrasing (clichés and AI tropes). Routing: PASS goes on; MINOR DRIFT raises tickets for the Author; MAJOR DRIFT
blocks, goes to the Rewrite (35) and needs a second Style Check. It also takes the Book Constructor's voice-drift
escalations (NEW-48). Judgement on every domain stays with the checker's model (P8). A finding is
{"check", "description"}.
"""
from __future__ import annotations

import re

from eos_app.plot_scene_brief import GateRefused, _blank, _f, _norm

LABELS = ("drift vector and style audit report", "line scans and drift routing")

QUESTION = "Is this the writing this project is supposed to sound like?"
LAYERS = ("A", "B", "C")                   # pen name, project, scene; C overrides are intentional and exempt
EXEMPLARS = (3, 10)
DOMAINS = ("Narrative Voice", "Sentence Architecture", "Diction", "Imagery", "Dialogue", "Emotional Expression",
           "Narrative Distance")
DOMAIN_STATUS = ("Consistent", "Drift Detected", "Violation")
DISTANCES = ("DISTANT", "CLOSE", "DEEP")
AXES = ("narrative_distance", "sentence_variation", "metaphor_density", "dialogue_density", "emotional_exposition",
        "sensory_detail", "interior_monologue", "adjective_density", "formality", "humor")
SCALE = (1, 10)
DRIFT_GAP = 2                              # a gap of 1 is tolerance
CONFORMANCE = ("HIGH", "MODERATE", "LOW")
VERDICTS = ("PASS", "MINOR DRIFT", "MAJOR DRIFT")
SEVERITIES = ("Low", "Medium", "High")
REWRITE = "PROHIBITED"
REPORT = ("overall_conformance", "routing_verdict", "intentional_scene_overrides", "drift_vector", "domain_summary",
          "findings")
FINDING = ("finding_id", "domain", "severity", "evidence", "reference", "observation", "automatic_rewrite")
FINDING_ID = re.compile(r"^S-\d{3}$")
MAJOR_AXES = 3                             # three drifting axes at once read as a different voice

FILTER_WORDS = ("noticed", "saw", "felt", "heard", "realized", "watched", "seemed", "wondered", "knew")
STOCK = ("let out a breath", "letting out a breath", "released a breath she didn't know",
         "released a breath he didn't know", "eyes widening", "eyes widened", "a shiver ran down",
         "heart pounding in", "time seemed to stop", "a wave of", "the weight of the world", "palpable tension",
         "something shifted", "in that moment", "jaw clenched", "a testament to")
SVO_RUN = 3
STARTER_RUN = 3

_SENT = re.compile(r"[^.!?]+[.!?]+|[^.!?]+$")
_WORD = re.compile(r"[a-z']+")
_PRONOUN = {"he", "she", "they", "i", "we", "it", "you"}
_SUBORDINATE = {"when", "while", "after", "before", "because", "if", "as", "although", "though", "since", "until"}

ROUTES = {"PASS": [], "MINOR DRIFT": [], "MAJOR DRIFT": ["35", "34"]}


def check_spec(spec: dict) -> list:
    """The style spec: every layer present, Layer B or A as the reference, and 3 to 10 approved exemplars."""
    found = []
    layers = spec.get("layers") or {}
    for layer in ("A", "B"):
        if _blank(layers.get(layer)):
            found.append(_f("reference hierarchy", f"Layer {layer} is missing from the style reference"))
    extra = set(layers) - set(LAYERS)
    if extra:
        found.append(_f("reference hierarchy", f"unknown layers: {', '.join(sorted(extra))}"))
    ex = [e for e in spec.get("exemplars") or [] if e.get("approved")]
    lo, hi = EXEMPLARS
    if not lo <= len(ex) <= hi:
        found.append(_f("exemplars", f"{len(ex)} approved exemplars; the spec needs {lo} to {hi}"))
    if spec.get("genre_convention_as_style"):
        found.append(_f("style vs genre", "a genre convention is listed as authorial style"))
    return found


def drift_vector(baseline: dict, observed: dict, overrides=()) -> list:
    """The ten axes: baseline against observed, drift at a gap of DRIFT_GAP; Layer C overrides are exempt."""
    lo, hi = SCALE
    out = []
    for axis in AXES:
        b, o = baseline.get(axis), observed.get(axis)
        for name, v in (("baseline", b), ("observed", o)):
            if not isinstance(v, int) or isinstance(v, bool) or not lo <= v <= hi:
                raise ValueError(f"{axis}: {name} must be a whole number from {lo} to {hi}, got {v!r}")
        exempt = axis in overrides
        out.append({"axis": axis, "baseline": b, "observed": o, "delta": o - b,
                    "drift_flag": abs(o - b) >= DRIFT_GAP and not exempt, "exempt": exempt})
    return out


def verdict(vector: list, domain_summary: dict, findings: list) -> str:
    """The routing verdict the counts support: MAJOR on a Violation, a High finding or three drifting axes."""
    drifting = sum(1 for a in vector if a["drift_flag"])
    status = set(domain_summary.values())
    sev = {f.get("severity") for f in findings}
    if "Violation" in status or "High" in sev or drifting >= MAJOR_AXES:
        return "MAJOR DRIFT"
    if drifting or "Drift Detected" in status or "Medium" in sev:
        return "MINOR DRIFT"
    return "PASS"


def check_report(report: dict) -> list:
    """The style_audit_report: shape, values, ids, no automatic rewrite, overrides not cited, verdict supported."""
    found = []
    for k in REPORT:
        if k not in report:
            found.append(_f("report", f"style_audit_report is missing {k}"))
    if found:
        return found
    if report["overall_conformance"] not in CONFORMANCE:
        found.append(_f("report", f"overall_conformance {report['overall_conformance']!r} is not one of "
                                  f"{', '.join(CONFORMANCE)}"))
    if report["routing_verdict"] not in VERDICTS:
        found.append(_f("report", f"routing_verdict {report['routing_verdict']!r} is not one of {', '.join(VERDICTS)}"))
    ds = report["domain_summary"]
    if set(ds) != set(DOMAINS):
        found.append(_f("domains", "the domain summary must cover exactly the seven domains"))
    for d, s in ds.items():
        if s not in DOMAIN_STATUS:
            found.append(_f("domains", f"{d}: {s!r} is not one of {', '.join(DOMAIN_STATUS)}"))
    vector = report["drift_vector"]
    if [a.get("axis") for a in vector] != list(AXES):
        found.append(_f("drift vector", "the drift vector must hold the ten axes in order"))
    overrides = {o.get("axis") for o in report["intentional_scene_overrides"] or []}
    seen = set()
    for f in report["findings"]:
        fid = f.get("finding_id")
        where = fid or "a finding"
        missing = [k for k in FINDING if _blank(f.get(k))]
        if missing:
            found.append(_f("finding", f"{where} is missing {', '.join(missing)}"))
        if fid and not FINDING_ID.match(fid):
            found.append(_f("finding", f"{fid} is not an S-### id"))
        if fid in seen:
            found.append(_f("finding", f"{fid} appears twice"))
        seen.add(fid)
        if f.get("severity") and f["severity"] not in SEVERITIES:
            found.append(_f("finding", f"{where}: severity {f['severity']!r} is not Low, Medium or High"))
        if f.get("automatic_rewrite") != REWRITE:
            found.append(_f("no rewrite", f"{where}: automatic_rewrite must be {REWRITE}"))
        if f.get("axis") and f["axis"] in overrides:
            found.append(_f("intentional override", f"{where} faults {f['axis']}, an intentional Layer C override"))
        if f.get("domain") and f["domain"] not in DOMAINS:
            found.append(_f("finding", f"{where}: {f['domain']!r} is not one of the seven domains"))
    if not found and report["routing_verdict"] != verdict(vector, ds, report["findings"]):
        found.append(_f("verdict", f"routing_verdict {report['routing_verdict']} does not match the findings "
                                   f"({verdict(vector, ds, report['findings'])})"))
    return found


def _sentences(text: str) -> list:
    return [s.strip() for s in _SENT.findall(text) if s.strip()]


def _svo(sentence: str) -> bool:
    """A plain subject-verb-object sentence: a pronoun or name subject first, short, no subordinate opener."""
    w = _WORD.findall(sentence.lower())
    if not 3 <= len(w) <= 12 or w[0] in _SUBORDINATE or "," in sentence:
        return False
    first = sentence.split()[0].strip("\"'“")
    return w[0] in _PRONOUN or (first[:1].isupper() and w[0] not in ("the", "a", "an"))


def line_scan(text: str) -> list:
    """Filter words, runs of SVO sentences, runs of one sentence starter, and stock phrasing."""
    found = []
    low = text.lower()
    words = _WORD.findall(low)
    for fw in FILTER_WORDS:
        n = words.count(fw)
        if n:
            found.append(_f("filter word", f"'{fw}' appears {n} time{'s' if n > 1 else ''}"))
    sents = _sentences(text)
    run = 0
    for i, s in enumerate(sents):
        run = run + 1 if _svo(s) else 0
        if run == SVO_RUN:
            found.append(_f("rhythm monotony", f"sentences {i - SVO_RUN + 2}–{i + 1} are {SVO_RUN} plain "
                                               "subject-verb-object sentences in a row"))
    starters = [(_WORD.findall(s.lower()) or [""])[0] for s in sents]
    start = 0
    for i in range(1, len(starters) + 1):
        if i == len(starters) or starters[i] != starters[start]:
            if starters[start] and i - start >= STARTER_RUN:
                found.append(_f("repeated starter", f"sentences {start + 1}–{i} all open on '{starters[start]}'"))
            start = i
    norm = _norm(text)
    for phrase in STOCK:
        if _norm(phrase) in norm:
            found.append(_f("stock phrasing", f"'{phrase}' is a cliché or AI trope"))
    return found


def route(report: dict, recheck: bool = False) -> dict:
    """PASS goes on; MINOR DRIFT raises Author tickets; MAJOR DRIFT blocks, goes to the Rewrite and a second check.

    A MAJOR DRIFT on the second Style Check goes to the Author rather than looping again.
    """
    problems = check_report(report)
    if problems:
        raise GateRefused("style_audit_report: " + "; ".join(p["description"] for p in problems))
    v = report["routing_verdict"]
    tickets = [f["finding_id"] for f in report["findings"]] if v == "MINOR DRIFT" else []
    if v == "MAJOR DRIFT" and recheck:
        return {"verdict": v, "blocks": True, "to": [], "author": True, "tickets": [], "automatic_rewrite": REWRITE}
    return {"verdict": v, "blocks": v == "MAJOR DRIFT", "to": list(ROUTES[v]), "author": v == "MINOR DRIFT",
            "tickets": tickets, "automatic_rewrite": REWRITE}


def take_escalation(handoff: dict) -> dict:
    """The Book Constructor's voice-drift hand-off (book_constructor.hand_off) opens a whole-manuscript check."""
    if handoff.get("rewrite_by_constructor"):
        raise GateRefused("the Book Constructor never rewrites prose")
    route_ = handoff.get("route") or []
    if not route_ or route_[0] != "34":
        raise GateRefused("the hand-off is not routed to the Voice and Style Check")
    return {"scope": "manuscript", "findings": list(handoff.get("findings") or []), "then": route_[1:]}

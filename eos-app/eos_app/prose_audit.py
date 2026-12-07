"""Prose Structural Audit checks and prose metrics (D78, the restructured Prose Structural Auditor page).

Structure Check (NEW-44) audits how a drafted chapter is built, at paragraph, passage, scene and manuscript level, and
never rewrites it. Each finding carries ten fields (location, finding, evidence, classification, severity, reader
impact, narrative impact, the smallest effective intervention, confidence, approval status) and stays diagnostic until
the Author decides. This module holds the parts that need no model:

* the rhythm and density telemetry the page assigns to code (sentence length and its spread, paragraph density, the
  dialogue-to-narration ratio), which the report's own numbers must match;
* the report checks: read-only mode, the ten fields and their vocabularies, quoted evidence that really is in the
  draft, no rewritten text smuggled into a recommendation, a possible intentional-style finding never Confirmed, and
  no finding re-raised where the Author has logged an approved style exception;
* the Author's decisions: accepted (or modified) findings become items for the Rewrite's Controlled Revision
  Contract, intentional ones become logged style exceptions, rejected ones go nowhere.
"""

from __future__ import annotations

import re
import statistics

LABELS = ("structural audit report checks", "prose rhythm and density metrics")
SCOPES = ("scene", "chapter", "act", "full_manuscript")
CLASSES = ("Flow", "Sequencing", "Redundancy", "Information", "Pacing", "Coherence", "Emphasis")
SEVERITIES = ("Critical", "Major", "Moderate", "Minor", "Observation")
CONFIDENCE = ("Confirmed", "Probable", "Interpretive")
STYLE_CHECK = ("CONFIRMED_STRUCTURAL_ISSUE", "POSSIBLE_INTENTIONAL_STYLE_VERIFY_WITH_FABLE")
PENDING = "DIAGNOSTIC_ONLY_PENDING_AUTHOR"
MODE = "READ_ONLY_DIAGNOSTIC"
FIELDS = ("location", "finding", "evidence", "classification", "severity", "reader_impact", "narrative_impact",
          "recommendation_smallest_effective_intervention", "confidence", "approval_status")
DECISIONS = ("accept", "reject", "intentional", "modify")

_QUOTED = re.compile(r'"([^"]+)"|“([^”]+)”')
_SENTENCE_END = re.compile(r'(?<=[.!?…])["”’)]*\s+')
_WORD = re.compile(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*")


def _norm(s: str) -> str:
    s = s.replace("“", '"').replace("”", '"').replace("’", "'").replace("‘", "'")
    return re.sub(r"\s+", " ", s).strip()


def _blank(v) -> bool:
    return v is None or (isinstance(v, (str, list, dict)) and not v)


def _f(check, description):
    return {"check": check, "description": description}


def _quotes(s: str) -> list:
    return [a or b for a, b in _QUOTED.findall(s or "")]


def metrics(draft: str) -> dict:
    """The deterministic telemetry: sentence length (mean, spread), paragraph density, dialogue against narration."""
    paragraphs = [p for p in re.split(r"\n\s*\n", draft.strip()) if p.strip()]
    sentences = [s for p in paragraphs for s in _SENTENCE_END.split(p.strip()) if _WORD.search(s)]
    lengths = [len(_WORD.findall(s)) for s in sentences]
    words = len(_WORD.findall(draft))
    spoken = sum(len(_WORD.findall(q)) for q in _quotes(draft))
    share = round(100 * spoken / words) if words else 0
    return {"words": words, "sentences": len(lengths), "paragraphs": len(paragraphs),
            "avg_sentence_length": round(statistics.mean(lengths), 1) if lengths else 0.0,
            "sentence_length_stdev": round(statistics.pstdev(lengths), 1) if lengths else 0.0,
            "avg_paragraph_words": round(words / len(paragraphs), 1) if paragraphs else 0.0,
            "dialogue_to_narration_ratio": f"{share}:{100 - share}"}


def check_report(report: dict, draft: str | None = None, exceptions=()) -> list:
    """Findings on one Prose Structural Audit Report: [{check, description}]. `draft` is the audited text, when at
    hand; `exceptions` the Author's logged style exceptions, as (location, classification). Empty means code found
    nothing."""
    out = []
    if report.get("auditor_mode") != MODE:
        out.append(_f("read-only", f"auditor mode {report.get('auditor_mode')!r} is not {MODE}"))
    if report.get("scope") not in SCOPES:
        out.append(_f("shape", f"scope {report.get('scope')!r} is not one of {', '.join(SCOPES)}"))
    if _blank(report.get("style_dna_ref")):
        out.append(_f("style", "the report does not name the Style DNA it was checked against"))
    if "Controlled Revision" not in (report.get("handoff_if_approved") or ""):
        out.append(_f("read-only", "approved fixes must hand off to Controlled Revision"))
    findings = report.get("findings") or []
    ids = [x.get("finding_id") for x in findings]
    if len(set(ids)) != len(ids) or any(_blank(i) for i in ids):
        out.append(_f("shape", "every finding needs its own finding_id"))
    logged = {(loc, cls) for loc, cls in exceptions}
    text = _norm(draft) if draft is not None else None
    for x in findings:
        fid = x.get("finding_id")
        missing = [k for k in FIELDS if _blank(x.get(k))]
        if missing:
            out.append(_f("fields", f"{fid}: missing {', '.join(missing)}"))
        for key, allowed in (("classification", CLASSES), ("severity", SEVERITIES), ("confidence", CONFIDENCE),
                             ("intentional_style_check", STYLE_CHECK)):
            if x.get(key) not in allowed:
                out.append(_f("shape", f"{fid}: {key} {x.get(key)!r} is not one of {', '.join(allowed)}"))
        if x.get("approval_status") not in (None, "", PENDING):
            out.append(_f("read-only", f"{fid}: approval status {x.get('approval_status')!r}; only the Author decides"))
        if x.get("intentional_style_check") == STYLE_CHECK[1] and x.get("confidence") == "Confirmed":
            out.append(_f("style", f"{fid}: a possible intentional style choice cannot be a Confirmed defect"))
        if (x.get("location"), x.get("classification")) in logged:
            out.append(_f("style", f"{fid}: re-raises an approved authorial style exception at {x.get('location')}"))
        if text is not None:
            for q in _quotes(x.get("evidence")):
                if _norm(q) not in text:
                    out.append(_f("evidence", f"{fid}: quoted evidence is not in the draft: {q[:60]!r}"))
            for q in _quotes(x.get("recommendation_smallest_effective_intervention")):
                if _norm(q) not in text:
                    out.append(_f("rewrite", f"{fid}: the recommendation carries new prose, a silent rewrite: "
                                             f"{q[:60]!r}"))
    numbers = (report.get("macro_pacing_summary") or {}).get("deterministic_metrics") or {}
    if draft is not None and numbers:
        m = metrics(draft)
        if "avg_sentence_length" in numbers and abs(float(numbers["avg_sentence_length"]) - m["avg_sentence_length"]) > 0.5:
            out.append(_f("metrics", f"average sentence length reported {numbers['avg_sentence_length']}, "
                                     f"measured {m['avg_sentence_length']}"))
        if numbers.get("dialogue_to_narration_ratio") not in (None, "", m["dialogue_to_narration_ratio"]):
            out.append(_f("metrics", f"dialogue to narration reported {numbers['dialogue_to_narration_ratio']}, "
                                     f"measured {m['dialogue_to_narration_ratio']}"))
    return out


def decide(report: dict, decisions: dict) -> dict:
    """Apply the Author's decisions: {finding_id: "accept" | "reject" | "intentional" | ("modify", recommendation)}.
    Returns the Controlled Revision Contract items, the style exceptions to log, the rejected and the still-pending
    finding ids. Observations never become edits."""
    problems = check_report(report)
    if problems:
        raise ValueError("the report cannot go to the Author while checks fail: "
                         + "; ".join(p["description"] for p in problems))
    by_id = {x["finding_id"]: x for x in report.get("findings") or []}
    stray = [k for k in decisions if k not in by_id]
    if stray:
        raise ValueError(f"no such findings: {', '.join(stray)}")
    out = {"contract_items": [], "style_exceptions": [], "rejected": [], "pending": []}
    for fid, x in by_id.items():
        d = decisions.get(fid)
        kind, text = (d[0], d[1]) if isinstance(d, tuple) else (d, None)
        if d is None:
            out["pending"].append(fid)
        elif kind not in DECISIONS or (kind == "modify" and _blank(text)):
            raise ValueError(f"{fid}: {d!r} is not a decision ({', '.join(DECISIONS)}, modify with a recommendation)")
        elif kind == "reject":
            out["rejected"].append(fid)
        elif kind == "intentional":
            out["style_exceptions"].append({"finding_id": fid, "location": x["location"],
                                            "classification": x["classification"]})
        elif x["severity"] == "Observation":
            raise ValueError(f"{fid} is an Observation; there is nothing to revise")
        else:
            out["contract_items"].append({"finding_id": fid, "location": x["location"],
                                          "classification": x["classification"], "severity": x["severity"],
                                          "objective": text if kind == "modify" else
                                          x["recommendation_smallest_effective_intervention"]})
    return out

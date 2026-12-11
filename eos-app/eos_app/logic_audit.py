"""Logic Critique audit checks and constraint math (D79, the restructured Logic Critique page).

The Logic Check (18) adversarially tests the plot, arcs, cast and world across nine domains and never patches canon:
"never confuse 'I can imagine an explanation' with 'the story has established an explanation'." Pass 1 (the THINK
lead) reconstructs the chains; Pass 2, a model of another family, challenges them; the Author decides every gap.
This module holds the parts that need no model:

* the Logic Critique Matrix checks: the two passes (Pass 1 never on the judged component's Primary, Pass 2 of another
  family), the nine domains, consequence-based severity, the six statuses, the decision nuance, candidate explanations
  and the Author's decision on every gap, an evidence citation on every finding, and the constraint ledger agreeing
  with the findings;
* the Constraint Ledger's resource math (oxygen hours, money, ammunition, inventory): a running balance per resource
  that may never go below zero;
* the Author's decision gate: approve a canon fix (stated by the Author), route to Controlled Revision, or log an
  intentional choice. Nothing is applied silently.
"""

from __future__ import annotations

LABELS = ("logic audit matrix checks", "constraint ledger resource math")
DOMAINS = ("causal", "character_decision", "knowledge", "evidence", "consequence", "constraint", "problem_solving",
           "information_flow", "counterfactual")
SEVERITIES = ("CRITICAL", "MAJOR", "MODERATE", "MINOR", "POSSIBLE")
STATUSES = ("VALID", "PLAUSIBLE", "WEAKLY_SUPPORTED", "AMBIGUOUS", "CONTRADICTED", "IMPOSSIBLE")
SOUND = ("VALID", "PLAUSIBLE")
NUANCE = ("N/A", "BAD_DECISION", "PSYCHOLOGICALLY_IRRATIONAL", "UNEXPLAINED_LOGIC_ERROR")
LEDGER = ("HELD", "VIOLATED", "HAND_WAVED")
KNOWLEDGE_STATES = ("KNOWN", "BELIEVED", "SUSPECTED", "MISUNDERSTOOD", "UNKNOWN", "FORGOTTEN", "FALSELY_ASSUMED")
PATHWAYS = ("told", "observed", "document", "overheard", "deduced", "independent_proof")
PASS_1 = ("GPT-6.2 Sol", "GPT-6.2 Astra", "DeepSeek V4 Pro 0813")
PASS_2 = ("Gemini 4 Carbon", "Gemini 4 Neon", "Kimi K3.1 Pro")
FIELDS = ("claim_or_event", "location", "story_state_at_location", "logic_domain", "expected_logic",
          "actual_logic_in_text", "supporting_evidence", "contradiction_or_gap", "severity", "status")
DECISIONS = ("canon_fix", "revise", "intentional")


def _blank(v) -> bool:
    return v is None or (isinstance(v, (str, list, dict)) and not v)


def _f(check, description):
    return {"check": check, "description": description}


def check_audit(audit: dict, writer_primary: str | None = None) -> list:
    """Findings on one Logic Critique Matrix: [{check, description}]. `writer_primary` is the Primary of the component
    under audit, when known (P8). Empty means code found nothing."""
    out = []
    p1, p2 = audit.get("pass_1_auditor"), audit.get("pass_2_challenger")
    if p1 not in PASS_1:
        out.append(_f("passes", f"Pass 1 auditor {p1!r} is not one of {', '.join(PASS_1)}"))
    elif writer_primary and p1 == writer_primary:
        out.append(_f("passes", f"Pass 1 ran on {p1}, the Primary of the work it audits (P8)"))
    if p2 not in PASS_2:
        out.append(_f("passes", f"Pass 2 challenger {p2!r} is not a cross-family verifier ({', '.join(PASS_2)})"))
    if _blank(audit.get("story_bible_version")):
        out.append(_f("shape", "the audit does not name the Story Bible version it read"))
    ledger = audit.get("constraint_ledger_checked") or []
    for c in ledger:
        if c.get("status") not in LEDGER or _blank(c.get("rule")):
            out.append(_f("ledger", f"constraint {c.get('constraint_id')!r}: needs a rule and a status of "
                                    f"{', '.join(LEDGER)}"))
    findings = audit.get("findings") or []
    ids = [x.get("finding_id") for x in findings]
    if len(set(ids)) != len(ids) or any(_blank(i) for i in ids):
        out.append(_f("shape", "every finding needs its own finding_id"))
    broken = [c.get("constraint_id") for c in ledger if c.get("status") in ("VIOLATED", "HAND_WAVED")]
    if broken and not any(x.get("logic_domain") == "constraint" for x in findings):
        out.append(_f("ledger", f"constraints {', '.join(map(str, broken))} are broken but no constraint finding "
                                f"says so"))
    for x in findings:
        fid, dom, status, sev = x.get("finding_id"), x.get("logic_domain"), x.get("status"), x.get("severity")
        missing = [k for k in FIELDS if _blank(x.get(k))]
        if missing:
            out.append(_f("fields", f"{fid}: missing {', '.join(missing)}"))
        for key, allowed in (("logic_domain", DOMAINS), ("severity", SEVERITIES), ("status", STATUSES),
                             ("decision_nuance_check", NUANCE)):
            if x.get(key) not in allowed:
                out.append(_f("shape", f"{fid}: {key} {x.get(key)!r} is not one of {', '.join(allowed)}"))
        if dom == "character_decision" and x.get("decision_nuance_check") in (None, "N/A"):
            out.append(_f("nuance", f"{fid}: a decision finding must say whether it is bad, psychologically "
                                    f"irrational or an unexplained logic error"))
        if dom == "counterfactual" and _blank(x.get("causal_necessity_removal_impact")):
            out.append(_f("fields", f"{fid}: a counterfactual finding must say what breaks if the event is removed"))
        if dom == "consequence" and status not in SOUND and _blank(x.get("downstream_consequences")):
            out.append(_f("fields", f"{fid}: a consequence gap must name the fallout that should follow"))
        if status in SOUND and sev in ("CRITICAL", "MAJOR"):
            out.append(_f("severity", f"{fid}: a {status} chain cannot be {sev}"))
        if status not in SOUND:
            if _blank(x.get("possible_explanations")):
                out.append(_f("author", f"{fid}: a gap needs candidate explanations for the Author"))
            if x.get("author_decision_required") is not True:
                out.append(_f("author", f"{fid}: a gap is the Author's decision; it cannot be closed by the audit"))
    return out


def resource_math(ledger: dict) -> list:
    """The Constraint Ledger's finite resources: {resource: {"start": n, "events": [{"location", "delta"}]}}.
    Findings where a running balance goes below zero, in event order."""
    out = []
    for name, r in ledger.items():
        balance = r.get("start", 0)
        for e in r.get("events") or []:
            balance += e.get("delta", 0)
            if balance < 0:
                out.append(_f("constraint", f"{name} runs out at {e.get('location')}: balance {balance}"))
                break
    return out


def decide(audit: dict, decisions: dict) -> dict:
    """The Author's decision gate: {finding_id: ("canon_fix", the Author's stated fix) | "revise" | "intentional"}.
    Returns the canon fixes, the Controlled Revision items, the logged intentional choices and the pending gaps."""
    problems = check_audit(audit)
    if problems:
        raise ValueError("the audit cannot go to the Author while checks fail: "
                         + "; ".join(p["description"] for p in problems))
    gaps = {x["finding_id"]: x for x in audit.get("findings") or [] if x.get("status") not in SOUND}
    stray = [k for k in decisions if k not in gaps]
    if stray:
        raise ValueError(f"not open gaps: {', '.join(stray)}")
    out = {"canon_fixes": [], "revision_items": [], "intentional": [], "pending": []}
    for fid, x in gaps.items():
        d = decisions.get(fid)
        kind, text = (d[0], d[1]) if isinstance(d, tuple) else (d, None)
        if d is None:
            out["pending"].append(fid)
        elif kind not in DECISIONS or (kind == "canon_fix" and _blank(text)):
            raise ValueError(f"{fid}: {d!r} is not a decision (a canon fix carries the Author's own words)")
        elif kind == "canon_fix":
            out["canon_fixes"].append({"finding_id": fid, "location": x["location"], "fix": text})
        elif kind == "revise":
            out["revision_items"].append({"finding_id": fid, "location": x["location"],
                                          "objective": x["contradiction_or_gap"], "severity": x["severity"]})
        else:
            out["intentional"].append({"finding_id": fid, "location": x["location"],
                                       "logic_domain": x["logic_domain"]})
    return out

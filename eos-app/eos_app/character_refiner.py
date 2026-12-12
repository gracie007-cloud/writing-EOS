"""Character refinement checks (D89, the restructured Fictional Character Refiner page).

Character Polish (CD-11) makes an existing character "more specifically themselves", never more interesting and never
more likable: it refines without replacing, deepens productive contradictions instead of flattening them, and
records every change in an auditable CANON DELTA, so refinement never silently becomes a rewrite. The EXPERIENCE Team
Lead and Sub-Agents 1-4 write the refinement; Sub-Agents 5-7 audit narrative function, the canon delta and the
character under pressure; the Author rules item by item at G5 before anything is promoted to canon. This module
holds the parts that need no model:

* the deliverable schema, the nine refinement dimensions and the 10-part Distinctiveness Signature;
* the Generic Character Syndrome detector (placeholders such as "haunted by his past" must become behavior);
* the trait-to-behavior table (ordinary, under stress, unobserved) and the five-behavior Removal Test;
* the Two-Dilemma Pressure Test (Want against Need, arc-start against arc-end choice);
* the Anti-Likability Hard Rule: such requests are refused, not carried out;
* the CANON DELTA ledger: DO NOT CHANGE locks stay UNCHANGED, new canon waits for the Author, BLOCKING stops the gate;
* the three verification verdicts and the item-by-item Author Approval Gate.

A finding is {"check", "description"}.
"""

from __future__ import annotations

import copy
import re

LABELS = ("character refinement checks", "canon delta ledger")
DIMENSIONS = ("psychological_coherence", "contradiction", "character_specificity", "desire_vs_need",
              "behavioral_specificity", "voice_and_speech_identity", "relationship_behavior", "narrative_function",
              "distinctiveness")
SIGNATURE = ("behavioral", "speech", "emotional", "contradiction", "relationship", "decision", "sensory", "moral",
             "avoidance_pattern", "unexpected_capability")
SECTIONS = ("refinement_case_id", "project_id", "character_id", "canon_status", "refusals_and_redirects",
            "psychological_refinement", "behavioral_and_distinctiveness", "voice_and_relational",
            "pressure_test_dilemmas", "verification_lane_reports", "canon_delta_ledger", "author_approval_items")
PSYCHOLOGY = ("want", "fear", "need", "false_belief", "want_need_gap")
TRAIT_ROW = ("trait", "ordinary", "under_stress", "unobserved")
DILEMMA = ("dilemma_name", "want_cost", "need_cost", "arc_start_choice", "arc_end_choice")
REMOVAL_TEST = 5                    # camera-visible behaviors that identify the character with the biography stripped
DILEMMAS = 2
DELTA_STATUSES = ("UNCHANGED", "REFINED", "NEW", "REQUIRES AUTHOR APPROVAL", "BLOCKING")
CANON_STATUSES = ("PENDING_AUTHOR_APPROVAL", "APPROVED")
FUNCTION_VERDICTS = ("FUNCTION INTACT", "WEAKENED", "DRIFTED")         # Sub-Agent 5
STRESS_VERDICTS = ("HOLDS", "WEAK", "FAILS")                           # Sub-Agent 7
LANES = ("narrative_function_audit_subagent_5", "canon_delta_audit_subagent_6", "adversarial_stress_test_subagent_7")
# the page's placeholders: each names a trait without saying what it makes the person do
GENERIC = ("fiercely independent", "dry sense of humor", "dry sense of humour", "secretly cares deeply",
           "haunted by his past", "haunted by her past", "haunted by their past", "haunted by the past",
           "doesn't trust easily", "does not trust easily", "troubled past", "heart of gold")
# the Anti-Likability Hard Rule: requests that soften installed flaws
LIKABILITY = ("more sympathetic", "more relatable", "more emotionally open", "more likable", "more likeable",
              "more inspiring", "more redeemable", "softer")
_VERDICT = re.compile(r"(FUNCTION INTACT|WEAKENED|DRIFTED|HOLDS|WEAK|FAILS|(\d+)\s+BLOCKING)")


class GateRefused(Exception):
    """The Author Approval Gate needs a clean refinement and a ruling on every item that waits for the Author."""


def _blank(v) -> bool:
    return v is None or (isinstance(v, (str, list, dict)) and not v) or (isinstance(v, str) and not v.strip())


def _f(check, description):
    return {"check": check, "description": description}


def _same(a, b) -> bool:
    return str(a or "").strip().casefold() == str(b or "").strip().casefold()


def generic_phrases(text: str) -> list:
    """The Generic Character Syndrome placeholders in a piece of text."""
    t = str(text or "").casefold().replace("’", "'")
    return [g for g in GENERIC if g in t]


def likability_requests(objectives) -> list:
    """The refinement objectives the Anti-Likability Hard Rule refuses."""
    return [o for o in objectives if any(p in str(o).casefold() for p in LIKABILITY)]


def check_refinement(r: dict, objectives=()) -> list:
    """Every way the deliverable breaks the schema or the page's diagnostics. `objectives`: the refinement
    objectives the contract asked for; any likability request among them must be refused."""
    out = [_f("schema", f"the refinement has no {k}") for k in SECTIONS if k not in r]
    if out:
        return out
    if r["canon_status"] not in CANON_STATUSES:
        out.append(_f("schema", f"canon_status {r['canon_status']!r} is not one of {CANON_STATUSES}"))
    p = r["psychological_refinement"]
    out += [_f("psychology", f"{k} is empty") for k in PSYCHOLOGY if _blank(p.get(k))]
    if not _blank(p.get("want")) and _same(p.get("want"), p.get("need")):
        out.append(_f("psychology", "want and need are the same: there is no gap to dramatize"))
    if len(p.get("coherence_chain", [])) < 2:
        out.append(_f("psychology", "the coherence chain does not run from history to behavior"))
    poles = p.get("core_contradiction_poles", {})
    if any(_blank(poles.get(k)) for k in ("pole_a", "pole_b", "collision_behavior")):
        out.append(_f("contradiction", "the core contradiction needs two poles and the behavior where they collide"))
    elif _same(poles["pole_a"], poles["pole_b"]):
        out.append(_f("contradiction", "the two poles are the same: the contradiction is flattened"))
    bd = r["behavioral_and_distinctiveness"]
    rows = bd.get("trait_to_behavior_table", [])
    if not rows:
        out.append(_f("behavior", "no trait is turned into behavior"))
    for row in rows:
        missing = [k for k in TRAIT_ROW[1:] if _blank(row.get(k))]
        if missing:
            out.append(_f("behavior", f"{row.get('trait')!r} has no {', '.join(missing)} behavior"))
        for k in TRAIT_ROW[1:]:
            for g in generic_phrases(row.get(k)):
                out.append(_f("generic character", f"{row.get('trait')!r} ({k}) is still a placeholder: {g!r}"))
    removal = [b for b in bd.get("removal_test_behaviors", []) if not _blank(b)]
    if len(removal) < REMOVAL_TEST:
        out.append(_f("removal test", f"{len(removal)} of {REMOVAL_TEST} camera-visible behaviors"))
    for b in removal:
        out += [_f("generic character", f"removal test behavior is a placeholder: {g!r}") for g in generic_phrases(b)]
    sig = bd.get("distinctiveness_signature_10_parts") or {}
    out += [_f("distinctiveness", f"the signature has no {k} part") for k in SIGNATURE if _blank(sig.get(k))]
    dilemmas = r["pressure_test_dilemmas"]
    if len(dilemmas) != DILEMMAS:
        out.append(_f("pressure test", f"{len(dilemmas)} dilemmas; the page asks for {DILEMMAS}"))
    for d in dilemmas:
        out += [_f("pressure test", f"{d.get('dilemma_name') or 'a dilemma'} has no {k}") for k in DILEMMA
                if _blank(d.get(k))]
        if not _blank(d.get("arc_start_choice")) and _same(d.get("arc_start_choice"), d.get("arc_end_choice")):
            out.append(_f("pressure test", f"{d.get('dilemma_name')}: the arc-end choice is the arc-start choice"))
    refused = " | ".join(r["refusals_and_redirects"]).casefold()
    for o in likability_requests(objectives):
        if str(o).casefold() not in refused:
            out.append(_f("likability", f"the likability request {o!r} was carried out, not refused"))
    return out


def check_ledger(r: dict, locks=()) -> list:
    """The CANON DELTA: every DO NOT CHANGE lock appears UNCHANGED; new canon is filed REQUIRES AUTHOR APPROVAL; the
    author approval items are exactly the rows that wait for the Author; a BLOCKING row stops the gate."""
    out = []
    ledger = r["canon_delta_ledger"]
    ids = [row.get("row_id") for row in ledger]
    if len(set(ids)) != len(ids):
        out.append(_f("canon delta", "row ids repeat"))
    by_item = {str(row.get("item", "")).strip().casefold(): row for row in ledger}
    for row in ledger:
        st = row.get("status")
        if st not in DELTA_STATUSES:
            out.append(_f("canon delta", f"{row.get('item')!r} has status {st!r}"))
        elif st == "NEW":
            out.append(_f("canon delta", f"{row.get('item')!r} is new canon: it waits as REQUIRES AUTHOR APPROVAL"))
        elif st == "BLOCKING":
            out.append(_f("canon delta", f"{row.get('item')!r} is BLOCKING"))
        if st in ("REFINED", "NEW", "REQUIRES AUTHOR APPROVAL") and _blank(row.get("rationale")):
            out.append(_f("canon delta", f"{row.get('item')!r} changed without a rationale"))
    for lock in locks:
        row = by_item.get(str(lock).strip().casefold())
        if row is None:
            out.append(_f("do not change", f"the lock {lock!r} is not in the ledger"))
        elif row.get("status") != "UNCHANGED":
            out.append(_f("do not change", f"the lock {lock!r} is {row.get('status')}"))
    waiting = {str(row.get("item", "")).strip().casefold() for row in ledger
               if row.get("status") == "REQUIRES AUTHOR APPROVAL"}
    listed = {str(i).strip().casefold() for i in r["author_approval_items"]}
    out += [_f("canon delta", f"{i!r} waits for the Author but is not in author_approval_items")
            for i in sorted(waiting - listed)]
    out += [_f("canon delta", f"{i!r} is in author_approval_items but not filed for approval")
            for i in sorted(listed - waiting)]
    return out


def delta_counts(r: dict) -> dict:
    """The ledger by status, the automated delta count the MEASURE support reports."""
    counts = {s: 0 for s in DELTA_STATUSES}
    for row in r["canon_delta_ledger"]:
        if row.get("status") in counts:
            counts[row["status"]] += 1
    return counts


def verdicts(r: dict) -> list:
    """The verification lanes that do not clear the refinement: function not intact, the canon audit naming any
    BLOCKING item, the character weak or failing under the stress-test, or a lane with no verdict."""
    out = []
    reports = r["verification_lane_reports"]
    for lane in LANES:
        m = _VERDICT.search(str(reports.get(lane, "")))
        if not m:
            out.append(_f("verification", f"{lane} has no verdict"))
        elif m.group(2) is not None:
            if int(m.group(2)):
                out.append(_f("verification", f"{lane}: {m.group(1)}"))
        elif m.group(1) not in ("FUNCTION INTACT", "HOLDS"):
            out.append(_f("verification", f"{lane}: {m.group(1)}"))
    return out


def gate(r: dict, rulings: dict, locks=(), objectives=()) -> dict:
    """The Author Approval Gate (G5), item by item. `rulings` maps each author approval item to True (approved) or
    False (rejected). Returns an APPROVED copy: rejected items leave the ledger, approved ones are filed REFINED.
    The refinement that came in is not changed."""
    problems = check_refinement(r, objectives) + check_ledger(r, locks) + verdicts(r)
    unruled = [i for i in r["author_approval_items"] if i not in rulings]
    problems += [_f("author gate", f"no ruling on {i!r}") for i in unruled]
    if problems:
        raise GateRefused("; ".join(p["description"] for p in problems))
    out = copy.deepcopy(r)
    keyed = {str(i).strip().casefold(): ok for i, ok in rulings.items()}
    ledger = []
    for row in out["canon_delta_ledger"]:
        ok = keyed.get(str(row.get("item", "")).strip().casefold())
        if row.get("status") == "REQUIRES AUTHOR APPROVAL":
            if not ok:
                continue
            row["status"] = "REFINED"
        ledger.append(row)
    out["canon_delta_ledger"] = ledger
    out["author_rulings"] = dict(rulings)
    out["author_approval_items"] = []
    out["canon_status"] = "APPROVED"
    return out

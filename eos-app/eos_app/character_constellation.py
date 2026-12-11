"""Character Constellation checks (D80, the restructured Character Selector page).

Cast Picks (24) is the casting director for each chapter's slots. It chooses the constellation that makes what
happens dramatically inevitable, not the individually strongest or most likable characters (interesting is not
likable; constellations are not solo stars), and makes every choice auditable, because the Author holds final casting
approval. It never writes dialogue or prose. This module holds the parts that need no model:

* the 13 weighted dimensions: a candidate's score is always returned with its breakdown, never a naked winner;
* the constellation record: roles, the six-function audit and the Indispensability Test per selected character, the
  anti-likability edge, a Relational Tension Map that ties every selected character to another, every candidate in
  the pool either selected or removed with a reason;
* Stage 3, the structural cross-check: run by the THINK co-leader (GPT-6.2 Sol or DeepSeek V4 Pro 0813, never the
  selector's own model), and an unsustained plot, an Act II drop-off or a functional duplication goes to the Author;
* the Author's approval: PROVISIONAL until approved with nothing outstanding, then canon.
"""

from __future__ import annotations

import copy

LABELS = ("constellation record and stage 3 checks", "weighted casting dimensions")
ROLES = ("PROTAGONIST", "ANTAGONISTIC_FORCE", "ALLY", "FOIL", "WILDCARD", "SUPPORTING")
FUNCTIONS = ("narrative", "psychological", "thematic", "relational", "conflict", "arc_potential")
CHEMISTRY = ("HIGH", "MODERATE", "LOW")
STATUSES = ("PROVISIONAL", "APPROVED")
STAGE_3 = ("GPT-6.2 Sol", "DeepSeek V4 Pro 0813")
WEIGHT = {"very high": 3.0, "high": 2.0, "medium-high": 1.5, "medium": 1.0, "low": 0.5}
DIMENSIONS = {
    "psychological_distinctiveness": "very high", "chemistry": "very high", "internal_contradiction": "very high",
    "thematic_embodiment": "very high", "emotional_pressure_on_protagonist": "very high",
    "dramatic_utility": "high", "conflict_generation": "high", "arc_potential": "high",
    "relationship_complexity": "high", "novelty": "high",
    "plot_utility": "medium-high", "worldbuilding_utility": "medium", "prose_quality": "low",
}
ANTI_LIKABILITY = ("hypocritical", "emotionally withholding", "morally inconsistent", "self-deceiving", "obsessive",
                   "cowardly", "charismatic but destructive", "principled to the point of cruelty",
                   "sympathetic but dangerous", "genuinely good but catastrophically wrong")


class CastLocked(ValueError):
    pass


def _blank(v) -> bool:
    return v is None or (isinstance(v, (str, list, dict)) and not v)


def _f(check, description):
    return {"check": check, "description": description}


def score(scores: dict) -> dict:
    """A candidate's weighted score on the 13 dimensions (each 0 to 5), with its breakdown. Likability is not one."""
    missing = [d for d in DIMENSIONS if d not in scores]
    stray = [d for d in scores if d not in DIMENSIONS]
    if missing or stray:
        raise ValueError(f"scores need exactly the 13 dimensions (missing {missing}, unknown {stray})")
    bad = [d for d, v in scores.items() if not 0 <= v <= 5]
    if bad:
        raise ValueError(f"scores run 0 to 5: {', '.join(bad)}")
    parts = {d: round(v * WEIGHT[DIMENSIONS[d]], 2) for d, v in scores.items()}
    return {"total": round(sum(parts.values()), 2), "breakdown": parts}


def check_constellation(c: dict, pool: list | None = None, selector_model: str | None = None) -> list:
    """Findings on one Character Constellation: [{check, description}]. `pool` is the candidate list it chose from;
    `selector_model` the model that selected. Empty means code found nothing."""
    out = []
    if c.get("canon_status") not in STATUSES:
        out.append(_f("shape", f"canon status {c.get('canon_status')!r} is not PROVISIONAL or APPROVED"))
    cast = c.get("selected_constellation") or []
    ids = [x.get("character_id") for x in cast]
    if not cast:
        out.append(_f("shape", "no character was selected"))
    if len(set(ids)) != len(ids):
        out.append(_f("shape", "a character is selected twice"))
    if sum(x.get("constellation_role") == "PROTAGONIST" for x in cast) > 1:
        out.append(_f("shape", "more than one PROTAGONIST"))
    for x in cast:
        who = x.get("character_id")
        if x.get("constellation_role") not in ROLES:
            out.append(_f("shape", f"{who}: role {x.get('constellation_role')!r} is not one of {', '.join(ROLES)}"))
        if _blank(x.get("why_necessary_indispensability_test")):
            out.append(_f("indispensable", f"{who}: no Indispensability Test (what breaks if removed)"))
        audit = x.get("six_function_audit") or {}
        missing = [k for k in FUNCTIONS if _blank(audit.get(k))]
        if missing:
            out.append(_f("functions", f"{who}: no {', '.join(missing)} function"))
        if _blank(x.get("core_contradiction_or_anti_likability_edge")):
            out.append(_f("likability", f"{who}: no contradiction or anti-likability edge"))
    tied = set()
    for p in c.get("relational_tension_map") or []:
        a, b = p.get("character_a"), p.get("character_b")
        if a == b or a not in ids or b not in ids:
            out.append(_f("tension", f"tension pair {a!r}/{b!r} must join two different selected characters"))
        if p.get("chemistry_rating") not in CHEMISTRY or _blank(p.get("tension_axis")):
            out.append(_f("tension", f"tension pair {a!r}/{b!r} needs an axis and a chemistry of "
                                     f"{', '.join(CHEMISTRY)}"))
        tied |= {a, b}
    if len(ids) > 1:
        alone = [i for i in ids if i not in tied]
        if alone:
            out.append(_f("tension", f"solo stars, in no tension pair: {', '.join(map(str, alone))}"))
    removed = {r.get("candidate_name"): r.get("reason_removed") for r in c.get("removed_candidates") or []}
    if any(_blank(v) for v in removed.values()):
        out.append(_f("removed", "a removed candidate has no reason"))
    if pool is not None:
        stray = [i for i in ids if i not in pool]
        if stray:
            out.append(_f("pool", f"selected from outside the pool: {', '.join(map(str, stray))}"))
        unaccounted = [p for p in pool if p not in ids and p not in removed]
        if unaccounted:
            out.append(_f("removed", f"candidates neither selected nor removed with a reason: "
                                     f"{', '.join(map(str, unaccounted))}"))
    s3 = c.get("structural_cross_check_stage_3") or {}
    auditor = s3.get("auditor_model")
    if auditor not in STAGE_3:
        out.append(_f("stage 3", f"the structural cross-check ran on {auditor!r}, not GPT-6.2 Sol or "
                                 f"DeepSeek V4 Pro 0813"))
    elif selector_model and auditor == selector_model:
        out.append(_f("stage 3", f"the cross-check ran on {auditor}, the selector's own model"))
    if s3.get("sustains_proposed_plot") is not True:
        out.append(_f("structure", "Stage 3: the constellation does not sustain the proposed plot"))
    for key, what in (("post_act_2_drop_offs", "Act II drop-off"), ("functional_duplications",
                                                                     "functional duplication"),
                      ("missing_dramatic_functions", "missing dramatic function")):
        found = [v for v in s3.get(key) or [] if v and str(v).strip().lower() != "none"]
        if found:
            out.append(_f("structure", f"Stage 3 {what}: {'; '.join(map(str, found))}"))
    return out


def approve(c: dict, pool: list | None = None) -> dict:
    """The Author's casting approval: a PROVISIONAL constellation with nothing outstanding becomes APPROVED (a copy)."""
    if c.get("canon_status") == "APPROVED":
        raise CastLocked(f"{c.get('constellation_id')} is already approved")
    found = check_constellation(c, pool)
    if found:
        raise ValueError("the constellation cannot be approved while checks fail: "
                         + "; ".join(f["description"] for f in found))
    out = copy.deepcopy(c)
    out["canon_status"] = "APPROVED"
    return out


def revise(c: dict, changes: dict) -> dict:
    """A provisional constellation with the changes applied (a copy). An approved one is canon."""
    if c.get("canon_status") == "APPROVED":
        raise CastLocked(f"{c.get('constellation_id')} is approved canon; the Author must reopen it first")
    out = copy.deepcopy(c)
    out.update(copy.deepcopy(changes))
    return out

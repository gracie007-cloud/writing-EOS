"""Character Arc Spec checks (D76, the restructured Character Arc Generator page).

Character Arc (13) turns the approved Plot Blueprint (8) and the character's Psychological Structure (Inner Life,
CD-03a) into a causal, machine-verifiable Character Arc Spec: Ghost (Beat 0, an Unmet Pillar), Lie, Want vs Need,
seven beats on the four GANT 2.0 rings, the arc type and its Climax Outcome, the permanent Cost, and a seven-dimension
state delta. This module holds the parts that need no model: the shape, the arc type that permits each outcome, the
Plot Ring moving only forward, the Adaptation Ring's loops counted (at least one relapse before Collapse), a causal
trigger and proof scenes for every beat (the Evidence Rule), the metrics agreeing with the beats, and the Author's
lock, after which the spec is immutable.
"""

from __future__ import annotations

import copy

from .blueprint import Tables, load_tables

LABEL = "arc spec checks"   # the code part, as component_inputs.yaml names it
ARC_TYPES = ("Positive", "Negative", "Flat", "Disillusionment", "Corruption", "Tragic", "Circular", "Ambiguous")
OUTCOMES = ("Triumph", "Bittersweet", "Hollow Victory", "Downfall", "Flat", "Ambiguous")
PERMITTED = {"Positive": ("Triumph", "Bittersweet"), "Negative": ("Hollow Victory", "Downfall"),
             "Corruption": ("Hollow Victory", "Downfall"), "Tragic": ("Hollow Victory", "Downfall"),
             "Flat": ("Flat",), "Disillusionment": ("Bittersweet",), "Circular": ("Hollow Victory", "Downfall"),
             "Ambiguous": OUTCOMES}
PLOT_RING = ("Exposition", "Inciting Incident", "Rising Action", "Midpoint", "Pre-Climax", "Climax", "Denouement")
BELIEF_RING = ("Lie", "Threat", "Want", "Need", "Reckoning", "Truth", "New Self")
STAKES_STATES = ("Secure", "Threatened", "Unmet", "Restored", "Relinquished")
SPINE = ("beat_0_ghost_unmet_pillar", "lie_protective_strategy", "want_visibly_threatened_pillar",
         "need_true_midpoint_pillar", "core_fear", "cost_of_transformation_or_refusal")
DIMENSIONS = ("belief", "desire", "fear", "self_image", "relationships", "agency", "knowledge")
STATUSES = ("PROVISIONAL", "APPROVED_IMMUTABLE")


class ArcLocked(ValueError):
    pass


def _blank(v) -> bool:
    return v is None or (isinstance(v, (str, list, dict)) and not v)


def _f(check, description):
    return {"check": check, "description": description}


def check_spec(spec: dict, tables: Tables | None = None) -> list:
    """Findings on one Character Arc Spec: [{check, description}]. Empty means code found nothing."""
    t = tables or load_tables()
    states = t.adaptation_states
    out = []
    if spec.get("canon_status") not in STATUSES:
        out.append(_f("shape", f"canon status {spec.get('canon_status')!r} is not PROVISIONAL or APPROVED_IMMUTABLE"))
    arc, outcome = spec.get("arc_type"), spec.get("gant_2_outcome")
    if arc not in ARC_TYPES:
        out.append(_f("shape", f"arc type {arc!r} is not one of the eight"))
    if outcome not in OUTCOMES:
        out.append(_f("shape", f"outcome {outcome!r} is not a GANT 2.0 outcome"))
    elif arc in PERMITTED and outcome not in PERMITTED[arc]:
        out.append(_f("outcome", f"a {arc} arc cannot end in {outcome} (it allows {', '.join(PERMITTED[arc])})"))
    spine = spec.get("origin_and_spine") or {}
    out += [_f("spine", f"the spine has no {k}") for k in SPINE if _blank(spine.get(k))]

    beats = spec.get("four_ring_progression") or []
    nums = [b.get("beat_number") for b in beats]
    if sorted(set(n for n in nums if isinstance(n, int))) != list(range(1, 8)):
        out.append(_f("beats", f"the progression must cover beats 1 to 7; it has {sorted(set(map(str, nums)))}"))
    if any(not isinstance(n, int) for n in nums) or nums != sorted(n for n in nums if isinstance(n, int)):
        out.append(_f("beats", "the beats are not in order"))
    plot_idx, path = [], []
    for b in beats:
        n = b.get("beat_number")
        for ring, allowed in (("plot_ring", PLOT_RING), ("stakes_ring_pillar_state", STAKES_STATES),
                              ("adaptation_ring", states), ("belief_ring", BELIEF_RING)):
            if b.get(ring) not in allowed:
                out.append(_f("beats", f"beat {n}: {ring} {b.get(ring)!r} is not a recognised state"))
        if b.get("plot_ring") in PLOT_RING:
            plot_idx.append(PLOT_RING.index(b["plot_ring"]))
        if b.get("adaptation_ring") in states:
            path.append((n, states.index(b["adaptation_ring"]), bool(b.get("is_backward_oscillation_relapse"))))
        if _blank(b.get("causal_trigger_making_old_state_unsustainable")):
            out.append(_f("causality", f"beat {n} has no causal trigger: a shift with no cause is an epiphany"))
        if _blank(b.get("proof_scene_refs")):
            out.append(_f("evidence", f"beat {n} names no proof scene: the arc is unbuilt there"))
    if any(b < a for a, b in zip(plot_idx, plot_idx[1:])):
        out.append(_f("rings", "the Plot Ring moves backward; it may only move forward"))

    loops = [(n, flag) for (_, a, _), (n, b, flag) in zip(path, path[1:]) if b < a]
    flagged = {n for n, _, flag in path if flag}
    for n, _ in loops:
        if n not in flagged:
            out.append(_f("rings", f"beat {n} moves the Adaptation Ring back but is not marked as a relapse"))
    for n in flagged - {n for n, _ in loops}:
        out.append(_f("rings", f"beat {n} is marked as a relapse but the Adaptation Ring does not move back"))
    collapse = states.index("Collapse")
    first_collapse = next((i for i, (_, a, _) in enumerate(path) if a == collapse), None)
    if first_collapse is not None and not any(b < a for (_, a, _), (_, b, _) in
                                              zip(path[:first_collapse], path[1:first_collapse + 1])):
        out.append(_f("rings", "there is no backward oscillation (relapse) before Collapse"))
    if outcome in ("Triumph", "Bittersweet") and first_collapse is None:
        out.append(_f("rings", f"a {outcome} arc must pass through Collapse"))

    metrics = spec.get("gant_2_validation_metrics") or {}
    if metrics.get("adaptation_oscillation_count") != len(loops):
        out.append(_f("metrics", f"the oscillation count says {metrics.get('adaptation_oscillation_count')}; "
                                 f"the beats loop back {len(loops)} times"))
    if metrics.get("passed_through_collapse") is not (first_collapse is not None):
        out.append(_f("metrics", "passed_through_collapse does not match the beats"))

    delta = spec.get("state_delta_summary") or {}
    for d in DIMENSIONS:
        pair = delta.get(d) or {}
        if _blank(pair.get("beginning")) or _blank(pair.get("end")):
            out.append(_f("delta", f"the state delta has no beginning and end for {d}"))
    belief = delta.get("belief") or {}
    if arc in ARC_TYPES and arc not in ("Flat", "Circular", "Ambiguous") and belief.get("beginning") and \
            belief.get("beginning") == belief.get("end"):
        out.append(_f("delta", f"a {arc} arc ends with the belief it began with"))
    return out


def lock(spec: dict, tables: Tables | None = None) -> dict:
    """The Author's lock: a PROVISIONAL spec with no findings becomes APPROVED_IMMUTABLE (a copy)."""
    if spec.get("canon_status") == "APPROVED_IMMUTABLE":
        raise ArcLocked(f"{spec.get('arc_spec_id')} is already locked")
    found = check_spec(spec, tables)
    if found:
        raise ValueError("the spec cannot be locked while checks fail: "
                         + "; ".join(f["description"] for f in found))
    locked = copy.deepcopy(spec)
    locked["canon_status"] = "APPROVED_IMMUTABLE"
    return locked


def revise(spec: dict, changes: dict) -> dict:
    """A provisional spec with the changes applied (a copy). A locked spec is canon and is never edited."""
    if spec.get("canon_status") == "APPROVED_IMMUTABLE":
        raise ArcLocked(f"{spec.get('arc_spec_id')} is locked canon; the Author must reopen it first")
    out = copy.deepcopy(spec)
    out.update(copy.deepcopy(changes))
    return out

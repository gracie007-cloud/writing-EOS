"""Character Arc Development Map checks (D77, the restructured Character Arc Developer page).

Arc Beats (20.1) takes the locked Character Arc Spec (13), its planned setbacks (13.4) and the outline's chapter map
(Outline Ledgers, NEW-32) and unfolds the transformation chapter by chapter: for each chapter the entering state, the
external, relational and internal pressures, the choice, the consequence, the movement type and the change on four
dimensions (psychological, behavioral, relational, identity), each traced to proof scenes. It then runs the 9-point
integrity audit and the Removal Test. This module holds the parts that need no model: the shape, a proof scene for
every movement (otherwise UNSUPPORTED ARC TRANSITION), no instant epiphany (a transformation only after a break),
at least one resistance, relapse or false-transformation beat, a changing arc ending in a different belief, the audit
agreeing with what code found, and ARC/PLOT DECOUPLING raised for the Author, who may confirm an ornamental arc as
intentional at the lock. A locked map is canon.
"""

from __future__ import annotations

import copy

LABEL = "arc development map checks"   # the code part, as component_inputs.yaml names it
ARC_TYPES = ("Positive", "Negative", "Flat", "Disillusionment", "Corruption", "Tragic", "Circular", "Ambiguous")
MODES = ("Full", "Partial", "Compartmentalized", "Relational", "Moral", "Identity", "Behavioral")
MOVEMENTS = ("reinforced", "resistance", "regression", "relapse", "false_transformation", "reconsideration", "break",
             "genuine_reversal", "development", "transformation", "strategic_adaptation")
RESISTING = ("resistance", "regression", "relapse", "false_transformation")
DIMENSIONS = ("psychological", "behavioral", "relational", "identity")
PRESSURES = ("external", "relational", "internal")
INITIAL = ("worldview_and_false_belief", "desire_vs_need", "fear_and_wound", "coping_strategy",
           "identity_and_moral_position")
FINAL = ("worldview_and_belief", "coping_strategy", "identity_and_moral_position")
SPINE = ("Status Quo", "Testing Ground", "Midpoint Shift", "Collapse & Reckoning", "Climax & Resolution")
NINE_TESTS = ("Causal", "Resistance", "Evidence", "Behavioral", "Consequence", "Cost", "Regression", "Ending",
              "Plot Coupling")
AUDIT = ("causal_test_passed", "resistance_and_false_resolution_present", "evidence_and_behavioral_proof_verified",
         "cost_and_consequence_verified", "plot_and_relationship_coupled")
VERDICTS = ("ESSENTIALLY_COUPLED", "ARC_PLOT_DECOUPLING_FLAG")
STATUSES = ("PROVISIONAL", "APPROVED")
UNCHANGING = ("Flat", "Circular", "Ambiguous")
UNSUPPORTED = "UNSUPPORTED ARC TRANSITION"
DECOUPLING = "ARC / PLOT DECOUPLING"


class MapLocked(ValueError):
    pass


def _blank(v) -> bool:
    return v is None or (isinstance(v, (str, list, dict)) and not v)


def _f(check, description):
    return {"check": check, "description": description}


def unsupported(dmap: dict) -> list:
    """Chapters whose movement has no proof scene: the UNSUPPORTED ARC TRANSITIONs code can see."""
    return [e.get("chapter_id") for e in dmap.get("chapter_development_ledger") or [] if _blank(e.get("scene_refs"))]


def check_map(dmap: dict, chapters: list | None = None) -> list:
    """Findings on one Development Map: [{check, description}]. `chapters` is the outline's chapter order, if known.
    Empty means code found nothing."""
    out = []
    if dmap.get("canon_status") not in STATUSES:
        out.append(_f("shape", f"canon status {dmap.get('canon_status')!r} is not PROVISIONAL or APPROVED"))
    if _blank(dmap.get("source_arc_spec_ref")):
        out.append(_f("shape", "the map does not name the Arc Spec it develops"))
    cls = dmap.get("arc_classification") or {}
    arc = cls.get("primary_arc_type")
    if arc not in ARC_TYPES:
        out.append(_f("shape", f"arc type {arc!r} is not one of the eight"))
    if cls.get("granular_mode") not in MODES:
        out.append(_f("shape", f"granular mode {cls.get('granular_mode')!r} is not one of {', '.join(MODES)}"))
    start, end = dmap.get("initial_state") or {}, dmap.get("target_and_final_state") or {}
    out += [_f("shape", f"initial state has no {k}") for k in INITIAL if _blank(start.get(k))]
    out += [_f("shape", f"final state has no {k}") for k in FINAL if _blank(end.get(k))]

    ledger = dmap.get("chapter_development_ledger") or []
    if not ledger:
        out.append(_f("shape", "the chapter ledger is empty"))
    ids = [e.get("chapter_id") for e in ledger]
    if len(set(ids)) != len(ids):
        out.append(_f("shape", "a chapter appears twice in the ledger"))
    if chapters is not None:
        stray = [c for c in ids if c not in chapters]
        if stray:
            out.append(_f("outline", f"chapters not in the outline: {', '.join(map(str, stray))}"))
        known = [chapters.index(c) for c in ids if c in chapters]
        if known != sorted(known):
            out.append(_f("outline", "the ledger is not in the outline's chapter order"))
    seen_break = False
    for e in ledger:
        ch, move = e.get("chapter_id"), e.get("movement_type")
        if move not in MOVEMENTS:
            out.append(_f("shape", f"chapter {ch}: movement {move!r} is not one of the eleven"))
        if _blank(e.get("scene_refs")):
            out.append(_f("evidence", f"{UNSUPPORTED}: chapter {ch} has no proof scene"))
        if all(_blank((e.get("pressures") or {}).get(p)) for p in PRESSURES):
            out.append(_f("causality", f"chapter {ch} names no pressure"))
        for k, what in (("choice_and_behavior", "choice"), ("consequence_and_plot_impact", "consequence")):
            if _blank(e.get(k)):
                out.append(_f("causality", f"chapter {ch} has no {what}"))
        if move != "reinforced" and _blank(e.get("contradiction_and_interpretation")):
            out.append(_f("causality", f"chapter {ch}: a {move} with no contradiction or interpretation behind it"))
        delta = e.get("four_dimension_delta") or {}
        missing = [d for d in DIMENSIONS if _blank(delta.get(d))]
        if missing:
            out.append(_f("delta", f"chapter {ch}: no {', '.join(missing)} change recorded"))
        if move == "transformation" and not seen_break:
            out.append(_f("epiphany", f"chapter {ch}: a transformation before any break (an instant epiphany)"))
        seen_break = seen_break or move == "break"
    if ledger and arc not in ("Flat",) and not any(e.get("movement_type") in RESISTING for e in ledger):
        out.append(_f("resistance", "no resistance, regression, relapse or false-transformation beat"))
    if arc in ARC_TYPES and arc not in UNCHANGING and start.get("worldview_and_false_belief") and \
            start.get("worldview_and_false_belief") == end.get("worldview_and_belief"):
        out.append(_f("delta", f"a {arc} arc ends with the worldview it began with"))

    audit = dmap.get("integrity_audit_9_points") or {}
    failed = [k for k in AUDIT if audit.get(k) is not True]
    if failed:
        out.append(_f("audit", f"integrity audit not passed: {', '.join(failed)}"))
    verdict = audit.get("removal_test_verdict")
    if verdict not in VERDICTS:
        out.append(_f("audit", f"removal test verdict {verdict!r} is not one of {', '.join(VERDICTS)}"))
    elif verdict == "ARC_PLOT_DECOUPLING_FLAG":
        out.append(_f("decoupling", f"{DECOUPLING}: removing this arc would not change the plot; the Author decides"))
    claimed = set(audit.get("unsupported_arc_transitions") or [])
    missed = [c for c in unsupported(dmap) if c not in claimed]
    if missed:
        out.append(_f("audit", f"the audit misses unsupported transitions in chapters {', '.join(map(str, missed))}"))
    return out


def lock(dmap: dict, chapters: list | None = None, ornamental_arc_intended: bool = False) -> dict:
    """The Author's approval: a PROVISIONAL map with no findings becomes APPROVED (a copy). A decoupled arc locks only
    when the Author confirms it is ornamental on purpose."""
    if dmap.get("canon_status") == "APPROVED":
        raise MapLocked(f"{dmap.get('development_map_id')} is already approved")
    found = [f for f in check_map(dmap, chapters)
             if not (ornamental_arc_intended and f["check"] == "decoupling")]
    if found:
        raise ValueError("the map cannot be approved while checks fail: "
                         + "; ".join(f["description"] for f in found))
    locked = copy.deepcopy(dmap)
    locked["canon_status"] = "APPROVED"
    if ornamental_arc_intended:
        locked["author_confirmed_ornamental_arc"] = True
    return locked


def revise(dmap: dict, changes: dict) -> dict:
    """A provisional map with the changes applied (a copy). An approved map is canon and is never edited."""
    if dmap.get("canon_status") == "APPROVED":
        raise MapLocked(f"{dmap.get('development_map_id')} is approved canon; the Author must reopen it first")
    out = copy.deepcopy(dmap)
    out.update(copy.deepcopy(changes))
    return out

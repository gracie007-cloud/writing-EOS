"""Plot Scene Brief checks (D94, the restructured Plot Scene Brief page, 2026-12-11, the Author).

Scene Plan (27) is the Narrative Blueprint Engine. It answers one question: "given everything the story has already
established, what specifically must this scene accomplish?" It never writes the scene. This module holds the parts
that need no model:

* the plot_scene_brief schema and the 3-5+ chronological micro-beats;
* epistemic provenance: every element is INHERITED, DERIVED or PROPOSED, and every PROPOSED item is quarantined in
  proposed_canon_items until the Author (or the Story Bible) approves it;
* the Scene Contract's countable rules: the character state moves, the scene ends on changed circumstances, nothing
  withheld or locked leaks, nothing already delivered is repeated, continuity locks name their source;
* the boundary lock: no prose paragraphs or dialogue script;
* three of the five mechanical-plot risks (single-track resolution, frictionless information dump, premature
  closure). Sanitized moral choice and padding conflict are judged by the Logic Check, not counted here;
* the handoff into the Prose Architect's prose_contract (D93).

A finding is {"check", "description"}.
"""
from __future__ import annotations

import re
from copy import deepcopy

LABELS = ("plot scene brief checks", "scene contract and provenance audit")
HEADER = ("scene_id", "pov", "location", "time", "target_word_count")
TAGS = ("INHERITED", "DERIVED", "PROPOSED")
MIN_BEATS = 3
SETTING_HOOKS = (2, 3)
MAX_FIELD_WORDS = 60                  # past this a field reads as prose, not specification
RISKS = {1: "Single-Track Resolution", 2: "Sanitized Moral Choice", 3: "Frictionless Information Dump",
         4: "Padding Conflict", 5: "Premature Closure"}
COUNTED = (1, 3, 5)
JUDGED = (2, 4)                       # the Logic Check judges these
_ARROW = re.compile(r"\s*(?:->|→)\s*")
_WORD = re.compile(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*")
_DIALOGUE = re.compile(r'"[^"]{25,}"|“[^”]{25,}”')


class GateRefused(Exception):
    """A PROPOSED item becomes canon only with the Author's approval."""


def _blank(v) -> bool:
    return v is None or (isinstance(v, str) and not v.strip()) or (isinstance(v, (list, dict)) and not v)


def _f(check, description):
    return {"check": check, "description": description}


def _norm(s: str) -> str:
    return " ".join(_WORD.findall(str(s).lower()))


def _tagged(items, where: str) -> list:
    """Every element is {"text", "provenance"}; returns findings for missing or unknown tags."""
    out = []
    for i, it in enumerate(items):
        tag = it.get("provenance") if isinstance(it, dict) else None
        if tag not in TAGS:
            out.append(_f("provenance", f"{where}[{i}] carries no INHERITED, DERIVED or PROPOSED tag"))
    return out


def elements(brief: dict) -> list:
    """Every tagged element of the brief, as (where, element)."""
    out = []
    dp = brief.get("dramatic_purpose") or {}
    if isinstance(dp.get("primary"), dict):
        out.append(("dramatic_purpose.primary", dp["primary"]))
    out += [(f"dramatic_purpose.secondary[{i}]", x) for i, x in enumerate(dp.get("secondary") or [])]
    for k in ("scene_objective", "opposing_force", "immediate_stakes"):
        v = (brief.get("core_conflict") or {}).get(k)
        if isinstance(v, dict):
            out.append((f"core_conflict.{k}", v))
    out += [(f"conflict_progression[{i}]", b) for i, b in enumerate(brief.get("conflict_progression") or [])]
    for k in ("revelation", "foreshadowing"):
        v = (brief.get("information_architecture") or {}).get(k)
        if isinstance(v, dict):
            out.append((f"information_architecture.{k}", v))
    if isinstance(brief.get("ending_beat"), dict):
        out.append(("ending_beat", brief["ending_beat"]))
    return out


def _text(v) -> str:
    return v.get("text", "") if isinstance(v, dict) else (v or "")


def check_brief(brief: dict, delivered=(), locked=()) -> list:
    """The schema, provenance, Scene Contract, boundary lock and counted mechanical-plot risks.
    delivered: truths the reader or POV already has; locked: future-locked mysteries (Act III and the like)."""
    out = [_f("header", f"no {h}") for h in HEADER if _blank(brief.get(h))]
    twc = brief.get("target_word_count")
    if twc is not None and (not isinstance(twc, int) or twc <= 0):
        out.append(_f("header", "target_word_count must be a positive whole number from the Word Count Estimator"))
    found = elements(brief)
    for where, el in found:
        out += _tagged([el], where)
        if _blank(el.get("text")):
            out.append(_f("blank", f"{where} is empty"))
        if len(_WORD.findall(_text(el))) > MAX_FIELD_WORDS or _DIALOGUE.search(_text(el)):
            out.append(_f("boundary_lock", f"{where} reads as prose or dialogue script, not specification"))
    dp = brief.get("dramatic_purpose") or {}
    if _blank(_text(dp.get("primary"))):
        out.append(_f("dramatic_purpose", "no primary dramatic purpose"))
    beats = brief.get("conflict_progression") or []
    if len(beats) < MIN_BEATS:
        out.append(_f("beats", f"{len(beats)} micro-beats; the scene needs at least {MIN_BEATS}"))
    ia = brief.get("information_architecture") or {}
    shifts = brief.get("value_and_state_shifts") or {}
    move = _ARROW.split(str(shifts.get("character_movement") or "").strip())
    if len(move) != 2 or not all(s.strip() for s in move) or _norm(move[0]) == _norm(move[1]):
        out.append(_f("must_change_state", "character_movement must read 'starting state -> different ending state'"))
    if _blank(_text(ia.get("revelation"))) and _blank(brief.get("dramatic_question")):
        out.append(_f("must_question", "the scene neither surfaces a revelation nor creates a dramatic question"))
    # leaks: withheld truths and locked mysteries may appear nowhere in what the scene delivers
    said = " ".join(_norm(_text(el)) for w, el in found if not w.startswith("information_architecture.foreshadowing"))
    for x in list(ia.get("information_withheld") or []) + list(locked):
        if _norm(x) and _norm(x) in said:
            out.append(_f("must_not_leak", f"withheld or locked truth surfaces in the brief: {x!r}"))
    rev = _norm(_text(ia.get("revelation")))
    if rev and any(rev == _norm(d) for d in delivered):
        out.append(_f("must_not_repeat", "the revelation was already delivered to the reader or POV"))
    for i, dep in enumerate(brief.get("continuity_dependencies") or []):
        if _blank(dep.get("constraint")) or _blank(dep.get("source")):
            out.append(_f("continuity_source", f"continuity_dependencies[{i}] needs its constraint and its source"))
    hooks = brief.get("sibling_brief_hooks") or {}
    n = len(hooks.get("setting_and_sensory_hooks") or [])
    if not SETTING_HOOKS[0] <= n <= SETTING_HOOKS[1]:
        out.append(_f("setting_hooks", f"{n} setting and sensory hooks; the Setting Notes need 2-3"))
    # PROPOSED items are quarantined, all of them, and nothing else
    proposed = {_norm(_text(el)) for _, el in found if el.get("provenance") == "PROPOSED"}
    listed = {_norm(x) for x in brief.get("proposed_canon_items") or []}
    for x in sorted(proposed - listed):
        out.append(_f("quarantine", f"PROPOSED item missing from proposed_canon_items: {x!r}"))
    for x in sorted(listed - proposed):
        out.append(_f("quarantine", f"proposed_canon_items lists an item no element proposes: {x!r}"))
    out += mechanical_risks(brief)
    return out


def mechanical_risks(brief: dict) -> list:
    """The countable mechanical-plot risks (1, 3, 5)."""
    out = []
    if _blank((brief.get("dramatic_purpose") or {}).get("secondary")):
        out.append(_f("risk_1", f"{RISKS[1]}: no secondary purpose or competing constraint complicates the win"))
    ia = brief.get("information_architecture") or {}
    if not _blank(_text(ia.get("revelation"))) and _blank(ia.get("information_withheld")):
        out.append(_f("risk_3", f"{RISKS[3]}: a revelation with nothing withheld; enforce a partial confession"))
    if _blank(_text(brief.get("ending_beat"))):
        out.append(_f("risk_5", f"{RISKS[5]}: no exit hook or reversal that changes circumstances"))
    return out


def approve_canon(brief: dict, item: str, approved_by: str) -> dict:
    """Promote one PROPOSED item to canon. Only the Author promotes; returns a copy, the input left unchanged."""
    if approved_by != "Author":
        raise GateRefused("only the Author promotes a PROPOSED item to canon")
    b = deepcopy(brief)
    key = _norm(item)
    if key not in {_norm(x) for x in b.get("proposed_canon_items") or []}:
        raise GateRefused(f"{item!r} is not in proposed_canon_items")
    b["proposed_canon_items"] = [x for x in b["proposed_canon_items"] if _norm(x) != key]
    for _, el in elements(b):
        if el.get("provenance") == "PROPOSED" and _norm(el.get("text")) == key:
            el["provenance"] = "INHERITED"
    b.setdefault("approved_canon", []).append(item)
    return b


def to_prose_contract(brief: dict) -> dict:
    """The handoff into the Prose Architect's prose_contract (the page's section 2.3)."""
    dp = brief.get("dramatic_purpose") or {}
    cc = brief.get("core_conflict") or {}
    ia = brief.get("information_architecture") or {}
    sh = brief.get("value_and_state_shifts") or {}
    hooks = brief.get("sibling_brief_hooks") or {}
    start, end = (_ARROW.split(str(sh.get("character_movement") or ""), maxsplit=1) + ["", ""])[:2]
    return {
        "chapter_id": brief.get("scene_id"),
        "pov": brief.get("pov"),
        "narrative_purpose": "; ".join([_text(dp.get("primary"))] + [_text(x) for x in dp.get("secondary") or []]),
        "opening_state": start.strip(),
        "closing_state": end.strip(),
        "emotional_trajectory": str(sh.get("character_movement") or ""),
        "required_actions": [_text(cc.get(k)) for k in ("scene_objective", "opposing_force", "immediate_stakes")]
        + [_text(b) for b in brief.get("conflict_progression") or []] + [_text(brief.get("ending_beat"))],
        "required_revelations": [x for x in [_text(ia.get("revelation"))] if x],
        "required_setup_payoff": [x for x in [_text(ia.get("foreshadowing"))] if x],
        "required_state_changes": [x for x in [sh.get("relationship_movement")] if x],
        "forbidden_changes": list(ia.get("information_withheld") or []),
        "continuity_constraints": [d.get("constraint") for d in brief.get("continuity_dependencies") or []],
        "dialogue_requirements": list(hooks.get("subtext_and_unspoken_motives") or []),
        "world_requirements": list(hooks.get("setting_and_sensory_hooks") or []),
    }

"""Character Scene Brief checks (D88, the restructured Character Scene Brief page).

Character Notes (28) writes one Character Scene Brief per POV character per scene: what the scene does to the person
living it (what they want, fear, conceal, misread and become), never narrative, dialogue or prose. It runs as two
sequential passes and a gate: Pass 1, the EXPERIENCE Character Director, writes the brief; Pass 2, the THINK
Structural & Causality Auditor, answers seven structural checks; the Leader QA Gate approves the brief or sends it
back before it reaches the Narrative Brief Generator. This module holds the parts that need no model:

* the brief schema;
* the Hard Emotion-Causality Rule: no emotion without its cause. Every step of the causal chain names
  stimulus -> interpretation -> emotion -> behavior -> consequence, and every emotion the trajectory moves into is
  one a step activates;
* the mandatory five-field Character State Delta (belief, knowledge, emotion, desire, relationship);
* the knowledge boundary: the character does not enter the scene knowing what it has not learned yet;
* continuity: a brief starts where the character's previous brief ended;
* the seven Pass 2 checks and the Leader QA Gate, which approves only a brief that passes all of them.

A finding is {"check", "description"}.
"""

from __future__ import annotations

import copy
import json
import re

LABELS = ("character scene brief checks", "scene brief structural audit")
SECTIONS = ("character_scene_brief_id", "project_id", "scene_id", "character_id", "is_pov_character", "states",
            "objectives_and_tension", "causal_progression_and_tells", "character_state_delta_required",
            "pass_2_structural_audit")
STATES = ("current_emotional_state", "desired_external_mask", "underlying_state")
OBJECTIVES = ("conscious_scene_objective", "hidden_emotional_objective", "active_false_belief", "activated_fear",
              "emotional_contradiction", "internal_pressure")
CAUSAL_STEP = ("stimulus", "character_interpretation", "emotion_activated", "behavioral_response", "consequence")
DELTA = ("belief", "knowledge", "emotion", "desire", "relationship")
MIN_TELLS = 3                       # the page's 3-4 concrete micro-behaviors
# the seven Pass 2 checks and the answer each must give for the brief to pass, in the page's order
AUDIT = (("contradicts_plot", False, "character behavior contradicts the plot"),
         ("progression_earned", True, "the emotional progression is not earned"),
         ("knowledge_boundary_clean", True, "the character knows information it should not"),
         ("contradicts_prior_scenes", False, "the brief contradicts previous scenes"),
         ("advances_character_arc", True, "the scene does not advance the Character Arc"),
         ("premature_realization_flag", False, "the proposed realization is premature"),
         ("psychology_driven_not_plot_puppet", True, "the character acts because the plot needs it, not because "
                                                    "its psychology demands it"))
GATE = ("PENDING", "APPROVED", "REVISE")
# the THINK line that runs Pass 2 (a different line from the EXPERIENCE writer, P8)
AUDITORS = ("GPT-6.2 Sol", "GPT-6.2 Astra", "DeepSeek V4 Pro 0813", "GPT-6.1 Sol", "GLM-5.4", "Amazon Ergo")
_ARROW = re.compile(r"\s*(?:->|→)\s*")


class GateRefused(Exception):
    """The Leader QA Gate approves only a brief with no findings and a clean Pass 2 audit."""


def _blank(v) -> bool:
    return v is None or (isinstance(v, (str, list, dict)) and not v) or (isinstance(v, str) and not v.strip())


def _f(check, description):
    return {"check": check, "description": description}


def trajectory(b: dict) -> list:
    """The emotional trajectory as a list of states ("CONTROL -> SUSPICION -> DREAD" or one state per entry)."""
    raw = b["causal_progression_and_tells"].get("emotional_trajectory", [])
    return [s.strip() for entry in raw for s in _ARROW.split(str(entry)) if s.strip()]


def uncaused_emotions(b: dict) -> list:
    """The emotions the trajectory moves into that no causal step activates. The first state is the one the
    character enters with; every later one needs a cause."""
    caused = " | ".join(str(s.get("emotion_activated", "")) for s in
                        b["causal_progression_and_tells"].get("causal_chain_steps", [])).casefold()
    return [e for e in trajectory(b)[1:] if e.casefold() not in caused]


def check_brief(b: dict, knowledge_state=None) -> list:
    """Every way the brief breaks the schema, the Emotion-Causality Rule, the delta or the knowledge boundary.
    knowledge_state = {"known": [...], "not_yet": [...]} for this character as the scene opens."""
    out = [_f("schema", f"the brief has no {k}") for k in SECTIONS if k not in b]
    if out:
        return out
    for group, keys in (("states", STATES), ("objectives_and_tension", OBJECTIVES)):
        out += [_f("schema", f"{group}.{k} is empty") for k in keys if _blank(b[group].get(k))]
    cp = b["causal_progression_and_tells"]
    steps = cp.get("causal_chain_steps", [])
    if not steps:
        out.append(_f("emotion causality", "the brief has no causal chain"))
    for i, step in enumerate(steps, 1):
        out += [_f("emotion causality", f"causal step {i} has no {k}") for k in CAUSAL_STEP if _blank(step.get(k))]
    if len(trajectory(b)) < 2:
        out.append(_f("emotion causality", "the emotional trajectory needs a starting and an ending state"))
    out += [_f("emotion causality", f"{e!r} has no cause: no causal step activates it") for e in uncaused_emotions(b)]
    if _blank(cp.get("defense_breaking_trigger")):
        out.append(_f("schema", "the brief names no trigger that breaks the defense"))
    if len([t for t in cp.get("sensory_and_physical_tells", []) if not _blank(t)]) < MIN_TELLS:
        out.append(_f("tells", f"fewer than {MIN_TELLS} physical tells"))
    pairs = cp.get("spoken_vs_actual_meaning", [])
    if not pairs:
        out.append(_f("subtext", "the brief has no spoken vs. actual meaning map"))
    for p in pairs:
        said, meant = str(p.get("spoken_subtext_cue", "")).strip(), str(p.get("actual_internal_meaning", "")).strip()
        if not said or not meant:
            out.append(_f("subtext", "a subtext pair is missing its spoken cue or its meaning"))
        elif said.casefold() == meant.casefold():
            out.append(_f("subtext", f"{said!r} means exactly what it says: no subtext"))
    delta = b["character_state_delta_required"]
    for k in DELTA:
        d = delta.get(k) or {}
        if _blank(d.get("before")) or _blank(d.get("after")):
            out.append(_f("state delta", f"the {k} delta needs a before and an after"))
    if all(str((delta.get(k) or {}).get("before", "")).strip().casefold()
           == str((delta.get(k) or {}).get("after", "")).strip().casefold() for k in DELTA):
        out.append(_f("state delta", "nothing changes: the scene leaves the character as it found it"))
    entering = json.dumps({"states": b["states"], "objectives": b["objectives_and_tension"],
                           "before": {k: (delta.get(k) or {}).get("before") for k in DELTA}},
                          ensure_ascii=False).casefold()
    for fact in (knowledge_state or {}).get("not_yet", []):
        if fact.strip() and fact.casefold() in entering:
            out.append(_f("knowledge boundary", f"{b['character_id']} enters the scene knowing what it has not "
                                                f"learned yet: {fact!r}"))
    return out


def continuity(previous: dict, b: dict) -> list:
    """The brief starts where the same character's previous brief ended: each delta's before is that brief's after."""
    if previous["character_id"] != b["character_id"]:
        return [_f("continuity", "the previous brief is for another character")]
    prior, now = previous["character_state_delta_required"], b["character_state_delta_required"]
    return [_f("continuity", f"{k} starts at {now[k]['before']!r}; the previous scene ended at {prior[k]['after']!r}")
            for k in DELTA if str(now[k]["before"]).strip().casefold() != str(prior[k]["after"]).strip().casefold()]


def audit(b: dict) -> list:
    """The Pass 2 structural audit: every check that fails, and an auditor that is not on the THINK line."""
    a = b["pass_2_structural_audit"]
    out = []
    if a.get("auditor_model") not in AUDITORS:
        out.append(_f("structural audit", f"Pass 2 ran on {a.get('auditor_model')!r}, not on the THINK line"))
    for key, passing, failure in AUDIT:
        if key not in a:
            out.append(_f("structural audit", f"Pass 2 did not answer {key}"))
        elif a[key] is not passing:
            out.append(_f("structural audit", failure))
    if a.get("leader_qa_gate_status") not in GATE:
        out.append(_f("structural audit", f"gate status {a.get('leader_qa_gate_status')!r} is not one of {GATE}"))
    return out


def gate(b: dict, approve: bool, knowledge_state=None, previous=None) -> dict:
    """The Leader QA Gate: a copy of the brief marked APPROVED, or REVISE to send it back. Approval needs a brief
    with no findings and a clean audit; the brief that came in is not changed."""
    if approve:
        problems = check_brief(b, knowledge_state) + audit(b) + (continuity(previous, b) if previous else [])
        if problems:
            raise GateRefused("; ".join(p["description"] for p in problems))
    out = copy.deepcopy(b)
    out["pass_2_structural_audit"]["leader_qa_gate_status"] = "APPROVED" if approve else "REVISE"
    return out


def ready_for_handoff(b: dict) -> bool:
    """Only an APPROVED brief goes on to the Narrative Brief Generator and Prose Realization."""
    return b["pass_2_structural_audit"].get("leader_qa_gate_status") == "APPROVED"

"""Psychological DNA checks (D83, the restructured Psychological Structure Architect page, CPSA).

Inner Life (CD-03a) builds the internally coherent psychological machinery under a character, so that every later
decision, line and arc turn comes from authentic human causality. It does not describe what the character feels; it
constructs the system that makes them feel, interpret, defend, desire, decide and behave. It models mechanisms
(defenses, attachment tendencies, biases, regulation) and never turns dramatic behaviour into a psychiatric disorder
unless the Author grounds it. Personality Type (CD-03b) works with it both ways: personality describes psychology and
never dictates it. This module holds the parts that need no model:

* the Psychological DNA: the foundation (attachment tendency, ghost, the lie and the truth resisted, a primary defense
  traced threat -> benefit -> cost), the motivation and contradiction matrix, triggers with a healthy post-arc target,
  the self architecture (the public and private selves must split), relational psychology and the state ledger;
* causal chains: an emotion is a chain (never "she is angry"), a defense runs threat -> defense -> benefit -> cost ->
  consequence, and a pressure trace runs the eleven steps of the pressure model in order;
* the anti-clinical-diagnosis safeguard;
* Stage 2: strict JSON is extracted from the Leader-approved merge only, never from a raw Stage 1 draft;
* the QA continuity gate at the per-arc and full-series checkpoints: a behaviour that breaks the established core fear
  or wound blocks release unless the state ledger records the shift. The gate blocks; it never rewrites psychology.
"""

from __future__ import annotations

import copy
import re

LABELS = ("psychological dna checks", "continuity qa gate")
CHAIN = ("identity", "perception", "belief", "desire", "fear", "need", "defense", "emotional_regulation", "cognition",
         "motivation", "behavior", "contradiction", "relationships", "choice")
LAYERS = ("psychological_core", "belief_architecture", "motivational_architecture", "emotional_architecture",
          "defense_architecture", "cognitive_architecture", "relational_psychology", "self_architecture",
          "contradiction_engine", "pressure_model")
BELIEF_FRAMES = ("character_believes", "story_establishes_as_true", "character_fears_is_true",
                 "character_refuses_to_believe", "character_does_not_yet_know")
FORCES = ("want", "need", "fear", "avoidance", "duty", "desire", "obligation", "curiosity", "status", "attachment",
          "control", "meaning", "survival", "identity", "moral", "unconscious")
DEFENSES = ("Avoidance", "Intellectualization", "Rationalization", "Projection", "Denial", "Compartmentalization",
            "Displacement", "Reaction Formation", "Humor", "Control", "Perfectionism", "Withdrawal", "People-Pleasing",
            "Emotional Detachment", "Aggression", "Self-Sabotage")
SELVES = ("public", "private", "ideal", "actual", "defensive", "relational", "child_origin", "shadow", "projected",
          "feared", "desired_future")
ATTACHMENT = ("Anxious-Preoccupied", "Dismissive-Avoidant", "Fearful-Avoidant", "Secure", "Mixed")
PRESSURE_MODEL = ("trigger", "perception", "interpretation", "emotional_activation", "defense", "motivation",
                  "decision", "behavior", "immediate_consequence", "internal_interpretation", "state_delta")
DEFENSE_CHAIN = ("threat", "defense", "benefit", "cost", "consequence")
CANON = ("PROVISIONAL", "APPROVED")
CHECKPOINTS = ("per_arc", "full_series")
CLEAN = "CLEAN_MECHANISMS_ONLY"
# diagnostic labels the safeguard keeps out unless the Author grounds them
CLINICAL = ("personality disorder", "ptsd", "bipolar", "schizophren", "psychopath", "sociopath", "ocd", "adhd",
            "autis", "major depressive", "diagnosed", "disorder")
SCHEMA_SELVES = ("public_self", "private_self", "ideal_self", "shadow_self", "feared_self", "desired_future_self")
MATRIX = ("external_want", "internal_need", "core_fear", "core_value_conflict", "moral_line_in_the_sand",
          "central_psychological_contradiction", "self_sabotage_pattern")
TRIGGER = ("trigger", "internal_fear_activated", "maladaptive_response", "healthy_post_arc_target")
LEDGER = ("event_ref", "trigger_and_interpretation", "emotional_and_defense_response",
          "belief_reinforced_or_challenged", "new_psychological_state")


class NotApproved(ValueError):
    pass


class ReleaseBlocked(ValueError):
    pass


def _blank(v) -> bool:
    return v is None or (isinstance(v, (str, list, dict)) and not v)


def _f(check, description):
    return {"check": check, "description": description}


def _strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _strings(v)


def clinical_terms(dna: dict) -> list:
    text = " ".join(_strings({k: v for k, v in dna.items() if k != "clinical_grounding"})).lower()
    return sorted({t for t in CLINICAL if re.search(r"\b" + re.escape(t), text)})


def check_dna(dna: dict) -> list:
    findings = []
    for k in ("character_id", "canon_status", "psychological_foundation", "motivational_and_contradiction_matrix",
              "cognitive_and_emotional_profile", "self_architecture", "relational_psychology",
              "psychological_state_ledger", "qa_continuity_gate"):
        if k not in dna:
            findings.append(_f("schema", f"the Psychological DNA is missing {k}"))
    if findings:
        return findings
    if dna["canon_status"] not in CANON:
        findings.append(_f("canon", f"canon status must be {' or '.join(CANON)}"))

    fd = dna["psychological_foundation"] or {}
    for k in ("core_identity_and_self_concept", "central_wound_beat_0_ghost", "governing_belief_and_worldview",
              "core_misbelief_the_lie", "the_truth_resisted"):
        if _blank(fd.get(k)):
            findings.append(_f("foundation", f"the foundation is missing {k}"))
    if fd.get("attachment_tendency") not in ATTACHMENT:
        findings.append(_f("attachment", f"attachment tendency must be one of {', '.join(ATTACHMENT)}"))
    if not _blank(fd.get("core_misbelief_the_lie")) and fd.get("core_misbelief_the_lie") == fd.get("the_truth_resisted"):
        findings.append(_f("belief", "the lie and the truth resisted cannot be the same (belief is not truth)"))
    pd = fd.get("primary_defense") or {}
    if pd.get("mechanism") not in DEFENSES:
        findings.append(_f("defense", f"primary defense {pd.get('mechanism')!r} is not one of the sixteen"))
    for k in ("threat_protected_against", "immediate_benefit", "long_term_cost"):
        if _blank(pd.get(k)):
            findings.append(_f("defense", f"the primary defense is missing its {k.replace('_', ' ')}"))
    for d in fd.get("secondary_defenses") or []:
        if d not in DEFENSES:
            findings.append(_f("defense", f"secondary defense {d!r} is not one of the sixteen"))

    m = dna["motivational_and_contradiction_matrix"] or {}
    for k in MATRIX:
        if _blank(m.get(k)):
            findings.append(_f("contradiction" if k == "central_psychological_contradiction" else "motivation",
                               f"the matrix is missing {k.replace('_', ' ')}"))

    ce = dna["cognitive_and_emotional_profile"] or {}
    if _blank(ce.get("emotional_regulation_and_baseline")):
        findings.append(_f("emotion", "the profile needs the emotional regulation baseline"))
    if _blank(ce.get("behavioral_triggers")):
        findings.append(_f("triggers", "the profile needs at least one behavioural trigger"))
    for i, t in enumerate(ce.get("behavioral_triggers") or []):
        if any(_blank(t.get(k)) for k in TRIGGER):
            findings.append(_f("triggers", f"trigger {i + 1} needs the fear it activates, the maladaptive response "
                                           "and the healthy post-arc target"))

    s = dna["self_architecture"] or {}
    for k in SCHEMA_SELVES:
        if _blank(s.get(k)):
            findings.append(_f("selves", f"the {k.replace('_', ' ')} is empty"))
    if not _blank(s.get("public_self")) and s.get("public_self") == s.get("private_self"):
        findings.append(_f("selves", "the public and private selves must split"))

    for r in dna["relational_psychology"] or []:
        if _blank(r.get("counterpart_id")) or r.get("counterpart_id") == dna["character_id"]:
            findings.append(_f("relational", "relational psychology is configured per other counterpart"))
        elif _blank(r.get("unspoken_contract")):
            findings.append(_f("relational", f"the configuration with {r['counterpart_id']} needs its unspoken "
                                             "contract"))
    for i, e in enumerate(dna["psychological_state_ledger"] or []):
        if any(_blank(e.get(k)) for k in LEDGER):
            findings.append(_f("ledger", f"state ledger entry {i + 1} runs trigger -> response -> belief -> new state"))

    terms = clinical_terms(dna)
    grounding = dna.get("clinical_grounding") or {}
    if terms and (_blank(grounding.get("authorial_intent")) or _blank(grounding.get("research"))):
        findings.append(_f("clinical", f"mechanisms, not diagnoses: {', '.join(terms)} needs the Author's intent and "
                                       "dedicated clinical research"))
    if (dna["qa_continuity_gate"] or {}).get("clinical_pathologizing_check") != CLEAN:
        findings.append(_f("clinical", f"the clinical pathologizing check must read {CLEAN}"))
    return findings


def check_emotion_chain(chain: list) -> list:
    """Emotion -> interpretation -> behaviour: a label alone ("she is angry") is not a chain."""
    return [] if len([c for c in chain if not _blank(c)]) >= 3 else [
        _f("emotion", "an emotion is a causal chain of at least perception -> interpretation -> behaviour")]


def check_defense_chain(d: dict) -> list:
    return [_f("defense", f"the defense chain is missing its {k}") for k in DEFENSE_CHAIN if _blank(d.get(k))] + (
        [] if _blank(d.get("defense")) or d["defense"] in DEFENSES
        else [_f("defense", f"{d['defense']!r} is not one of the sixteen defenses")])


def check_pressure_trace(trace: list) -> list:
    """The pressure model runs its eleven steps in order and ends in a psychological state delta."""
    steps = [t.get("step") for t in trace]
    if steps != list(PRESSURE_MODEL):
        return [_f("pressure", "the trace must run " + " -> ".join(PRESSURE_MODEL))]
    return [_f("pressure", f"the {t['step'].replace('_', ' ')} step is empty") for t in trace if _blank(t.get("text"))]


def extract(merge: dict) -> dict:
    """Stage 2: strict JSON comes from the Leader-approved merge only, never a raw Stage 1 draft."""
    if not merge.get("leader_approved"):
        raise NotApproved("Stage 2 extracts the Leader-approved merge only")
    return copy.deepcopy(merge["dna"])


def approve(dna: dict) -> dict:
    findings = check_dna(dna)
    if findings:
        raise ValueError(f"the Psychological DNA has {len(findings)} outstanding finding(s)")
    out = copy.deepcopy(dna)
    out["canon_status"] = "APPROVED"
    return out


def continuity(dna: dict, events: list) -> list:
    """Behaviour that acts against the established core fear or wound breaks continuity unless the state ledger
    records the shift (an event carries the fear/wound it contradicts, if any)."""
    fd = dna["psychological_foundation"]
    anchors = {"core_fear": dna["motivational_and_contradiction_matrix"].get("core_fear"),
               "wound": fd.get("central_wound_beat_0_ghost")}
    recorded = {e.get("event_ref") for e in dna["psychological_state_ledger"] or []}
    breaks = []
    for ev in events:
        for anchor in ev.get("contradicts") or ():
            if anchor not in anchors:
                raise ValueError(f"unknown anchor {anchor!r}: events contradict the core_fear or the wound")
            if ev["event_ref"] not in recorded:
                breaks.append(f"{ev['event_ref']} breaks the established {anchor.replace('_', ' ')} "
                              f"({anchors[anchor]}) with no state-ledger shift")
    return breaks


def qa_gate(dna: dict, checkpoint: str, events: list) -> dict:
    """The per-arc and full-series audits block release on a continuity break; they never rewrite psychology."""
    if checkpoint not in CHECKPOINTS:
        raise ValueError(f"checkpoint must be one of {', '.join(CHECKPOINTS)}")
    breaks = continuity(dna, events)
    if breaks:
        raise ReleaseBlocked("; ".join(breaks))
    out = copy.deepcopy(dna)
    out["qa_continuity_gate"][f"{checkpoint}_audit_passed"] = True
    return out

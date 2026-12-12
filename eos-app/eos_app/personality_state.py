"""Personality State Exam checks (D85, the restructured Character Personality State Examiner page, CPSE).

Character State (27.5) examines, per chapter, which version of a character's enduring personality is operating right
now and why: the dynamic state that emerges from traits, current conditions, relationships, beliefs, pressures,
defenses and recent experience, without mistaking temporary activation for permanent transformation. Personality Type
(CD-03b) gives the baseline and Inner Life (CD-03a) the machinery; this step only examines which parts are active. It
observes and diagnoses: it never turns an observation into an arc decision. This module holds the parts that need no
model:

* the exam: never a bare label but the causal chain from event to behaviour, defenses from Inner Life's sixteen, a
  stress level 1 to 10 and cognitive dissonance 0 to 1, the seven-domain state vector, the mask vs the authentic state
  and relationship-specific activation;
* the state-vs-trait safeguard: an observation is classified by the page's table, and trait modification needs three
  or more stable anchors in the ledger; trait modification and arc-level change go to the Author (and the Arc
  Developer), never auto-applied;
* stress reveals personality, never randomly replaces it: the trait-to-stress-expression map;
* the append-only Personality State Ledger and its continuity check (calm in Ch. 18 after a trauma in Ch. 17 needs a
  justified transition).
"""

from __future__ import annotations

import copy
import re

from eos_app.psychological_structure import DEFENSES

LABELS = ("personality state exam checks", "append-only personality state ledger")
CAUSAL_CHAIN = ("triggering_event", "character_interpretation", "emotional_activation", "psychological_pressure")
EGO_STATES = ("Nurturing Parent", "Critical Parent", "Adult", "Free Child", "Adapted Child")
CLASSIFICATIONS = ("stable", "temporary", "stress_activated", "recurring", "adaptive", "maladaptive", "developmental",
                   "transformational")
VERDICTS = ("state", "state_deviation", "behavioral_pattern", "potential_trait_modification", "developmental_change",
            "belief_state_change", "arc_level_change")
ESCALATE = ("potential_trait_modification", "arc_level_change")
STRESS_EXPRESSION = {"Analytical": "Controlling", "Independent": "Isolated", "Empathetic": "Emotionally unavailable",
                     "Confident": "Defensive", "Patient": "Rigid", "Idealistic": "Moralistic",
                     "Protective": "Possessive"}
DOMAINS = {
    "cognitive": ("certainty", "ambiguity_tolerance", "analytical_control", "flexibility", "focus"),
    "emotional": ("stability", "activation", "suppression", "vulnerability", "awareness"),
    "interpersonal": ("openness", "trust", "defensiveness", "attachment_activation", "social_energy"),
    "agency": ("confidence", "perceived_control", "initiative", "helplessness"),
    "moral": ("integrity", "rationalization", "guilt", "shame", "rigidity"),
    "behavioral": ("impulsivity", "avoidance", "aggression", "risk_tolerance", "control_seeking"),
    "self": ("self_confidence", "self_concept_stability", "identity_security", "self_criticism"),
}
TRIGGERS = ("External threat", "Rejection", "Betrayal", "Intimacy", "Humiliation", "Success", "Failure", "Uncertainty",
            "Loss", "Responsibility", "Power", "Helplessness", "Moral conflict", "Identity threat", "Memory",
            "Environmental pressure", "Sensory trigger", "Information revelation")
DRIFT = ("Stable", "Temporary deviation", "Recurring activation", "Adaptive change", "Maladaptive change",
         "Personality restructuring", "Arc transformation")
CONFIDENCE = ("HIGH", "MODERATE", "LOW")
STABLE_ANCHORS = 3
CONTINUITY_DROP = 5          # a fall of five or more stress points between chapters needs a justified transition
BARE_LABEL = re.compile(r"^\s*[EI][NS][TF][JP]\s*$")
REQUIRED = ("exam_id", "character_id", "location", "baseline_and_prior", "current_state_diagnosis",
            "multidimensional_state_vector", "mask_and_relational_expression", "continuity_and_coherence")


class LedgerIsAppendOnly(ValueError):
    pass


def _blank(v) -> bool:
    return v is None or (isinstance(v, (str, list, dict)) and not v)


def _f(check, description):
    return {"check": check, "description": description}


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def check_exam(e: dict) -> list:
    findings = []
    for k in REQUIRED:
        if k not in e:
            findings.append(_f("schema", f"the exam is missing {k}"))
    if findings:
        return findings
    loc = e["location"] or {}
    if _blank(loc.get("chapter")) or _blank(loc.get("scene")):
        findings.append(_f("location", "the exam is anchored to a chapter and scene"))

    b = e["baseline_and_prior"] or {}
    if _blank(b.get("baseline_personality_ref")):
        findings.append(_f("baseline", "the exam inherits its baseline from Personality Type (CD-03b)"))
    if b.get("dominant_ta_ego_state") not in EGO_STATES:
        findings.append(_f("ego state", f"the ego state must be one of {', '.join(EGO_STATES)}"))

    d = e["current_state_diagnosis"] or {}
    cs = d.get("current_state") or ""
    if _blank(cs) or BARE_LABEL.match(cs):
        findings.append(_f("bare label", "the current state is a described state, never a bare type label"))
    if d.get("state_classification") not in CLASSIFICATIONS:
        findings.append(_f("classification", f"state classification must be one of {', '.join(CLASSIFICATIONS)}"))
    if d.get("state_vs_trait_verdict") not in VERDICTS:
        findings.append(_f("state vs trait", f"the verdict must be one of {', '.join(VERDICTS)}"))
    for k in CAUSAL_CHAIN:
        if _blank(d.get(k)):
            findings.append(_f("causal chain", f"the chain is missing its {k.replace('_', ' ')}"))
    for m in d.get("active_defense_mechanisms") or []:
        if m not in DEFENSES:
            findings.append(_f("defense", f"{m!r} is not one of Inner Life's sixteen defenses"))
    s = d.get("stress_level_1_to_10")
    if not isinstance(s, int) or isinstance(s, bool) or not 1 <= s <= 10:
        findings.append(_f("stress", "the stress level is a whole number from 1 to 10"))
    cd = d.get("cognitive_dissonance_0_to_1")
    if not _num(cd) or not 0 <= cd <= 1:
        findings.append(_f("dissonance", "cognitive dissonance runs 0 to 1"))

    vec = e["multidimensional_state_vector"] or {}
    for dom, fields in DOMAINS.items():
        missing = [f for f in fields if _blank((vec.get(dom) or {}).get(f))]
        if missing:
            findings.append(_f("state vector", f"the {dom} domain is missing {', '.join(missing)}"))

    mr = e["mask_and_relational_expression"] or {}
    for k in ("internal_authentic_state", "desired_presentation_mask", "actual_external_presentation"):
        if _blank(mr.get(k)):
            findings.append(_f("mask", f"the exam is missing the {k.replace('_', ' ')}"))
    for r in mr.get("relationship_specific_variations") or []:
        if _blank(r.get("counterpart_id")) or r.get("counterpart_id") == e["character_id"] \
                or _blank(r.get("activated_state")):
            findings.append(_f("relational", "a variation names another character and the state it activates"))

    c = e["continuity_and_coherence"] or {}
    if _blank(c.get("state_transition_chain")):
        findings.append(_f("continuity", "the exam traces the state transition chain"))
    if _blank(c.get("evidence")):
        findings.append(_f("evidence", "the diagnosis is backed by evidence from the chapter"))
    if c.get("confidence") not in CONFIDENCE:
        findings.append(_f("confidence", f"confidence must be one of {', '.join(CONFIDENCE)}"))
    decisions = " ".join(c.get("author_decisions_required") or []).lower()
    verdict = d.get("state_vs_trait_verdict")
    if verdict in ESCALATE and "author" not in decisions and "arc" not in decisions:
        findings.append(_f("escalation", f"a {verdict.replace('_', ' ')} goes to the Author, never auto-applied"))
    if verdict == "arc_level_change" and "arc" not in decisions:
        findings.append(_f("escalation", "an arc-level change also goes to the Arc Developer"))
    if c.get("is_state_change_justified") is False and _blank(c.get("author_decisions_required")):
        findings.append(_f("continuity", "an unjustified state change goes to the Author"))
    return findings


def classify(occurrences: int, stable_anchors: int = 0, pages_spanned: int = 0, temporary_cause: bool = False,
             worldview_revelation: bool = False, restructuring: bool = False) -> str:
    """The state-vs-trait table: one crisis or a single deviation never becomes a trait."""
    if restructuring:
        return "arc_level_change"
    if worldview_revelation:
        return "belief_state_change"
    if pages_spanned >= 200 and occurrences >= STABLE_ANCHORS:
        return "developmental_change"
    if stable_anchors >= STABLE_ANCHORS:
        return "potential_trait_modification"
    if occurrences >= 2:
        return "behavioral_pattern"
    if temporary_cause:
        return "state"
    return "state_deviation"


def stress_expression(trait: str) -> str:
    """Stress reveals personality: the depleted-resource expression of a baseline trait."""
    if trait not in STRESS_EXPRESSION:
        raise ValueError(f"no stress expression mapped for {trait!r}")
    return STRESS_EXPRESSION[trait]


def append(ledger: list, entry: dict) -> list:
    """The Personality State Ledger is append-only and chapter-anchored."""
    if _blank(entry.get("chapter")) or _blank(entry.get("state")):
        raise ValueError("a ledger entry names its chapter and state")
    if any(x["chapter"] == entry["chapter"] for x in ledger):
        raise LedgerIsAppendOnly(f"chapter {entry['chapter']} is already in the ledger; append, never rewrite")
    if entry.get("drift", "Stable") not in DRIFT:
        raise ValueError(f"drift must be one of {', '.join(DRIFT)}")
    return [*copy.deepcopy(ledger), copy.deepcopy(entry)]


def eligible_for_trait_modification(ledger: list, pattern: str) -> bool:
    """Three or more stable anchors before any trait modification is eligible."""
    return sum(1 for x in ledger if x.get("anchor") and x.get("pattern") == pattern) >= STABLE_ANCHORS


def check_verdict(exam: dict, ledger: list, pattern: str) -> list:
    verdict = exam["current_state_diagnosis"].get("state_vs_trait_verdict")
    if verdict == "potential_trait_modification" and not eligible_for_trait_modification(ledger, pattern):
        return [_f("anchors", f"a trait modification of {pattern!r} needs {STABLE_ANCHORS}+ stable anchors")]
    return []


def continuity_breaks(ledger: list) -> list:
    """A sharp fall in stress from one chapter to the next (calm in Ch. 18 after a trauma in Ch. 17) needs a
    justified transition."""
    out = []
    for prev, cur in zip(ledger, ledger[1:]):
        if prev.get("stress", 0) - cur.get("stress", 0) >= CONTINUITY_DROP and _blank(cur.get("transition")):
            out.append(f"Ch. {cur['chapter']}: stress {prev['stress']} -> {cur['stress']} after Ch. {prev['chapter']} "
                       "with no justified transition")
    return out

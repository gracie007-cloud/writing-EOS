"""Character Type Profile checks (D81, the restructured Character Type Classifier page).

Character Type (CD-05) says what kind of character someone is in practical narrative, functional, agency, moral,
relational and genre terms, strictly from demonstrated behaviour. It is descriptive only: it records what the
character currently is and never decides what they should become, so a profile reaches canon only with the Author's
approval. It stays separate from Archetype Check (CD-04), whose profile it references, and from narrative function and
arc work. This module holds the parts that need no model:

* the six-axis taxonomy (A to D are closed lists; relationship and genre types are open but must be stated), plus the
  social type;
* the layered classification (primary, secondary, conditional, former, emergent), type distance with its rationale,
  the dynamic trajectory with a trigger for every shift, and the five confidence levels backed by evidence;
* the three ensemble diagnostics: type/behaviour conflict, type drift (silent promotion of a supporting character)
  and type redundancy (a crowded function where someone carries no utility of their own), each routed to the Author;
* the canon gate: nothing changes canon without the Author's approval.
"""

from __future__ import annotations

import copy

LABELS = ("type profile checks", "type drift and redundancy diagnostics")
NARRATIVE_POSITIONS = ("Protagonist", "Antagonist", "Deuteragonist", "Tritagonist", "Secondary protagonist",
                       "Supporting character", "Minor character", "Ensemble member", "Narrator", "Framing character")
DRAMATIC_FUNCTIONS = ("Catalyst", "Foil", "Confidant", "Mentor", "Guardian", "Rival", "Obstacle", "Ally", "Informant",
                      "Messenger", "Witness", "Investigator", "Intermediary", "Love interest", "Moral counterweight",
                      "Comic counterpoint", "Exposition carrier")
AGENCY_TYPES = ("Driver", "Responder", "Catalyst", "Reactive", "Strategist", "Manipulator", "Opportunist", "Observer",
                "Victim", "Survivor", "Instigator", "Protector", "Gatekeeper")
MORAL_TYPES = ("Hero", "Antihero", "Villain", "Antivillain", "Morally gray protagonist", "Reluctant hero",
               "Fallen hero", "Redeemed antagonist", "Tragic figure", "Innocent", "Opportunist", "Pragmatist",
               "Idealist", "Cynic")
GENRE_TYPES = {
    "mystery": ("Detective", "Suspect", "Informant", "Victim", "Investigator", "Red Herring", "Witness",
                "Hidden Antagonist"),
    "romance": ("Romantic Lead", "Love Interest", "Rival", "Matchmaker", "Obstacle", "Confidant"),
    "fantasy": ("Chosen One", "Mage", "Guardian", "Heir", "Usurper", "Seer", "Quest Companion"),
    "horror": ("Final Survivor", "Skeptic", "Believer", "Witness", "Victim", "Investigator", "Corrupted Survivor"),
}
CONFIDENCE = ("HIGH", "MODERATE", "LOW", "AMBIGUOUS", "UNRESOLVED")
TYPE_DISTANCE = ("LOW", "MODERATE", "HIGH", "VERY_HIGH", "REJECTED")
EVIDENCE_CHAIN = ("observed_behavior", "repeated_pattern", "narrative_function", "classification_candidate",
                  "contradictory_evidence", "final_classification")
UTILITIES = ("information", "emotional", "conflict", "relationship", "agency", "thematic", "arc", "scene")
SUPPORTING = ("Supporting character", "Minor character", "Ensemble member")
DRIFT_SIGNALS = ("pov", "independent_objective", "climax_control")
REQUIRED = ("character_id", "character_name", "chapter_range", "archetype_detector_ref", "taxonomy_stack",
            "layered_classification", "character_type_trajectory", "evidence_and_confidence", "diagnostics",
            "author_decisions_required")


class CanonLocked(ValueError):
    pass


def _blank(v) -> bool:
    return v is None or (isinstance(v, (str, list, dict)) and not v)


def _f(check, description):
    return {"check": check, "description": description}


def _axis(findings, name, block, allowed):
    block = block or {}
    if block.get("primary") not in allowed:
        findings.append(_f(name, f"{name} primary must be one of the listed types, got {block.get('primary')!r}"))
    for s in block.get("secondary") or []:
        if s not in allowed:
            findings.append(_f(name, f"{name} secondary type {s!r} is not on the list"))


def check_evidence_chain(chain: dict) -> list:
    """One tag's chain runs observed behaviour → … → final classification, with no link skipped."""
    return [_f("evidence chain", f"the evidence chain is missing {link}")
            for link in EVIDENCE_CHAIN if link != "contradictory_evidence" and _blank(chain.get(link))]


def check_profile(p: dict) -> list:
    findings = []
    for k in REQUIRED:
        if k not in p:
            findings.append(_f("schema", f"the profile is missing {k}"))
    if findings:
        return findings
    if _blank(p["archetype_detector_ref"]):
        findings.append(_f("boundary", "the profile must reference the Archetype Check (CD-04) profile"))

    t = p["taxonomy_stack"] or {}
    if "archetype" in t:
        findings.append(_f("boundary", "archetype belongs to Archetype Check (CD-04), not the type profile"))
    _axis(findings, "narrative position", t.get("narrative_position"), NARRATIVE_POSITIONS)
    _axis(findings, "dramatic function", t.get("dramatic_function"), DRAMATIC_FUNCTIONS)
    if t.get("agency_type") not in AGENCY_TYPES:
        findings.append(_f("agency", f"agency type {t.get('agency_type')!r} is not on the list"))
    if t.get("moral_behavioral_type") not in MORAL_TYPES:
        findings.append(_f("moral", f"moral/behavioural type {t.get('moral_behavioral_type')!r} is not on the list"))
    for r in t.get("relationship_types") or []:
        if _blank(r.get("target_character")) or _blank(r.get("relation_type")):
            findings.append(_f("relationship", "a relationship type names both its target and the relation"))
        elif r["target_character"] == p["character_id"]:
            findings.append(_f("relationship", "a relationship type is relational: it cannot target the character"))
    if any(_blank(g) for g in t.get("genre_character_types") or []):
        findings.append(_f("genre", "genre character types cannot be blank"))

    lc = p["layered_classification"] or {}
    if _blank(lc.get("primary_type")):
        findings.append(_f("layers", "the classification needs a primary type"))
    if lc.get("is_composite_hybrid") and _blank(lc.get("secondary_types")):
        findings.append(_f("layers", "a composite hybrid carries at least one secondary type"))
    for c in lc.get("conditional_types") or []:
        cond = c.split("—", 1)[1].strip() if "—" in c else ""
        if not cond:
            findings.append(_f("layers", f"conditional type {c!r} must state its condition (Type — condition)"))
    if lc.get("type_distance") not in TYPE_DISTANCE:
        findings.append(_f("type distance", f"type distance must be one of {', '.join(TYPE_DISTANCE)}"))
    elif lc["type_distance"] != "LOW" and _blank(lc.get("type_distance_rationale")):
        findings.append(_f("type distance", "a type distance above LOW needs its rationale"))

    for i, step in enumerate(p["character_type_trajectory"] or []):
        if _blank(step.get("chapter_or_phase")) or _blank(step.get("active_type")):
            findings.append(_f("trajectory", f"trajectory step {i + 1} names its chapter and active type"))
        if i and _blank(step.get("shift_trigger")):
            findings.append(_f("trajectory", f"trajectory step {i + 1} needs the trigger for the shift"))

    ev = p["evidence_and_confidence"] or {}
    if ev.get("confidence") not in CONFIDENCE:
        findings.append(_f("confidence", f"confidence must be one of {', '.join(CONFIDENCE)}"))
    elif ev["confidence"] != "UNRESOLVED" and _blank(ev.get("type_evidence")):
        findings.append(_f("evidence", "a classification is backed by demonstrated behaviour, not stated role"))

    d = p["diagnostics"] or {}
    decisions = p["author_decisions_required"] or []
    drift = d.get("type_drift_detected") or {}
    if drift.get("has_drift"):
        if _blank(drift.get("original_type")) or _blank(drift.get("current_demonstrated_type")) \
                or drift.get("original_type") == drift.get("current_demonstrated_type"):
            findings.append(_f("drift", "a drift names the original and the different demonstrated type"))
        if _blank(drift.get("evidence")):
            findings.append(_f("drift", "a drift needs its evidence"))
        if not any("drift" in x.lower() for x in decisions):
            findings.append(_f("author review", "type drift requires Author review"))
    for kind, key in (("conflict", "type_behavior_conflicts"), ("redundancy", "type_redundancy_flags")):
        if d.get(key) and not any(kind in x.lower() for x in decisions):
            findings.append(_f("author review", f"a type {kind} goes to the Author"))
    return findings


def detect_drift(stated_type: str, scenes: list) -> dict:
    """A supporting character who accumulates POV scenes, an independent objective and control of a climax has
    drifted into a Deuteragonist: flagged for the Author, never silently promoted."""
    counts = {s: sum(1 for sc in scenes if sc.get(s)) for s in DRIFT_SIGNALS}
    drifted = stated_type in SUPPORTING and all(counts.values())
    return {
        "has_drift": drifted,
        "original_type": stated_type,
        "current_demonstrated_type": "Deuteragonist" if drifted else stated_type,
        "evidence": [f"{s.replace('_', ' ')} in {n} scene(s)" for s, n in counts.items() if n],
        "author_review_required": drifted,
    }


def redundancy(cast: list) -> list:
    """Within a crowded dramatic function, each member must carry some utility the others don't."""
    groups: dict = {}
    for c in cast:
        bad = set(c.get("utilities") or ()) - set(UTILITIES)
        if bad:
            raise ValueError(f"unknown utilities for {c['character_id']}: {sorted(bad)}")
        groups.setdefault(c["dramatic_function"], []).append(c)
    flags = []
    for fn, members in groups.items():
        if len(members) < 2:
            continue
        for c in members:
            others = set().union(*(set(o.get("utilities") or ()) for o in members if o is not c))
            if not set(c.get("utilities") or ()) - others:
                flags.append(f"{c['character_id']} is one of {len(members)} {fn}s and carries no utility of its own")
    return flags


def apply_to_canon(profile: dict, canon: dict, author_approved: bool = False) -> dict:
    """Descriptive only: a profile changes canon solely with the Author's approval, and only when it is clean."""
    if not author_approved:
        raise CanonLocked("the type profile describes; only the Author's review updates canon")
    findings = check_profile(profile)
    if findings:
        raise ValueError(f"profile has {len(findings)} outstanding finding(s)")
    out = copy.deepcopy(canon)
    out[profile["character_id"]] = copy.deepcopy(profile)
    return out

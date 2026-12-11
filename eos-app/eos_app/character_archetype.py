"""Archetype Profile checks (D82, the restructured Character Archetype Detector page).

Archetype Check (CD-04) infers the deep psychological, symbolic, relational and narrative patterns a character
embodies, combines, subverts, inverts or rejects, from behaviour and never from resemblance or adjectives. It detects,
explains, compares and diagnoses; it never redesigns. A character that leans on a generic archetype hands off to the
Fictional Character Refiner, and the Author decides. Character type (CD-05) and tropes stay out of the archetype
profile. This module holds the parts that need no model:

* the 12-tier behavioural evidence hierarchy: an inference rests on repeated behaviour or choices under pressure,
  never on explicit description alone;
* the profile: the five planes (psychological, narrative, relational, symbolic, shadow) plus counter- and
  situational archetypes, the six psychological anchors, Archetype Distance 0 to 5 (descriptive, not a quality score)
  consistent with one of seven modes, arc coupling, and confidence backed by quotes;
* the ensemble diagnostics: archetype overdependence, archetype collision across nine differentiation axes, and the
  constellation's pairwise archetypal tensions, with overdependence and collisions routed to the Author.
"""

from __future__ import annotations

from itertools import combinations

LABELS = ("archetype profile checks", "archetype collision and constellation diagnostics")
ARCHETYPES = ("Mentor", "Trickster", "Caregiver", "Ruler", "Rebel", "Innocent", "Explorer", "Shadow", "Orphan",
              "Lover", "Seeker", "Witness", "Martyr", "Outcast", "Destroyer", "Guardian")
CAMPBELL_ROLES = ("Hero", "Threshold Guardian", "Herald", "Shapeshifter", "Ally")
GENERIC = ("Mentor", "Chosen One", "Rebel", "Femme Fatale", "Trickster", "Wise Old Man", "Innocent", "Warrior",
           "Caregiver")
EVIDENCE_HIERARCHY = ("repeated_behavior", "choices_under_pressure", "motivations", "relationship_patterns", "values",
                      "fears", "desires", "beliefs", "character_arc", "narrative_function", "symbolic_associations",
                      "explicit_description")
DIMENSIONS = ("core_desire", "core_fear", "value", "behavioral_pattern", "pressure_response", "relationship_pattern",
              "power_orientation", "moral_orientation", "agency", "wound", "defense", "shadow", "narrative_function",
              "arc", "symbolism")
PLANES = ("psychological_archetype", "narrative_archetype", "relational_archetypes", "symbolic_archetype",
          "shadow_archetype")
DISTANCE = {0: "conventional", 1: "recognizable with minor variation", 2: "substantially individualized",
            3: "hybridized", 4: "heavily subverted", 5: "deliberately rejected"}
MODES = ("Conventional", "Inverted", "Subverted", "Corrupted", "False_Archetype", "Hybrid", "Evolving")
CONFIDENCE = ("HIGH", "MODERATE", "LOW", "AMBIGUOUS")
ANCHORS = ("core_desire", "core_fear", "central_value", "wound", "defense", "repeated_behavioral_pattern")
DIFFERENTIATION = ("motivation", "morals", "method", "relationships", "worldview", "socioeconomic_position", "wound",
                   "arc", "symbolism")
# labels that belong to Character Type (CD-05) or to tropes, not to the archetype profile
NOT_ARCHETYPES = ("Protagonist", "Antagonist", "Deuteragonist", "Tritagonist", "Antihero", "Foil", "Detective",
                  "Bureaucrat", "Aristocrat", "Enemies to Lovers", "Found Family", "Mentor Dies", "Redemption Arc")
REQUIRED = ("character_id", "character_name", "character_type_classifier_ref", "archetype_stack", "distance_and_mode",
            "psychological_anchors", "evidence_and_confidence", "ensemble_diagnostics", "author_decisions_required")


def _blank(v) -> bool:
    return v is None or (isinstance(v, (str, list, dict)) and not v)


def _f(check, description):
    return {"check": check, "description": description}


def _norm(name: str) -> str:
    name = (name or "").strip()
    return name[4:] if name.lower().startswith("the ") else name


def check_inference(evidence: list) -> list:
    """Never classify by adjectives: the evidence carries its tier, and something must come from the top two."""
    findings = []
    for e in evidence:
        if e.get("tier") not in EVIDENCE_HIERARCHY:
            findings.append(_f("evidence tier", f"unknown evidence tier {e.get('tier')!r}"))
        if _blank(e.get("text")):
            findings.append(_f("evidence tier", "every evidence item quotes or cites the behaviour"))
    if not any(e.get("tier") in EVIDENCE_HIERARCHY[:2] for e in evidence):
        findings.append(_f("resemblance", "the inference needs repeated behaviour or choices under pressure, "
                                          "not description or resemblance"))
    return findings


def check_profile(p: dict) -> list:
    findings = []
    for k in REQUIRED:
        if k not in p:
            findings.append(_f("schema", f"the profile is missing {k}"))
    if findings:
        return findings

    s = p["archetype_stack"] or {}
    if _blank(s.get("primary_archetype")):
        findings.append(_f("stack", "the profile needs a primary archetype"))
    for plane in PLANES:
        if _blank(s.get(plane)):
            findings.append(_f("planes", f"the {plane.replace('_', ' ')} plane is empty"))
    for r in s.get("relational_archetypes") or []:
        if _blank(r.get("target_character")) or _blank(r.get("archetype")):
            findings.append(_f("planes", "a relational archetype names its target and the archetype"))
        elif r["target_character"] == p["character_id"]:
            findings.append(_f("planes", "a relational archetype is towards another character"))
    if _blank(s.get("archetype_signature")):
        findings.append(_f("stack", "the profile needs its archetype signature"))
    labels = [s.get("primary_archetype"), *(s.get("secondary_archetypes") or []),
              *(s.get(k) for k in ("psychological_archetype", "narrative_archetype", "symbolic_archetype",
                                   "shadow_archetype", "counter_archetype", "situational_archetype_under_pressure"))]
    for lab in labels:
        if lab and _norm(lab) in NOT_ARCHETYPES:
            findings.append(_f("boundary", f"{lab!r} is a character type or trope, not an archetype"))

    dm = p["distance_and_mode"] or {}
    dist, mode = dm.get("archetype_distance_0_to_5"), dm.get("expression_mode")
    if not isinstance(dist, int) or isinstance(dist, bool) or dist not in DISTANCE:
        findings.append(_f("distance", "Archetype Distance is a whole number from 0 to 5"))
        dist = None
    if mode not in MODES:
        findings.append(_f("mode", f"the expression mode must be one of {', '.join(MODES)}"))
    elif dist is not None:
        if (mode == "Conventional") != (dist <= 1):
            findings.append(_f("mode", f"mode {mode} does not fit distance {dist} ({DISTANCE[dist]})"))
        if mode == "Hybrid" and _blank(s.get("secondary_archetypes")):
            findings.append(_f("mode", "a hybrid names its secondary archetypes"))
    if (dist or 0) >= 2 and _blank(dm.get("subversion_or_inversion_analysis")):
        findings.append(_f("distance", "a distance of 2 or more explains where the character departs"))
    arc = dm.get("character_arc_relationship") or ""
    if mode == "Evolving" and arc.count("->") + arc.count("→") < 1:
        findings.append(_f("arc", "an evolving archetype traces initial expression -> final expression"))

    a = p["psychological_anchors"] or {}
    for k in ANCHORS:
        if _blank(a.get(k)):
            findings.append(_f("anchors", f"the {k.replace('_', ' ')} anchor is empty"))

    ev = p["evidence_and_confidence"] or {}
    if ev.get("confidence_label") not in CONFIDENCE:
        findings.append(_f("confidence", f"confidence must be one of {', '.join(CONFIDENCE)}"))
    score = ev.get("confidence_score")
    if not isinstance(score, (int, float)) or not 0 <= score <= 1:
        findings.append(_f("confidence", "the confidence score runs 0 to 1"))
    if _blank(ev.get("evidence_quotes")):
        findings.append(_f("evidence", "the archetype is backed by quoted manuscript behaviour"))

    d = p["ensemble_diagnostics"] or {}
    decisions = " ".join(p["author_decisions_required"] or []).lower()
    if d.get("archetype_overdependence_flag"):
        if _blank(d.get("cliche_risk_notes")):
            findings.append(_f("overdependence", "an overdependence flag explains the cliché risk"))
        if "refiner" not in decisions:
            findings.append(_f("handoff", "overdependence hands off to the Fictional Character Refiner"))
    if d.get("archetype_collision_flags") and "collision" not in decisions:
        findings.append(_f("author review", "an archetype collision goes to the Author"))
    return findings


def overdependence(primary: str, unlike: list) -> bool:
    """A generic archetype with nothing that makes the character unlike it is ARCHETYPE_OVERDEPENDENCE."""
    return _norm(primary) in GENERIC and not [u for u in unlike if not _blank(u)]


def collision(cast: list, shared_limit: int = 5) -> list:
    """Characters sharing a primary archetype must be differentiated: a pair that shares five or more of the nine
    axes is ARCHETYPE_COLLISION."""
    groups: dict = {}
    for c in cast:
        groups.setdefault(_norm(c["primary_archetype"]), []).append(c)
    flags = []
    for arch, members in groups.items():
        for x, y in combinations(members, 2):
            shared = [ax for ax in DIFFERENTIATION
                      if not _blank(x.get(ax)) and x.get(ax) == y.get(ax)]
            if len(shared) >= shared_limit:
                flags.append(f"{x['character_id']} and {y['character_id']} are both {arch} and share "
                             f"{', '.join(shared)}")
    return flags


def constellation(cast: list) -> list:
    """Pairwise archetypal tensions across the cast (Seeker <-> Ruler, Shadow <-> Seeker ...)."""
    return [f"{_norm(x['primary_archetype'])} <-> {_norm(y['primary_archetype'])} "
            f"({x['character_id']}, {y['character_id']})"
            for x, y in combinations(cast, 2)
            if _norm(x["primary_archetype"]) != _norm(y["primary_archetype"])]

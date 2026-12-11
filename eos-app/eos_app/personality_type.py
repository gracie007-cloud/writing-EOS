"""Personality Profile checks (D84, the restructured Personality Type Identifier page).

Personality Type (CD-03b) infers a character's most defensible personality configuration from recurring
psychological patterns across contexts, not from surface behaviour, stereotypes or a single questionnaire. It is
framework-agnostic first and probabilistic: never "definitely INTJ", always a strong fit, a plausible alternative, a
confidence and the primary ambiguity. It separates stable traits from temporary states, the social mask from the core,
and works both ways with Inner Life (CD-03a): personality describes the Psychological DNA, never dictates it. Role in
the narrative stays with Archetype Check and Character Type. This module holds the parts that need no model:

* the six lenses (MBTI, Big Five, Enneagram with an adjacent wing, temperament, attachment, motivational orientation)
  and the probabilistic MBTI fit;
* the four mandatory outputs: the core contradiction, mask vs core, the ten-state stress profile, and type distance
  with stereotype-risk flags routed to the Author;
* trait vs state across the five diagnostic conditions: a pattern seen only under crisis or pressure is a state, not
  a trait, so a single crisis never mistypes a character;
* agreement with the Psychological DNA, and the relational pairings fed to the Relationship Ledger.
"""

from __future__ import annotations

import re

LABELS = ("personality profile checks", "psychological dna agreement")
LENSES = ("mbti", "big_five_ocean", "enneagram", "temperament", "attachment_orientation", "motivational_orientation")
MBTI = re.compile(r"^[EI][NS][TF][JP]$")
OCEAN = ("openness", "conscientiousness", "extraversion", "agreeableness", "neuroticism")
TEMPERAMENT = ("Choleric", "Sanguine", "Melancholic", "Phlegmatic", "Mixed")
ATTACHMENT = ("Secure", "Anxious", "Avoidant", "Fearful-Avoidant")
MOTIVATIONS = ("Achievement", "Security", "Autonomy", "Belonging", "Power", "Meaning", "Recognition", "Mastery")
CONFIDENCE = ("HIGH", "MODERATE_HIGH", "MODERATE", "LOW", "AMBIGUOUS")
CONDITIONS = ("baseline", "pressure", "intimacy", "conflict", "crisis")
STRESS_STATES = ("baseline", "stressed", "threatened", "humiliated", "abandoned", "powerful", "powerless", "intimate",
                 "grieving", "morally_conflicted")
MASK = ("core_personality", "public_social_persona", "private_self", "defensive_personality", "ideal_self",
        "shadow_behavior")
SIGNATURE = ("primary_pattern", "secondary_pattern", "core_personality_contradiction", "shadow_pattern",
             "stress_pattern", "relational_pattern")
DISTANCE = ("LOW", "MODERATE", "HIGH", "VERY_HIGH")
STEREOTYPES = {"INTJ": ("emotionless", "mastermind"), "ENFP": ("chaotic", "bubbly"),
               "INFJ": ("mystical", "prophetic"), "ENTP": ("sarcastic", "argumentative")}
# Inner Life's five attachment tendencies against this page's four orientations ("Mixed" agrees with any)
DNA_ATTACHMENT = {"Anxious-Preoccupied": "Anxious", "Dismissive-Avoidant": "Avoidant",
                  "Fearful-Avoidant": "Fearful-Avoidant", "Secure": "Secure"}
REQUIRED = ("character_id", "character_name", "cpsa_psychological_dna_ref", "personality_signature",
            "probabilistic_framework_mappings", "mask_vs_core", "stress_personality_profile",
            "behavioral_and_relational_dynamics", "diagnostics_and_longitudinal_tracking")


def _blank(v) -> bool:
    return v is None or (isinstance(v, (str, list, dict)) and not v)


def _f(check, description):
    return {"check": check, "description": description}


def wing_ok(core: int, wing: str) -> bool:
    adjacent = {core % 9 + 1, (core - 2) % 9 + 1}
    m = re.fullmatch(r"(\d)w(\d)", wing or "")
    return bool(m) and int(m.group(1)) == core and int(m.group(2)) in adjacent


def check_profile(p: dict) -> list:
    findings = []
    for k in REQUIRED:
        if k not in p:
            findings.append(_f("schema", f"the profile is missing {k}"))
    if findings:
        return findings
    if _blank(p["cpsa_psychological_dna_ref"]):
        findings.append(_f("bidirectional", "the profile references the Psychological DNA from Inner Life (CD-03a)"))

    sig = p["personality_signature"] or {}
    for k in SIGNATURE:
        if _blank(sig.get(k)):
            findings.append(_f("contradiction" if k == "core_personality_contradiction" else "signature",
                               f"the signature is missing its {k.replace('_', ' ')}"))

    fw = p["probabilistic_framework_mappings"] or {}
    mb = fw.get("mbti") or {}
    if not MBTI.match(mb.get("strong_fit") or ""):
        findings.append(_f("mbti", f"strong fit {mb.get('strong_fit')!r} is not an MBTI type"))
    alt = mb.get("plausible_alternative") or ""
    if not MBTI.match(alt) or alt == mb.get("strong_fit"):
        findings.append(_f("probabilistic", "typing is probabilistic: name a different plausible alternative"))
    if mb.get("confidence") not in CONFIDENCE:
        findings.append(_f("probabilistic", f"MBTI confidence must be one of {', '.join(CONFIDENCE)}"))
    if _blank(mb.get("primary_ambiguity")):
        findings.append(_f("probabilistic", "the typing states its primary ambiguity"))
    if _blank(mb.get("evidence_quotes")):
        findings.append(_f("evidence", "the MBTI fit is backed by quoted behaviour"))
    ocean = fw.get("big_five_ocean") or {}
    for trait in OCEAN:
        t = ocean.get(trait) or {}
        s = t.get("score")
        if not isinstance(s, (int, float)) or isinstance(s, bool) or not 0 <= s <= 1:
            findings.append(_f("big five", f"{trait} scores 0 to 1"))
        elif _blank(t.get("evidence")):
            findings.append(_f("big five", f"{trait} needs its evidence"))
    en = fw.get("enneagram") or {}
    core = en.get("core_type")
    if not isinstance(core, int) or isinstance(core, bool) or not 1 <= core <= 9:
        findings.append(_f("enneagram", "the Enneagram core type runs 1 to 9"))
    elif not wing_ok(core, en.get("wing")):
        findings.append(_f("enneagram", f"wing {en.get('wing')!r} must be {core}w and an adjacent type"))
    if _blank(en.get("core_fear")) or _blank(en.get("core_desire")):
        findings.append(_f("enneagram", "the Enneagram names its core fear and core desire"))
    if fw.get("temperament") not in TEMPERAMENT:
        findings.append(_f("temperament", f"temperament must be one of {', '.join(TEMPERAMENT)}"))
    if fw.get("attachment_orientation") not in ATTACHMENT:
        findings.append(_f("attachment", f"attachment orientation must be one of {', '.join(ATTACHMENT)}"))
    mo = fw.get("motivational_orientation") or []
    if not mo or any(m not in MOTIVATIONS for m in mo):
        findings.append(_f("motivation", f"motivational orientation is drawn from {', '.join(MOTIVATIONS)}"))

    mask = p["mask_vs_core"] or {}
    for k in MASK:
        if _blank(mask.get(k)):
            findings.append(_f("mask", f"mask vs core is missing the {k.replace('_', ' ')}"))
    if not _blank(mask.get("public_social_persona")) and mask.get("public_social_persona") == mask.get("private_self"):
        findings.append(_f("mask", "the social persona and the private self must differ"))

    stress = p["stress_personality_profile"] or {}
    for k in STRESS_STATES:
        if _blank(stress.get(k)):
            findings.append(_f("stress", f"the stress profile is missing the {k.replace('_', ' ')} state"))
    if not _blank(stress.get("baseline")) and stress.get("baseline") == stress.get("stressed"):
        findings.append(_f("stress", "stressed behaviour must differ from baseline"))

    for r in (p["behavioral_and_relational_dynamics"] or {}).get("interpersonal_pairings") or []:
        if _blank(r.get("counterpart_id")) or r.get("counterpart_id") == p["character_id"] or _blank(r.get("dynamic")):
            findings.append(_f("relational", "a pairing names another character and its dynamic"))

    d = p["diagnostics_and_longitudinal_tracking"] or {}
    if d.get("personality_type_distance") not in DISTANCE:
        findings.append(_f("type distance", f"type distance must be one of {', '.join(DISTANCE)}"))
    decisions = " ".join(d.get("author_decisions_required") or []).lower()
    if d.get("personality_stereotype_risk_flags") and "stereotype" not in decisions:
        findings.append(_f("author review", "a personality stereotype risk goes to the Author"))
    return findings


def stereotype_risk(mbti: str, description: str) -> list:
    """PERSONALITY STEREOTYPE RISK: the character has collapsed into its type's cliché."""
    words = STEREOTYPES.get(mbti, ())
    text = (description or "").lower()
    return [f"{mbti}: {' '.join(words)} cliché"] if words and all(w in text for w in words) else []


def check_conditions(observations: list) -> list:
    seen = {o.get("condition") for o in observations}
    return [_f("conditions", f"no observation under the {c} condition") for c in CONDITIONS if c not in seen]


def trait_or_state(observations: list) -> dict:
    """A pattern is a stable trait when it shows at baseline and in at least three of the five conditions; one seen
    only under pressure or crisis is a temporary state; anything else is not yet settled."""
    by_pattern: dict = {}
    for o in observations:
        if o.get("condition") not in CONDITIONS:
            raise ValueError(f"unknown condition {o.get('condition')!r}")
        by_pattern.setdefault(o["pattern"], set()).add(o["condition"])
    out = {}
    for pattern, conds in by_pattern.items():
        if "baseline" in conds and len(conds) >= 3:
            out[pattern] = "TRAIT"
        elif conds <= {"pressure", "crisis"}:
            out[pattern] = "STATE"
        else:
            out[pattern] = "UNSETTLED"
    return out


def agrees_with_dna(profile: dict, dna: dict) -> list:
    """Bidirectional with Inner Life: the profile describes the Psychological DNA it references and never contradicts
    it."""
    findings = []
    if profile["character_id"] != dna["character_id"]:
        findings.append(_f("bidirectional", "the profile and the Psychological DNA describe different characters"))
    tendency = dna["psychological_foundation"].get("attachment_tendency")
    orientation = profile["probabilistic_framework_mappings"].get("attachment_orientation")
    if tendency != "Mixed" and DNA_ATTACHMENT.get(tendency) != orientation:
        findings.append(_f("bidirectional", f"attachment {orientation!r} contradicts the DNA's {tendency!r}: "
                                            "personality describes psychology, never dictates it"))
    return findings


def relational_pairing(a: dict, b: dict) -> str | None:
    """Avoidant + Autonomy against Anxious + Belonging is the Pursuer <-> Distancer pattern."""
    def distancer(x):
        return x.get("attachment") == "Avoidant" and "Autonomy" in x.get("motivations", ())

    def pursuer(x):
        return x.get("attachment") == "Anxious" and "Belonging" in x.get("motivations", ())

    if distancer(a) and pursuer(b):
        return f"{b['id']} pursues <-> {a['id']} distances"
    if distancer(b) and pursuer(a):
        return f"{a['id']} pursues <-> {b['id']} distances"
    return None

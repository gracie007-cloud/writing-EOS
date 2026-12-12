"""Name critique checks (D91, the restructured Character Name Critique page).

Name Check (16) is the Onomastic Consultant, Phonetic/Etymological Auditor & Cast Collision Analyst: it asks whether
a name belongs to this person and what the reader will unconsciously assume because of it. It diagnoses and never
renames; it gives no numeric scores; a common name is not a defect. The Team Lead runs the context-rich reading and
the Blind Name Test; the KNOW co-lead verifies era, culture and trademark; the THINK co-lead audits cast collisions;
alternatives are generated only when the Author asks. The Author chooses at G2, and unchosen candidates go to the
run's Name Reserve. This module holds the parts that need no model:

* the critique card schema and its nine dimensions;
* the five-value verdict, with no numeric scores anywhere in the card;
* the Blind Name Test delta;
* the cast collision audit (first letter, ending, syllables, visual shape, shared nicknames), which the card may not
  understate;
* the AI-slop naming corpus;
* the no-rename rule and the author-gated alternatives;
* the Author's choice and the Name Reserve.

A finding is {"check", "description"}.
"""

from __future__ import annotations

import re

LABELS = ("name critique checks", "cast collision audit", "name reserve")
SECTIONS = ("critique_id", "project_id", "character_id", "evaluated_name", "nine_dimension_evaluation",
            "blind_name_test", "verdict", "author_action_required")
DIMENSIONS = ("character_fit", "era_and_setting_fit", "cultural_authenticity", "social_signal", "phonetic_profile",
              "visual_profile", "cast_collision_analysis", "cliche_and_ai_slop_check", "symbolic_load",
              "narrative_utility")
VERDICTS = ("RETAIN", "RETAIN — WITH CAVEAT", "MODIFY", "REPLACE", "AUTHOR DECISION")
NEEDS_AUTHOR = ("MODIFY", "REPLACE", "AUTHOR DECISION")
CONFIDENCE = ("HIGH", "MODERATE", "LOW")
RISKS = ("NONE", "LOW", "MODERATE", "HIGH")              # in rising order
INTENTIONAL = ("deliberately ordinary", "deliberately ironic", "culturally specific", "historically accurate",
               "symbolically loaded", "intentionally misleading", "completely neutral")
# the page's AI-Slop Naming Bias Corpus: names a model reaches for out of statistical convenience
SLOP_CORPUS = ("elara", "lyra", "kael", "kaelen", "thorne", "arin", "seraphina", "malakor", "cipher")
MIN_ALTERNATIVES = 20
_SCORE = re.compile(r"\b\d+(?:\.\d+)?\s*/\s*(?:10|100|5)\b|\b(?:score|rating)d?\s*(?:of|:|=)?\s*\d", re.I)
_VOWELS = re.compile(r"[aeiouy]+")


class GateRefused(Exception):
    """Renaming and alternatives belong to the Author."""


def _blank(v) -> bool:
    return v is None or (isinstance(v, (str, list, dict)) and not v) or (isinstance(v, str) and not v.strip())


def _f(check, description):
    return {"check": check, "description": description}


def _k(s) -> str:
    return re.sub(r"[^a-z]", "", str(s or "").casefold())


def syllables(name: str) -> int:
    """A reading-aloud syllable estimate: vowel groups, a silent final e dropped, at least one."""
    w = _k(name)
    n = len(_VOWELS.findall(w))
    if w.endswith("e") and not w.endswith(("le", "ee")) and n > 1:
        n -= 1
    return max(n, 1)


def _distance(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def collisions(name: str, cast: dict) -> dict:
    """For each other cast member ({name: [nicknames]}), the ways the two first names could be confused."""
    a = _k(str(name).split()[0]) if str(name).split() else ""
    own = {_k(n) for n in cast.get(name, [])}
    out = {}
    for other, nicks in cast.items():
        if other == name or not str(other).split():
            continue
        b = _k(str(other).split()[0])
        why = []
        if a[:1] == b[:1] and syllables(a) == syllables(b):
            why.append("first letter and syllable count")
        if len(a) > 2 and len(b) > 2 and a[-2:] == b[-2:]:
            why.append("ending")
        if _distance(a, b) <= max(1, min(len(a), len(b)) // 3):
            why.append("visual shape")
        if own & {_k(n) for n in nicks}:
            why.append("nickname")
        if why:
            out[other] = why
    return out


def collision_risk(found: dict) -> str:
    """HIGH for a near-identical shape or three shared features, MODERATE for two, LOW for one."""
    if not found:
        return "NONE"
    worst = max(len(w) for w in found.values())
    if any("visual shape" in w for w in found.values()) or worst >= 3:
        return "HIGH"
    return "MODERATE" if worst == 2 else "LOW"


def is_slop(name: str) -> bool:
    return any(_k(part) in SLOP_CORPUS for part in str(name).split())


def numeric_scores(node, path="") -> list:
    """Every place a numeric quality score has crept into the card."""
    out = []
    if isinstance(node, dict):
        for k, v in node.items():
            out += numeric_scores(v, f"{path}.{k}" if path else k)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            out += numeric_scores(v, f"{path}[{i}]")
    elif isinstance(node, str) and _SCORE.search(node):
        out.append(path)
    return out


def check_card(card: dict, current_name: str, cast: dict | None = None) -> list:
    """Every way the critique card breaks the schema or the page's rules. `current_name` is the character's name now;
    `cast` maps every named character (this one included) to their nicknames."""
    out = [_f("schema", f"the card has no {k}") for k in SECTIONS if k not in card]
    if out:
        return out
    ev = card["evaluated_name"]
    if str(ev.get("full_name", "")).strip() != str(current_name).strip():
        out.append(_f("no rename", f"the card evaluates {ev.get('full_name')!r}, not the character's name "
                                   f"{current_name!r}: only the Author renames"))
    dims = card["nine_dimension_evaluation"]
    out += [_f("dimensions", f"no {k}") for k in DIMENSIONS if _blank(dims.get(k))]
    blind = card["blind_name_test"]
    if _blank(blind.get("context_blind_projected_impression")) or _blank(blind.get("delta_vs_intended_characterization")):
        out.append(_f("blind name test", "the Blind Name Test was not run, or its delta is missing"))
    v = card["verdict"]
    if v.get("recommendation") not in VERDICTS:
        out.append(_f("verdict", f"{v.get('recommendation')!r} is not one of the five verdicts"))
    if v.get("confidence") not in CONFIDENCE:
        out.append(_f("verdict", f"confidence {v.get('confidence')!r} is not HIGH, MODERATE or LOW"))
    if _blank(v.get("primary_reasoning")):
        out.append(_f("verdict", "the verdict gives no reasoning"))
    if v.get("suggested_modifications_if_modify") and v.get("recommendation") != "MODIFY":
        out.append(_f("no rename", "modifications suggested without a MODIFY verdict: alternatives need the Author"))
    if v.get("recommendation") in NEEDS_AUTHOR and card["author_action_required"] is not True:
        out.append(_f("author gate", f"a {v.get('recommendation')} verdict needs the Author's action"))
    out += [_f("no numeric scores", f"{p} carries a numeric score") for p in numeric_scores(card)]
    slop = (dims.get("cliche_and_ai_slop_check") or {}).get("is_statistically_common_ai_name")
    if is_slop(current_name) and slop is not True:
        out.append(_f("ai slop", f"{current_name!r} is in the AI-slop naming corpus but the card says it is not"))
    if cast:
        found = collisions(current_name, cast)
        cc = dims.get("cast_collision_analysis") or {}
        said = cc.get("visual_or_auditory_confusion_risk")
        if said not in RISKS:
            out.append(_f("cast collision", f"risk {said!r} is not HIGH, MODERATE, LOW or NONE"))
        elif RISKS.index(said) < RISKS.index(collision_risk(found)):
            out.append(_f("cast collision", f"the card says {said}; the cast audit finds {collision_risk(found)}"))
        listed = " ".join(cc.get("collisions_detected") or []).casefold()
        out += [_f("cast collision", f"{other!r} collides ({', '.join(why)}) but is not listed")
                for other, why in found.items() if str(other).casefold() not in listed]
    return out


def request_alternatives(by: str, count: int = MIN_ALTERNATIVES) -> dict:
    """The Conditional Specialist runs only on the Author's explicit request."""
    if by != "author":
        raise GateRefused("alternative names are generated only when the Author asks")
    return {"requested_by": "author", "min_count": max(count, MIN_ALTERNATIVES)}


def check_alternatives(names, cast: dict | None = None, minimum: int = MIN_ALTERNATIVES) -> list:
    """The requested alternatives: enough of them, no repeats, no slop, none a high collision with the cast."""
    out = []
    if len(names) < minimum:
        out.append(_f("alternatives", f"{len(names)} of {minimum} alternatives"))
    keys = [_k(n) for n in names]
    out += [_f("alternatives", f"{n!r} repeats") for i, n in enumerate(names) if keys[i] in keys[:i]]
    out += [_f("ai slop", f"{n!r} is in the AI-slop naming corpus") for n in names if is_slop(n)]
    for n in names:
        if cast and collision_risk(collisions(n, {**cast, n: []})) == "HIGH":
            out.append(_f("cast collision", f"{n!r} would collide with the cast"))
    return out


def choose(chosen: str, candidates, reserve=(), by: str = "author") -> tuple:
    """The Author's choice at G2: the chosen name goes to canon, the unchosen candidates to the Name Reserve."""
    if by != "author":
        raise GateRefused("only the Author chooses a character's name")
    if chosen not in candidates:
        raise GateRefused(f"{chosen!r} is not one of the candidates")
    kept = list(reserve)
    seen = {_k(r) for r in kept}
    for c in candidates:
        if c != chosen and _k(c) not in seen:
            kept.append(c)
            seen.add(_k(c))
    return chosen, [r for r in kept if _k(r) != _k(chosen)]

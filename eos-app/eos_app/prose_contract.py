"""Prose Contract checks (D75, the restructured Prose Realization page).

First Draft (32) writes each scene's prose under a locked Prose Contract: what the scene must do, where it starts and
must end, the Character Direction it obeys (NEW-42), its required turns, its voice, its emotional trajectory, what the
reader may learn and what must stay hidden, and its length. The routed writer returns the draft with a seven-gate
self-assessment. This module holds the parts that need no model: the contract's shape, the length check on the counted
words (never the writer's own count), the banned style anti-patterns and the prohibited spoilers, which must not
appear in the prose, and the self-assessment's shape. A gate the writer FLAGs goes to the independent checkers
(Continuity Checker 33, Style Checker 34) as a note; a self-assessed PASS never stands in for their checks.
"""

from __future__ import annotations

import re

LABEL = "prose contract, length and leak checks"   # the code part, as component_inputs.yaml names it
SECTIONS = ("narrative_purpose", "opening_state", "closing_state_required", "character_direction_refs",
            "structural_requirements", "narrative_voice", "emotional_trajectory", "information_control",
            "target_word_count_range")
DISTANCES = ("immediate", "close", "moderate", "distant")
GATES = ("fidelity", "voice", "dramatic_realization", "subtext", "emotional_credibility", "prose_integrity",
         "continuity")
VERDICTS = ("PASS", "FLAG")


def word_count(text: str) -> int:
    return len(re.findall(r"\b[\w'’-]+\b", text or ""))


def target_range(text) -> tuple | None:
    """'1800-2400' (or an en dash, or 'to') as (1800, 2400); None if it is not a range of two whole numbers."""
    m = re.fullmatch(r"\s*(\d[\d,]*)\s*(?:-|–|—|to)\s*(\d[\d,]*)\s*(?:words)?\s*", str(text or ""), re.I)
    if not m:
        return None
    lo, hi = (int(g.replace(",", "")) for g in m.groups())
    return (lo, hi) if 0 < lo <= hi else None


def _empty(v) -> bool:
    return v is None or (isinstance(v, (str, list, dict)) and not v)


def check_contract(contract: dict) -> list:
    out = [{"check": "contract", "description": f"the contract has no {k}"} for k in SECTIONS
           if _empty(contract.get(k))]
    if out:
        return out
    voice = contract["narrative_voice"]
    if voice.get("narrative_distance") not in DISTANCES:
        out.append({"check": "contract", "description": f"narrative distance {voice.get('narrative_distance')!r} "
                                                        f"is not one of {', '.join(DISTANCES)}"})
    for k in ("style_dna_ref", "pov_and_tense"):
        if _empty(voice.get(k)):
            out.append({"check": "contract", "description": f"the narrative voice has no {k}"})
    if _empty(contract["structural_requirements"].get("required_events_and_turns")):
        out.append({"check": "contract", "description": "the contract names no required event or turn"})
    traj = contract["emotional_trajectory"]
    for k in ("entering_condition", "exiting_condition"):
        if _empty(traj.get(k)):
            out.append({"check": "contract", "description": f"the emotional trajectory has no {k}"})
    if target_range(contract["target_word_count_range"]) is None:
        out.append({"check": "contract", "description": f"target word count {contract['target_word_count_range']!r} "
                                                        f"is not a range such as 1800-2400"})
    return out


def _present(phrase: str, text: str) -> bool:
    return bool(phrase.strip()) and re.search(r"(?<!\w)" + re.escape(phrase.strip()) + r"(?!\w)", text, re.I)


def check_draft(pc: dict) -> list:
    """Findings on one Prose Contract and its draft: [{check, description}]. Empty means code found nothing; the
    seven gates are still judged by the independent checkers."""
    contract, draft = pc.get("contract", {}), pc.get("draft_output", {})
    out = check_contract(contract)
    text = draft.get("prose_text") or ""
    if not text.strip():
        return out + [{"check": "draft", "description": "the draft has no prose"}]
    n = word_count(text)
    if draft.get("word_count") not in (None, n):
        out.append({"check": "length", "description": f"the draft reports {draft['word_count']} words; it has {n}"})
    rng = target_range(contract.get("target_word_count_range"))
    if rng and not rng[0] <= n <= rng[1]:
        out.append({"check": "length", "description": f"{n} words is outside the contract's {rng[0]}-{rng[1]}"})
    for p in contract.get("narrative_voice", {}).get("banned_style_anti_patterns", []):
        if _present(p, text):
            out.append({"check": "anti-pattern", "description": f"the banned pattern {p!r} is in the prose"})
    for s in contract.get("information_control", {}).get("strictly_prohibited_spoilers", []):
        if _present(s, text):
            out.append({"check": "spoiler", "description": f"the prohibited spoiler {s!r} is in the prose"})
    gates = draft.get("self_assessment_7_gates") or {}
    for g in GATES:
        if gates.get(g) not in VERDICTS:
            out.append({"check": "self-assessment", "description": f"gate {g} is {gates.get(g)!r}, not PASS or FLAG"})
    if flagged(pc) and not gates.get("notes_for_independent_auditors"):
        out.append({"check": "self-assessment", "description": "gates are FLAGged with no note for the checkers"})
    return out


def flagged(pc: dict) -> list:
    """The gates the writer FLAGged, in gate order: notes for Continuity Checker 33 and Style Checker 34."""
    gates = (pc.get("draft_output") or {}).get("self_assessment_7_gates") or {}
    return [g for g in GATES if gates.get(g) == "FLAG"]

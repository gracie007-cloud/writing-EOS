"""The First Draft's mechanical parts (D97, the restructured First Draft page, 2026-12-12, the Author).

First Draft (32) is the Dramatic Realization Engine: Layer 1 of the three-layer drafting loop each scene runs before it
enters the manuscript (Layer 1 scene draft, Layer 2 refinement under named modes, Layer 3 continuity audit by the Logic
Check and Gemini 4 Carbon). The upstream system decides what the story is; the draft decides how it sounds on the page,
without quietly making new decisions. When the brief is silent it makes the smallest creative decision (the
Minimum-Invention Rule). Write the scene; do not redesign it.

Code holds what can be counted: the scene packet is complete (never "write chapter 7"); the dialogue mode is one of two
and integrated mode carries the Dialogue Generator's approved lines, which the prose keeps word for word; every required
revelation lands and no withheld truth, banned pattern or stock AI trope appears; the prose has no preamble, word-count
note or recap; its length is near the budget; the Faithful Dramatic Realization rubric adds to 100 and is scored on all
eight dimensions; the layers run in order; only a scene that passes all seven Layer 3 gates, approved by the Author,
enters the manuscript. Character authenticity, subtext, causality and craft are judged by the checkers (P8).
A finding is {"check", "description"}.
"""
from __future__ import annotations

import re
from copy import deepcopy

from eos_app.plot_scene_brief import GateRefused, _blank, _f, _norm
from eos_app.prose_contract import _present, word_count

LABELS = ("scene packet and dialogue mode", "realization rubric and manuscript gate")

# The scene packet, in the page's six groups (§3.1). The page calls it 24 fields; its schema lists these 25.
IDENTITY = ("scene_id", "chapter", "pov", "pov_character", "target_word_count")
CONTRACTS = ("plot_contract", "character_contract", "world_contract", "dialogue_mode")
DRAMATIC = ("scene_objective", "hidden_objective", "conflict", "stakes", "emotional_state", "character_state_delta")
LOCKS = ("required_revelations", "required_withholdings", "world_rules", "chronology_constraints",
         "continuity_constraints")
BOUNDARIES = ("opening_condition", "ending_condition")
VOICE = ("voice_profile", "style_rules", "banned_patterns")
PACKET = IDENTITY + CONTRACTS + DRAMATIC + LOCKS + BOUNDARIES + VOICE
LISTS = LOCKS + ("style_rules", "banned_patterns")       # lists; a scene may lock nothing in one of them
DIALOGUE_MODES = ("integrated", "direct")

MAY = ("dramatize locked beats", "characterize through behavior", "render sensory experience",
       "integrate (direct mode: create) natural dialogue", "build subtext", "vary rhythm and syntax",
       "choose voice-authentic metaphors", "control micro-pacing", "transition between beats",
       "make the scene emotionally alive")
MAY_NOT = ("change the plot or beat order", "add major events", "remove required events", "alter motivations",
           "introduce new world rules or lore", "resolve withheld information early", "change chronology",
           "alter POV or leak non-POV knowledge", "invent conflicting backstory", "manufacture a twist",
           "override the author's architecture")

# Faithful Dramatic Realization (§4.1): dimension, weight, who judges it.
RUBRIC = (("scene_contract_fidelity", 20, "Logic Check"),
          ("character_authenticity", 20, "Emotional Critique + Gemini 4 Carbon"),
          ("voice_style_fidelity", 15, "Style Check"),
          ("emotional_subtextual_depth", 15, "Emotional Critique"),
          ("narrative_causality", 10, "Logic Check"),
          ("dialogue_quality", 10, "Style Check"),
          ("sensory_grounding", 5, "Gemini 4 Carbon + Style Check"),
          ("sentence_craft", 5, "Layer 2 fine-tuning"))
WEIGHTS = {d: w for d, w, _ in RUBRIC}
assert sum(WEIGHTS.values()) == 100

LAYERS = ("scene_draft", "scene_refinement", "continuity_audit")
# Layer 3 (§4.3): gate, owner. "logic" is the Logic Check (GPT-6.2 Sol); "canon" is Gemini 4 Carbon (Continuity Check 33).
AUDIT_GATES = (("chronology", "logic + canon"), ("character_knowledge", "canon"), ("world_rules", "canon"),
               ("causal_consistency", "logic"), ("continuity", "canon"), ("setup_payoff", "logic"),
               ("scene_contract_compliance", "logic"))
LENGTH_TOLERANCE = 0.15            # the draft lands within 15% of target_word_count; past that it is rushed or padded

_I = re.IGNORECASE
_PREAMBLE = re.compile(r"^\s*(here(?:'s| is)\b|sure\b|certainly\b|below is\b|okay,|of course\b)", _I)
_COUNT_NOTE = re.compile(r"\bword count\s*[:=]|\(\s*~?\d[\d,]*\s+words\s*\)", _I)
_RECAP = re.compile(r"^\s*(in this scene\b|summary\s*:|this scene (?:shows|establishes|ends)\b)", _I)
TROPES = (re.compile(r"\bbreath (?:s?he|they|I|we|you) (?:didn't|did not) know (?:s?he|they|I|we|you) "
                     r"(?:was|were|had been) holding\b", _I),)


def check_packet(packet: dict, dialogue=()) -> list:
    """Findings on a scene packet before drafting; empty means it may be drafted."""
    out = [_f("packet", f"the scene packet has no {k}") for k in PACKET
           if k not in packet or (k not in LISTS and _blank(packet[k]))]
    out += [_f("packet", f"{k} is not a list") for k in LISTS if k in packet and not isinstance(packet[k], list)]
    n = packet.get("target_word_count")
    if "target_word_count" in packet and not (isinstance(n, int) and not isinstance(n, bool) and n > 0):
        out.append(_f("packet", f"target_word_count {n!r} is not a positive whole number"))
    mode = packet.get("dialogue_mode")
    if mode not in (None, "") and mode not in DIALOGUE_MODES:
        out.append(_f("dialogue", f"dialogue mode {mode!r} is not integrated or direct"))
    if mode == "integrated" and not dialogue:
        out.append(_f("dialogue", "integrated mode needs the Dialogue Generator's approved lines"))
    if mode == "direct" and dialogue:
        out.append(_f("dialogue", "direct mode drafts its own dialogue; approved lines mean integrated mode"))
    held = {_norm(w) for w in packet.get("required_withholdings") or [] if isinstance(w, str)}
    for r in packet.get("required_revelations") or []:
        if isinstance(r, str) and _norm(r) in held:
            out.append(_f("packet", f"{r!r} is both a required revelation and a required withholding"))
    return out


def _line(d) -> str:
    return d.get("line", "") if isinstance(d, dict) else str(d)


def check_draft(packet: dict, text: str, dialogue=()) -> list:
    """Findings on a Layer 1 draft against its packet; empty means code found nothing (the checkers still judge it)."""
    if not (text or "").strip():
        return [_f("draft", "the draft has no prose")]
    out = []
    paras = [p for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
    if _PREAMBLE.search(paras[0]):
        out.append(_f("output", "the draft opens with a preamble; it outputs the scene only"))
    if _COUNT_NOTE.search(text):
        out.append(_f("output", "the draft carries a word-count note"))
    if _RECAP.search(paras[-1]):
        out.append(_f("output", "the draft ends with a recap of the scene"))
    for r in packet.get("required_revelations") or []:
        if not _present(r, text):
            out.append(_f("revelation", f"the required revelation {r!r} does not land on the page"))
    for w in packet.get("required_withholdings") or []:
        if _present(w, text):
            out.append(_f("withholding", f"the withheld {w!r} leaks into the prose"))
    for p in packet.get("banned_patterns") or []:
        if _present(p, text):
            out.append(_f("anti-pattern", f"the banned pattern {p!r} is in the prose"))
    for t in TROPES:
        if t.search(text):
            out.append(_f("trope", f"stock AI trope: {t.search(text).group(0)!r}"))
    if packet.get("dialogue_mode") == "integrated":
        prose = _norm(text)
        for d in dialogue:
            if _line(d).strip() and _norm(_line(d)) not in prose:
                out.append(_f("dialogue", f"the approved line {_line(d)!r} is changed or missing"))
    n, target = word_count(text), packet.get("target_word_count")
    if isinstance(target, int) and target > 0 and abs(n - target) > target * LENGTH_TOLERANCE:
        out.append(_f("length", f"{n} words is more than {LENGTH_TOLERANCE:.0%} from the {target}-word budget"))
    return out


def score(scores: dict) -> float:
    """The rubric total out of 100: each dimension scored 0-100 by its checker, weighted."""
    missing = [d for d in WEIGHTS if d not in scores]
    if missing:
        raise ValueError(f"no score for {', '.join(missing)}")
    bad = [d for d in WEIGHTS if not isinstance(scores[d], (int, float)) or not 0 <= scores[d] <= 100]
    if bad:
        raise ValueError(f"scores must be 0-100: {', '.join(bad)}")
    return round(sum(WEIGHTS[d] * scores[d] for d in WEIGHTS) / 100, 1)


def check_layers(run) -> list:
    """The layers ran in order, none skipped: run is the list of layer names as they ran."""
    if list(run) != list(LAYERS[:len(run)]):
        return [_f("layers", f"the layers ran as {' → '.join(run)}; the order is {' → '.join(LAYERS)}")]
    return []


def failed_gates(audit: dict) -> list:
    """The Layer 3 gates that did not PASS, in gate order."""
    return [g for g, _ in AUDIT_GATES if audit.get(g) != "PASS"]


def enter_manuscript(scene: dict, audit: dict, approved_by: str) -> dict:
    """A scene enters the manuscript only after all seven Layer 3 gates PASS and the Author approves."""
    failed = failed_gates(audit)
    if failed:
        raise GateRefused(f"Layer 3 has not passed: {', '.join(failed)}")
    if approved_by != "Author":
        raise GateRefused("only the Author approves a scene into the manuscript")
    out = deepcopy(scene)
    out["status"] = "manuscript"
    return out

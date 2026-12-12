"""The Rewrite's mechanical parts (D106, the restructured Rewrite page, the Narrative Prose Rewrite Engine, 2026-12-12).

The Rewrite (35) improves drafted prose while changing as little of the author's creative decisions as possible:
"the first draft creates, the rewrite refines; neither silently rewrites the author's story". It sits beside the
Controlled Revision contract (D74, eos_app.revision), which still governs the change log and the Author's disposition;
this module holds the D106 envelope that every run is called under and the gate its output must pass.

Code holds what can be counted. The 12-step Preservation Hierarchy has 7 protected tiers and 5 improvement tiers;
improvement is subordinate to preservation. Seven explicit modes replace a generic "rewrite": FAITHFUL, DEEP, VOICE,
SUBTEXT, PACING, HUMANIZE, and STRUCTURAL, which overrides the default locks only on the Author's authorization and
always needs a full re-audit. No unbounded "make this better" call: the envelope names the mode, what to improve,
what to preserve, what to reduce and what not to do, and the 8-component input stack always carries the ORIGINAL
PROSE (never the scene brief alone). The output packet is a 2-bullet structural shift summary, the rewritten prose,
a 10-axis creative_delta (6 protected axes held near 0 unless STRUCTURAL, 4 prose axes free to move) and a 10-point
Rewrite Fidelity Check whose hard gate is UNREQUESTED CREATIVE CHANGES = 0: any other count rejects the rewrite and
regenerates it. Length discipline holds the Word Count Estimator budget unless PACING asks to change length.
Re-audit routing: VOICE, HUMANIZE and DEEP go to the Voice and Style Check (34); SUBTEXT to the Chapter Emotional
Critique (NEW-47); STRUCTURAL to the Prose Structural Auditor (NEW-44) and Chronology Check 2 (33) before Book Assembly
(NEW-48); the page names no lane for FAITHFUL or PACING, so they go to 34. Judgement on the prose stays with the
models (P8). A finding is {"check", "description"}.
"""
from __future__ import annotations

import re

from eos_app.plot_scene_brief import GateRefused, _blank, _f, _norm

LABEL = "rewrite envelope, creative delta and fidelity gate"   # the code part, as component_inputs.yaml names it

PRINCIPLE = ("The first draft creates. The rewrite refines. "
             "Neither is allowed to silently rewrite the author's underlying story.")
PROTECTED = ("narrative facts", "character intent", "POV", "chronology", "scene events", "emotional trajectory",
             "author's voice")
IMPROVEMENT = ("clarity", "rhythm", "imagery", "redundancy", "subtext")
HIERARCHY = PROTECTED + IMPROVEMENT                       # tiers 1-12, in priority order

MODES = ("FAITHFUL", "DEEP", "VOICE", "SUBTEXT", "PACING", "HUMANIZE", "STRUCTURAL")
STRUCTURAL = "STRUCTURAL"
LENGTH_MODES = ("PACING", "STRUCTURAL")                   # the only modes that may change length on purpose

INPUT_STACK = ("original_prose", "scene_contract", "character_state", "world_state", "style_bible", "chronology",
               "rewrite_mode", "do_not_change")
ENVELOPE = ("scene_id", "rewrite_mode", "improve", "preserve", "reduce", "do_not")
GENERIC = ("make this better", "make it better", "improve this", "improve it", "rewrite this", "rewrite it",
           "make it good", "polish this", "fix this")

PROTECTED_AXES = ("plot_events", "character_behavior", "information_state", "chronology", "worldbuilding",
                  "emotional_trajectory")
PROSE_AXES = ("sentence_structure", "vocabulary", "imagery", "rhythm")
DELTA_AXES = PROTECTED_AXES + PROSE_AXES
PROTECTED_TOLERANCE = 2                                   # percent; the page's own worked packet moves 2% and 1%

FIDELITY = ("scene_events", "pov", "character_objective", "character_knowledge", "ending", "chronology",
            "world_rules", "no_new_characters", "no_new_plot_events", "emotional_trajectory")
STRUCTURAL_EXEMPT = ("scene_events",)                     # "unless explicitly overridden in Structural Mode"
VERDICTS = ("PASS", "REJECT_AND_REGENERATE")
SHIFT_BULLETS = 2
PACKET = ("scene_id", "rewrite_mode", "structural_shift_summary", "rewritten_prose", "creative_delta",
          "fidelity_check", "unrequested_creative_changes")

REAUDIT = {"VOICE": ["34"], "HUMANIZE": ["34"], "DEEP": ["34"], "SUBTEXT": ["NEW-47"],
           "STRUCTURAL": ["NEW-44", "33"], "FAITHFUL": ["34"], "PACING": ["34"]}
COMMIT_TO = "NEW-48"                                      # Book Assembly, only after the re-audit passes
LENGTH_TOLERANCE = 0.10

_PCT = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*%?\s*$")
_WORDS = re.compile(r"[A-Za-z0-9']+")


def _pct(v):
    """'63%', 63 or 63.0 -> 63.0; anything else -> None."""
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    m = _PCT.match(str(v)) if v is not None else None
    return float(m.group(1)) if m else None


def words(text: str) -> int:
    return len(_WORDS.findall(text or ""))


def check_envelope(envelope: dict, author_authorized: bool = False) -> list:
    """The bounded operating envelope: an explicit mode, a named target, and what to preserve, reduce and avoid."""
    out = []
    for k in ENVELOPE:
        if k == "reduce" and envelope.get("rewrite_mode") not in ("SUBTEXT", "PACING", "HUMANIZE"):
            continue                                       # only the subtractive modes must name what to reduce
        if _blank(envelope.get(k)):
            out.append(_f("envelope", f"{k} is missing"))
    mode = envelope.get("rewrite_mode")
    if mode is not None and mode not in MODES:
        out.append(_f("mode", f"{mode!r} is not one of {', '.join(MODES)}"))
    if mode == STRUCTURAL and not author_authorized:
        out.append(_f("structural", "REWRITE — STRUCTURAL overrides the locks only on the Author's authorization"))
    targets = envelope.get("improve") or []
    if isinstance(targets, str):
        targets = [targets]
    for t in targets:
        if _norm(t) in {_norm(g) for g in GENERIC}:
            out.append(_f("generic", f"{t!r} is an unbounded instruction; name what to improve"))
    return out


def check_inputs(stack: dict) -> list:
    """All eight inputs, and the original prose itself: a scene brief is never a substitute for it."""
    out = [_f("input stack", f"{k} is missing") for k in INPUT_STACK if _blank(stack.get(k))]
    if _blank(stack.get("original_prose")) and not _blank(stack.get("scene_brief")):
        out.append(_f("original prose", "the Rewrite reads the drafted prose, never the scene brief alone"))
    return out


def prompt_envelope(envelope: dict) -> str:
    """The page's bounded instruction: improve X while preserving A..E, keeping lines that already work."""
    if check_envelope(envelope, author_authorized=True):
        raise GateRefused("the envelope is incomplete; fix it before calling the model")
    improve = envelope["improve"] if isinstance(envelope["improve"], str) else ", ".join(envelope["improve"])
    return (f"REWRITE — {envelope['rewrite_mode']}: improve {improve} while preserving "
            f"{', '.join(envelope['preserve'])}, and keep effective original sentences intact; "
            "never rewrite lines that already work.")


def check_delta(delta: dict, mode: str) -> list:
    """Ten axes, each a percentage; the protected six stay within tolerance unless the mode is STRUCTURAL."""
    out = []
    for a in DELTA_AXES:
        v = _pct(delta.get(a))
        if v is None:
            out.append(_f("creative delta", f"{a} is missing or not a percentage"))
        elif not 0 <= v <= 100:
            out.append(_f("creative delta", f"{a} = {v:g}% is out of range"))
        elif a in PROTECTED_AXES and mode != STRUCTURAL and v > PROTECTED_TOLERANCE:
            out.append(_f("protected axis", f"{a} moved {v:g}% under {mode}; the protected layer stays near 0"))
    for a in delta:
        if a not in DELTA_AXES:
            out.append(_f("creative delta", f"{a} is not one of the ten axes"))
    return out


def fidelity(checks: dict, unrequested: int, mode: str, author_authorized: bool = False) -> dict:
    """The 10-point Rewrite Fidelity Check; any unrequested creative change rejects and regenerates."""
    failed = []
    for item in FIDELITY:
        if checks.get(item) is True:
            continue
        if mode == STRUCTURAL and author_authorized and item in STRUCTURAL_EXEMPT:
            continue
        failed.append(item)
    ok = not failed and unrequested == 0
    return {"verdict": VERDICTS[0] if ok else VERDICTS[1], "failed": failed,
            "unrequested_creative_changes": unrequested, "regenerate": not ok}


def length_check(original: str, rewritten: str, mode: str, budget: int | None = None,
                 tolerance: float = LENGTH_TOLERANCE) -> list:
    """No involuntary expansion: within tolerance of the budget (or the original) unless the mode changes length."""
    if mode in LENGTH_MODES:
        return []
    target = budget if budget else words(original)
    got = words(rewritten)
    if target and abs(got - target) > tolerance * target:
        return [_f("length", f"{got} words against a target of {target} (±{tolerance:.0%}) under {mode}")]
    return []


def check_packet(packet: dict, original: str = "", author_authorized: bool = False,
                 budget: int | None = None) -> list:
    """The rewrite_output_packet: shape, the two-bullet summary, the delta, the fidelity gate and length."""
    out = [_f("packet", f"{k} is missing") for k in PACKET if k not in packet]
    mode = packet.get("rewrite_mode")
    if mode not in MODES:
        out.append(_f("mode", f"{mode!r} is not one of {', '.join(MODES)}"))
    summary = packet.get("structural_shift_summary") or []
    if len(summary) != SHIFT_BULLETS or any(_blank(b) for b in summary):
        out.append(_f("shift summary", f"exactly {SHIFT_BULLETS} concise bullets, got {len(summary)}"))
    if _blank(packet.get("rewritten_prose")):
        out.append(_f("prose", "the rewritten prose is missing"))
    out += check_delta(packet.get("creative_delta") or {}, mode)
    gate = fidelity(packet.get("fidelity_check") or {}, packet.get("unrequested_creative_changes", 1), mode,
                    author_authorized)
    if gate["regenerate"]:
        out.append(_f("fidelity", f"rejected: failed {gate['failed']}, "
                                  f"{gate['unrequested_creative_changes']} unrequested creative change(s)"))
    if original:
        out += length_check(original, packet.get("rewritten_prose", ""), mode, budget)
    return out


def route(packet: dict, findings: list) -> dict:
    """A rejected rewrite regenerates; a passed one goes to its targeted re-audit, then Book Assembly."""
    mode = packet.get("rewrite_mode")
    if findings:
        return {"action": "regenerate", "to": ["35"], "findings": findings, "replaces_draft": False}
    return {"action": "reaudit", "to": list(REAUDIT[mode]), "then": COMMIT_TO, "full_reaudit": mode == STRUCTURAL,
            "replaces_draft": False}

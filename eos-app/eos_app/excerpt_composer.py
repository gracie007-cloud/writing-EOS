"""The Scene Excerpt Composer's mechanical parts (D99, the restructured Scene Excerpt Composer page, 2026-12-12, the Author).

The Passage Composer (NEW-46) is a precision prose instrument, a separate agent and contract from First Draft (32),
which realizes whole chapters in sequence. It composes one targeted passage from an approved scene: an opening, a
confrontation, a key emotional beat, a query sample, a replacement for weak prose, or three realizations (A
Restrained, B Psychological, C Cinematic) of the same approved beat. Governing rule: do not invent the scene, do not
redesign it, make the approved scene happen on the page. Betrayals, endings, reversals, secrets and placement belong
to the Narrative Intelligence layer.

Code holds what can be counted. Before composing: the scene_excerpt_contract is complete, its composition mode is
one of the thirteen, the start and end states differ, objectives belong to characters who are present, and no fact
is both a required revelation and must remain hidden. On the passage: no preamble, count note or recap; required
revelations land, hidden facts and forbidden inventions stay out; the suppressed AI patterns of §4.1 are absent
(stock buzzwords, emotional labels, "didn't know it yet", the "Not X. Not Y. But Z." shape, em-dash runs); approved
Dialogue Generator lines appear word for word; the length stays within 15% of a word budget the scope names. With
multi_version on, Versions A, B and C each pass and share one state delta. The excerpt_state_delta is complete, names
this excerpt, records every required revelation and reveals nothing that must stay hidden. The 10-point Excerpt
Fidelity Test is the separate validation pass: the excerpt is approved only when all ten gates PASS and the Author
signs off. Character, emotion, voice and style are judged by the Style Check (34) and the Continuity Check (33) on
their own lines (P8). A finding is {"check", "description"}.
"""
from __future__ import annotations

import re
from copy import deepcopy

from eos_app.first_draft import LENGTH_TOLERANCE, TROPES, _COUNT_NOTE, _PREAMBLE, _RECAP, _line
from eos_app.plot_scene_brief import GateRefused, _blank, _f, _norm
from eos_app.prose_contract import _present, word_count

LABELS = ("excerpt contract and composition mode", "excerpt state delta and fidelity test")

# The scene_excerpt_contract (§3.1), in the page's seven groups. The page calls it 31 fields; its schema lists
# these 36 top-level keys (information holds four more).
IDENTIFIERS = ("project_id", "story_id", "chapter_id", "scene_id", "excerpt_id", "composition_mode",
               "multi_version", "narrative_function", "excerpt_scope", "start_state", "end_state")
PERSPECTIVE = ("pov", "narrative_distance", "tense", "characters_present")
ENGINE = ("character_objectives", "hidden_objectives", "emotional_state", "emotional_trajectory", "conflict",
          "stakes")
EPISTEMIC = ("information",)
INFORMATION = ("known_to_pov", "known_to_other_characters", "known_to_reader", "must_remain_hidden")
BEATS = ("required_events", "required_actions", "required_revelations", "required_subtext", "world_constraints",
         "continuity_constraints")
AESTHETIC = ("style_dna", "voice_fingerprint", "sensory_requirements", "dialogue_requirements",
             "thematic_requirements")
PROHIBITIONS = ("forbidden_changes", "forbidden_inventions", "authorial_non_negotiables")
CONTRACT = IDENTIFIERS + PERSPECTIVE + ENGINE + EPISTEMIC + AESTHETIC + BEATS + PROHIBITIONS
LISTS = BEATS + PROHIBITIONS + ("sensory_requirements", "dialogue_requirements", "thematic_requirements")
_OPTIONAL = set(LISTS) | {"hidden_objectives", "multi_version"}

MODES = ("FIRST PASS", "OPENING", "CONFRONTATION", "INTERIOR", "DIALOGUE", "ATMOSPHERIC", "ACTION", "TRANSITION",
         "EMOTIONAL", "RESTRAINT", "LITERARY", "COMMERCIAL", "EXCERPT")
VERSIONS = {"A": "Restrained", "B": "Psychological", "C": "Cinematic"}

# The 11-step internal reasoning sequence (§3.2); prose realization always comes last.
REASONING = ("scene_purpose", "character_state", "immediate_objective", "perception", "action_interaction",
             "subtext", "emotional_pressure", "decision_reaction", "consequence", "state_change",
             "prose_realization")
GEOMETRY = ("emotional baseline", "subtle disturbance", "recognition", "resistance", "pressure", "exposure",
            "choice", "emotional consequence")
CHANNELS = ("attention", "bodily response", "avoidance", "thought pattern", "dialogue", "timing", "perception",
            "action")
DIALOGUE_UNIT = ("spoken", "intended", "concealed", "believed_by_speaker", "believed_by_listener",
                 "misinterpreted_as", "power_shift", "emotional_shift")
LAYERS = ("action", "perception", "interior", "subtext", "meaning")   # never all five equally in every paragraph

# The excerpt_state_delta (§3.6): group -> fields. Scalars must be filled ("unchanged" is an answer); lists may be empty.
DELTA = {"character": ("emotional", "psychological", "behavioral", "knowledge", "belief", "desire"),
         "relationships": ("changed", "strengthened", "weakened"),
         "information": ("revealed", "concealed", "recontextualized"),
         "plot": ("event", "consequence"),
         "world": ("changed",),
         "theme": ("movement",),
         "setup_payoff": ("setup", "payoff")}
_DELTA_LISTS = {"relationships", "information", "world", "setup_payoff"}

# The 10-point Excerpt Fidelity Test (§4.2): gate, owning auditor.
FIDELITY = (("canon", "Gemini 4 Carbon"), ("character", "Emotional Critique"), ("scene", "Logic Critique"),
            ("pov", "Style Check + Gemini 4 Carbon"), ("information", "Logic Critique + Gemini 4 Carbon"),
            ("emotion", "Emotional Critique"), ("voice", "Style Check"), ("style", "Style Check"),
            ("continuity", "Gemini 4 Carbon"), ("invention", "Logic Critique"))

_I = re.IGNORECASE
EM_DASHES_PER_100 = 2              # past two em dashes per hundred words the dash is a tic, not punctuation
SUPPRESSED = (re.compile(r"\btestament (?:to|of)\b", _I),
              re.compile(r"\bdance of (?:the )?shadows\b", _I),
              re.compile(r"\bshivers? (?:ran |went |raced )?down (?:\w+ )?spines?\b", _I),
              re.compile(r"\b(?:s?he|they|I|we|you) (?:didn't|did not) know it yet\b", _I),
              re.compile(r"\b(?:s?he|they|I|we|you|it) felt (?:increasingly |suddenly |deeply |so |very )?"
                         r"(?:anxious|afraid|angry|sad|nervous|happy|scared|guilty|lonely|ashamed|jealous|hurt)\b",
                         _I),
              re.compile(r"\bNot [^.!?\n]{1,40}\. Not [^.!?\n]{1,40}\. (?:But|Just|Only) ", 0)) + TROPES
_BUDGET = re.compile(r"(\d[\d,]*)\s*words?\b", _I)


def check_contract(contract: dict) -> list:
    """Findings on a scene_excerpt_contract before composing; empty means it may be composed."""
    out = [_f("contract", f"the excerpt contract has no {k}") for k in CONTRACT
           if k not in contract or (k not in _OPTIONAL and _blank(contract[k]))]
    out += [_f("contract", f"{k} is not a list") for k in LISTS if k in contract and not isinstance(contract[k], list)]
    mode = contract.get("composition_mode")
    if not _blank(mode) and mode not in MODES:
        out.append(_f("mode", f"composition mode {mode!r} is not one of the thirteen"))
    if not isinstance(contract.get("multi_version", False), bool):
        out.append(_f("contract", "multi_version is not true or false"))
    if not _blank(contract.get("start_state")) and _norm(contract.get("start_state")) == _norm(contract.get("end_state")):
        out.append(_f("state", "the start and end states are the same; the passage must change something"))
    present = {_norm(c) for c in contract.get("characters_present") or [] if isinstance(c, str)}
    for k in ("character_objectives", "hidden_objectives"):
        v = contract.get(k)
        if v is not None and not isinstance(v, dict):
            out.append(_f("contract", f"{k} is not a map of character to objective"))
            continue
        for who in (v or {}):
            if _norm(who) not in present:
                out.append(_f("cast", f"{k} names {who!r}, who is not present"))
    info = contract.get("information")
    if isinstance(info, dict):
        out += [_f("contract", f"information has no {k}") for k in INFORMATION if k not in info]
    elif "information" in contract:
        out.append(_f("contract", "information is not a map"))
    hidden = {_norm(h) for h in _hidden(contract)}
    for r in contract.get("required_revelations") or []:
        if isinstance(r, str) and _norm(r) in hidden:
            out.append(_f("information", f"{r!r} is both a required revelation and must remain hidden"))
    return out


def _hidden(contract) -> list:
    info = contract.get("information")
    return [h for h in (info.get("must_remain_hidden") or [] if isinstance(info, dict) else []) if isinstance(h, str)]


def budget(scope) -> int | None:
    """The word budget an excerpt_scope names ('opening 600 words' -> 600); None if it names none."""
    m = _BUDGET.search(str(scope or ""))
    return int(m.group(1).replace(",", "")) if m else None


def check_passage(contract: dict, text: str, dialogue=()) -> list:
    """Findings on one composed passage against its contract; empty means code found nothing (the gates still judge)."""
    if not (text or "").strip():
        return [_f("passage", "the excerpt has no prose")]
    out = []
    paras = [p for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
    if _PREAMBLE.search(paras[0]):
        out.append(_f("output", "the excerpt opens with a preamble; it outputs the passage only"))
    if _COUNT_NOTE.search(text):
        out.append(_f("output", "the excerpt carries a word-count note"))
    if _RECAP.search(paras[-1]):
        out.append(_f("output", "the excerpt ends with a recap of the scene"))
    for r in contract.get("required_revelations") or []:
        if isinstance(r, str) and not _present(r, text):
            out.append(_f("revelation", f"the required revelation {r!r} does not land on the page"))
    for h in _hidden(contract):
        if _present(h, text):
            out.append(_f("information", f"{h!r} must remain hidden and leaks into the passage"))
    for x in contract.get("forbidden_inventions") or []:
        if isinstance(x, str) and _present(x, text):
            out.append(_f("invention", f"the forbidden invention {x!r} is in the passage"))
    for p in SUPPRESSED:
        m = p.search(text)
        if m:
            out.append(_f("anti-ai", f"suppressed pattern: {m.group(0).strip()!r}"))
    n = word_count(text)
    dashes = text.count("—")
    if n and dashes * 100 > EM_DASHES_PER_100 * max(n, 100):
        out.append(_f("anti-ai", f"{dashes} em dashes in {n} words; the limit is {EM_DASHES_PER_100} per hundred"))
    prose = _norm(text)
    for d in dialogue:
        if _line(d).strip() and _norm(_line(d)) not in prose:
            out.append(_f("dialogue", f"the approved line {_line(d)!r} is changed or missing"))
    target = budget(contract.get("excerpt_scope"))
    if target and abs(n - target) > target * LENGTH_TOLERANCE:
        out.append(_f("length", f"{n} words is more than {LENGTH_TOLERANCE:.0%} from the {target}-word scope"))
    return out


def check_delta(contract: dict, delta: dict) -> list:
    """Findings on an excerpt_state_delta; empty means it plugs back into the narrative-state ledger."""
    if not isinstance(delta, dict) or not delta:
        return [_f("delta", "the excerpt emits no state delta")]
    out = []
    if delta.get("excerpt_id") != contract.get("excerpt_id"):
        out.append(_f("delta", f"the delta names excerpt {delta.get('excerpt_id')!r}, "
                               f"not {contract.get('excerpt_id')!r}"))
    for group, fields in DELTA.items():
        g = delta.get(group)
        if not isinstance(g, dict):
            out.append(_f("delta", f"the delta has no {group}"))
            continue
        for k in fields:
            if k not in g:
                out.append(_f("delta", f"{group} has no {k}"))
            elif group in _DELTA_LISTS and not isinstance(g[k], list):
                out.append(_f("delta", f"{group}.{k} is not a list"))
            elif group not in _DELTA_LISTS and _blank(g[k]):
                out.append(_f("delta", f"{group}.{k} is blank"))
    if not isinstance(delta.get("unresolved", []), list):
        out.append(_f("delta", "unresolved is not a list"))
    info = delta.get("information") if isinstance(delta.get("information"), dict) else {}
    revealed = " | ".join(_norm(x) for x in info.get("revealed") or [] if isinstance(x, str))
    for r in contract.get("required_revelations") or []:
        if isinstance(r, str) and _norm(r) not in revealed:
            out.append(_f("delta", f"the delta does not record the required revelation {r!r}"))
    for h in _hidden(contract):
        if _norm(h) and _norm(h) in revealed:
            out.append(_f("information", f"the delta reveals {h!r}, which must remain hidden"))
    return out


def check_output(contract: dict, output: dict, dialogue=()) -> list:
    """Findings on the Composer's whole output: the passage (or Versions A/B/C), its state delta and self-check."""
    out = []
    versions = output.get("versions")
    if contract.get("multi_version"):
        if not isinstance(versions, dict) or set(versions) != set(VERSIONS):
            got = ", ".join(sorted(versions)) if isinstance(versions, dict) else "none"
            out.append(_f("versions", f"multi_version needs Versions A, B and C; got {got}"))
        for v, text in sorted((versions or {}).items()) if isinstance(versions, dict) else ():
            label = VERSIONS.get(v, v)
            out += [_f(x["check"], f"Version {v} ({label}): {x['description']}")
                    for x in check_passage(contract, text, dialogue)]
    else:
        if versions:
            out.append(_f("versions", "multi_version is off; the Composer emits one passage"))
        out += check_passage(contract, output.get("passage") or "", dialogue)
    out += check_delta(contract, output.get("excerpt_state_delta"))
    self_check = output.get("fidelity_self_check")
    if not isinstance(self_check, dict):
        out.append(_f("fidelity", "the excerpt carries no 10-point fidelity self-check"))
    else:
        out += [_f("fidelity", f"the self-check does not answer {g}") for g, _ in FIDELITY if g not in self_check]
    return out


def failed_gates(fidelity: dict) -> list:
    """The Excerpt Fidelity gates that did not PASS, in gate order."""
    return [g for g, _ in FIDELITY if (fidelity or {}).get(g) != "PASS"]


def approve(output: dict, fidelity: dict, approved_by: str, version: str | None = None) -> dict:
    """An excerpt is approved only after all ten fidelity gates PASS on the separate validation pass and the
    Author signs off; with Versions A/B/C, the Author's chosen version is the one approved."""
    failed = failed_gates(fidelity)
    if failed:
        raise GateRefused(f"the Excerpt Fidelity Test has not passed: {', '.join(failed)}")
    if approved_by != "Author":
        raise GateRefused("only the Author approves an excerpt")
    versions = output.get("versions")
    if versions:
        if version not in VERSIONS or version not in versions:
            raise GateRefused("the Author picks Version A, B or C")
        passage = versions[version]
    else:
        if version is not None:
            raise GateRefused("there is one passage; there is no version to pick")
        passage = output.get("passage")
    return {"excerpt_id": (output.get("excerpt_state_delta") or {}).get("excerpt_id"), "version": version,
            "passage": passage, "excerpt_state_delta": deepcopy(output.get("excerpt_state_delta")),
            "status": "approved"}

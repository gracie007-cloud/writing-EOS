"""The Dialogue Generator's mechanical parts (D98, the restructured Dialogue Generator page, 2026-12-12, the Author).

Dialogue (NEW-45) is the Character Speech & Subtext Realization Engine. It runs between the locked scene briefs and
First Draft, whose integrated mode weaves its approved lines into the prose word for word (D97). The upstream system
decides what the characters are trying to accomplish; the dialogue decides how these particular people try to do it
through speech. A conversation is a contest of objectives, not an interview, and it must change something.

Hard isolation rule: it never writes from the raw plot. It writes from a dialogue contract assembled from the Plot,
Character and Worldbuilding Scene Briefs, the relationship state, each speaker's voice fingerprint and knowledge
state. Code holds what can be counted: the contract is complete; every speaker carries all fourteen speech dimensions
with a recognised setting, and no two speakers share one fingerprint (voice homogenization); their objectives differ
and the scene's emotional start and end differ (the character-state delta); no fact is both required and forbidden.
In the exchange: every speaker is a participant; required revelations surface; forbidden revelations, a speaker's
"would never say" list, another speaker's secret the speaker cannot know, and on-the-nose emotion declarations stay
out; it is not an interview (a run of question-and-answer pairs); it is not talking heads (no beat or silence at all);
and the nine-step line audit is answered in full, with any line failing two or more steps rewritten before handoff.
The nametag-removal test, subtext density and the rest are judged by the Voice and Style Check (34) and the
Continuity Check (33) on their own lines (P8). A finding is {"check", "description"}.
"""
from __future__ import annotations

import re

from eos_app.plot_scene_brief import GateRefused, _blank, _f, _norm
from eos_app.prose_contract import _present

LABELS = ("dialogue contract and speech fingerprints", "exchange leak checks and line audit")

SECTIONS = ("scene_id", "participants", "scene_frame", "relational_and_subtext_dynamics",
            "information_and_arc_locks", "constraints_and_anchors")
PARTICIPANT = ("character_id", "conscious_objective", "hidden_objective", "emotional_state", "fear", "false_belief",
               "knowledge_state", "secrets", "conversational_strategy", "speech_fingerprint",
               "things_they_would_never_say")
PARTICIPANT_LISTS = ("knowledge_state", "secrets", "things_they_would_never_say")
SCENE_FRAME = ("scene_objective", "scene_conflict", "scene_stakes")
DYNAMICS = ("relationship_state", "power_dynamic", "subtext", "unsaid_information")
LOCKS = ("required_revelations", "forbidden_revelations", "emotional_start", "emotional_end",
         "dialogue_turning_points", "silence_beats", "interruption_points")
ANCHORS = ("pov_constraints", "period_language_constraints", "world_constraints", "voice_exemplars",
           "canon_dialogue")
_LISTS = {"unsaid_information", "required_revelations", "forbidden_revelations", "dialogue_turning_points",
          "silence_beats", "interruption_points", "world_constraints", "voice_exemplars", "canon_dialogue"}
_OPTIONAL = _LISTS | {"pov_constraints", "period_language_constraints"}

# The fourteen-dimension speech asymmetry profile (§3.2): dimension -> settings. None: free text (the verbal tic).
DIMENSIONS = {
    "vocabulary": ("educated", "ordinary", "technical", "regional idiom"),
    "sentence_length": ("clipped", "moderate", "expansive"),
    "syntax": ("formal", "fragmented", "associative"),
    "directness": ("blunt", "evasive", "diplomatic"),
    "emotional_disclosure": ("explicit", "concealed"),
    "humor": ("dry", "defensive", "playful", "absent"),
    "questions": ("probing", "rhetorical", "genuine"),
    "silence": ("rare", "strategic", "frequent"),
    "conflict_style": ("attack", "retreat", "redirect"),
    "metaphor": ("frequent", "occasional", "none"),
    "self_correction": ("frequent", "rare"),
    "profanity": ("none", "restrained", "habitual"),
    "verbal_tic": None,
    "status_behavior": ("defer", "dominate", "negotiate"),
}
SUBTEXT_LAYERS = ("said", "meant", "concealed", "heard", "changed")
METRICS = ("voice_fidelity", "subtext_density", "objective_conflict", "information_asymmetry",
           "character_state_delta")
AUDIT = ("knows_it", "would_reveal_now", "fits_state", "fits_relationship", "fits_status", "fits_fingerprint",
         "advances_objective", "carries_subtext", "changes_state")
REWRITE_AT = 2                    # "if multiple checks return No, discard and rewrite the line"
INTERVIEW_RUN = 3                 # three question-and-answer pairs in a row read as an interview

_EMOTION = re.compile(r"\bI(?:'m| am| feel)\s+(?:so\s+|really\s+|very\s+)?(?:upset|angry|sad|hurt|afraid|scared|"
                      r"jealous|betrayed|furious|lonely|ashamed|happy)\b[^.?!]*\bbecause\b", re.IGNORECASE)


def _participants(contract) -> list:
    p = contract.get("participants")
    return p if isinstance(p, list) else []


def check_contract(contract: dict) -> list:
    """Findings on a dialogue contract before generation; empty means it may be generated."""
    out = [_f("contract", f"the dialogue contract has no {k}") for k in SECTIONS if _blank(contract.get(k))]
    for sect, keys in (("scene_frame", SCENE_FRAME), ("relational_and_subtext_dynamics", DYNAMICS),
                       ("information_and_arc_locks", LOCKS), ("constraints_and_anchors", ANCHORS)):
        part = contract.get(sect) or {}
        for k in keys:
            if k not in part or (k not in _OPTIONAL and _blank(part[k])):
                out.append(_f("contract", f"{sect} has no {k}"))
            elif k in _LISTS and not isinstance(part[k], list):
                out.append(_f("contract", f"{sect}.{k} is not a list"))
    people = _participants(contract)
    if len(people) < 2:
        out.append(_f("contract", "a dialogue needs at least two participants"))
    ids = [p.get("character_id") for p in people]
    if len(set(ids)) != len(ids):
        out.append(_f("contract", "two participants share a character_id"))
    for p in people:
        who = p.get("character_id") or "a participant"
        for k in PARTICIPANT:
            if k not in p or (k not in PARTICIPANT_LISTS and _blank(p[k])):
                out.append(_f("participant", f"{who} has no {k}"))
        out += _fingerprint(who, p.get("speech_fingerprint") or {})
    prints = [tuple(sorted((p.get("speech_fingerprint") or {}).items())) for p in people]
    for i in range(len(people)):
        for j in range(i + 1, len(people)):
            if prints[i] and prints[i] == prints[j]:
                out.append(_f("asymmetry", f"{ids[i]} and {ids[j]} share one speech fingerprint"))
    goals = [_norm(p.get("conscious_objective", "")) for p in people]
    if len(goals) > 1 and len(set(goals)) == 1 and goals[0]:
        out.append(_f("objectives", "every participant pursues the same objective; a dialogue is a contest"))
    locks = contract.get("information_and_arc_locks") or {}
    if locks.get("emotional_start") and _norm(locks.get("emotional_start")) == _norm(locks.get("emotional_end", "")):
        out.append(_f("delta", "the emotional start and end are the same; the conversation must change something"))
    banned = {_norm(x) for x in locks.get("forbidden_revelations") or [] if isinstance(x, str)}
    for r in locks.get("required_revelations") or []:
        if isinstance(r, str) and _norm(r) in banned:
            out.append(_f("contract", f"{r!r} is both a required and a forbidden revelation"))
    return out


def _fingerprint(who, fp: dict) -> list:
    out = []
    for dim, settings in DIMENSIONS.items():
        v = fp.get(dim)
        if _blank(v):
            out.append(_f("fingerprint", f"{who} has no {dim}"))
        elif settings and v not in settings:
            out.append(_f("fingerprint", f"{who}'s {dim} {v!r} is not one of {', '.join(settings)}"))
    return out


def check_exchange(contract: dict, lines: list) -> list:
    """Findings on a generated exchange: lines are {"speaker", "line"} and beats {"beat": ...} ({"silence": ...})."""
    people = {p.get("character_id"): p for p in _participants(contract)}
    locks = contract.get("information_and_arc_locks") or {}
    spoken = [x for x in lines if isinstance(x, dict) and "line" in x]
    if not spoken:
        return [_f("exchange", "the exchange has no spoken line")]
    out = []
    for x in spoken:
        who, text = x.get("speaker"), x.get("line") or ""
        if who not in people:
            out.append(_f("speaker", f"{who!r} is not a participant in the dialogue contract"))
            continue
        for w in people[who].get("things_they_would_never_say") or []:
            if _present(w, text):
                out.append(_f("voice", f"{who} says {w!r}, which they would never say"))
        for other, p in people.items():
            if other == who:
                continue
            for s in p.get("secrets") or []:
                if _present(s, text) and not any(_present(s, k) for k in people[who].get("knowledge_state") or []):
                    out.append(_f("knowledge", f"{who} says {other}'s secret {s!r}, which {who} cannot know"))
        m = _EMOTION.search(text)
        if m:
            out.append(_f("on-the-nose", f"{who} declares an emotion outright: {m.group(0)!r}"))
    every = " ".join(x.get("line") or "" for x in spoken)
    for r in locks.get("required_revelations") or []:
        if not _present(r, every):
            out.append(_f("revelation", f"the required revelation {r!r} never surfaces"))
    for b in locks.get("forbidden_revelations") or []:
        if _present(b, every):
            out.append(_f("revelation", f"the forbidden revelation {b!r} is spoken"))
    if _interview(spoken):
        out.append(_f("interview", f"{INTERVIEW_RUN} question-and-answer pairs in a row: an interview, not a contest"))
    if not any(isinstance(x, dict) and ("beat" in x or "silence" in x) for x in lines):
        out.append(_f("talking heads", "the exchange has no action beat or silence"))
    return out


def _interview(spoken) -> bool:
    run = i = 0
    while i + 1 < len(spoken):
        q, a = spoken[i], spoken[i + 1]
        if (q.get("line") or "").rstrip().endswith("?") and q.get("speaker") != a.get("speaker") \
                and not (a.get("line") or "").rstrip().endswith("?"):
            run, i = run + 1, i + 2
            if run >= INTERVIEW_RUN:
                return True
        else:
            run, i = 0, i + 1
    return False


def failing_lines(audit: list) -> list:
    """The lines to discard and rewrite: an audit entry is {"line", "answers": {step: bool}} over the nine steps.
    A line with an unanswered step is returned too; it has not been audited."""
    out = []
    for a in audit:
        ans = a.get("answers") or {}
        if any(not isinstance(ans.get(s), bool) for s in AUDIT) or sum(ans[s] is False for s in AUDIT) >= REWRITE_AT:
            out.append(a.get("line"))
    return out


def hand_off(contract: dict, lines: list, audit: list) -> list:
    """The exchange First Draft weaves in (integrated mode): refused while the contract, the exchange or the line
    audit has findings."""
    problems = [f["description"] for f in check_contract(contract) + check_exchange(contract, lines)]
    problems += [f"rewrite the line {t!r}" for t in failing_lines(audit)]
    if problems:
        raise GateRefused("; ".join(problems))
    return [{"speaker": x["speaker"], "line": x["line"]} for x in lines if isinstance(x, dict) and "line" in x]

"""The Chapter Emotional Critique's mechanical parts (D100, the restructured Emotional Critique page, 2026-12-12, the Author).

The Chapter Feel Check (NEW-47) is the per-chapter Emotional Critique Engine: a post-draft, pre-rewrite literary audit
in the parallel diagnostic gate beside the Continuity Check (33), the Voice and Style Check (34) and the Structure
Check (NEW-44). Rewrite (35) fixes only what the gate diagnoses. Its job is not to say whether a scene "feels moving"
but why it does or does not earn its effect. North-star metric: Emotional Earnedness, i.e. has the story paid enough
narrative cost for this moment. The story-stage Emotion Check (17) keeps its own role.

Code holds what can be counted. The emotional_critique_matrix is complete. Its classifications come from the eight
canonical tags. It carries no numeric score (8.7/10 manufactures false precision) and no prediction of what a reader
will do (it reads mechanisms, not readers). Intended restraint is never marked flat or faulted for lacking emotion
(the Authorial Intent Override). Every verdict short of EARNED or INTENTIONALLY RESTRAINED hands Rewrite at least one
intervention. Interventions stay in scope: no grammar, punctuation or spelling, which belong to the Style Check. An
EARNED beat whose character leaves unchanged is ornamental, not dramatic. On the draft, a scan surfaces overwriting
candidates for the critic: crying density, repeated declarations of grief, intensity ladders and authorial telling.
Across chapters, a motif that recurs three times in a row without transformation is flagged. The arc cross-check
tells a character-arc violation from an earned dramatic rupture. Judgement itself stays with the critic's model
(P8). A finding is {"check", "description"}.
"""
from __future__ import annotations

import re

from eos_app.plot_scene_brief import GateRefused, _blank, _f, _norm
from eos_app.prose_contract import word_count

LABELS = ("critique matrix and diagnostic classifications", "repetition, restraint and scope checks")

DIMENSIONS = ("emotional_causality", "emotional_credibility", "emotional_specificity", "subtext",
              "emotional_escalation", "vulnerability", "consequence", "reader_experience")
CLASSIFICATIONS = ("EARNED", "PARTIALLY EARNED", "UNDERDEVELOPED", "OVERSTATED", "INCONSISTENT", "EMOTIONALLY FLAT",
                   "INTENTIONALLY RESTRAINED", "ARC-DEPENDENT")
_NO_FIX_NEEDED = {"EARNED", "INTENTIONALLY RESTRAINED"}

# The emotional_critique_matrix (§3.3). Scalars must be filled; the override may be blank (no special strategy).
SCALARS = ("scene_or_chapter", "intended_emotional_effect", "actual_emotional_trajectory", "emotional_causality",
           "emotional_credibility", "vulnerability", "escalation", "contradiction", "behavioral_expression",
           "relational_effect", "character_state_delta", "reader_invitation", "emotional_payoff")
NESTED = {"character_emotional_state": ("beginning", "turning_point", "end"),
          "subtext": ("what_is_being_said", "what_is_actually_meant")}
DIAGNOSTICS = ("emotional_weaknesses", "emotional_overstatements", "emotional_gaps", "repetition_flags")
MATRIX = (("scene_or_chapter", "diagnostic_classification", "authorial_intent_override") + SCALARS[1:]
          + tuple(NESTED) + ("diagnostics", "recommended_interventions"))

# Emotional overwriting and manipulative cueing (§4.1); the scan surfaces candidates, the critic rules on them.
OVERWRITING = ("excessive crying or physical melodrama", "repeated explicit declarations of grief or pain",
               "melodramatic metaphors inflating ordinary moments", "authorial explanation of what to feel",
               "revelations timed purely for a tearjerker beat", "emotions a character would realistically conceal")
CRYING_PER_1000 = 3                 # past three crying words per thousand the tears are doing the work, not the scene
DECLARATION_LIMIT = 2               # a second outright declaration of grief is a repetition
REPETITION_RUN = 3                  # three chapters in a row of one motif with nothing shifting

_I = re.IGNORECASE
_SCORE = re.compile(r"\b\d+(?:\.\d+)?\s*(?:/|out of)\s*(?:10|100|5)\b|\b\d+(?:\.\d+)?\s*%", _I)
_READER = re.compile(r"\b(?:the )?readers? will (?:definitely |surely |certainly |absolutely )?"
                     r"(?:cry|weep|sob|tear up|be moved|be devastated|feel)\b", _I)
_FLAT_COMPLAINT = re.compile(r"\black(?:s|ing)? (?:of )?emotion\b|\bnot emotional enough\b|\bneeds? more emotion\b", _I)
_RESTRAINT = re.compile(r"\brestrain", _I)
_MECHANICS = re.compile(r"\b(?:grammar|grammatical|punctuation|spelling|typos?|commas?|semicolons?|capitali[sz]ation)\b",
                        _I)
_UNCHANGED = {"", "none", "unchanged", "no change", "n a"}
_CRYING = re.compile(r"\b(?:tears?|sob(?:s|bed|bing)?|wept|weep(?:s|ing)?|cri(?:ed|es)|crying)\b", _I)
_DECLARATION = re.compile(r"\b(?:I|s?he|they|we) (?:was|were|am|is|are|felt|feel|feels) (?:so |utterly |completely |"
                          r"totally )?(?:devastated|heartbroken|grief-stricken|shattered|broken)\b", _I)
_LADDER = re.compile(r"\b(?:utterly|completely|totally) (?:devastated|destroyed|shattered)\b|\bso very (?:sad|hurt)\b",
                     _I)
_TELLING = re.compile(r"\b(?:it|this|that) was (?:so )?(?:heartbreaking|devastating|tragic|unbearably sad)\b|"
                      r"\b(?:anyone|you) would have (?:cried|wept)\b", _I)


def classifications(matrix: dict) -> list:
    """The matrix's diagnostic classifications as a list (one or more)."""
    v = matrix.get("diagnostic_classification")
    if isinstance(v, str):
        return [v.strip()] if v.strip() else []
    return [x.strip() for x in v if isinstance(x, str) and x.strip()] if isinstance(v, list) else []


def _strings(v):
    if isinstance(v, str):
        yield v
    elif isinstance(v, dict):
        for x in v.values():
            yield from _strings(x)
    elif isinstance(v, list):
        for x in v:
            yield from _strings(x)


def check_matrix(matrix: dict) -> list:
    """Findings on one emotional_critique_matrix; empty means it may go to Rewrite."""
    out = [_f("matrix", f"the critique matrix has no {k}") for k in ("diagnostic_classification",) + SCALARS
           if _blank(matrix.get(k))]
    for group, fields in NESTED.items():
        g = matrix.get(group)
        if not isinstance(g, dict):
            out.append(_f("matrix", f"the critique matrix has no {group}"))
            continue
        out += [_f("matrix", f"{group}.{k} is blank") for k in fields if _blank(g.get(k))]
    d = matrix.get("diagnostics")
    if not isinstance(d, dict):
        out.append(_f("matrix", "the critique matrix has no diagnostics"))
        d = {}
    out += [_f("matrix", f"diagnostics.{k} is not a list") for k in DIAGNOSTICS if not isinstance(d.get(k, []), list)]
    fixes = matrix.get("recommended_interventions")
    if not isinstance(fixes, list):
        out.append(_f("matrix", "recommended_interventions is not a list"))
        fixes = []
    tags = classifications(matrix)
    out += [_f("classification", f"{t!r} is not one of the eight diagnostic classifications")
            for t in tags if t not in CLASSIFICATIONS]
    for s in _strings(matrix):
        if _SCORE.search(s):
            out.append(_f("no-score", f"numeric rating {_SCORE.search(s).group(0)!r}; use the diagnostic tags"))
        if _READER.search(s):
            out.append(_f("reader", f"predicts the reader: {_READER.search(s).group(0)!r}; describe the mechanism"))
    if _RESTRAINT.search(str(matrix.get("authorial_intent_override") or "")):
        if "EMOTIONALLY FLAT" in tags:
            out.append(_f("override", "intended restraint is marked EMOTIONALLY FLAT; judge it against the intent"))
        for s in _strings(d):
            if _FLAT_COMPLAINT.search(s):
                out.append(_f("override", f"intended restraint is faulted for lacking emotion: {s!r}"))
    if tags and not set(tags) <= _NO_FIX_NEEDED and not [x for x in fixes if isinstance(x, str) and x.strip()]:
        out.append(_f("interventions", f"{', '.join(tags)} hands Rewrite no intervention"))
    for x in fixes:
        if isinstance(x, str) and _MECHANICS.search(x):
            out.append(_f("scope", f"out of scope for the emotional critique (Style Check owns it): {x!r}"))
    state = matrix.get("character_emotional_state") if isinstance(matrix.get("character_emotional_state"), dict) else {}
    unchanged = (_norm(matrix.get("character_state_delta") or "") in _UNCHANGED
                 or (not _blank(state.get("beginning")) and _norm(state.get("beginning")) == _norm(state.get("end"))))
    if "EARNED" in tags and unchanged:
        out.append(_f("consequence", "EARNED, yet the character leaves unchanged; the emotion is ornamental"))
    return out


def needs_arc_scan(matrix: dict) -> bool:
    """ARC-DEPENDENT beats go to the full-manuscript arc and repetition scan before Rewrite."""
    return "ARC-DEPENDENT" in classifications(matrix)


def arc_check(contradicts_arc: bool, at_breaking_point: bool) -> str | None:
    """The character-arc cross-check (§4.2): behaviour against the locked arc."""
    if not contradicts_arc:
        return None
    return "INTENTIONAL DRAMATIC RUPTURE" if at_breaking_point else "INCONSISTENT"


def scan_overwriting(text: str) -> list:
    """Overwriting and cueing candidates in a draft, for the critic's emotional_overstatements."""
    n, out = word_count(text), []
    cries = len(_CRYING.findall(text or ""))
    if n and cries * 1000 > CRYING_PER_1000 * max(n, 1000):
        out.append(_f("overwriting", f"{cries} crying words in {n}; the limit is {CRYING_PER_1000} per thousand"))
    decl = _DECLARATION.findall(text or "")
    if len(decl) >= DECLARATION_LIMIT:
        out.append(_f("overwriting", f"{len(decl)} outright declarations of grief or pain"))
    for p, what in ((_LADDER, "intensity ladder"), (_TELLING, "authorial telling")):
        m = p.search(text or "")
        if m:
            out.append(_f("overwriting", f"{what}: {m.group(0)!r}"))
    return out


def repetition(beats: list) -> list:
    """The multi-chapter repetition detector (§4.3): beats are {"chapter", "motif", "shift"} in chapter order. A motif
    recurring in REPETITION_RUN consecutive chapters with no shift after its first showing is flagged once per run."""
    out, run, last = [], [], None
    for b in list(beats) + [None]:
        motif = _norm(b.get("motif", "")) if b else None
        if b and motif == last and _blank(b.get("shift")):
            run.append(b)
            continue
        if len(run) >= REPETITION_RUN:
            chs = ", ".join(str(x.get("chapter")) for x in run)
            out.append(_f("repetition", f"emotional motif {run[0].get('motif')!r} repeated without sufficient "
                                        f"transformation (chapters {chs})"))
        run, last = ([b] if b else []), motif
    return out


def hand_off(matrix: dict) -> dict:
    """The diagnosis Rewrite (35) receives; refused while the matrix has findings."""
    problems = [x["description"] for x in check_matrix(matrix)]
    if problems:
        raise GateRefused("; ".join(problems))
    return {"scene_or_chapter": matrix["scene_or_chapter"], "classifications": classifications(matrix),
            "arc_scan": needs_arc_scan(matrix), "recommended_interventions": list(matrix["recommended_interventions"])}

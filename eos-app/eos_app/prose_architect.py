"""The Prose Architect's mechanical parts (D93, the restructured Prose Architect page, 2026-12-11, the Author).

First Draft (32) is the Prose Architecture & Realization Engine. It runs three phases in order: a Prose Plan on six
dimensions, the chapter draft under the locked contract (eos_app.prose_contract), then fine-tuning under named modes
only, which emits a Creative Delta and the seven-point "Do No Harm" fidelity check. Authorial Fidelity outranks
elegance; prose quality sits at the bottom of the precedence hierarchy.

Code holds what can be counted: the plan is complete and its dialogue/prose ratio adds up; the phases ran in order; a
fine-tuning pass names its modes (never "make it better"); the Style Risk Scanner's countable risks; the delta keeps
every preserved dimension and records each risk the revision removed (flag, never delete silently); the fidelity check
answers all seven questions and routes any FLAG to the Author. The judged risks (overly perfect dialogue, voice
homogenization, metaphor inflation and the rest) stay with the Style Check (34), never the drafting model (P8).
"""
from __future__ import annotations

import re
from copy import deepcopy

LABELS = ("prose plan and phase order", "style risk scanner", "creative delta and fidelity check")
PRECEDENCE = ("canon", "narrative_architecture", "character_psychology", "authorial_voice", "scene_intent",
              "prose_quality")
PHASES = ("prose_architecture", "prose_realization", "prose_fine_tuning")
PLAN_DIMENSIONS = ("narrative_voice", "sentence_architecture", "diction", "imagery", "interior_experience",
                   "dialogue_prose_ratio")
RATIO_MODES = ("dialogue", "action", "interiority", "description", "exposition", "reflection")
MODES = ("Voice", "Rhythm", "Diction", "Imagery", "Subtext", "Interior", "Compression", "Expansion", "Transition",
         "Humanization", "Restraint", "Literary Density")
PRESERVED = ("plot", "character_intent", "chronology", "pov", "emotional_trajectory", "information_order")
FIDELITY = ("narrative", "character", "voice", "pov", "emotional", "information", "style")
VERDICTS = ("PASS", "FLAG")
RISKS = {1: "Generic Abstraction", 2: "Emotional Labeling", 3: "Manufactured Profundity",
         4: "Generic Metaphor & Cliché", 5: "Symmetrical Prose", 6: "Filter Words", 7: "Adverbial Dialogue Tags",
         8: "Excessive Em Dashes", 9: "Overuse of Fragments", 10: "Overly Perfect Dialogue",
         11: "Voice Homogenization", 12: "Metaphor Inflation", 13: "Constant Sensory Padding",
         14: "Excessive Interior Explanation", 15: "Artificially Poetic Chapter Endings", 16: '"Literary" Filler'}
SCANNED = (1, 2, 3, 4, 5, 6, 7, 8, 9)          # countable here; the rest are judged by the Style Check (34)
JUDGED = tuple(k for k in RISKS if k not in SCANNED)

_I = re.IGNORECASE
_PATTERNS = {
    1: re.compile(r"\b(?:a|an)\s+(?:profound|deep|overwhelming|strange|sudden)\s+sense\s+of\b", _I),
    2: re.compile(r"\b(?:was|were|felt|seemed|looked)\s+(?:utterly\s+|completely\s+|so\s+)?(?:devastated|"
                  r"heartbroken|furious|terrified|elated|overjoyed|crushed|horrified|ecstatic)\b", _I),
    3: re.compile(r"\b(?:sometimes\s+life\s+has\s+a\s+way|life\s+has\s+a\s+way\s+of|in\s+the\s+end,\s+(?:we|it)|"
                  r"perhaps\s+that\s+was\s+the\s+point|some\s+things\s+are\s+meant\s+to)\b", _I),
    4: re.compile(r"\b(?:a\s+storm\s+was\s+brewing|a\s+surge\s+of\s+adrenaline|web\s+of\s+(?:secrets|lies)|"
                  r"shiver\s+(?:ran|went)\s+down\s+(?:her|his|their)\s+spine|time\s+stood\s+still|"
                  r"heart\s+skipped\s+a\s+beat|let\s+out\s+a\s+breath\s+(?:she|he|they)\s+didn'?t\s+know)\b", _I),
    5: re.compile(r"\bNot\s+[^.!?]{1,40}[.!?]\s+Not\s+[^.!?]{1,40}[.!?]\s+(?:But|Just|Only)\s+[^.!?]{1,60}[.!?]"),
    6: re.compile(r"\b(?:she|he|they|I|we)\s+(?:saw|felt|noticed|realized|realised|heard|watched|wondered)\b", _I),
    7: re.compile(r"\b(?:said|asked|replied|whispered|shouted|muttered|snapped|answered|cried)\s+[a-z]+ly\b", _I),
}
_SENTENCE = re.compile(r'(?<=[.!?…])["”’)]*\s+')
_WORD = re.compile(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*")


def _blank(v) -> bool:
    return v is None or (isinstance(v, str) and not v.strip()) or (isinstance(v, (list, dict)) and not v)


def _f(check, description):
    return {"check": check, "description": description}


def sentences(text: str) -> list:
    return [s.strip() for s in _SENTENCE.split(text.strip()) if s.strip()]


def check_plan(plan: dict) -> list:
    """Phase 1: every dimension locked before drafting; the dialogue/prose ratio covers the six modes and adds to 100."""
    out = [_f("plan_dimension", f"Prose Plan has no {d}") for d in PLAN_DIMENSIONS if _blank(plan.get(d))]
    ratio = plan.get("dialogue_prose_ratio")
    if isinstance(ratio, dict):
        unknown = sorted(set(ratio) - set(RATIO_MODES))
        if unknown:
            out.append(_f("ratio_modes", f"ratio names modes outside the six: {', '.join(unknown)}"))
        missing = [m for m in RATIO_MODES if m not in ratio]
        if missing:
            out.append(_f("ratio_modes", f"ratio leaves out {', '.join(missing)}"))
        total = sum(float(v) for v in ratio.values() if isinstance(v, (int, float)))
        if abs(total - 100) > 1:
            out.append(_f("ratio_total", f"ratio adds to {total:g}, not 100"))
    elif ratio is not None:
        out.append(_f("ratio_modes", "dialogue_prose_ratio must give a share for each of the six modes"))
    return out


def check_phases(log: list) -> list:
    """The three phases run in order, none skipped; fine-tuning names its modes from the twelve."""
    out, seen = [], [e.get("phase") for e in log]
    for p in seen:
        if p not in PHASES:
            out.append(_f("phase", f"unknown phase {p!r}"))
    idx = [PHASES.index(p) for p in seen if p in PHASES]
    if idx and (idx[0] != 0 or any(b - a not in (0, 1) for a, b in zip(idx, idx[1:]))):
        out.append(_f("phase_order", "phases must run Prose Architecture, then Realization, then Fine-Tuning"))
    for e in log:
        if e.get("phase") != "prose_fine_tuning":
            continue
        modes = e.get("modes") or []
        if not modes:
            out.append(_f("unconstrained_fine_tuning", "a fine-tuning pass must name its modes; "
                                                       "'make this prose better' is forbidden"))
        bad = [m for m in modes if m not in MODES]
        if bad:
            out.append(_f("mode", f"not one of the twelve fine-tuning modes: {', '.join(bad)}"))
    return out


def _fragment_runs(text: str, short: int = 3, run: int = 3) -> list:
    found, cur = [], []
    for s in sentences(text):
        if len(_WORD.findall(s)) <= short:
            cur.append(s)
        else:
            if len(cur) >= run:
                found.append(" ".join(cur))
            cur = []
    if len(cur) >= run:
        found.append(" ".join(cur))
    return found


def _dash_runs(text: str, run: int = 3) -> list:
    found, cur = [], []
    for s in sentences(text):
        if "—" in s or " -- " in s:
            cur.append(s)
        else:
            if len(cur) >= run:
                found.append(" ".join(cur))
            cur = []
    if len(cur) >= run:
        found.append(" ".join(cur))
    return found


def scan(text: str) -> list:
    """The Style Risk Scanner's countable categories. Each hit is a style risk, never a deletion: the Author or the
    pen name may intend any device."""
    hits = []
    for n, rx in _PATTERNS.items():
        hits += [{"risk": n, "category": RISKS[n], "excerpt": m.group(0)} for m in rx.finditer(text)]
    hits += [{"risk": 8, "category": RISKS[8], "excerpt": x} for x in _dash_runs(text)]
    hits += [{"risk": 9, "category": RISKS[9], "excerpt": x} for x in _fragment_runs(text)]
    return sorted(hits, key=lambda h: (h["risk"], h["excerpt"]))


def check_delta(delta: dict, original: str | None = None, revised: str | None = None) -> list:
    """The Creative Delta: named modes, every preserved dimension held, and each style risk the revision removed
    recorded in `removed` (flagged, never deleted silently)."""
    out = []
    modes = delta.get("modes_applied") or []
    if not modes:
        out.append(_f("modes_applied", "the delta names no fine-tuning modes"))
    out += [_f("mode", f"not one of the twelve fine-tuning modes: {m}") for m in modes if m not in MODES]
    kept = delta.get("preserved") or {}
    for d in PRESERVED:
        if kept.get(d) is not True:
            out.append(_f("preserved", f"{d} is not marked preserved: plot-level change belongs to the Rewrite, "
                                       "with the Author"))
    if original is not None and revised is not None:
        before = {h["excerpt"] for h in scan(original)}
        after = {h["excerpt"] for h in scan(revised)}
        logged = " ".join(str(x) for x in (delta.get("removed") or [])).lower()
        for x in sorted(before - after):
            if x.lower() not in logged:
                out.append(_f("silent_removal", f"style risk removed without a delta entry: {x!r}"))
        if original.strip() == revised.strip() and not _blank(delta.get("changed")):
            out.append(_f("changed", "the delta reports changes but the text is unchanged"))
    return out


def check_fidelity(fc: dict) -> list:
    """The seven-point Do No Harm check: each dimension PASS or FLAG; a FLAG carries its note."""
    out = []
    for d in FIDELITY:
        v = (fc.get(d) or {})
        verdict = v.get("verdict") if isinstance(v, dict) else v
        if verdict not in VERDICTS:
            out.append(_f("fidelity", f"{d} fidelity has no PASS or FLAG"))
        elif verdict == "FLAG" and (not isinstance(v, dict) or _blank(v.get("note"))):
            out.append(_f("fidelity_note", f"{d} fidelity is FLAG without a note"))
    return out


def route_to_author(delta: dict, fc: dict) -> dict:
    """Copy of the delta with every FLAG added to requires_author_review; the input is left unchanged."""
    d = deepcopy(delta)
    review = list(d.get("requires_author_review") or [])
    for k in FIDELITY:
        v = fc.get(k)
        if isinstance(v, dict) and v.get("verdict") == "FLAG":
            item = f"{k} fidelity: {v.get('note', '').strip()}"
            if item not in review:
                review.append(item)
    d["requires_author_review"] = review
    return d

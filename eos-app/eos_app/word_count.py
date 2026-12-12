"""The Word Count Estimator's mechanical parts (D107, the restructured Word Count Estimator page, 2026-12-12).

Word Count (PROP-02) is two strictly separate parts. The Word Counter is code: it is the only thing that ever counts
written words, and it never converts tokens to words. The Estimator is a light model call (GPT-6 Luna) that budgets
how many words the locked architecture will probably need, for the manuscript, a chapter or a scene. It sits strictly
downstream of the selectors and the act structure, so it refuses to run until they are locked.

Code holds what can be counted. The constrained formula: base = chapters x average chapter length; planning range =
base +/- structural variance. Eight adjustment modifiers with a fixed direction each. Never a single false-precision
figure: every estimate carries an estimated range, a planning target inside it, a confidence tier and a driver
table, and every scene and beat carries a +/-10% tolerance. A scene budget splits into micro-beats (Setup, Inciting
Shift, Climax, Resolution / Exit Hook) that add up to the scene's target. Hard locks: no prose, no model counting,
no padding. Post-draft reconciliation: within 10% passes to Book Assembly (NEW-48); outside it is flagged in the Global
Pacing Ledger and goes to the Rewrite (35, REWRITE - PACING) only when the Author approves, never silently dropping a
beat. A finding is {"check", "description"}.
"""
from __future__ import annotations

import re

from eos_app.plot_scene_brief import GateRefused, _blank, _f
from eos_app.prose_contract import word_count as count_words   # the deterministic Word Counter

LABELS = ("word count estimate", "word counter, budget ranges and variance reconciliation")

UPSTREAM = ("2", "NEW-13", "23", "NEW-38", "20")   # format, audience, plot, act structure, outline (chapter count)
SCOPES = ("MANUSCRIPT_ALLOCATION", "CHAPTER_BUDGET", "SCENE_BEAT_BUDGET")
VARIABLES = ("genre", "target_audience", "publishing_format", "narrative_complexity", "acts", "chapters",
             "scene_density", "pov_structure", "pacing_style", "planned_lengths")
MODIFIERS = {"dialogue-heavy": "lower", "action sequences": "lower", "descriptive passages": "higher",
             "multiple POVs": "higher", "interludes": "variable", "epistolary": "variable", "flashbacks": "higher",
             "worldbuilding density": "higher"}
CONFIDENCE = ("High", "Moderate", "Low")
DENSITY = ("Low", "Moderate", "High")
VELOCITY = ("Fast", "Moderate", "Measured / Slow")
BEATS = ("Setup", "Inciting Shift", "Climax", "Resolution / Exit Hook")
TOLERANCE = 0.10
PASS_TO, PACING_TO = "NEW-48", "35"
FORBIDDEN = ("prose", "dialogue", "draft", "scene_text")   # the estimator outputs numbers and rationale only

_NUM = re.compile(r"\d[\d,]*")


def _int(v):
    return v if isinstance(v, int) and not isinstance(v, bool) else None


def parse_range(text) -> tuple | None:
    """'78,000–92,000', '80K–90K' or (78000, 92000) as a (low, high) pair; None if it is not one."""
    if isinstance(text, (tuple, list)) and len(text) == 2 and all(_int(x) is not None for x in text):
        lo, hi = text
    else:
        s = str(text or "").replace("K", "000").replace("k", "000")
        nums = [int(n.replace(",", "")) for n in _NUM.findall(s)]
        if len(nums) != 2:
            return None
        lo, hi = nums
    return (lo, hi) if 0 < lo <= hi else None


def band(target: int, tolerance: float = TOLERANCE) -> tuple:
    """The +/-10% tolerance band around a target, in whole words."""
    return (round(target * (1 - tolerance)), round(target * (1 + tolerance)))


def require_upstream(locked: set) -> None:
    """Word count only means something once the system knows what it is building."""
    missing = [s for s in UPSTREAM if s not in locked]
    if missing:
        raise GateRefused(f"the Word Count Estimator runs after {', '.join(missing)} are locked")


def baseline(chapters: int, avg_chapter_words: int, variance: int, modifiers=()) -> dict:
    """The constrained formula and the driver table; modifiers are named, never applied by guesswork."""
    if not (_int(chapters) and _int(avg_chapter_words) and chapters > 0 and avg_chapter_words > 0):
        raise ValueError("chapters and average chapter length are positive whole numbers")
    unknown = [m for m in modifiers if m not in MODIFIERS]
    if unknown:
        raise ValueError(f"unknown modifiers: {unknown}")
    base = chapters * avg_chapter_words
    return {"chapters": chapters, "avg_chapter_words": avg_chapter_words, "base_manuscript": base,
            "structural_variance": variance, "planning_range": (base - variance, base + variance),
            "active_modifiers": {m: MODIFIERS[m] for m in modifiers}}


def reasoning_effort(scope: str, pov_count: int = 1, chapters: int = 0) -> str:
    """none for routine metering; low for a full manuscript; medium for multi-POV or 30+ chapter budgeting."""
    if scope == "MANUSCRIPT_ALLOCATION":
        return "medium" if pov_count > 1 or chapters >= 30 else "low"
    return "none"


def check_estimate(est: dict) -> list:
    """manuscript_estimation: a range, a target inside it, a confidence tier and drivers that add up."""
    out = []
    rng = parse_range(est.get("estimated_range"))
    target = _int(est.get("planning_target"))
    if rng is None:
        out.append(_f("range", "estimated_range is missing or not a low-high pair"))
    if target is None:
        out.append(_f("target", "planning_target is missing"))
    elif rng and not rng[0] <= target <= rng[1]:
        out.append(_f("target", f"planning target {target} is outside the estimated range {rng}"))
    if rng and rng[0] == rng[1]:
        out.append(_f("false precision", "a single exact figure is not an estimate; give a range"))
    if est.get("planning_range") is not None and rng:
        pr = parse_range(est["planning_range"])
        if pr is None or not rng[0] <= pr[0] <= pr[1] <= rng[1]:
            out.append(_f("range", "the planning range sits inside the estimated range"))
    if est.get("confidence") not in CONFIDENCE:
        out.append(_f("confidence", f"confidence is one of {', '.join(CONFIDENCE)}"))
    d = est.get("drivers") or {}
    if _blank(d):
        out.append(_f("drivers", "the driver table is missing"))
    elif _int(d.get("chapters")) and _int(d.get("avg_chapter_words")) and \
            d.get("base_manuscript") != d["chapters"] * d["avg_chapter_words"]:
        out.append(_f("drivers", f"base_manuscript {d.get('base_manuscript')} is not "
                                 f"{d['chapters']} x {d['avg_chapter_words']}"))
    for m in d.get("active_modifiers") or []:
        if m not in MODIFIERS:
            out.append(_f("modifier", f"{m!r} is not one of the eight adjustment modifiers"))
    return out


def check_acts(acts: list, est_range) -> list:
    """Act allocations are ranges; their sums must reach into the manuscript's estimated range."""
    out, lo, hi = [], 0, 0
    for a in acts:
        r = parse_range(a.get("range"))
        if r is None:
            out.append(_f("act", f"{a.get('act')}: range is missing or not a low-high pair"))
            continue
        lo, hi = lo + r[0], hi + r[1]
    rng = parse_range(est_range)
    if not out and rng and (hi < rng[0] or lo > rng[1]):
        out.append(_f("acts", f"acts sum to {lo}-{hi}, outside the estimated range {rng[0]}-{rng[1]}"))
    return out


def check_scene(scene: dict) -> list:
    """A scene budget: a target with its +/-10% band, density and velocity, micro-beats that add up to the target."""
    out = []
    target = _int(scene.get("target_word_count"))
    if not target or target <= 0:
        return [_f("scene", "target_word_count is not a positive whole number")]
    if scene.get("information_density") not in DENSITY:
        out.append(_f("density", f"information_density is one of {', '.join(DENSITY)}"))
    if scene.get("pacing_velocity") not in VELOCITY:
        out.append(_f("velocity", f"pacing_velocity is one of {', '.join(VELOCITY)}"))
    beats = scene.get("beats") or []
    names = [b.get("beat_name") for b in beats]
    if names != list(BEATS):
        out.append(_f("beats", f"micro-beats are {', '.join(BEATS)}, in order"))
    total = sum(_int(b.get("target_words")) or 0 for b in beats)
    if any(not _int(b.get("target_words")) or b["target_words"] <= 0 for b in beats):
        out.append(_f("beats", "every beat has a positive word target"))
    elif beats and total != target:
        out.append(_f("beats", f"beats add up to {total}, not the scene's {target}"))
    for k, v in scene.items():
        if k in FORBIDDEN and not _blank(v):
            out.append(_f("no prose", f"{k}: the estimator outputs numbers and rationale only"))
    return out


def split_beats(target: int, weights=(0.2, 0.25, 0.35, 0.2)) -> list:
    """A default split of a scene target across the four micro-beats; the remainder lands on the Climax."""
    parts = [int(target * w) for w in weights]
    parts[2] += target - sum(parts)
    return [{"beat_name": n, "target_words": p, "tolerance": f"±{TOLERANCE:.0%}"} for n, p in zip(BEATS, parts)]


def reconcile(drafted_text: str, target: int, author_approved: bool = False) -> dict:
    """Post-draft: code counts the draft; within 10% passes, outside is flagged and goes to PACING only on approval."""
    actual = count_words(drafted_text)
    lo, hi = band(target)
    if lo <= actual <= hi:
        return {"actual": actual, "band": (lo, hi), "status": "WITHIN", "to": PASS_TO, "ledger_flag": False}
    status = "OVER" if actual > hi else "UNDER"
    return {"actual": actual, "band": (lo, hi), "status": status, "ledger_flag": True,
            "to": PACING_TO if author_approved else "Author", "mode": "PACING" if author_approved else None,
            "pad": False, "drop_beats": False}

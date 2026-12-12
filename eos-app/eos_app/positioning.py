"""The Positioning Moderator's mechanical parts (D110, the restructured Positioning Moderator page, 2026-12-12).

Positioning (NEW-51) is Stage 3 of a three-stage pipeline: experiential "vibe" comps (Stage 1) and live market
verification (Stage 2, Market Research and the comp checks) are moderated on GPT-6.2 Sol into the one most
defensible position and the authoritative positioning_bible. It runs after Book Assembly and before the Media
Director; nothing propagates to the query, blurb, cover or launch until the Author approves the bible.

Code holds what can be checked without a model:
- authorial primacy: Authorial Intent > Story > Audience > Positioning > Marketing, never the reverse;
- comps: four evidence types, the Why This Comp? test (similarity, difference, utility; weak utility rejects), the
  2-5 year recency window, the eight anti-slop bans and the five purpose tiers (an aspirational comp is never a
  market comp);
- publishers: six qualitative fit statuses, never a 1-100 score, never reputation without catalog evidence;
- the Positioning Distance scale (0-5, descriptive, not a quality grade);
- conflict detection across the upstream signals: it halts the lock and lists the Author's five options without
  choosing one;
- the evidence-derived statement, the X-meets-Y hook (only on passing anchors), the bible's shape, the Author gate
  and the query export.
A finding is {"check", "description"}.
"""
from __future__ import annotations

import datetime as dt

from eos_app.plot_scene_brief import GateRefused, _blank, _f, _norm

LABELS = ("comp tiers and why-this-comp test", "positioning bible and conflict detection")
UPSTREAM = ("NEW-48", "2", "4.1", "3", "NEW-13")   # book manifest, manuscript type, genre, pen name, audience
READS = ("NEW-50", "5.1", "NEW-13.1")              # read when supplied: the dossier and the live comp checks
CONSUMERS = ("NEW-49", "40", "NEW-09", "NEW-10")

HIERARCHY = ("Authorial Intent", "Story", "Audience", "Positioning", "Marketing")
SIGNALS = ("genre", "subgenre", "manuscript form", "target audience", "tone", "narrative architecture", "themes",
           "protagonist", "setting", "prose accessibility", "commercial premise", "literary positioning",
           "comparable titles", "author positioning", "publisher lists", "imprint identity", "category conventions")

EVIDENCE_TYPES = ("structural", "experiential", "market", "aspirational")
TIERS = ("Primary", "Secondary", "Contrast", "Aspirational", "Rejected")
RECENT_YEARS = (2, 5)    # comps published within the last 2-5 years
DIMENSIONS = ("structural_similarity", "thematic_similarity", "character_similarity", "world_similarity",
              "tonal_similarity", "prose_similarity", "market_similarity", "reader_similarity")
SURFACE = {"thematic_similarity", "character_similarity", "world_similarity"}   # never enough on their own
COMP_PROFILE = ("title", "author", "publication_year", "publisher", "imprint", "genre", "subgenre", "audience",
                *DIMENSIONS, "primary_similarity", "secondary_similarity", "meaningful_differences",
                "positioning_value", "risk", "comp_type", "tier", "confidence")
SLOP = ("fans of x will love this", "mega-hit name-dropping", "genre-only comparison", "surface similarity",
        "protagonist similarity", "theme-only similarity", "prestige inflation", "publisher name-dropping")
OVERUSED = ("Fourth Wing", "ACOTAR", "A Court of Thorns and Roses")   # the page's own examples; extendable

CATALOG_VARIABLES = ("genres published", "subgenres", "audience", "recent comparable titles", "editorial identity",
                     "list composition", "literary vs commercial orientation", "debut vs established tendencies",
                     "thematic patterns", "format", "category positioning")
FIT_STATUSES = ("STRONG FIT", "GOOD FIT", "POSSIBLE FIT", "WEAK FIT", "POOR FIT", "UNKNOWN")
PUBLISHER_FIT = ("publisher", "imprint", "genre_fit", "audience_fit", "comp_fit", "thematic_fit", "editorial_fit",
                 "list_fit", "market_position_fit", "strongest_evidence", "contradictions", "recent_relevant_titles",
                 "fit_status", "confidence")

DISTANCE = {0: "Category conventional", 1: "Recognizable but differentiated", 2: "Hybrid",
            3: "Unusual market combination", 4: "Category-resistant", 5: "Deliberately category-defying"}
CONFLICT_SIGNALS = ("genre", "audience", "prose", "comps", "imprint", "title")
CONFLICT_OPTIONS = ("Revise comps", "Revise target audience", "Revise working title", "Revise manuscript",
                    "Accept deliberate crossover positioning")
CONFLICT = "POSITIONING CONFLICT DETECTED"

BIBLE = ("book", "positioning_equation", "positioning_statement", "positioning_distance", "primary_category",
         "secondary_categories", "primary_audience", "secondary_audience", "core_reader_promise", "market_position",
         "literary_position", "commercial_position", "primary_comps", "secondary_comps", "contrast_comps",
         "aspirational_comps", "rejected_comps", "publisher_targets", "imprint_targets", "title_positioning",
         "differentiators", "similarity_points", "market_gaps", "positioning_risks", "positioning_conflicts",
         "evidence", "confidence", "last_verified", "author_approved")
STATEMENT = ("For {reader}, {title} is a {category} that delivers {promise}, combining {distinctive} with "
             "{comp_territory}, while differentiating itself through {distinction}.")
GRADES = ("A", "B", "C", "D")
_TIER_LIST = {"Primary": "primary_comps", "Secondary": "secondary_comps", "Contrast": "contrast_comps",
              "Aspirational": "aspirational_comps", "Rejected": "rejected_comps"}


def require_upstream(locked) -> None:
    missing = [s for s in UPSTREAM if s not in set(locked)]
    if missing:
        raise GateRefused(f"Positioning moderates a finished, classified book; not locked yet: {missing}")


def check_hierarchy(order) -> list:
    """Positioning follows the story; the market never reshapes it."""
    order = tuple(order)
    if order == HIERARCHY:
        return []
    return [_f("authorial_primacy", f"{' → '.join(order)} inverts {' → '.join(HIERARCHY)}")]


# ---- comps ----------------------------------------------------------------------------------------------------------

def why_this_comp(comp: dict) -> list:
    """The three questions. Weak utility rejects the comp outright."""
    out = []
    if _blank(comp.get("primary_similarity")):
        out.append(_f("why_this_comp", "similarity: what genuinely makes them comparable is not stated"))
    if _blank(comp.get("meaningful_differences")):
        out.append(_f("why_this_comp", "difference: comps are not copies; where it diverges is not stated"))
    if _blank(comp.get("positioning_value")):
        out.append(_f("why_this_comp", "utility: no reason an agent, editor or reader would act on it"))
    return out


def recency(year, today: dt.date | None = None) -> list:
    today = today or dt.date.today()
    if not isinstance(year, int) or year <= 0:
        return [_f("recency", "publication_year is not verified")]
    age = today.year - year
    if age < 0:
        return [_f("recency", f"{year} is in the future")]
    if age > RECENT_YEARS[1]:
        return [_f("recency", f"published {age} years ago; comps come from the last {RECENT_YEARS[0]}-{RECENT_YEARS[1]}")]
    return []


def slop(comp: dict, debut: bool = True) -> list:
    """The eight bans. Each one moves the comp to Rejected."""
    out, text = [], _norm(" ".join(str(comp.get(k) or "") for k in
                                   ("primary_similarity", "secondary_similarity", "positioning_value")))
    if "fans of" in text:
        out.append(_f("slop", "'fans of X will love this' without evidence"))
    if any(_norm(t) in _norm(comp.get("title")) for t in OVERUSED):
        out.append(_f("slop", f"{comp.get('title')} is an overused mega-hit"))
    filled = {d for d in DIMENSIONS if not _blank(comp.get(d))}
    genre = _norm(comp.get("genre"))
    if not filled and genre and genre in text:
        out.append(_f("slop", "genre-only comparison"))
    elif filled and filled <= SURFACE:
        kind = {"world_similarity": "surface (setting)", "character_similarity": "protagonist",
                "thematic_similarity": "theme-only"}
        out.append(_f("slop", f"{' + '.join(sorted(kind[d] for d in filled))} similarity is not a comp"))
    if debut and comp.get("prestige") and comp.get("tier") in ("Primary", "Secondary"):
        out.append(_f("slop", "prestige inflation: a debut is not positioned against the category's titan"))
    return out


def tier_comp(comp: dict, today: dt.date | None = None, debut: bool = True) -> dict:
    """The comp with its tier settled: a failing comp is Rejected with its reasons; an aspirational one can only be
    Aspirational or Rejected; a stale comp cannot be Primary."""
    reasons = why_this_comp(comp) + slop(comp, debut)
    types = set(comp.get("comp_type") or [])
    if types - set(EVIDENCE_TYPES):
        reasons.append(_f("comp_type", f"unknown evidence type {sorted(types - set(EVIDENCE_TYPES))}"))
    tier = comp.get("tier")
    if tier not in TIERS:
        reasons.append(_f("tier", f"unknown tier {tier!r}"))
    stale = recency(comp.get("publication_year"), today)
    if tier == "Primary":
        reasons += stale
    if types == {"aspirational"} and tier in ("Primary", "Secondary", "Contrast"):
        reasons.append(_f("tier", "an aspirational comp is never treated as a market comp"))
    out = dict(comp)
    if reasons and tier != "Rejected":
        out.update(tier="Rejected", rejected_because=[r["description"] for r in reasons])
    return out


# ---- publishers, distance and conflicts -----------------------------------------------------------------------------

def check_publisher_fit(pf: dict) -> list:
    who = pf.get("imprint") or pf.get("publisher") or "?"
    out = [_f("publisher_fit", f"{who}: '{k}' is missing") for k in PUBLISHER_FIT if k not in pf]
    status = pf.get("fit_status")
    if isinstance(status, (int, float)) and not isinstance(status, bool):
        out.append(_f("publisher_fit", f"{who}: a numeric score is not a fit status; use one of {', '.join(FIT_STATUSES)}"))
    elif status not in FIT_STATUSES:
        out.append(_f("publisher_fit", f"{who}: unknown fit status {status!r}"))
    if status not in ("UNKNOWN", None) and not isinstance(status, (int, float)):
        if not pf.get("strongest_evidence") or not pf.get("recent_relevant_titles"):
            out.append(_f("publisher_fit", f"{who}: {status} needs recent catalog evidence, never reputation alone"))
    return out


def distance(n) -> str:
    if not isinstance(n, int) or isinstance(n, bool) or n not in DISTANCE:
        raise ValueError("Positioning Distance is a whole number from 0 to 5")
    return DISTANCE[n]


def detect_conflicts(signals: dict) -> dict | None:
    """signals: {"genre": "Adult", "audience": "Adult", "comps": "YA", ...}, the audience each signal points to.
    Any disagreement halts the lock: the conflict lists the Author's options and chooses none of them."""
    pointing = {k: v for k, v in signals.items() if k in CONFLICT_SIGNALS and not _blank(v)}
    if len(set(pointing.values())) <= 1:
        return None
    anchor = pointing.get("audience") or pointing.get("genre")
    return {"verdict": CONFLICT, "signals": pointing,
            "clashing": sorted(k for k, v in pointing.items() if v != anchor),
            "options": list(CONFLICT_OPTIONS), "chosen": None}


# ---- the statement, the hook and the bible --------------------------------------------------------------------------

def statement(**parts) -> str:
    missing = [k for k in ("reader", "title", "category", "promise", "distinctive", "comp_territory", "distinction")
               if _blank(parts.get(k))]
    if missing:
        raise GateRefused(f"the statement is derived from evidence; these parts are not established: {missing}")
    return STATEMENT.format(**parts)


def check_equation(equation: str, comps: list) -> list:
    """X meets Y only when every anchor is a passing (Primary or Secondary) comp."""
    passing = {_norm(c.get("title")) for c in comps if c.get("tier") in ("Primary", "Secondary")}
    anchors = [a.strip() for a in str(equation).split(" meets ")]
    if len(anchors) < 2:
        return [_f("equation", "the hook is written 'X meets Y'")]
    # the last anchor may carry a qualifier ("Y in space"); a passing title must start it
    out = []
    for i, a in enumerate(anchors):
        n = _norm(a)
        ok = n in passing or (i == len(anchors) - 1 and any(n.startswith(p) for p in passing))
        if not ok:
            out.append(_f("equation", f"'{a}' has not passed the Why This Comp? test"))
    return out


def check_bible(b: dict) -> list:
    out = [_f("bible", f"'{k}' is missing") for k in BIBLE if k not in b]
    try:
        distance(b.get("positioning_distance"))
    except ValueError as e:
        out.append(_f("bible", str(e)))
    for tier, key in _TIER_LIST.items():
        out += [_f("bible", f"{key}: '{c.get('title')}' is tiered {c.get('tier')}") for c in b.get(key, [])
                if c.get("tier") != tier]
    for p in b.get("publisher_targets", []):
        out += check_publisher_fit(p)
    for e in b.get("evidence", []):
        if any(_blank(e.get(k)) for k in ("source", "date_checked", "fact_or_inference", "confidence")):
            out.append(_f("bible", "every evidence item carries SOURCE | DATE CHECKED | FACT/INFERENCE | CONFIDENCE"))
        elif e.get("confidence") not in GRADES:
            out.append(_f("bible", f"evidence confidence must be A-D, not {e.get('confidence')!r}"))
    if b.get("last_verified"):
        try:
            dt.date.fromisoformat(str(b["last_verified"]))
        except ValueError:
            out.append(_f("bible", "last_verified must be ISO (YYYY-MM-DD)"))
    if b.get("positioning_equation"):
        comps = sum((b.get(k, []) for k in _TIER_LIST.values()), [])
        out += check_equation(b["positioning_equation"], comps)
    return out


def approve(b: dict, approved_by: str) -> dict:
    if _blank(approved_by):
        raise GateRefused("only the Author approves the Positioning Bible")
    open_conflicts = [c for c in b.get("positioning_conflicts", []) if not c.get("resolved_by")]
    if open_conflicts:
        raise GateRefused(f"{len(open_conflicts)} positioning conflict(s) wait for the Author's decision")
    return dict(b, author_approved=True, approved_by=approved_by)


def propagate(b: dict) -> dict:
    """What the pitch, query, blurb, cover and launch read. Refused until the Author approves."""
    if b.get("author_approved") is not True:
        raise GateRefused("positioning propagates only after author_approved is true")
    return export_query(b)


def export_query(b: dict) -> dict:
    """The strict query / dashboard export."""
    return {
        "manuscript_title": b.get("book", ""),
        "positioning_equation": b.get("positioning_equation", ""),
        "target_market": {"primary_category": b.get("primary_category", ""),
                          "secondary_subgenre": (b.get("secondary_categories") or [""])[0],
                          "target_demographic": b.get("primary_audience", "")},
        "comparative_titles": [{"book_title": c.get("title", ""), "author": c.get("author", ""),
                                "publication_year": c.get("publication_year"),
                                "publisher_imprint": c.get("imprint") or c.get("publisher", ""),
                                "comp_angle": f"{c.get('primary_similarity', '')}; differs: "
                                              f"{c.get('meaningful_differences', '')}"}
                               for c in b.get("primary_comps", [])],
        "publisher_imprint_targets": [{"imprint_name": p.get("imprint", ""), "parent_publisher": p.get("publisher", ""),
                                       "acquisition_fit_rationale": "; ".join(map(str, p.get("strongest_evidence", [])))}
                                      for p in b.get("publisher_targets", [])
                                      if p.get("fit_status") in ("STRONG FIT", "GOOD FIT")],
        "positioning_risks": list(b.get("positioning_risks", [])),
    }

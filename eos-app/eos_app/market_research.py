"""Market Research's mechanical parts (D109, the restructured Market Researcher page, 2026-12-12).

Market Research (NEW-50) gathers and synthesizes external publishing evidence into the market_intelligence_dossier:
Sonar Deep Research finds it on the live web, Gemini 4 Carbon synthesizes it without fabricating. It never decides
positioning; that stays with the selectors on GPT-6.2 Sol and the Author's gates. It is cross-cutting, re-anchored
every January and July.

Code holds what can be checked without a model:
- the dossier's shape, its five investigation domains and its source-traceable evidence ledger;
- the confidence grades and their error bands (A ±3, B ±6, C ±10, D ±15);
- the Popularity Index boundary rules: each source belongs to one market and measures one thing (BookScan is US
  point-of-sale, NielsenIQ is UK and corroborating only, BookNet Canada is a survey proxy, OverDrive is library
  demand, Bowker is supply), SEO aggregators are refused, star ratings are never invented;
- never merging measurement windows, never adding a parent genre to its subgenre, never ranking across peer groups;
- the seven safeguards: fact vs inference, provenance, quantitative integrity, geography, recency and the January /
  July refresh, labelled gaps for missing data, and neutrality (a cooling signal in the evidence may not be dropped);
- the boundary lock: the dossier carries positioning implications, never a positioning decision.
A finding is {"check", "description"}.
"""
from __future__ import annotations

import datetime as dt

from eos_app.plot_scene_brief import GateRefused, _blank, _f, _norm

LABELS = ("market dossier and evidence ledger", "research safeguards and confidence grades")
UPSTREAM = ("1",)          # the concept; the 4-tier genre classification is read when supplied
CONSUMERS = ("2", "4.1", "3", "NEW-13", "5", "40", "NEW-10", "NEW-49")   # read the dossier; not rewired

DOMAINS = ("Market Size & Performance", "Comparable-Title Intelligence", "Publisher & Imprint Landscape",
           "Reader & Competitive Intelligence", "Trends & Opportunity Analysis")
SAFEGUARDS = ("Fact vs. Inference", "Source Provenance", "Quantitative Integrity", "Geographic Boundaries",
              "Recency & Refresh Cadence", "Negative Findings", "Research Neutrality")

DOSSIER = ("project_id", "research_date", "target_markets", "research_questions", "market_overview",
           "comparable_titles", "publisher_landscape", "reader_intelligence", "trend_analysis", "competitive_gaps",
           "positioning_implications", "unresolved_questions", "evidence_ledger", "author_decisions_required")
OVERVIEW = ("genre", "subgenre", "audience", "geography", "format", "market_size", "growth_signals", "limitations")
COMP = ("title", "author", "publication_date", "publisher", "audience", "verified_performance", "relevance",
        "meaningful_differences")
PUBLISHER = ("publisher", "imprint", "catalog_evidence", "submission_policy", "editorial_fit", "verification_date")
READER = ("reader_segments", "motivations", "recurring_preferences", "objections", "discovery_channels")
TRENDS = ("emerging_trends", "established_trends", "declining_signals", "saturation_risks", "opportunity_hypotheses")
EVIDENCE = ("claim", "source", "publication_date", "access_date", "window_label", "evidence_type", "confidence",
            "limitations")

MARKETS = ("US", "Canada", "UK", "International")
AUDIENCES = ("Adult", "New Adult", "YA", "Middle Grade", "Children's")
FORMATS = ("Print", "Ebook", "Audiobook", "Graphic Novel")
EVIDENCE_TYPES = ("Point-of-Sale", "Revenue", "Library Proxy", "Survey", "Review Sample", "Catalog", "Supply")
GRADES = {"A": 3, "B": 6, "C": 10, "D": 15}
INFERENCE_TAGS = ("INFERENCE", "HYPOTHESIS")
GAP = "labelled gap"
GAP_MARKETS = ("Australia", "New Zealand", "India", "Ireland", "South Africa")   # genre splits are paywalled
REFRESH_MONTHS = (1, 7)    # the January annual round-up and the July mid-year update

# Each primary source: its market, and the only evidence types it can carry. Anything else is a boundary breach.
SOURCES = {
    "Circana BookScan": ("US", ("Point-of-Sale",)),
    "Publishers Weekly": ("US", ("Point-of-Sale", "Catalog")),
    "AAP StatShot": ("US", ("Revenue",)),
    "NielsenIQ BookData": ("UK", ("Point-of-Sale", "Revenue")),
    "The Bookseller": ("UK", ("Point-of-Sale", "Revenue", "Catalog")),
    "BookNet Canada": ("Canada", ("Survey",)),
    "OverDrive": ("International", ("Library Proxy",)),
    "Libby": ("International", ("Library Proxy",)),
    "Bowker": ("US", ("Supply",)),
    "Goodreads": ("International", ("Review Sample",)),
}
CORROBORATING = ("UK",)    # a different taxonomy: directional evidence, never merged into US unit tables
FORBIDDEN_KEYS = ("positioning_decision", "recommended_positioning", "final_positioning")
SEO_MARKERS = ("seo", "content farm", "aggregator", "listicle")


def require_upstream(locked) -> None:
    missing = [s for s in UPSTREAM if s not in set(locked)]
    if missing:
        raise GateRefused(f"Market Research needs the concept first; not done yet: {missing}")


def _date(v):
    try:
        return dt.date.fromisoformat(str(v))
    except ValueError:
        return None


def _source(name: str):
    n = _norm(name)
    return next((k for k in SOURCES if _norm(k) in n), None)


# ---- the evidence ledger --------------------------------------------------------------------------------------------

def check_evidence(row: dict) -> list:
    """One ledger row: complete, dated, graded, and inside its source's market and measurement."""
    claim = str(row.get("claim") or "?")[:40]
    out = [_f("provenance", f"'{claim}': no {k}") for k in EVIDENCE if k != "limitations" and _blank(row.get(k))]
    pub, acc = _date(row.get("publication_date")), _date(row.get("access_date"))
    if row.get("publication_date") and not pub or row.get("access_date") and not acc:
        out.append(_f("provenance", f"'{claim}': dates must be ISO (YYYY-MM-DD)"))
    elif pub and acc and acc < pub:
        out.append(_f("provenance", f"'{claim}': accessed before it was published"))
    if row.get("confidence") and row["confidence"] not in GRADES:
        out.append(_f("confidence", f"'{claim}': grade must be one of A, B, C, D"))
    et = row.get("evidence_type")
    if et and et not in EVIDENCE_TYPES:
        out.append(_f("evidence_type", f"'{claim}': unknown evidence type {et!r}"))
    src = str(row.get("source") or "")
    if any(m in _norm(src) for m in SEO_MARKERS):
        out.append(_f("source", f"'{claim}': {src} is an SEO aggregator; cite the primary panel or publisher"))
        return out
    known = _source(src)
    if known:
        market, types = SOURCES[known]
        if et and et not in types:
            out.append(_f("boundary", f"'{claim}': {known} is {'/'.join(types)}, not {et}"))
        if row.get("market") and row["market"] != market:
            out.append(_f("geography", f"'{claim}': {known} measures {market}, not {row['market']}"))
        if known == "Goodreads" and "star" in _norm(row.get("claim")) and "genre" in _norm(row.get("claim")):
            out.append(_f("quantitative", f"'{claim}': genre-level star ratings are never invented "
                                          "(ratings cluster 3.5-4.1 across all genres)"))
    elif et in ("Point-of-Sale", "Revenue"):
        out.append(_f("source", f"'{claim}': a {et} figure needs a primary panel, not {src or 'no source'}"))
    return out


def band(grade: str) -> int:
    return GRADES[grade]


def combine(rows: list) -> list:
    """Figures added or compared together must share one market, one window and one evidence type; a parent genre is
    never added to its own subgenre. Returns findings; empty means the combination is sound."""
    out = []
    for key, what in (("window_label", "windows"), ("market", "markets"), ("evidence_type", "measurements")):
        vals = {r.get(key) for r in rows}
        if len(vals) > 1:
            out.append(_f("quantitative", f"mixes {what}: {', '.join(sorted(map(str, vals)))}"))
    genres = {r.get("genre") for r in rows}
    for r in rows:
        if r.get("parent_genre") in genres:
            out.append(_f("quantitative", f"adds {r.get('genre')} to its parent {r['parent_genre']} (double count)"))
    if any(r.get("market") in CORROBORATING for r in rows) and any(r.get("market") == "US" for r in rows):
        out.append(_f("geography", "UK figures corroborate; they are never merged into US unit tables"))
    return out


def league_table(rows: list) -> list:
    """Ranks compare only inside one peer group."""
    groups = {r.get("peer_group") for r in rows}
    return [] if len(groups) == 1 else [_f("quantitative", f"ranks span peer groups {sorted(map(str, groups))}")]


# ---- the dossier ----------------------------------------------------------------------------------------------------

def _missing(obj: dict, keys, where: str) -> list:
    return [_f("shape", f"{where}: '{k}' is missing") for k in keys if k not in obj]


def check_dossier(d: dict) -> list:
    out = _missing(d, DOSSIER, "dossier")
    out += [_f("boundary", f"'{k}' is a positioning decision; hand implications to the selectors and the Author")
            for k in FORBIDDEN_KEYS if k in d]
    if d.get("research_date") and not _date(d["research_date"]):
        out.append(_f("shape", "research_date must be ISO (YYYY-MM-DD)"))
    out += [_f("geography", f"unknown target market {m!r}") for m in d.get("target_markets", []) if m not in MARKETS]
    ov = d.get("market_overview") or {}
    out += _missing(ov, OVERVIEW, "market_overview")
    if ov.get("audience") and ov["audience"] not in AUDIENCES:
        out.append(_f("shape", f"unknown audience {ov['audience']!r}"))
    if ov.get("format") and ov["format"] not in FORMATS:
        out.append(_f("shape", f"unknown format {ov['format']!r}"))
    for c in d.get("comparable_titles", []):
        out += _missing(c, COMP, f"comp '{c.get('title', '?')}'")
        if not _blank(c.get("title")) and (_blank(c.get("relevance")) or _blank(c.get("meaningful_differences"))):
            out.append(_f("comps", f"'{c['title']}': say why it is a defensible comp and how the book differs"))
    for p in d.get("publisher_landscape", []):
        out += _missing(p, PUBLISHER, f"publisher '{p.get('publisher', '?')}'")
        if p.get("submission_policy") and not _date(p.get("verification_date")):
            out.append(_f("provenance", f"'{p.get('publisher')}': a submission policy needs its verification date"))
    out += _missing(d.get("reader_intelligence") or {}, READER, "reader_intelligence")
    tr = d.get("trend_analysis") or {}
    out += _missing(tr, TRENDS, "trend_analysis")
    for h in tr.get("opportunity_hypotheses", []):
        if not any(str(h).upper().startswith(t) for t in INFERENCE_TAGS):
            out.append(_f("fact_vs_inference", f"hypothesis not tagged INFERENCE / HYPOTHESIS: {str(h)[:50]}"))
    ledger = d.get("evidence_ledger") or []
    for row in ledger:
        out += check_evidence(row)
    out += neutrality(d)
    return out


def neutrality(d: dict) -> list:
    """A cooling or saturation signal in the evidence must reach the trend analysis, whatever the preferred position."""
    tr = d.get("trend_analysis") or {}
    shown = _norm(" ".join(map(str, tr.get("declining_signals", []) + tr.get("saturation_risks", []))))
    return [_f("neutrality", f"negative evidence left out of the trend analysis: {r.get('claim')}")
            for r in d.get("evidence_ledger") or []
            if r.get("direction") in ("declining", "saturated") and _norm(r.get("claim")) not in shown]


def gap(market: str, value) -> list:
    """A market with no verified free genre totals is a labelled gap: never a zero, never an estimate."""
    if market in GAP_MARKETS and value != GAP:
        return [_f("negative_findings", f"{market}: report '{GAP}', not {value!r}")]
    return []


# ---- the refresh cadence --------------------------------------------------------------------------------------------

def next_refresh(day: dt.date) -> dt.date:
    for y in (day.year, day.year + 1):
        for m in REFRESH_MONTHS:
            d = dt.date(y, m, 1)
            if d > day:
                return d
    raise AssertionError("unreachable")


def is_stale(research_date, today) -> bool:
    """A dossier is stale once a January or July re-anchor has passed since it was researched."""
    r, t = _date(research_date), _date(today) if not isinstance(today, dt.date) else today
    return next_refresh(r) <= t

"""The Positioning Bible's mechanical parts (D111, the restructured Positioning Bible page, 2026-12-12).

The Positioning Bible is the versioned, authoritative commercial record that Positioning (NEW-51) emits. It completes
the three canonical bibles: the Story Bible (19) governs narrative canon, the Media Bible (NEW-49) audiovisual
identity, and this one market category, audience, comps, USP, imprint fit and promotional boundaries. Everything
after it in Sales reads it as hard constraints, and only once the Author has approved it.

Code holds what can be checked without a model:
- the nested canonical schema and its eleven required contents;
- the lifecycle DRAFT > PENDING_AUTHOR_REVIEW > APPROVED, with SUPERSEDED for the prior approved version; a model
  never approves, and approval needs no open conflict;
- versioning: every change makes a new draft, logs decision_history and lists the downstream assets it invalidates;
- publisher targets bucketed into verified, possible and excluded fits;
- research outranks assumptions: every comp and fit links to a source-ledger entry, never an SEO aggregator;
- boundaries as hard negative constraints on any copy a consumer writes;
- compiling a draft from the Moderator's flat bible (eos_app.positioning).
A finding is {"check", "description"}.
"""
from __future__ import annotations

import datetime as dt

from eos_app.market_research import SEO_MARKERS
from eos_app.plot_scene_brief import GateRefused, _blank, _f, _norm

LABELS = ("versioned bible, boundaries and review cascade",)
STEP = "NEW-51"

STATUSES = ("DRAFT", "PENDING_AUTHOR_REVIEW", "APPROVED", "SUPERSEDED")
NEXT = {"DRAFT": "PENDING_AUTHOR_REVIEW", "PENDING_AUTHOR_REVIEW": "APPROVED"}

REQUIRED = {   # the eleven required contents and where each lives in the record
    "Core Positioning & USP": ("positioning", "core_statement"),
    "Audience": ("manuscript_identity", "target_audience"),
    "Category & Taxonomy": ("positioning", "market_category"),
    "Reader Promise": ("positioning", "reader_promise"),
    "Comparable Titles": ("comparable_titles",),
    "Differentiation": ("differentiation", "primary_distinction"),
    "Publisher Landscape": ("publisher_targets",),
    "Title Positioning": ("title_positioning", "current_title"),
    "Positioning Boundaries": ("boundaries",),
    "Evidence Ledger": ("evidence", "source_ledger"),
    "Decision History": ("decision_history",),
}
SECTIONS = ("project_id", "version", "status", "manuscript_identity", "positioning", "differentiation",
            "comparable_titles", "publisher_targets", "title_positioning", "boundaries", "evidence", "conflicts",
            "unresolved_questions", "author_decisions_required", "decision_history", "approval")
COMP_TIERS = ("primary", "secondary", "contrast", "aspirational", "rejected")
FIT_BUCKETS = {"verified_fits": ("STRONG FIT", "GOOD FIT"), "possible_fits": ("POSSIBLE FIT",),
               "excluded_fits": ("WEAK FIT", "POOR FIT", "UNKNOWN")}
SAFEGUARDS = ("The Manuscript Outranks Market Convenience", "Research Outranks Assumptions",
              "Authorial Intent Is Preserved, Not Silently Overridden", "Approval Is Explicit",
              "Changes Are Versioned with Mandatory Cascade Reviews")

# A changed field flags these assets for review (the page's cascade table), and the step that owns each asset.
CASCADE = {
    "manuscript_identity.target_audience": ("Story Pitch", "Blurb", "Query Letter", "Publisher Targeting",
                                            "Cover Contract", "Thumbnail Contract"),
    "manuscript_identity.genre": ("Story Pitch", "Blurb", "Query Letter", "Publisher Targeting", "Cover Contract",
                                  "Thumbnail Contract"),
    "comparable_titles": ("Query Letter", "Book Proposal", "Story Pitch", "Marketing Director",
                          "Ad/Keyword Targeting"),
    "positioning.core_statement": ("Blurb", "Trailer Contract", "Story Pitch", "Sales Copy"),
    "positioning.reader_promise": ("Blurb", "Trailer Contract", "Story Pitch", "Sales Copy"),
    "title_positioning.current_title": ("Book Cover", "Thumbnail Concept", "Trailer Title Card", "Book Manifest"),
    "boundaries.prohibited_positioning": ("Blurb", "Story Pitch", "Query Letter", "Marketing Copy"),
}
ASSET_STEPS = {"Story Pitch": "5", "Blurb": "40", "Query Letter": "NEW-09", "Book Proposal": "NEW-09",
               "Publisher Targeting": "NEW-09", "Cover Contract": "NEW-49", "Book Cover": "NEW-08",
               "Thumbnail Contract": "NEW-49", "Thumbnail Concept": "NEW-23", "Trailer Contract": "NEW-49",
               "Trailer Title Card": "42", "Marketing Director": "NEW-10", "Ad/Keyword Targeting": "NEW-10",
               "Sales Copy": "43", "Marketing Copy": "43", "Book Manifest": "NEW-48"}
PURGE = "boundaries.prohibited_positioning"   # a full audit pass, not a review


def _get(d: dict, path) -> object:
    for k in (path.split(".") if isinstance(path, str) else path):
        if not isinstance(d, dict) or k not in d:
            return None
        d = d[k]
    return d


# ---- versions and the lifecycle -------------------------------------------------------------------------------------

def parse_version(v: str) -> tuple:
    core = str(v).removesuffix("-draft")
    major, minor = (int(x) for x in core.split("."))
    return major, minor


def bump(v: str, major: bool = False) -> str:
    a, b = parse_version(v)
    return f"{a + 1}.0-draft" if major else f"{a}.{b + 1}-draft"


def advance(bible: dict, to: str, approved_by: str | None = None, today: dt.date | None = None) -> dict:
    """One step through the lifecycle. Approval is explicit: it needs the Author and no open conflict."""
    cur = bible.get("status")
    if NEXT.get(cur) != to:
        raise GateRefused(f"{cur} → {to} is not a lifecycle step")
    out = dict(bible, status=to)
    if to == "APPROVED":
        if _blank(approved_by):
            raise GateRefused("a model never approves the Positioning Bible; the Author does")
        open_conflicts = [c for c in bible.get("conflicts", []) if not c.get("resolved_by")]
        if open_conflicts:
            raise GateRefused(f"{len(open_conflicts)} conflict(s) wait for the Author")
        version = str(bible["version"]).removesuffix("-draft")
        out.update(version=version, approval={"author_approved": True, "approved_version": version,
                                              "approval_date": (today or dt.date.today()).isoformat(),
                                              "approved_by": approved_by})
    return out


def diff(old: dict, new: dict) -> list:
    """The watched fields that differ between two versions."""
    return [p for p in CASCADE if _get(old, p) != _get(new, p)]


def cascade(fields) -> dict:
    """{asset: step} for every downstream asset the changed fields invalidate, plus whether a purge audit runs."""
    assets = {a for f in fields for a in CASCADE.get(f, ())}
    return {"review": {a: ASSET_STEPS[a] for a in sorted(assets)}, "purge_audit": PURGE in fields}


def new_version(approved: dict, changes: dict, rationale: str, authorized_by: str,
                major: bool = False, today: dt.date | None = None) -> dict:
    """Apply only Author-authorized revisions to an approved bible: a new draft, logged, with its cascade."""
    if approved.get("status") != "APPROVED":
        raise GateRefused("only an approved bible is revised into a new version")
    if _blank(authorized_by):
        raise GateRefused("only Author-authorized revisions are applied")
    if _blank(rationale):
        raise GateRefused("every version change logs its rationale")
    draft = _deep_copy(approved)
    for path, value in changes.items():
        _set(draft, path, value)
    fields = diff(approved, draft)
    effect = cascade(fields)
    draft.update(version=bump(approved["version"], major), status="DRAFT",
                 approval={"author_approved": False, "approved_version": approved["approval"]["approved_version"],
                           "approval_date": ""})
    draft["decision_history"] = list(approved.get("decision_history", [])) + [{
        "version": draft["version"], "date": (today or dt.date.today()).isoformat(),
        "action": "Revised " + ", ".join(fields) if fields else "Revised", "rationale": rationale,
        "authorized_by": authorized_by, "triggered_downstream_reviews": sorted(effect["review"])}]
    return draft


def approve_version(draft: dict, prior: dict, approved_by: str, today: dt.date | None = None) -> tuple:
    """Re-approval of a new version supersedes the prior one (archived, never deleted)."""
    pending = advance(draft, "PENDING_AUTHOR_REVIEW") if draft.get("status") == "DRAFT" else draft
    new = advance(pending, "APPROVED", approved_by, today)
    return new, dict(prior, status="SUPERSEDED", superseded_by=new["version"])


def _deep_copy(d):
    if isinstance(d, dict):
        return {k: _deep_copy(v) for k, v in d.items()}
    if isinstance(d, list):
        return [_deep_copy(v) for v in d]
    return d


def _set(d: dict, path: str, value) -> None:
    keys = path.split(".")
    for k in keys[:-1]:
        d = d.setdefault(k, {})
    d[keys[-1]] = value


# ---- the record -----------------------------------------------------------------------------------------------------

def bucket_publishers(fits: list) -> dict:
    """verified (STRONG / GOOD with catalog evidence), possible, excluded (weak, poor, unknown or reputation-only)."""
    out = {k: [] for k in FIT_BUCKETS}
    for p in fits:
        status = p.get("fit_status")
        if status in FIT_BUCKETS["verified_fits"] and not p.get("strongest_evidence"):
            out["excluded_fits"].append(dict(p, excluded_because="reputation only"))
        else:
            key = next((k for k, v in FIT_BUCKETS.items() if status in v), "excluded_fits")
            out[key].append(p)
    return out


def check_bible(b: dict) -> list:
    out = [_f("schema", f"section '{s}' is missing") for s in SECTIONS if s not in b]
    out += [_f("required", f"'{name}' is not established") for name, path in REQUIRED.items()
            if _blank(_get(b, path))]
    if b.get("status") not in STATUSES:
        out.append(_f("lifecycle", f"unknown status {b.get('status')!r}"))
    approval = b.get("approval") or {}
    if (b.get("status") == "APPROVED") != (approval.get("author_approved") is True):
        out.append(_f("lifecycle", "status APPROVED and author_approved must agree"))
    if b.get("status") == "APPROVED" and approval.get("approved_version") != b.get("version"):
        out.append(_f("lifecycle", "the approved version is not this version"))
    ledger = {e.get("id"): e for e in _get(b, "evidence.source_ledger") or []}
    for e in ledger.values():
        if any(m in _norm(e.get("source")) for m in SEO_MARKERS):
            out.append(_f("evidence", f"{e.get('source')} is an SEO aggregator, not proof"))
    for tier in COMP_TIERS[:3]:
        for c in _get(b, ("comparable_titles", tier)) or []:
            if c.get("evidence_ref") not in ledger:
                out.append(_f("evidence", f"{tier} comp '{c.get('title')}' does not link to the source ledger"))
    for bucket in ("verified_fits", "possible_fits"):
        for p in _get(b, ("publisher_targets", bucket)) or []:
            if p.get("evidence_ref") not in ledger:
                out.append(_f("evidence", f"{bucket} '{p.get('imprint') or p.get('publisher')}' does not link to "
                                          "the source ledger"))
            if p.get("fit_status") not in FIT_BUCKETS[bucket]:
                out.append(_f("publisher", f"{bucket} holds a {p.get('fit_status')}"))
    return out


# ---- reading it downstream ------------------------------------------------------------------------------------------

def read_for(consumer: str, b: dict) -> dict:
    """What a downstream step reads: refused until approved; boundaries travel as hard negative constraints."""
    if b.get("status") != "APPROVED":
        raise GateRefused(f"{consumer} reads only an APPROVED Positioning Bible (this one is {b.get('status')})")
    boundaries = b.get("boundaries") or {}
    negatives = list(boundaries.get("prohibited_positioning", [])) + list(boundaries.get("misleading_comparisons", [])) \
        + list(boundaries.get("unsupported_claims", [])) \
        + [c.get("title") for c in _get(b, ("comparable_titles", "rejected")) or []]
    return {"version": b["version"], "positioning": b.get("positioning"), "audience":
            _get(b, "manuscript_identity.target_audience"), "comps": {t: _get(b, ("comparable_titles", t))
                                                                       for t in COMP_TIERS[:2]},
            "must_not": [n for n in negatives if not _blank(n)]}


def enforce_boundaries(copy: str, b: dict) -> list:
    """Any rejected comp, misleading comparison, unsupported claim or prohibited label that leaks into copy."""
    text = f" {_norm(copy)} "
    boundaries = b.get("boundaries") or {}
    out = []
    for kind in ("prohibited_positioning", "misleading_comparisons", "unsupported_claims"):
        out += [_f("boundary", f"{kind.replace('_', ' ')}: '{x}'") for x in boundaries.get(kind, [])
                if f" {_norm(x)} " in text]
    out += [_f("boundary", f"rejected comp: '{c.get('title')}'") for c in _get(b, ("comparable_titles", "rejected")) or []
            if f" {_norm(c.get('title'))} " in text]
    return out


# ---- compiling a draft from the Moderator ---------------------------------------------------------------------------

def compile_draft(flat: dict, project_id: str, identity: dict, ledger: list, today: dt.date | None = None) -> dict:
    """The Moderator's flat bible (eos_app.positioning) as the canonical nested DRAFT, never approved."""
    fits = bucket_publishers(flat.get("publisher_targets", []))
    evidence = {"source_ledger": list(ledger), "verified_facts": [], "inferences": [], "uncertainties": []}
    for e in flat.get("evidence", []):
        key = "verified_facts" if str(e.get("fact_or_inference", "")).upper() == "FACT" else "inferences"
        evidence[key].append(e)
    return {
        "project_id": project_id, "version": "1.0-draft", "status": "DRAFT", "manuscript_identity": dict(identity),
        "positioning": {"core_statement": flat.get("positioning_statement", ""),
                        "positioning_equation": flat.get("positioning_equation", ""),
                        "usp_map": list(flat.get("differentiators", [])),
                        "positioning_distance": flat.get("positioning_distance", 0),
                        "market_category": flat.get("primary_category", ""),
                        "literary_position": flat.get("literary_position", ""),
                        "commercial_position": flat.get("commercial_position", ""),
                        "reader_promise": flat.get("core_reader_promise", "")},
        "differentiation": {"primary_distinction": (flat.get("differentiators") or [""])[0],
                            "secondary_distinctions": list(flat.get("differentiators", [])[1:]),
                            "meaningful_comp_differences": [c.get("meaningful_differences") for c in
                                                            flat.get("primary_comps", [])]},
        "comparable_titles": {t: list(flat.get(f"{t}_comps", [])) for t in COMP_TIERS},
        "publisher_targets": fits,
        "title_positioning": {"current_title": identity.get("title", ""), "category_signals": [],
                              "mismatch_risks": list((flat.get("title_positioning") or {}).get("mismatch_risks", []))},
        "boundaries": {"unsupported_claims": [], "misleading_comparisons": [],
                       "prohibited_positioning": []},
        "evidence": evidence, "conflicts": list(flat.get("positioning_conflicts", [])),
        "unresolved_questions": [], "author_decisions_required": [],
        "decision_history": [{"version": "1.0-draft", "date": (today or dt.date.today()).isoformat(),
                              "action": "Compiled draft", "rationale": "from the Positioning Moderator",
                              "triggered_downstream_reviews": []}],
        "approval": {"author_approved": False, "approved_version": "", "approval_date": ""},
    }

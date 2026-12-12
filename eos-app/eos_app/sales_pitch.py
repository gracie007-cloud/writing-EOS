"""The Book Sales Pitch Generator's mechanical parts (D112, the restructured Book Sales Pitch Generator page, 2026-12-12).

Sales Pitch (NEW-09) turns the Author-approved Positioning Bible and the synopsis into a decision-maker pitch: why
this book merits representation, acquisition, stocking or licensing. It is distinct from the Story Pitch (5), the
reader blurb (40) and the full synopsis (11), and each invocation targets exactly one of five modes.

Code holds what can be checked without a model:
- the five modes and what each must carry (the elevator pitch is one or two sentences);
- the seven inputs, and the refusal to run on anything but an APPROVED Positioning Bible;
- the five anti-fabrication locks: a sales, award, readership, publishing-interest or adaptation claim is allowed only
  when it traces to the bible's evidence ledger or an Author-approved claim; fabricated_claims_count must be 0;
- the bible's boundaries as hard negatives (eos_app.positioning_bible.enforce_boundaries);
- the "hundred other novels" specificity gate against generic hype, and the synopsis boundary (no Act III spoilers);
- the exact word count from the book manifest, comps only from the primary, secondary and contrast tiers;
- staleness when the bible's version moves on, the claim audit for evidence-bearing modes, and Author approval.
A finding is {"check", "description"}.
"""
from __future__ import annotations

import re

from eos_app import positioning_bible
from eos_app.plot_scene_brief import GateRefused, _blank, _f, _norm

LABELS = ("five pitch modes and the pitch packet", "zero-fabrication locks and the specificity gate")
STEP = "NEW-09"
UPSTREAM = ("11", "36.5", "NEW-13.2", "NEW-51", "4.1", "NEW-48")
READ_WHEN_SUPPLIED = ("NEW-10", "NEW-49")   # Author-approved claims and the Media Bible; not wired

MODES = {
    "ELEVATOR": ("hook", "protagonist", "conflict", "stakes"),
    "AGENT_EDITOR": ("hook", "category", "word_count", "distinctive_qualities", "comps"),
    "PUBLISHER_ACQUISITION": ("editorial_proposition", "readership", "usp", "commercial_rationale"),
    "BOOKSELLER_LIBRARY": ("reader_appeal", "shelf_placement", "hand_sell_reason"),
    "RIGHTS_ADAPTATION": ("adaptation_potential", "dramatic_engine", "universality"),
}
ELEVATOR_MAX_SENTENCES = 2
AUDITED_MODES = ("PUBLISHER_ACQUISITION", "BOOKSELLER_LIBRARY", "RIGHTS_ADAPTATION")   # Gemini 4 Carbon pass
GRADES = ("A", "B", "C", "D", "Author-Verified")
COMP_TIERS = ("primary", "secondary", "contrast")       # rejected is barred, aspirational is not a pitch comp
COMP_MAX_AGE = 5                                        # verified comps from the last two to five years

INPUTS = ("Approved Positioning Bible", "Target Audience", "Genre & Category", "Manuscript Synopsis",
          "Distinctive Narrative Elements", "Comparable Titles", "Author-Approved Claims")

LOCKS = {   # what a pitch may never claim unless the claim is traced to evidence
    "Sales History": (r"copies sold", r"\bsold \d", r"print run", r"sell-through", r"best ?sell", r"#\s?1\b",
                      r"\branked\b"),
    "Awards": (r"\baward", r"\bprize", r"\bfinalist", r"starred review", r"\bshortlist", r"\blonglist"),
    "Readership Figures": (r"\bfollowers\b", r"\bsubscribers\b", r"newsletter of", r"market share", r"\d+k readers"),
    "Publishing Interest": (r"multiple offers", r"\bauction", r"competing offers", r"\bbidding", r"endorsed by",
                            r"pre-empt"),
    "Adaptation Commitments": (r"\boptioned\b", r"option deal", r"studio interest", r"box[- ]office",
                               r"streaming deal", r"in development at"),
}
HYPE = ("gripping", "unforgettable", "page-turner", "page turner", "tale of love and betrayal", "like no other",
        "must-read", "must read", "rollercoaster", "roller coaster", "breathtaking", "masterpiece", "edge of your seat",
        "unputdownable", "heart-pounding", "a story for the ages")
RETAIL_WORDS = ("sales", "sold", "units", "bestseller")

PACKET = ("project_id", "positioning_bible_version", "pitch_mode", "target_decision_maker", "manuscript_metadata",
          "pitch_deliverables", "evidence_and_boundary_audit", "anti_hype_self_check", "author_approved")
DELIVERABLES = ("elevator_hook", "primary_pitch_copy", "comp_positioning_line", "call_to_action")
STALE = "STALE — REQUIRES REVIEW"


def sentences(text: str) -> int:
    return len([s for s in re.split(r"(?<=[.!?])\s+", str(text).strip()) if s.strip()])


def _copy(packet: dict) -> str:
    d = packet.get("pitch_deliverables") or {}
    return " ".join(str(d.get(k, "")) for k in DELIVERABLES)


# ---- the inputs -----------------------------------------------------------------------------------------------------

def require_inputs(bible: dict, manifest: dict, synopsis: str) -> dict:
    """Refused until the bible is APPROVED; returns what the bible hands a consumer, with its hard negatives."""
    view = positioning_bible.read_for("Book Sales Pitch", bible)
    if _blank(synopsis):
        raise GateRefused("the pitch needs the manuscript synopsis (11)")
    if not isinstance(manifest.get("word_count"), int) or manifest["word_count"] <= 0:
        raise GateRefused("the exact word count comes from the book manifest (NEW-48)")
    return view


def build_packet(mode: str, bible: dict, manifest: dict, project_id: str, decision_maker: str = "") -> dict:
    """An empty packet for one mode, its metadata filled from the bible and the manifest, never approved."""
    if mode not in MODES:
        raise GateRefused(f"unknown pitch mode {mode!r}; one of {', '.join(MODES)}")
    ident = bible.get("manuscript_identity") or {}
    return {"project_id": project_id, "positioning_bible_version": bible.get("version"), "pitch_mode": mode,
            "target_decision_maker": decision_maker,
            "manuscript_metadata": {"title": ident.get("title", ""), "pen_name": ident.get("pen_name", ""),
                                    "genre_and_category": (bible.get("positioning") or {}).get("market_category", ""),
                                    "word_count": manifest.get("word_count", 0)},
            "pitch_deliverables": {k: "" for k in DELIVERABLES},
            "evidence_and_boundary_audit": {"verified_claims_used": [], "boundaries_honored": False,
                                            "fabricated_claims_count": None},
            "anti_hype_self_check": {"distinct_from_synopsis": False, "specificity_test_passed": False,
                                     "tone_match_requested": False},
            "components": {k: "" for k in MODES[mode]}, "comps_used": [], "author_approved": False}


# ---- the checks -----------------------------------------------------------------------------------------------------

def fabrication(copy: str, verified: list, bible: dict, author_claims: list = ()) -> list:
    """Every locked claim in the copy must sit inside a verified claim that traces to evidence."""
    ledger = {e.get("id") for e in (bible.get("evidence") or {}).get("source_ledger", [])}
    approved = {c.get("id") for c in author_claims}
    traced = [c for c in verified if c.get("source_ref") in ledger | approved]
    out = [_f("fabrication", f"claim '{c.get('claim')}' cites {c.get('source_ref')!r}, which is not in the evidence "
                             "ledger or the Author-approved claims") for c in verified if c not in traced]
    out += [_f("fabrication", f"claim '{c.get('claim')}' has no confidence grade") for c in traced
            if c.get("confidence_grade") not in GRADES]
    covered = " ".join(_norm(c.get("claim")) for c in traced)
    text = _norm(copy)
    seen = set()
    for lock, patterns in LOCKS.items():
        for p in patterns:
            for m in re.finditer(p, text):
                if not re.search(p, covered) and (lock, m.group(0)) not in seen:
                    seen.add((lock, m.group(0)))
                    out.append(_f("fabrication", f"{lock}: '{m.group(0)}' is not traced to verified evidence"))
    return out


def specificity(copy: str) -> list:
    text = _norm(copy)
    return [_f("specificity", f"generic hype '{h}' could describe a hundred other novels") for h in HYPE if h in text]


def spoilers(copy: str, act_three: list) -> list:
    text = _norm(copy)
    return [_f("synopsis", f"reveals '{s}', which belongs in the synopsis") for s in act_three if _norm(s) in text]


def check_comps(comps: list, bible: dict, year: int) -> list:
    tiers = bible.get("comparable_titles") or {}
    allowed = {_norm(c.get("title")): c for t in COMP_TIERS for c in tiers.get(t, [])}
    out = []
    for title in comps:
        c = allowed.get(_norm(title))
        if c is None:
            out.append(_f("comps", f"'{title}' is not a primary, secondary or contrast comp in the bible"))
        elif isinstance(c.get("year"), int) and year - c["year"] > COMP_MAX_AGE:
            out.append(_f("comps", f"'{title}' ({c['year']}) is older than {COMP_MAX_AGE} years"))
    return out


def check_mode(packet: dict, manifest: dict) -> list:
    mode, comp = packet.get("pitch_mode"), packet.get("components") or {}
    out = [_f("mode", f"{mode} needs its {k.replace('_', ' ')}") for k in MODES.get(mode, ()) if _blank(comp.get(k))]
    d = packet.get("pitch_deliverables") or {}
    if mode == "ELEVATOR" and sentences(d.get("elevator_hook", "")) > ELEVATOR_MAX_SENTENCES:
        out.append(_f("mode", f"the elevator pitch runs past {ELEVATOR_MAX_SENTENCES} sentences"))
    if (packet.get("manuscript_metadata") or {}).get("word_count") != manifest.get("word_count"):
        out.append(_f("mode", "the word count does not match the book manifest"))
    if mode == "AGENT_EDITOR" and str(manifest.get("word_count", "")) not in re.sub(r"[,\s]", "", str(
            comp.get("word_count", ""))):
        out.append(_f("mode", "the agent/editor pitch must state the exact word count"))
    for c in (packet.get("evidence_and_boundary_audit") or {}).get("verified_claims_used", []):
        if mode == "BOOKSELLER_LIBRARY" and c.get("evidence_type") == "Library Proxy" and any(
                w in _norm(c.get("claim")) for w in RETAIL_WORDS):
            out.append(_f("mode", f"a library demand proxy is labelled as retail sales: '{c.get('claim')}'"))
    return out


def audit(packet: dict, bible: dict, manifest: dict, year: int, act_three: list = (),
          author_claims: list = ()) -> dict:
    """Run every gate, write the audit and self-check into the packet, and return the findings."""
    copy = _copy(packet)
    ev = packet["evidence_and_boundary_audit"]
    fab = fabrication(copy, ev.get("verified_claims_used", []), bible, author_claims)
    bounds = positioning_bible.enforce_boundaries(copy, bible)
    hype, spoil = specificity(copy), spoilers(copy, list(act_three))
    findings = fab + bounds + hype + spoil + check_comps(packet.get("comps_used", []), bible, year) \
        + check_mode(packet, manifest)
    if packet.get("positioning_bible_version") != bible.get("version"):
        findings.append(_f("version", STALE))
    ev.update(fabricated_claims_count=len(fab), boundaries_honored=not bounds)
    packet["anti_hype_self_check"].update(specificity_test_passed=not hype, distinct_from_synopsis=not spoil)
    return {"findings": findings, "claim_audit": packet.get("pitch_mode") in AUDITED_MODES,
            "tone_match": packet["anti_hype_self_check"].get("tone_match_requested") is True}


# ---- after the pitch ------------------------------------------------------------------------------------------------

def is_stale(packet: dict, bible: dict) -> bool:
    return packet.get("positioning_bible_version") != bible.get("version")


def flag_stale(packets: list, bible: dict) -> list:
    """Every pitch written against an earlier bible version is flagged before external use."""
    return [dict(p, status=STALE, author_approved=False) if is_stale(p, bible) else p for p in packets]


def approve(packet: dict, findings: list, approved_by: str | None) -> dict:
    if _blank(approved_by):
        raise GateRefused("the Author signs off each pitch before external use")
    ev = packet.get("evidence_and_boundary_audit") or {}
    if ev.get("fabricated_claims_count") != 0 or findings:
        raise GateRefused(f"{len(findings)} finding(s) and fabricated_claims_count "
                          f"{ev.get('fabricated_claims_count')} stand; nothing ships until both are clear")
    return dict(packet, author_approved=True, approved_by=approved_by)

"""The Book Influencer Partnership Query Generator's mechanical parts (D115, the restructured Book Influencer
Partnership Query Generator page, 2026-12-12).

Creator Outreach (NEW-52) is a sub-agent of the Marketing Director (NEW-10). It turns the APPROVED Positioning Bible
and a launch objective into one personalized partnership inquiry for one verified creator. It is a strategic
alignment and value-exchange engine, not a cold-email blaster: it approaches creators as creative partners, not as
distribution channels, and it weighs relevance over follower count.

Code holds what can be checked without a model:
- the six operating modes, the four arrangement types and the six-output influencer_outreach_packet;
- the five inputs, and the refusal to run without an APPROVED Positioning Bible, a verified creator profile and, for
  paid work, an Author-approved offer;
- the Creator-Book Fit Assessment: seven signals, five statuses, a passed policy check, verified content anchors;
- the seven safeguards: verifiable personalization only, specific readership relevance, no implied endorsement, no
  quid pro quo for an ARC, strict arrangement separation, no fabricated metrics or claims, and author voice over PR
  speak; the bible's boundaries also apply as hard negatives;
- a zero-pressure follow-up, 1-3 collaboration formats, the tracking record, and the Author gate: nothing is sent
  until author_approved is true, and a sent packet logs back to the Director's campaign and performance ledgers.
A finding is {"check", "description"}.
"""
from __future__ import annotations

import re

from eos_app import marketing_director, positioning_bible
from eos_app.plot_scene_brief import GateRefused, _blank, _f, _norm

LABELS = ("six outreach modes, four arrangement types and the outreach packet",
          "creator-book fit, the seven safeguards and the approval gate")
STEP = "NEW-52"
UPSTREAM = ("NEW-51", "40", "4.1", "NEW-10")
READ_WHEN_SUPPLIED = ("NEW-50",)   # Market Research's verified creator profile (cross-cutting)

MODES = {
    "BOOKTOK_BOOKSTAGRAM": ("Email", "Instagram DM", "TikTok DM"),
    "BLOGGER_REVIEWER": ("Email", "Submission Form"),
    "PODCAST_YOUTUBE": ("Email", "Submission Form"),
    "NEWSLETTER_COMMUNITY": ("Email", "Submission Form"),
    "PAID_PARTNERSHIP": ("Email",),
    "LONG_TERM_AMBASSADOR": ("Email", "Instagram DM", "TikTok DM"),
}
PAID_MODES = ("PAID_PARTNERSHIP", "LONG_TERM_AMBASSADOR")
ARRANGEMENTS = ("VOLUNTARY_REVIEW_ARC", "VOLUNTARY_EDITORIAL", "PAID_SPONSORSHIP", "AFFILIATE")
VOLUNTARY = ("VOLUNTARY_REVIEW_ARC", "VOLUNTARY_EDITORIAL")
COMMERCIAL = ("PAID_SPONSORSHIP", "AFFILIATE")
INPUTS = ("positioning_bible_and_blurb", "genre_matrix", "launch_stage_and_brand_bible", "verified_creator_profile",
          "approved_offer")
OUTPUTS = ("creator_book_fit", "partnership_rationale", "outreach_message", "proposed_collaboration_formats",
           "follow_up_and_tracking", "governance_and_risks")
FIT_SIGNALS = ("genre", "subgenre", "tone", "reader_expectations", "engagement_quality", "collaboration_policies",
               "readership_interest")
FIT_STATUSES = ("STRONG FIT", "GOOD FIT", "POSSIBLE FIT", "WEAK FIT", "DO NOT CONTACT")
CONTACTABLE = ("STRONG FIT", "GOOD FIT", "POSSIBLE FIT")
TIERS = marketing_director.AUDIENCE_TIERS
TRACKING = ("DRAFT_PENDING_APPROVAL", "SENT", "REPLIED", "ARC_SENT", "COMPLETED", "DECLINED")
NEXT = {"DRAFT_PENDING_APPROVAL": ("SENT",), "SENT": ("REPLIED", "DECLINED"), "REPLIED": ("ARC_SENT", "DECLINED"),
        "ARC_SENT": ("COMPLETED",), "COMPLETED": (), "DECLINED": ()}
FOLLOW_UP_DAYS = 7
FORMATS = (1, 3)
SAFEGUARDS = ("verifiable personalization", "specific readership relevance", "no false endorsement",
              "no quid pro quo", "arrangement separation", "no fabricated metrics", "author voice")

# Patterns are matched against _norm text: lowercased words; apostrophes and hyphens inside a word survive.
FLATTERY = (r"\bi (?:just )?love your (?:content|page|channel|account|work|vibe)\b", r"\bhuge fan of your (?:page|account)\b",
            r"\byour amazing (?:content|page|account)\b", r"\bdear (?:influencer|creator|blogger)\b")
ENDORSEMENT = (r"\byou (?:loved|enjoyed|recommended|endorsed|praised|blurbed) (?:the|my|this|our) (?:book|novel)\b",
               r"\b(?:as|since) you (?:loved|enjoyed)\b", r"\bthank(?:s| you) for (?:reading|your review|endorsing)\b",
               r"\byour (?:endorsement|blurb|review) of (?:the|my|this) (?:book|novel)\b")
QUID_PRO_QUO = (r"\bin (?:exchange|return) for (?:a |an |your )?(?:honest |positive |glowing )?(?:review|post|feature)\b",
                r"\b(?:positive|glowing|five star|5 star) (?:review|rating|coverage)\b",
                r"\bguarantee(?:d)? (?:a |your )?(?:review|post|coverage|feature|reach)\b",
                r"\b(?:must|required to|agree to) (?:post|review|feature)\b", r"\bplease post by\b")
DISCLOSURE = (r"#ad\b", r"\bsponsored\b", r"\bpaid partnership\b", r"\bdisclos", r"\baffiliate\b")
METRIC = r"\b\d[\d,.]*\s*(?:k|m)?\s*(?:followers|subscribers|views|downloads|copies sold|readers|percent engagement)\b"
PR_SPEAK = ("we are thrilled to announce", "exciting opportunity", "synergy", "esteemed platform",
            "leverage your audience", "per my last email", "touching base", "circle back")
PRESSURE = ("just following up again", "haven't heard back", "urgent", "last chance", "asap", "final reminder",
            "time sensitive")


def require_inputs(bible: dict, blurb: str, director: dict, creator: dict, offer: dict, mode: str) -> dict:
    """The five-input context stack; the outreach refuses to run on anything less."""
    read = positioning_bible.read_for(STEP, bible)
    if _blank(blurb):
        raise GateRefused("outreach needs the approved blurb (40) for the book description")
    if _blank(director.get("launch_stage")) or _blank(director.get("author_brand_bible")):
        raise GateRefused("outreach needs the Director's launch stage and the Author Brand Bible (NEW-10)")
    anchors = creator.get("verifiable_content_anchors") or []
    if _blank(creator.get("creator_name_and_handle")) or not anchors:
        raise GateRefused("outreach needs a verified creator profile with recent content anchors (Stage 1)")
    if mode in PAID_MODES and _blank(offer.get("price_approved_by")):
        raise GateRefused("paid and ambassador inquiries need an Author-approved offer and budget")
    return {"must_not": read["must_not"], "positioning_bible_version": read["version"]}


def build_packet(mode: str, arrangement: str, bible: dict, creator: dict, project_id: str, campaign_id: str) -> dict:
    if mode not in MODES:
        raise GateRefused(f"unknown outreach mode {mode!r}; one of {', '.join(MODES)}")
    if arrangement not in ARRANGEMENTS:
        raise GateRefused(f"unknown arrangement {arrangement!r}; one of {', '.join(ARRANGEMENTS)}")
    read = positioning_bible.read_for(STEP, bible)
    return {"project_id": project_id, "positioning_bible_version": read["version"], "campaign_id": campaign_id,
            "outreach_mode": mode, "arrangement_type": arrangement,
            "creator_book_fit": {"creator_name_and_handle": creator.get("creator_name_and_handle", ""),
                                 "platform": creator.get("platform", ""), "audience_tier_match": "",
                                 "fit_status": "", "signals": {}, "policy_check_passed": False,
                                 "verifiable_content_anchors": list(creator.get("verifiable_content_anchors") or [])},
            "partnership_rationale": {"why_their_readership_cares": "", "mutual_value_offered": "",
                                      "why_this_creator_specifically": ""},
            "outreach_message": {"channel": "", "subject_line": "", "body_copy": "", "voice_refined_by_fable": False},
            "proposed_collaboration_formats": [],
            "follow_up_message": {"recommended_wait_days": FOLLOW_UP_DAYS, "body_copy": ""},
            "outreach_tracking_record": {"outreach_id": "", "status": "DRAFT_PENDING_APPROVAL", "contact_date": "",
                                         "deliverable_due_date": "", "compensation_or_arc_sent": "",
                                         "claims_ledger_refs": []},
            "offer": {},
            "governance_and_risks": {"missing_information": [], "risks_flagged": [], "approval_requirements": [],
                                     "author_approved": False}}


# ---- the checks -----------------------------------------------------------------------------------------------------

def check_fit(packet: dict) -> list:
    fit = packet.get("creator_book_fit") or {}
    out = [_f("fit", f"the {s.replace('_', ' ')} signal is not assessed") for s in FIT_SIGNALS
           if _blank((fit.get("signals") or {}).get(s))]
    status = fit.get("fit_status")
    if status not in FIT_STATUSES:
        out.append(_f("fit", f"fit status {status!r} is not one of {', '.join(FIT_STATUSES)}"))
    elif status not in CONTACTABLE:
        out.append(_f("fit", f"{status}: this creator is not contacted"))
    if fit.get("audience_tier_match") not in TIERS:
        out.append(_f("fit", "the creator's audience is not matched to an Audience Map tier"))
    if fit.get("policy_check_passed") is not True:
        out.append(_f("fit", "the creator's stated review and collaboration policy is not verified for this inquiry"))
    out += [_f("personalization", f"anchor '{a.get('reference_title_or_topic')}' is not verified (date and source)")
            for a in fit.get("verifiable_content_anchors") or []
            if _blank(a.get("date_verified")) or _blank(a.get("source_url_or_ref"))]
    return out


def _message(packet: dict) -> str:
    m = packet.get("outreach_message") or {}
    return f"{m.get('subject_line', '')} {m.get('body_copy', '')}"


def check_message(packet: dict) -> list:
    m, mode = packet.get("outreach_message") or {}, packet.get("outreach_mode")
    out = []
    if m.get("channel") not in MODES.get(mode, ()):
        out.append(_f("channel", f"{m.get('channel')!r} is not a channel for {mode}"))
    if m.get("channel") == "Email" and _blank(m.get("subject_line")):
        out.append(_f("channel", "an email needs a subject line"))
    if m.get("channel", "").endswith("DM") and not _blank(m.get("subject_line")):
        out.append(_f("channel", "a DM has no subject line"))
    if _blank(m.get("body_copy")):
        out.append(_f("message", "the outreach message is empty"))
    n = len(packet.get("proposed_collaboration_formats") or [])
    if not FORMATS[0] <= n <= FORMATS[1]:
        out.append(_f("formats", f"{n} collaboration formats; propose {FORMATS[0]}-{FORMATS[1]}"))
    return out


def safeguards(packet: dict, bible: dict, claims: list = ()) -> list:
    """The seven non-negotiable outreach safeguards, plus the bible's hard negatives."""
    text, out = _norm(_message(packet)), []
    fit = packet.get("creator_book_fit") or {}
    anchors = [a.get("reference_title_or_topic", "") for a in fit.get("verifiable_content_anchors") or []]
    out += [_f("personalization", "generic flattery stands in for verified personalization")
            for p in FLATTERY if re.search(p, text)][:1]
    if not any(_norm(a) and _norm(a) in text for a in anchors):
        out.append(_f("personalization", "the message cites none of the creator's verified recent work"))
    why = packet.get("partnership_rationale") or {}
    out += [_f("relevance", f"{k.replace('_', ' ')} is missing") for k in
            ("why_their_readership_cares", "mutual_value_offered", "why_this_creator_specifically") if _blank(why.get(k))]
    out += [_f("endorsement", "the message implies the creator has already read, enjoyed or endorsed the book")
            for p in ENDORSEMENT if re.search(p, text)][:1]
    arrangement = packet.get("arrangement_type")
    if arrangement == "VOLUNTARY_REVIEW_ARC":
        out += [_f("quid pro quo", "a review copy is offered against expected coverage")
                for p in QUID_PRO_QUO if re.search(p, text)][:1]
    out += separation(packet)
    out += [_f("metrics", f"'{m.group(0)}' is a metric the claims ledger does not hold") for m in re.finditer(METRIC, text)]
    tagged = {"claim_tags": (packet.get("outreach_tracking_record") or {}).get("claims_ledger_refs") or [],
              "kdp_description": _message(packet)}
    out += [dict(f, check="claims") if f["check"] == "fabrication" else f
            for f in marketing_director.claims_tagged(tagged, list(claims), bible)]
    out += [_f("voice", f"'{p}' is PR speak, not the author's voice") for p in PR_SPEAK if p in text]
    out += marketing_director.sludge(_message(packet))
    out += positioning_bible.enforce_boundaries(_message(packet), bible)
    return out


def separation(packet: dict) -> list:
    """Paid, affiliate, voluntary review and editorial never blur into one another."""
    mode, arrangement = packet.get("outreach_mode"), packet.get("arrangement_type")
    offer, raw = packet.get("offer") or {}, _message(packet).lower()   # raw: '#ad' survives
    out = []
    if mode == "PAID_PARTNERSHIP" and arrangement not in COMMERCIAL:
        out.append(_f("separation", "a paid partnership cannot be framed as a voluntary request"))
    if arrangement in VOLUNTARY and any(not _blank(offer.get(k)) for k in ("compensation", "deliverables", "usage_rights")):
        out.append(_f("separation", "a voluntary request carries compensation, deliverables or usage rights: "
                                    "paid expectations disguised as an ARC"))
    if arrangement in COMMERCIAL and not any(re.search(p, raw) for p in DISCLOSURE):
        out.append(_f("separation", "a paid or affiliate arrangement must say so and ask for disclosure"))
    if arrangement == "PAID_SPONSORSHIP" and any(_blank(offer.get(k)) for k in ("compensation", "deliverables",
                                                                                 "usage_rights", "timeline")):
        out.append(_f("separation", "a paid sponsorship states compensation, deliverables, usage rights and timeline"))
    return out


def check_follow_up(packet: dict) -> list:
    f = packet.get("follow_up_message") or {}
    out = [] if (f.get("recommended_wait_days") or 0) >= FOLLOW_UP_DAYS else [
        _f("follow-up", f"wait at least {FOLLOW_UP_DAYS} days before following up")]
    if _blank(f.get("body_copy")):
        out.append(_f("follow-up", "the follow-up message is empty"))
    text = _norm(f.get("body_copy", ""))
    out += [_f("follow-up", f"'{p}' puts pressure on the creator") for p in PRESSURE if p in text]
    return out


def audit(packet: dict, bible: dict, claims: list = ()) -> list:
    return check_fit(packet) + check_message(packet) + safeguards(packet, bible, claims) + check_follow_up(packet)


def approve(packet: dict, findings: list, approved_by: str | None) -> dict:
    """Zero autonomous outreach: the Author signs off the copy, the offer and any compensation."""
    if _blank(approved_by):
        raise GateRefused("no email or DM leaves Writing EOS without the Author's explicit approval")
    if findings:
        raise GateRefused(f"{len(findings)} finding(s) stand; nothing is sent until they are clear")
    if packet.get("outreach_mode") in PAID_MODES and _blank((packet.get("offer") or {}).get("price_approved_by")):
        raise GateRefused("compensation, deliverables and usage rights need the Author's budget sign-off")
    gov = dict(packet.get("governance_and_risks") or {}, author_approved=True, approved_by=approved_by)
    return dict(packet, governance_and_risks=gov)


def advance(packet: dict, status: str, today: str = "") -> dict:
    """Move the tracking record; SENT requires author_approved."""
    rec = packet.get("outreach_tracking_record") or {}
    if status not in NEXT.get(rec.get("status"), ()):
        raise GateRefused(f"outreach cannot move from {rec.get('status')} to {status}")
    if status == "SENT" and (packet.get("governance_and_risks") or {}).get("author_approved") is not True:
        raise GateRefused("author_approved must be true before anything is sent")
    rec = dict(rec, status=status, **({"contact_date": today} if status == "SENT" else {}))
    return dict(packet, outreach_tracking_record=rec)


def ledger_entry(packet: dict) -> dict:
    """What a sent outreach logs back to the Director's campaign and performance ledgers."""
    rec, fit = packet.get("outreach_tracking_record") or {}, packet.get("creator_book_fit") or {}
    if rec.get("status") == "DRAFT_PENDING_APPROVAL":
        raise GateRefused("a draft is not logged; only sent outreach is")
    return {"campaign_id": packet.get("campaign_id"), "outreach_id": rec.get("outreach_id"),
            "creator": fit.get("creator_name_and_handle"), "mode": packet.get("outreach_mode"),
            "arrangement": packet.get("arrangement_type"), "status": rec.get("status"),
            "contact_date": rec.get("contact_date"), "claims_ledger_refs": list(rec.get("claims_ledger_refs") or [])}


"""The Book Marketing, Promotion & Sales Director's mechanical parts (D114, the restructured Book Marketing, Promotion
& Sales Director page, 2026-12-12).

The Marketing Director (NEW-10) is the third post-manuscript director, alongside the Book Constructor (NEW-48) and
the Audio-Video Orchestrator (NEW-49). It turns the finished book, the APPROVED Positioning Bible and the Media Bible
into a measurable commercialization system. Marketing Copy (43) carries out the Director's briefs in the author's
voice. Canon is not marketing, and the flow runs one way: the book sets the promise and marketing communicates it.
Marketing never reshapes the manuscript.

Code holds what can be checked without a model:
- the eleven sub-agents and the five mandatory artifacts: the marketing bible (synced to an APPROVED Positioning
  Bible), the audience map (4 tiers x 11 attributes, evidence grade A-D), the marketing claims ledger (7 provenance
  classes), the campaign ledger with its 10-field offer, and the performance ledger (15 KPIs);
- claims provenance: "fans of X will love this" stays a MARKETING HYPOTHESIS until verified evidence backs it;
- the Author financial locks: no price, discount, offer or ad spend goes out without the Author's approval;
- evidence-driven analytics: every diagnosis names the KPI evidence and the next A/B test, with no "algorithm" talk;
- the Positioning Bible version cascade: a new version sends active campaigns, KDP copy and ad creatives back for
  review, and the Canon lock refuses any recommendation to alter the manuscript;
- for 43, the KDP launch and conversion kit: a 150-300-word description in <b>/<p>/<i> HTML, 7 multi-word keyword
  blocks, 3 BISAC categories, 3 reel hooks and 3 Meta variants framed as hypotheses, and the 3-email sequence. It
  also enforces the sludge ban list and the claims tagging.
A finding is {"check", "description"}.
"""
from __future__ import annotations

import re

from eos_app import positioning_bible, sales_pitch
from eos_app.plot_scene_brief import GateRefused, _blank, _f, _norm
from eos_app.prose_contract import word_count

LABELS = ("eleven sub-agents and the five mandatory artifacts",
          "claims provenance, author financial locks and evidence-driven analytics")
COPY_LABELS = ("KDP conversion kit, keyword blocks and ad hypotheses", "anti-sludge ban list and claims tagging")
STEP, COPY_STEP = "NEW-10", "43"
UPSTREAM = ("40", "NEW-51", "NEW-49", "NEW-48")
READ_WHEN_SUPPLIED = ("NEW-09", "NEW-50")   # the Book Sales Pitch (on demand) and Market Research (cross-cutting)

SUB_AGENTS = ("Book Positioning Interface", "Audience Agent", "Author Brand Agent", "Content Strategy Agent",
              "Social Content & Email Voice Generator", "Campaign Director", "Launch Manager", "Sales Agent",
              "Pricing & Offer Strategy", "Advertising Agent", "Marketing Analytics")
ARTIFACTS = ("marketing_bible", "audience_map", "marketing_claims_ledger", "campaign_ledger", "performance_ledger")
BIBLE_PILLARS = ("author", "book", "audience", "market", "campaigns", "performance")
AUDIENCE_TIERS = ("Primary", "Secondary", "Adjacent", "Experimental")
AUDIENCE_ATTRIBUTES = ("narrative_interests", "genre_interests", "emotional_motivations", "reading_motivations",
                       "adjacent_interests", "discovery_channels", "purchase_triggers", "objections", "language",
                       "format_preference", "evidence_confidence")
EVIDENCE_GRADES = ("A", "B", "C", "D")
CLAIM_CLASSES = ("BOOK FACT", "VERIFIED MARKET FACT", "AUTHOR CLAIM", "INFERENCE", "MARKETING HYPOTHESIS",
                 "CREATIVE POSITIONING", "UNVERIFIED")
EVIDENCED_CLASSES = ("BOOK FACT", "VERIFIED MARKET FACT")
DISTINCTIONS = ("Book Fact", "Marketing Claim", "Sales Claim")
CAMPAIGN_TYPES = ("pre-launch", "launch", "post-launch", "evergreen", "seasonal", "audiobook", "sequel", "series",
                  "award", "author-brand", "backlist", "bundle")
CAMPAIGN_COMPONENTS = ("objective", "target_audience_tier", "positioning_ref", "offer", "message", "creative_concept",
                       "channels", "content_pillars_used", "schedule_milestones", "cta", "measurement_kpis",
                       "optimization_rules")
OFFER_FIELDS = ("product", "audience", "objective", "price", "incentive", "duration", "eligibility", "channel",
                "expected_behavior", "measurement")
OFFER_TYPES = ("ebook", "paperback", "hardcover", "audiobook", "bundle", "series_bundle", "introductory_offer",
               "limited_promotion", "newsletter_incentive", "reader_magnet")
LAUNCH_PRIMITIVES = ("T-90", "T-75", "T-60", "T-45", "T-30", "T-21", "T-14", "T-7", "T-0", "T+7", "T+30")
FUNNEL = ("DISCOVERY", "INTEREST", "CONSIDERATION", "PURCHASE", "READING", "REVIEW / RECOMMENDATION", "NEXT BOOK")
CONTENT_PILLARS = ("worldbuilding", "character", "themes", "behind-the-book", "author journey", "research",
                   "quotations", "narrative questions", "book excerpts", "visual material", "audiobook material",
                   "trailer material", "reader discussion", "genre education")
AD_LOOP = ("Campaign Hypothesis", "Audience", "Creative Concept", "Message", "Variant", "Test", "Result",
           "Interpretation", "Next Experiment")
AD_CHANNELS = ("Meta", "TikTok", "Amazon Ads")
KPIS = ("impressions", "views", "ctr", "cpc", "conversion_rate", "preorders", "sales", "revenue", "read_through",
        "newsletter_growth", "email_open_click_rates", "social_engagement", "video_completion", "review_volume",
        "landing_page_behavior")
MODES = ("BUILD_CAMPAIGN_PLAN", "ANALYZE_PERFORMANCE")
REVIEW_ON_BIBLE_CHANGE = ("active campaigns", "KDP copy", "ad creatives")

# Patterns are matched against _norm text: lowercased words; apostrophes and hyphens inside a word survive.
STEREOTYPES = (r"\b(?:women|men|readers|people) (?:aged )?\d{2} \d{2}\b", r"\bwho love (?:compelling|great|good) "
               r"(?:stories|books|reads)\b", r"\beveryone who loves\b")
FAN_CLAIM = r"\bfans of [\w ]+? (?:will )?love\b"
ALGORITHM_TALK = (r"\bthe algorithm\b", r"\balgorithm (?:doesn't|does not|hates|dislikes|likes|shift|change)")
CANON_EDITS = (r"\b(?:rewrite|change|alter|cut|soften|retitle) (?:the )?(?:ending|manuscript|chapter|book|"
               r"protagonist|story|plot)\b", r"\bto (?:chase|match|suit) (?:the )?(?:ads|market|trend)")

# Marketing Copy (43): the launch and KDP conversion kit.
KDP_WORDS = (150, 300)
KDP_TAGS = ("b", "p", "i")
KEYWORD_BLOCKS, BISAC_COUNT, REEL_HOOKS, META_VARIANTS = 7, 3, 3, 3
EMAILS = ("ARC_INVITATION", "LAUNCH_DAY", "SOCIAL_PROOF")
SLUDGE = ("thrilling ride", "web of deceit", "unravel a web of secrets", "rollercoaster ride of emotions",
          "roller coaster ride of emotions", "unforgettable journey", "five reasons you'll absolutely love")


# ---- the Director (NEW-10) ------------------------------------------------------------------------------------------

def new_marketing_bible(project_id: str, bible: dict) -> dict:
    """The six-pillar marketing bible, synced to the APPROVED Positioning Bible it reads."""
    read = positioning_bible.read_for(STEP, bible)
    return {"project_id": project_id, "positioning_bible_version": read["version"],
            "author": {"brand": "", "voice": "", "positioning": "", "values": [], "boundaries": list(read["must_not"])},
            "book": {"genre": "", "premise": "", "themes": [], "characters": [], "world": "", "reader_promise": "",
                     "differentiation": []},
            "audience": {"segments": [], "motivations": [], "objections": [], "discovery": [], "purchase_behavior": []},
            "market": {"categories": [], "comparable_titles": read["comps"], "kdp_keywords_7_blocks": [],
                       "trends": [], "evidence": []},
            "campaigns": {"active": [], "completed": [], "planned": [], "experiments": []},
            "performance": {"metrics": {}, "results": [], "learnings": [], "active_hypotheses": []}}


def check_audience_map(audience_map: dict) -> list:
    tiers = audience_map.get("tiers") or []
    out = [] if any(t.get("tier") == "Primary" for t in tiers) else [_f("audience", "no Primary tier")]
    for t in tiers:
        name = t.get("segment_name") or t.get("tier")
        if t.get("tier") not in AUDIENCE_TIERS:
            out.append(_f("audience", f"tier {t.get('tier')!r} is not one of {', '.join(AUDIENCE_TIERS)}"))
        out += [_f("audience", f"{name}: {a} is empty") for a in AUDIENCE_ATTRIBUTES if _blank(t.get(a))]
        if not _blank(t.get("evidence_confidence")) and t.get("evidence_confidence") not in EVIDENCE_GRADES:
            out.append(_f("audience", f"{name}: evidence grade {t.get('evidence_confidence')!r} is not A-D"))
        text = _norm(" ".join([str(t.get("segment_name", ""))] + [str(x) for x in t.get("language") or []]))
        out += [_f("stereotype", f"{name}: a demographic cliche stands in for a behavioural segment")
                for p in STEREOTYPES if re.search(p, text)]
    return out


def check_claims(ledger: list, bible: dict) -> list:
    """Each outward claim carries its provenance; an evidenced class must point at the bible's evidence ledger."""
    sources = {e.get("id") for e in (bible.get("evidence") or {}).get("source_ledger", [])}
    out = []
    for c in ledger:
        cid, cat = c.get("claim_id"), c.get("claim_category")
        if cat not in CLAIM_CLASSES:
            out.append(_f("provenance", f"{cid}: class {cat!r} is not one of the seven"))
        if c.get("distinction_type") not in DISTINCTIONS:
            out.append(_f("provenance", f"{cid}: say whether it is a book fact, a marketing claim or a sales claim"))
        if cat in EVIDENCED_CLASSES and c.get("evidence_source") not in sources:
            out.append(_f("provenance", f"{cid}: a {cat} must cite the Positioning Bible's evidence ledger"))
        if re.search(FAN_CLAIM, _norm(c.get("claim_text"))) and cat != "MARKETING HYPOTHESIS" \
                and c.get("evidence_source") not in sources:
            out.append(_f("provenance", f"{cid}: 'fans of X will love this' stays a MARKETING HYPOTHESIS until "
                                        "verified comp or ad evidence supports it"))
    return out


def outward(ledger: list) -> list:
    """Only Author-approved claims leave the building."""
    return [c for c in ledger if c.get("author_approved") is True]


def check_campaign(entry: dict) -> list:
    cid = entry.get("campaign_id") or "campaign"
    out = [] if entry.get("campaign_type") in CAMPAIGN_TYPES else [
        _f("campaign", f"{cid}: type {entry.get('campaign_type')!r} is not one of the twelve")]
    out += [_f("campaign", f"{cid}: {k} is missing") for k in CAMPAIGN_COMPONENTS if _blank(entry.get(k))]
    offer = entry.get("offer") or {}
    out += [_f("offer", f"{cid}: offer {k} is missing") for k in OFFER_FIELDS if _blank(offer.get(k))]
    if offer and offer.get("product") not in OFFER_TYPES:
        out.append(_f("offer", f"{cid}: product {offer.get('product')!r} is not one of the ten offer types"))
    unknown = [m for m in entry.get("schedule_milestones") or [] if m not in LAUNCH_PRIMITIVES]
    if unknown:
        out.append(_f("timeline", f"{cid}: milestones {unknown} are not launch primitives"))
    bad_kpis = [k for k in entry.get("measurement_kpis") or [] if k not in KPIS]
    if bad_kpis:
        out.append(_f("measurement", f"{cid}: {bad_kpis} are not among the fifteen KPIs"))
    if offer and not offer.get("price_approved_by"):
        out.append(_f("financial", f"{cid}: the price is a proposal until the Author approves it"))
    return out


def approve_spend(item: dict, approved_by: str | None, kind: str = "price") -> dict:
    """Pricing, discounts and ad budgets: the Author's call, never executed autonomously."""
    if _blank(approved_by):
        raise GateRefused(f"the {kind} requires explicit Author approval; the Director only proposes it")
    return dict(item, **{f"{kind}_approved_by": approved_by})


def check_analysis(ledger: dict) -> list:
    """What changed, the evidence for it, and the next controlled test, with no hand-waving."""
    review = ledger.get("analytics_review") or {}
    out = [_f("analytics", f"{k.replace('_', ' ')} is missing") for k in
           ("what_changed", "supporting_evidence", "next_hypothesis_test") if _blank(review.get(k))]
    text = _norm(" ".join(str(review.get(k, "")) for k in review))
    out += [_f("analytics", "'the algorithm' is speculation, not evidence") for p in ALGORITHM_TALK
            if re.search(p, text)][:1]
    evidence = _norm(review.get("supporting_evidence", "")).replace(" ", "_")
    if not _blank(review.get("supporting_evidence")) and not any(k in evidence for k in KPIS):
        out.append(_f("analytics", "the supporting evidence names none of the fifteen KPIs"))
    unknown = [k for k in (ledger.get("kpis") or {}) if k not in KPIS]
    if unknown:
        out.append(_f("analytics", f"{unknown} are not among the fifteen KPIs"))
    return out


def canon_lock(recommendations: list) -> list:
    """CANON is not MARKETING: never recommend altering the finished manuscript to chase ads."""
    return [_f("canon", f"'{r}' would reshape the manuscript for marketing") for r in recommendations
            if any(re.search(p, _norm(r)) for p in CANON_EDITS)]


def review_cascade(assets: list, bible: dict) -> list:
    """A new Positioning Bible version sends every asset synced to an older one back for review."""
    return [dict(a, status="REVIEW", reason=f"Positioning Bible moved to {bible.get('version')}")
            for a in assets if a.get("positioning_bible_version") != bible.get("version")]


# ---- Marketing Copy (43) --------------------------------------------------------------------------------------------

def _tags(html: str) -> set:
    return {t.lower() for t in re.findall(r"</?\s*([a-zA-Z][a-zA-Z0-9]*)", html or "")}


def check_kit(kit: dict, bible: dict, claims: list, trademarks: list = ()) -> list:
    """The four-part launch and conversion kit, against the page's limits and the bible's hard negatives."""
    positioning_bible.read_for(COPY_STEP, bible)
    out = []
    desc = kit.get("kdp_description") or ""
    words = word_count(re.sub(r"<[^>]+>", " ", desc))
    if not KDP_WORDS[0] <= words <= KDP_WORDS[1]:
        out.append(_f("kdp", f"the KDP description is {words} words; it must be {KDP_WORDS[0]}-{KDP_WORDS[1]}"))
    extra = _tags(desc) - set(KDP_TAGS)
    if extra:
        out.append(_f("kdp", f"tags {sorted(extra)} are not clean KDP HTML (<b>, <p>, <i> only)"))
    blocks = kit.get("keyword_blocks") or []
    if len(blocks) != KEYWORD_BLOCKS or len({_norm(b) for b in blocks}) != len(blocks):
        out.append(_f("keywords", f"{len(blocks)} keyword blocks; it must be {KEYWORD_BLOCKS} distinct ones"))
    out += [_f("keywords", f"'{b}' is a single word; a search-term block is multi-word") for b in blocks
            if len(_norm(b).split()) < 2]
    marks = [m for m in trademarks if any(f" {_norm(m)} " in f" {_norm(b)} " for b in blocks)]
    out += [_f("keywords", f"'{m}' is a trademark and cannot go in a search-term block") for m in marks]
    if len(kit.get("bisac") or []) != BISAC_COUNT:
        out.append(_f("bisac", f"{len(kit.get('bisac') or [])} BISAC categories; it must be {BISAC_COUNT}"))
    hooks, meta = kit.get("reel_hooks") or [], kit.get("meta_variants") or []
    if len(hooks) != REEL_HOOKS:
        out.append(_f("ads", f"{len(hooks)} reel hooks; it must be {REEL_HOOKS}"))
    if len(meta) != META_VARIANTS:
        out.append(_f("ads", f"{len(meta)} Meta variants; it must be {META_VARIANTS}"))
    out += [_f("ads", f"Meta variant {i + 1} needs a headline and primary text") for i, v in enumerate(meta)
            if _blank(v.get("headline")) or _blank(v.get("primary_text"))]
    out += [_f("ads", f"'{a.get('text') or a.get('headline')}' is not framed as a testable ad hypothesis")
            for a in hooks + meta if _blank(a.get("hypothesis"))]
    emails = [e.get("kind") for e in kit.get("emails") or []]
    if tuple(emails) != EMAILS:
        out.append(_f("emails", f"the sequence is {emails}; it must be ARC invitation, launch day, social proof"))
    copy = _copy(kit)
    out += sludge(copy) + positioning_bible.enforce_boundaries(copy, bible)
    out += claims_tagged(kit, claims, bible)
    return out


def _copy(kit: dict) -> str:
    parts = [re.sub(r"<[^>]+>", " ", kit.get("kdp_description") or "")] + list(kit.get("keyword_blocks") or [])
    parts += [a.get("text", "") for a in kit.get("reel_hooks") or []]
    parts += [f"{v.get('headline', '')} {v.get('primary_text', '')}" for v in kit.get("meta_variants") or []]
    parts += [f"{e.get('subject', '')} {e.get('body', '')}" for e in kit.get("emails") or []]
    return " ".join(parts)


def sludge(copy: str) -> list:
    text = f" {_norm(copy)} "
    return [_f("sludge", f"'{s}' is generic AI marketing sludge") for s in SLUDGE if f" {s} " in text]


def claims_tagged(kit: dict, claims: list, bible: dict) -> list:
    """Every commercial claim the kit makes is in the claims ledger and Author-approved; no fabricated sales or awards."""
    ledger = {c.get("claim_id"): c for c in claims}
    out = [_f("claims", f"{t} is not in the marketing claims ledger") for t in kit.get("claim_tags") or []
           if t not in ledger]
    out += [_f("claims", f"{t} is not Author-approved") for t in kit.get("claim_tags") or []
            if t in ledger and ledger[t].get("author_approved") is not True]
    verified = [{"claim": ledger[t].get("claim_text"), "source_ref": ledger[t].get("evidence_source"),
                 "confidence_grade": "A"} for t in kit.get("claim_tags") or []
                if t in ledger and ledger[t].get("claim_category") in EVIDENCED_CLASSES]
    return out + sales_pitch.fabrication(_copy(kit), verified, bible)

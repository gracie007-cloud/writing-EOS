"""The Book Marketing, Promotion & Sales Director's mechanical parts (D114), checked against the page's own rules."""
import datetime as dt

import pytest

from eos_app import marketing_director as md
from eos_app import positioning_bible as pb
from eos_app.workflow import check_order, load_components

TODAY = dt.date(2026, 12, 12)
LEDGER = [{"id": "e1", "source": "Imprint One 2025 catalog"}, {"id": "e2", "source": "Circana BookScan"}]


def bible():
    flat = {"positioning_statement": "For adult heist readers ...", "differentiators": ["a moral reversal"],
            "primary_category": "Adult Fantasy", "core_reader_promise": "a con that costs a conscience",
            "primary_comps": [{"title": "The Dalvo Ledger", "year": 2024, "evidence_ref": "e2"}],
            "secondary_comps": [], "contrast_comps": [], "aspirational_comps": [],
            "rejected_comps": [{"title": "Quiet Harbour"}], "publisher_targets": [], "evidence": [],
            "positioning_conflicts": []}
    identity = {"title": "Tovren", "pen_name": "Pen Name A", "genre": "Fantasy", "subgenre": "Heist",
                "manuscript_type": "Novel", "target_audience": {"primary": "Adult", "secondary": "", "crossover": ""}}
    b = pb.compile_draft(flat, "p1", identity, LEDGER, TODAY)
    b["title_positioning"]["current_title"] = "Tovren"
    b["boundaries"].update(prohibited_positioning=["romantasy"], unsupported_claims=[])
    return pb.advance(pb.advance(b, "PENDING_AUTHOR_REVIEW"), "APPROVED", "Person A", TODAY)


def tier(name="Primary", **over):
    t = {a: ["x"] for a in md.AUDIENCE_ATTRIBUTES}
    t.update(tier=name, segment_name="Heist readers who track the con", evidence_confidence="B")
    t.update(over)
    return t


def test_the_page_counts_and_the_wiring():
    assert len(md.SUB_AGENTS) == 11 and len(md.ARTIFACTS) == 5 and len(md.BIBLE_PILLARS) == 6
    assert len(md.AUDIENCE_TIERS) == 4 and len(md.AUDIENCE_ATTRIBUTES) == 11 and len(md.CLAIM_CLASSES) == 7
    assert len(md.CAMPAIGN_TYPES) == 12 and len(md.CAMPAIGN_COMPONENTS) == 12 and len(md.OFFER_FIELDS) == 10
    assert len(md.OFFER_TYPES) == 10 and len(md.LAUNCH_PRIMITIVES) == 11 and len(md.FUNNEL) == 7
    assert len(md.CONTENT_PILLARS) == 14 and len(md.AD_LOOP) == 9 and len(md.KPIS) == 15
    w = load_components()
    director, copy = w.by_step["NEW-10"], w.by_step["43"]
    assert director.name == "Marketing Director" and director.code == list(md.LABELS) and director.runs == "sequence"
    assert copy.code == list(md.COPY_LABELS) and "NEW-10" in copy.needs
    assert set(md.UPSTREAM) <= set(director.needs) and not set(md.READ_WHEN_SUPPLIED) & set(director.needs)
    assert "pricing" in director.gate_after and director.candidates["comparable"] == "Gemini 4 Neon"
    assert director.candidates["fallback"] == "GPT-6.1 Sol, Hy4, MiniMax M4, MiMo-V2.6-Pro"          # D94 order
    assert copy.candidates["fallback"] == "Kimi K3.1 Pro, GLM-5.3, Kimi K3"                           # D94 order
    assert director.mature_fallback.startswith("Grok 4.7") and copy.mature_fallback.startswith("Grok 4.7")
    assert check_order(load_components()) == []


def test_the_marketing_bible_reads_only_an_approved_positioning_bible():
    b = bible()
    m = md.new_marketing_bible("p1", b)
    assert m["positioning_bible_version"] == b["version"] and set(md.BIBLE_PILLARS) <= set(m)
    assert "romantasy" in m["author"]["boundaries"] and "Quiet Harbour" in m["author"]["boundaries"]
    with pytest.raises(md.GateRefused):
        md.new_marketing_bible("p1", dict(b, status="DRAFT"))
    stale = md.review_cascade([{"id": "kdp", "positioning_bible_version": "0.9"},
                               {"id": "ad", "positioning_bible_version": b["version"]}], b)
    assert [a["id"] for a in stale] == ["kdp"] and stale[0]["status"] == "REVIEW"


def test_audience_map_and_claims_provenance():
    assert md.check_audience_map({"tiers": [tier(), tier("Adjacent")]}) == []
    bad = md.check_audience_map({"tiers": [tier("Secondary", segment_name="Women 25–45 who love compelling stories",
                                                 objections=[], evidence_confidence="E")]})
    assert {f["check"] for f in bad} == {"audience", "stereotype"} and any("Primary" in f["description"] for f in bad)
    b = bible()
    claims = [{"claim_id": "MC-001", "claim_text": "A heist fantasy", "claim_category": "BOOK FACT",
               "distinction_type": "Book Fact", "evidence_source": "e1", "author_approved": True},
              {"claim_id": "MC-002", "claim_text": "Fans of The Dalvo Ledger will love this",
               "claim_category": "MARKETING HYPOTHESIS", "distinction_type": "Marketing Claim", "evidence_source": "",
               "author_approved": False}]
    assert md.check_claims(claims, b) == [] and [c["claim_id"] for c in md.outward(claims)] == ["MC-001"]
    wrong = [dict(claims[1], claim_category="CREATIVE POSITIONING"), dict(claims[0], evidence_source="e9"),
             dict(claims[0], claim_id="MC-003", claim_category="RUMOUR", distinction_type="")]
    descs = " ".join(f["description"] for f in md.check_claims(wrong, b))
    assert "MARKETING HYPOTHESIS" in descs and "evidence ledger" in descs and "seven" in descs and "sales claim" in descs


def test_campaigns_offers_and_the_author_financial_lock():
    offer = {k: "x" for k in md.OFFER_FIELDS}
    offer.update(product="ebook", price="proposed 4.99")
    entry = {k: ["x"] for k in md.CAMPAIGN_COMPONENTS}
    entry.update(campaign_id="C1", campaign_type="launch", offer=offer, schedule_milestones=["T-30", "T-0", "T+7"],
                 measurement_kpis=["ctr", "sales"])
    findings = md.check_campaign(entry)
    assert [f["check"] for f in findings] == ["financial"]
    with pytest.raises(md.GateRefused):
        md.approve_spend(offer, "")
    entry["offer"] = md.approve_spend(offer, "Person A")
    assert md.check_campaign(entry) == []
    assert md.approve_spend({"budget": 50}, "Person A", "ad_spend")["ad_spend_approved_by"] == "Person A"
    bad = dict(entry, campaign_type="viral", schedule_milestones=["T-100"], measurement_kpis=["vibes"],
               offer=dict(entry["offer"], product="mug", duration=""), cta="")
    assert {f["check"] for f in md.check_campaign(bad)} == {"campaign", "offer", "timeline", "measurement"}


def test_analytics_needs_evidence_and_the_canon_lock_holds():
    good = {"kpis": {"ctr": 0.8, "sales": 12},
            "analytics_review": {"what_changed": "CTR fell after the cover test", "supporting_evidence":
                                 "CTR dropped from 1.4 to 0.8 on variant B", "next_hypothesis_test": "A/B the hook"}}
    assert md.check_analysis(good) == []
    bad = {"kpis": {"mood": 1}, "analytics_review": {"what_changed": "Engagement is down because the algorithm "
                                                                     "doesn't like your content",
                                                     "supporting_evidence": "it feels slower", "next_hypothesis_test": ""}}
    descs = " ".join(f["description"] for f in md.check_analysis(bad))
    assert "speculation" in descs and "next hypothesis test" in descs and "names none" in descs and "mood" in descs
    assert md.canon_lock(["Test a new hook", "Change the ending to chase the ads"]) and \
        md.canon_lock(["Test a new hook"]) == []


def kit(**over):
    body = " ".join(["word"] * 180)
    k = {"kdp_description": f"<p><b>A con that costs a conscience.</b></p><p>{body}</p><p><i>Tovren</i></p>",
         "keyword_blocks": ["heist fantasy con artist", "found family thieves", "morally grey crew",
                            "fantasy caper standalone", "betrayal and redemption", "magic heist crew",
                            "slow burn rivals"],
         "bisac": ["FIC009000", "FIC009020", "FIC031000"],
         "reel_hooks": [{"text": f"hook {i}", "hypothesis": "trope hook beats premise"} for i in range(3)],
         "meta_variants": [{"headline": f"h{i}", "primary_text": "p", "hypothesis": "comp readers click"}
                           for i in range(3)],
         "emails": [{"kind": k, "subject": "s", "body": "b"} for k in md.EMAILS], "claim_tags": ["MC-001"]}
    k.update(over)
    return k


CLAIMS = [{"claim_id": "MC-001", "claim_text": "A heist fantasy", "claim_category": "BOOK FACT",
           "distinction_type": "Book Fact", "evidence_source": "e1", "author_approved": True}]


def test_the_kdp_conversion_kit():
    b = bible()
    assert md.check_kit(kit(), b, CLAIMS) == []
    bad = kit(kdp_description="<div>Short. A thrilling ride through a web of deceit, romantasy for fans of "
                              "Quiet Harbour. A bestseller.</div>",
              keyword_blocks=["heist"] * 7, bisac=["FIC009000"], reel_hooks=[{"text": "x", "hypothesis": ""}],
              meta_variants=[{"headline": "", "primary_text": "p", "hypothesis": "h"}],
              emails=[{"kind": "LAUNCH_DAY"}], claim_tags=["MC-001", "MC-404"])
    checks = {f["check"] for f in md.check_kit(bad, b, CLAIMS)}
    assert checks == {"kdp", "keywords", "bisac", "ads", "emails", "sludge", "boundary", "claims", "fabrication"}
    marked = md.check_kit(kit(), b, CLAIMS, trademarks=["Magic Heist"])
    assert [f["check"] for f in marked] == ["keywords"]
    with pytest.raises(md.GateRefused):
        md.check_kit(kit(), dict(b, status="DRAFT"), CLAIMS)

"""The Book Influencer Partnership Query Generator's mechanical parts (D115), checked against the page's own rules."""
import datetime as dt

import pytest

from eos_app import creator_outreach as co
from eos_app import positioning_bible as pb
from eos_app.workflow import check_order, load_components

TODAY = dt.date(2026, 12, 12)
LEDGER = [{"id": "e1", "source": "Imprint One 2025 catalog"}]
CLAIMS = [{"claim_id": "MC-001", "claim_text": "A heist fantasy", "claim_category": "BOOK FACT",
           "distinction_type": "Book Fact", "evidence_source": "e1", "author_approved": True}]
CREATOR = {"creator_name_and_handle": "Person B (@personb_reads)", "platform": "TikTok",
           "verifiable_content_anchors": [{"reference_title_or_topic": "Heists where the crew betrays the planner",
                                           "date_verified": "2026-12-01", "source_url_or_ref": "stage1-ref-17"}]}


def bible():
    flat = {"positioning_statement": "For adult heist readers ...", "differentiators": ["a moral reversal"],
            "primary_category": "Adult Fantasy", "core_reader_promise": "a con that costs a conscience",
            "primary_comps": [{"title": "The Dalvo Ledger", "year": 2024, "evidence_ref": "e1"}],
            "secondary_comps": [], "contrast_comps": [], "aspirational_comps": [],
            "rejected_comps": [{"title": "Quiet Harbour"}], "publisher_targets": [], "evidence": [],
            "positioning_conflicts": []}
    identity = {"title": "Tovren", "pen_name": "Pen Name A", "genre": "Fantasy", "subgenre": "Heist",
                "manuscript_type": "Novel", "target_audience": {"primary": "Adult", "secondary": "", "crossover": ""}}
    b = pb.compile_draft(flat, "p1", identity, LEDGER, TODAY)
    b["title_positioning"]["current_title"] = "Tovren"
    b["boundaries"].update(prohibited_positioning=["romantasy"], unsupported_claims=[])
    return pb.advance(pb.advance(b, "PENDING_AUTHOR_REVIEW"), "APPROVED", "Person A", TODAY)


def packet(mode="BOOKTOK_BOOKSTAGRAM", arrangement="VOLUNTARY_REVIEW_ARC", **body):
    p = co.build_packet(mode, arrangement, bible(), CREATOR, "p1", "C1")
    p["creator_book_fit"].update(audience_tier_match="Primary", fit_status="STRONG FIT", policy_check_passed=True,
                                 signals={s: "aligned" for s in co.FIT_SIGNALS})
    p["partnership_rationale"].update(why_their_readership_cares="her viewers ask for betrayal heists",
                                      mutual_value_offered="an early ePub and a crew-dynamics prompt",
                                      why_this_creator_specifically="her series on heist crews")
    p["outreach_message"].update(channel="TikTok DM", subject_line="", body_copy=body.get("body", (
        "Hi Person B, your video on heists where the crew betrays the planner made me think of Tovren, a heist "
        "fantasy about a con that costs a conscience. Would a free ePub be useful? No obligation to post or review.")))
    p["proposed_collaboration_formats"] = ["voluntary review consideration", "trope reading-list feature"]
    p["follow_up_message"].update(body_copy="A gentle check-in in case the first note got buried. No pressure.")
    p["outreach_tracking_record"].update(outreach_id="O-1", claims_ledger_refs=["MC-001"])
    return p


def test_the_row_and_the_page_counts():
    w = load_components()
    c = w.by_step["NEW-52"]
    assert c.name == "Creator Outreach" and c.code == list(co.LABELS) and c.runs == "on_demand" and c.phase == "N"
    assert c.needs == list(co.UPSTREAM) and not set(co.READ_WHEN_SUPPLIED) & set(c.needs)
    assert c.gate_after and c.gate_when_run and c.flow_order == 145 > w.by_step["NEW-10"].flow_order
    assert c.candidates["comparable"] == "Gemini 4 Neon" and c.candidates["fallback"] == "GPT-6.1 Sol, GPT-6 Luna"
    assert c.mature_fallback.startswith("DeepSeek V4 Pro 0813") and check_order(w) == []
    assert len(co.MODES) == 6 and len(co.ARRANGEMENTS) == 4 and len(co.INPUTS) == 5 and len(co.OUTPUTS) == 6
    assert len(co.FIT_SIGNALS) == 7 and len(co.FIT_STATUSES) == 5 and len(co.SAFEGUARDS) == 7


def test_inputs_refuse_an_unapproved_bible_an_unverified_creator_and_an_unapproved_paid_offer():
    b, director = bible(), {"launch_stage": "T-60", "author_brand_bible": {"voice": "dry"}}
    assert co.require_inputs(b, "A con that costs a conscience.", director, CREATOR, {}, "BOOKTOK_BOOKSTAGRAM")
    with pytest.raises(co.GateRefused):
        co.require_inputs(dict(b, status="DRAFT"), "x", director, CREATOR, {}, "BOOKTOK_BOOKSTAGRAM")
    with pytest.raises(co.GateRefused):
        co.require_inputs(b, "x", director, dict(CREATOR, verifiable_content_anchors=[]), {}, "BLOGGER_REVIEWER")
    with pytest.raises(co.GateRefused):
        co.require_inputs(b, "x", director, CREATOR, {"compensation": "400"}, "PAID_PARTNERSHIP")
    with pytest.raises(co.GateRefused):
        co.build_packet("COLD_BLAST", "VOLUNTARY_REVIEW_ARC", b, CREATOR, "p1", "C1")


def test_a_clean_packet_passes_and_fit_failures_stop_it():
    assert co.audit(packet(), bible(), CLAIMS) == []
    p = packet()
    p["creator_book_fit"].update(fit_status="DO NOT CONTACT", policy_check_passed=False, audience_tier_match="",
                                 signals={})
    p["creator_book_fit"]["verifiable_content_anchors"][0] = {"reference_title_or_topic": "x"}
    descs = " ".join(f["description"] for f in co.check_fit(p))
    assert "not contacted" in descs and "policy" in descs and "tier" in descs and "not verified" in descs \
        and "genre signal" in descs


def test_the_seven_safeguards():
    b = bible()
    bad = packet(body="I love your content! Since you loved my book, here is a free ARC in exchange for a positive "
                      "review. We are thrilled to announce Tovren, a thrilling ride with 50k followers waiting, "
                      "romantasy for fans of Quiet Harbour, an instant bestseller.")
    bad["partnership_rationale"]["mutual_value_offered"] = ""
    bad["offer"] = {"compensation": "300"}
    bad["outreach_tracking_record"]["claims_ledger_refs"] = ["MC-404"]
    checks = {f["check"] for f in co.safeguards(bad, b, CLAIMS)}
    assert checks == {"personalization", "relevance", "endorsement", "quid pro quo", "separation", "metrics",
                      "claims", "voice", "sludge", "boundary"}


def test_paid_work_is_disclosed_and_complete_and_the_message_fits_its_channel():
    p = packet("PAID_PARTNERSHIP", "VOLUNTARY_REVIEW_ARC")
    p["outreach_message"].update(channel="TikTok DM")
    descs = " ".join(f["description"] for f in co.separation(p) + co.check_message(p))
    assert "voluntary request" in descs and "not a channel" in descs
    paid = packet("PAID_PARTNERSHIP", "PAID_SPONSORSHIP")
    paid["outreach_message"].update(channel="Email", subject_line="A paid partnership idea for your heist series")
    paid["offer"] = {"compensation": "400", "deliverables": "one video", "usage_rights": "30 days organic",
                     "timeline": "by T-7"}
    assert co.separation(paid) == [] and co.check_message(paid) == []
    paid["outreach_message"]["subject_line"] = "An idea for your heist series"
    paid["offer"].pop("usage_rights")
    assert len(co.separation(paid)) == 2
    p = packet()
    p["proposed_collaboration_formats"], p["follow_up_message"] = [], {"recommended_wait_days": 2,
                                                                       "body_copy": "Urgent: haven't heard back"}
    assert {f["check"] for f in co.check_message(p) + co.check_follow_up(p)} == {"formats", "follow-up"}


def test_the_author_gate_tracking_and_ledger_log():
    b, p = bible(), packet()
    with pytest.raises(co.GateRefused):
        co.advance(p, "SENT")
    with pytest.raises(co.GateRefused):
        co.approve(p, [], "")
    with pytest.raises(co.GateRefused):
        co.approve(p, [{"check": "fit", "description": "x"}], "Person A")
    with pytest.raises(co.GateRefused):
        co.ledger_entry(p)
    ok = co.approve(p, co.audit(p, b, CLAIMS), "Person A")
    sent = co.advance(ok, "SENT", "2026-12-12")
    entry = co.ledger_entry(sent)
    assert entry["status"] == "SENT" and entry["contact_date"] == "2026-12-12" and entry["campaign_id"] == "C1"
    with pytest.raises(co.GateRefused):
        co.advance(sent, "COMPLETED")
    assert co.advance(co.advance(co.advance(sent, "REPLIED"), "ARC_SENT"), "COMPLETED")
    paid = packet("PAID_PARTNERSHIP", "PAID_SPONSORSHIP")
    with pytest.raises(co.GateRefused):
        co.approve(paid, [], "Person A")

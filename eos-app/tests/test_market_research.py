"""Market Research's mechanical parts (D109), checked against the Market Researcher page's own rules."""
import datetime as dt

import pytest

from eos_app.market_research import (COMP, DOMAINS, DOSSIER, EVIDENCE, GAP, GRADES, LABELS, OVERVIEW, PUBLISHER,
                                     READER, SAFEGUARDS, TRENDS, UPSTREAM, GateRefused, band, check_dossier,
                                     check_evidence, combine, gap, is_stale, league_table, next_refresh,
                                     require_upstream)
from eos_app.workflow import check_order, load_components


def row(**kw):
    r = {"claim": "Fantasy print units grew", "source": "Circana BookScan via Publishers Weekly",
         "publication_date": "2026-01-08", "access_date": "2026-12-12", "window_label": "CY2025",
         "evidence_type": "Point-of-Sale", "confidence": "A", "limitations": "print only", "market": "US"}
    r.update(kw)
    return r


def dossier(**kw):
    d = {k: [] for k in DOSSIER} | {"project_id": "p1", "research_date": "2026-12-12", "target_markets": ["US", "UK"],
                                    "market_overview": {k: "" for k in OVERVIEW} | {"audience": "Adult", "format": "Print"},
                                    "reader_intelligence": {k: [] for k in READER},
                                    "trend_analysis": {k: [] for k in TRENDS}, "evidence_ledger": [row()]}
    d.update(kw)
    return d


def test_the_row_is_cross_cutting_and_feeds_without_rewiring():
    W = load_components()
    c = W.by_step["NEW-50"]
    assert c.code == list(LABELS) and c.needs == list(UPSTREAM) and c.runs == "cross_cutting"
    assert c.flow_order is None and c.task_type == "synthesis" and c.swarm == "full" and c.gate_after is None
    assert c.candidates["primary"].startswith("Sonar Deep Research") and c.candidates["comparable"].startswith("Gemini 4 Carbon")
    assert not any("NEW-50" in x.needs for x in W.components) and check_order(W) == []   # never stalls the queue
    assert len(DOMAINS) == 5 and len(SAFEGUARDS) == 7 and len(EVIDENCE) == 8
    require_upstream({"1"})
    with pytest.raises(GateRefused):
        require_upstream(set())


def test_the_evidence_ledger_keeps_each_source_in_its_market_and_measurement():
    assert check_evidence(row()) == []
    assert [band(g) for g in "ABCD"] == [3, 6, 10, 15] and set(GRADES) == set("ABCD")
    assert "no window_label" in check_evidence(row(window_label=""))[0]["description"]
    assert "accessed before it was published" in check_evidence(row(access_date="2025-12-01"))[0]["description"]
    assert "grade must be one of" in check_evidence(row(confidence="A+"))[0]["description"]
    assert "not Point-of-Sale" in check_evidence(row(source="BookNet Canada", market="Canada"))[0]["description"]
    assert "OverDrive is Library Proxy, not Point-of-Sale" in check_evidence(row(source="OverDrive", market="International"))[0]["description"]
    assert "measures UK, not US" in check_evidence(row(source="NielsenIQ BookData"))[0]["description"]
    assert "SEO aggregator" in check_evidence(row(source="BookStats SEO aggregator blog"))[0]["description"]
    assert "needs a primary panel" in check_evidence(row(source="a trade newsletter"))[0]["description"]
    stars = row(claim="Fantasy genre average star rating 4.3", source="Goodreads", evidence_type="Review Sample",
                market="International")
    assert "never invented" in check_evidence(stars)[0]["description"]


def test_figures_never_merge_windows_markets_or_parents():
    a, b = row(genre="Fantasy"), row(genre="Romantasy", parent_genre="Fantasy")
    assert combine([row(genre="Fantasy"), row(genre="Romance")]) == []
    assert [f["description"] for f in combine([a, row(window_label="TTM June 2025", genre="Romance")])] == [
        "mixes windows: CY2025, TTM June 2025"]
    assert "double count" in combine([a, b])[0]["description"]
    uk = row(market="UK", source="The Bookseller", genre="Romance")
    assert "never merged into US unit tables" in combine([a, uk])[-1]["description"]
    assert league_table([{"peer_group": "Adult"}, {"peer_group": "YA"}])[0]["check"] == "quantitative"
    assert gap("Australia", GAP) == [] and gap("India", 0)[0]["check"] == "negative_findings"


def test_the_dossier_shape_fact_vs_inference_and_the_boundary_lock():
    assert check_dossier(dossier()) == []
    bad = dossier(target_markets=["US", "Mars"], recommended_positioning="lead with the romance",
                  trend_analysis={k: [] for k in TRENDS} | {"opportunity_hypotheses": ["Cozy horror is underserved"]})
    found = {f["check"] for f in check_dossier(bad)}
    assert {"geography", "boundary", "fact_vs_inference"} <= found
    ok = dossier(trend_analysis={k: [] for k in TRENDS} | {"opportunity_hypotheses": ["HYPOTHESIS: cozy horror"]})
    assert check_dossier(ok) == []
    comp = {k: "x" for k in COMP} | {"title": "Tovren Rising", "meaningful_differences": ""}
    assert "defensible comp" in check_dossier(dossier(comparable_titles=[comp]))[0]["description"]
    pub = {k: "x" for k in PUBLISHER} | {"publisher": "Dalvo House", "verification_date": "soon"}
    assert "verification date" in check_dossier(dossier(publisher_landscape=[pub]))[0]["description"]


def test_neutrality_keeps_cooling_signals():
    cool = row(claim="Vampire romance is cooling", direction="declining")
    d = dossier(evidence_ledger=[cool])
    assert check_dossier(d)[0]["check"] == "neutrality"
    d["trend_analysis"]["declining_signals"] = ["Vampire romance is cooling"]
    assert check_dossier(d) == []


def test_the_january_and_july_refresh():
    assert next_refresh(dt.date(2026, 12, 12)) == dt.date(2027, 1, 1)
    assert next_refresh(dt.date(2026, 3, 1)) == dt.date(2026, 7, 1)
    assert not is_stale("2026-12-12", dt.date(2026, 12, 31))
    assert is_stale("2026-12-12", dt.date(2027, 1, 2)) and is_stale("2026-06-30", "2026-07-01")

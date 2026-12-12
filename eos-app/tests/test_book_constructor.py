"""The Book Constructor's mechanical parts (D101). Fixtures use invented tokens only (D10)."""
import copy

import pytest

from eos_app.book_constructor import (ARC_DEFECTS, CONTRACTS, DRIFT, ENTRY_GATES, GLOBAL_GATES, LABELS, MODES,
                                      PACING_METRICS, PACKAGE, REMEDIATION, SETUP_DEFECTS, STATE_DOMAINS, GateRefused,
                                      arc_defects, check_conflict, check_manifest, check_package, check_state, commit,
                                      drift_scan, faithful, hand_off, pacing, setup_payoff, state_mismatches)


def state(**over):
    s = {"character": {"Person A": {"location": "the Dalvo quay", "emotional_state": "guarded",
                                    "knowledge": ["the toll is forged"], "goals": "reach the archive",
                                    "relationships": {"Person B": "wary"}, "physical_condition": "sprained wrist",
                                    "possessions": ["Tovren key"], "commitments": ["meet B at dawn"],
                                    "beliefs": "asking is weakness"}},
         "plot": {"active_conflicts": ["the toll dispute"], "unresolved_problems": ["who forged it"],
                  "threats": ["the harbour watch"], "objectives": "reach the archive", "stakes": "the ledger",
                  "resources": ["one coin"]},
         "world": {"changed_conditions": ["the bridge is closed"], "institutions": ["harbour watch"],
                   "factions": ["the ferrymen"], "locations": ["quay"], "consequences": ["curfew"]},
         "information": {"character_known": ["the toll is forged"], "reader_known": ["B forged it"],
                         "secrets": ["B forged it"], "discoveries": [], "misconceptions": ["A trusts the watch"]}}
    for k, v in over.items():
        s[k] = v
    return s


def checks(found):
    return {f["check"] for f in found}


PASSED = {g: True for g in ENTRY_GATES}


def test_labels_and_the_page_counts():
    assert LABELS == ("state propagation and entry gates", "book package and conflict escalation")
    assert MODES == ("INCREMENTAL_COMMIT", "GLOBAL_RECONSTRUCTION")
    assert len(ENTRY_GATES) == len(GLOBAL_GATES) == 8
    assert [len(STATE_DOMAINS[d]) for d in ("character", "plot", "world", "information")] == [9, 6, 5, 5]
    assert len(PACING_METRICS) == 11 and len(ARC_DEFECTS) == 7 and len(SETUP_DEFECTS) == 5
    assert len(CONTRACTS) == 12 and len(PACKAGE) == 14 and len(DRIFT) == 11
    assert REMEDIATION == ("34", "35")


def test_state_propagates_or_the_commit_is_refused():
    assert check_state(state()) == [] and state_mismatches(state(), state()) == []
    ledger = [commit(1, PASSED, state(), state(), [])]
    nxt = commit(2, PASSED, state(), state(plot={**state()["plot"], "stakes": "the archive"}), ledger)
    assert nxt["chapter"] == 2
    # a wrist that heals between chapters is a state break
    moved = copy.deepcopy(state())
    moved["character"]["Person A"]["physical_condition"] = "healed"
    assert "physical_condition" in state_mismatches(state(), moved)[0]["description"]
    with pytest.raises(GateRefused, match="physical_condition"):
        commit(2, PASSED, moved, state(), ledger)
    gone = copy.deepcopy(state())
    del gone["character"]["Person A"]
    assert "missing from this chapter's opening" in state_mismatches(state(), gone)[0]["description"]
    with pytest.raises(GateRefused, match="out of sequence"):
        commit(3, PASSED, state(), state(), ledger)
    with pytest.raises(GateRefused, match="voice, transition"):
        commit(2, {**PASSED, "voice": False, "transition": None}, state(), state(), ledger)
    thin = state(world={"changed_conditions": []})
    assert "institutions" in check_state(thin)[0]["description"]
    assert faithful("One  line.\nTwo.", "One line. Two.") == []
    assert checks(faithful("One line.", "One better line.")) == {"zero silent rewriting"}


def manifest(**kw):
    chs = [{"chapter_id": f"ch{n}", "sequence_position": n, "word_count": 3000, "opening_state": "o", "closing_state": "c",
            "character_state_delta": {}, "information_delta": {}, "relationship_delta": {}, "plot_delta": {},
            "setup_payoffs": [], "continuity_dependencies": []} for n in (1, 2)]
    m = {"book_id": "b1", "title": "The Dalvo Ledger", "author": "Person C", "pen_name": "Person C",
         "genre": "Mystery", "manuscript_type": "Novel", "act_structure": "Three-Act", "chapter_count": 2,
         "word_count": 6000, "parts": [{"part_id": "p1", "title": "One", "chapters": ["ch1", "ch2"]}],
         "chapters": chs, "global_arcs": {k: [] for k in ("character", "plot", "relationship", "thematic",
                                                          "information")},
         "unresolved_threads": [], "completed_payoffs": [], "continuity_flags": [], "canon_status": "Locked"}
    m.update(kw)
    return m


def ticket(**kw):
    t = {"source": "Chapter 17", "conflict": "Person A carries the Tovren key that burned in chapter 4",
         "severity": "MAJOR", "possible_explanations": ["a replica, planted earlier", "the burning was partial"],
         "affected_chapters": [17, 18, 19], "automatic_correction": "PROHIBITED", "author_decision_required": True}
    t.update(kw)
    return t


def test_the_manifest_adds_up_and_conflicts_go_to_the_author():
    assert check_manifest(manifest()) == []
    bad = check_manifest(manifest(word_count=5000, chapter_count=3, canon_status="Done",
                                  parts=[{"part_id": "p1", "chapters": ["ch2", "ch1"]}]))
    text = " ".join(f["description"] for f in bad)
    assert "chapter_count says 3" in text and "add up to 6000" in text and "canon_status" in text
    assert "different order" in text
    assert "cannot be Locked" in check_manifest(manifest(continuity_flags=["key"]))[0]["description"]
    assert check_conflict(ticket()) == []
    silent = check_conflict(ticket(automatic_correction="ALLOWED", author_decision_required=False, severity="LOW",
                                   affected_chapters=[], possible_explanations=[""]))
    assert checks(silent) == {"zero silent rewriting", "conflict_detected"} and len(silent) == 5


def test_setup_payoff_pacing_and_arcs_are_flagged_never_edited():
    threads = [{"id": "t1", "promise": "the Tovren key opens the archive", "stages": {"SETUP": 2, "DEVELOPMENT": 6,
                                                                                    "PAYOFF": 20}},
               {"id": "t2", "promise": "the ferrymen will strike", "stages": {"SETUP": 3}},
               {"id": "t3", "promise": "B's brother", "stages": {"PAYOFF": 12}},
               {"id": "t4", "promise": "the watch captain", "stages": {"SETUP": 4, "PAYOFF": 5}},
               {"id": "t5", "promise": "the Tovren key opens the archive", "stages": {"SETUP": 9, "COMPLICATION": 11,
                                                                                    "PAYOFF": 20}},
               {"id": "t6", "promise": "a stray lantern", "stages": {"SETUP": 7}, "intended": False}]
    found = setup_payoff(threads)
    assert [f["check"] for f in found] == ["Unpaid Setup", "Orphaned Payoff", "Premature Payoff", "Redundant Setup",
                                           "Accidental Setup"]
    flat = {m: 0.5 for m in PACING_METRICS}
    peak = {**flat, "conflict_intensity": 0.9, "emotional_intensity": 0.85}
    still = {**flat, "action_reflection_ratio": 0.1, "character_movement": 0}
    ledger = [peak] * 5 + [flat] * 3 + [still] * 4 + [flat]
    assert [f["check"] for f in pacing(ledger)] == ["macro fatigue", "structural dead zone"]
    assert "chapters 9–12" in pacing(ledger)[1]["description"]
    assert checks(pacing([{"conflict_intensity": 0.5}])) == {"pacing ledger"}
    arcs = {"Person A": [(1, "Initial State"), (2, "Pressure"), (3, "Resistance"), (5, "Contradiction"),
                         (8, "Regression"), (10, "Break"), (12, "Transformation"), (14, "New State")],
            "Person B": [(1, "Initial State"), (3, "Pressure"), (5, "Transformation")],
            "Person C": [(1, "Initial State"), (2, "Contradiction"), (3, "Pressure")],
            "Person D": [(n, "Pressure") for n in range(1, 6)],
            "Person E": [(1, "Initial State"), (2, "Pressure")]}
    found = arc_defects(arcs, chapters=14)
    by = {}
    for f in found:
        by.setdefault(f["description"].split(":")[0], set()).add(f["check"])
    assert "Person A" not in by                                  # a full, causally continuous arc
    # every unfinished arc whose character leaves the book for six chapters or more is flagged as well
    gone = "character disappears from own arc"
    assert by["Person B"] == {"sudden transformation", gone}
    assert by["Person C"] == {"missing arc transition", "unexplained regression", gone}
    assert by["Person D"] == {"stagnant character", gone}
    assert by["Person E"] == {gone}
    assert arc_defects({"Person E": [(1, "Initial State"), (2, "Pressure")]}, chapters=5) == []

def test_assembly_drift_is_scanned_and_handed_to_the_style_check():
    chapters = [f"The rain fell on chapter {n}. Person A waited by the Dalvo quay {'x ' * n}. "
                f"Nothing would ever be the same." for n in range(1, 8)]
    found = drift_scan(chapters)
    assert {"repetitive chapter openings", "formulaic chapter endings", "recurring favorite metaphors"} <= checks(found)
    even = [" ".join(f"w{n}{i}" for i in range(500)) + "." for n in range(4)]
    assert checks(drift_scan(even)) == {"artificial chapter symmetry"}
    varied = ["Dawn broke. Person A left.", "Person B argued at length about tolls.", "Silence, then a bell rang."]
    assert drift_scan(varied) == []
    out = hand_off(found)
    assert out["route"] == ["34", "35"] and out["rewrite_by_constructor"] is False and out["revalidate"]
    assert hand_off([])["route"] == []


def test_the_book_package_holds_every_artifact_and_every_open_conflict():
    pkg = {a: "ok" for a in PACKAGE}
    pkg["Unresolved Issues"] = [ticket()]
    assert check_package(pkg, [ticket()], []) == []
    missing = check_package({**pkg, "Theme Ledger": "", "Unresolved Issues": [], "Voice Drift Report": ""},
                            [ticket()], [{"check": "formulaic chapter endings", "description": "x"}])
    text = " ".join(f["description"] for f in missing)
    assert "Theme Ledger is missing" in text and "not in Unresolved Issues" in text and "Voice Drift Report" in text

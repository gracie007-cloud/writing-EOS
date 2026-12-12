"""Order of work (requirements v0.10, FR-FLOW, D17, D18): the app follows the Notion database Narrative Components."""

import copy

import pytest
import yaml

from eos_app.blueprint import load_tables
from eos_app.workflow import (COMPONENTS_PATH, OrderError, chapter_loop, check_order, display_name, gates, needs_author_run,
                              is_chapter_gate, jev_role, load_components, next_to_run, passed_over, run_plan, validate,
                              audit_chain, impact_of,
                              waiting_on)


@pytest.fixture(scope="module")
def W():
    return load_components()


@pytest.fixture(scope="module")
def T():
    return load_tables()


def raw():
    return yaml.safe_load(COMPONENTS_PATH.read_text(encoding="utf-8"))


# ---------- the registry ----------

def test_all_153_components_load(W):                                  # + Creator Outreach (D115)
    assert len(W.components) == 153
    assert len({c.step for c in W.components}) == 153
    assert len({c.name for c in W.components}) == 153


def test_flow_order_is_1_to_145_and_word_count_has_none(W):
    orders = sorted(c.flow_order for c in W.components if c.flow_order is not None)
    assert orders == list(range(1, 146))
    assert W.by_step["PROP-02"].flow_order is None


def test_shipped_order_has_no_missing_inputs(W):
    assert check_order(W) == []


def test_phases_run_in_order(W):
    seq = [c.phase for c in W.ordered() if c.phase != "All"]
    letters = "ABCDEFGHIJKLMN"
    assert [letters.index(p) for p in seq] == sorted(letters.index(p) for p in seq)


def test_naming_rules_come_before_any_character_is_named(W):
    assert W.by_step["10.1"].flow_order < W.by_step["6.61"].flow_order < W.by_step["16"].flow_order


# ---------- names (D18) ----------

def test_writer_view_shows_the_plain_name_and_engine_view_the_database_row(W):
    c = W.by_step["33"]
    assert display_name(c, "writer") == "Continuity Check"
    assert display_name(c, "engine") == "33 · Chronology Check 2"


@pytest.mark.parametrize("step, name", [("19", "Story Bible Builder"), ("7", "Character Seeds"),
                                        ("27.5", "Character State"), ("13", "Character Arc"),
                                        ("36", "Character Changes Log"), ("37", "Polish")])
def test_plain_names(W, step, name):
    assert W.by_step[step].name == name


def test_plain_names_carry_no_codes(W):
    for c in W.components:
        assert "(" not in c.name and not any(ch.isdigit() for ch in c.name), c.name
        for code in ("GANT", "X1", "X2", "Triad", "CD-", "NEW-", "PROP-"):
            assert code not in c.name, c.name


# ---------- validation refuses broken orders (FR-FLOW-6) ----------

def test_an_order_that_runs_a_step_before_its_input_is_refused(W):
    bad = copy.deepcopy(W)
    a, b = bad.by_step["22.5"], bad.by_step["24"]           # Chapter Brief must come before Cast Picks
    a.flow_order, b.flow_order = b.flow_order, a.flow_order
    problems = check_order(bad)
    assert problems and "Cast Picks" in problems[0] and "Chapter Brief" in problems[0]


@pytest.mark.parametrize("mutate, message", [
    (lambda d: d["components"][1].update(name=d["components"][0]["name"]), "name"),
    (lambda d: d["components"][0].update(phase="Z"), "phase"),
    (lambda d: d["components"][0].update(runs="sometimes"), "runs"),
    (lambda d: d["components"][5].update(needs=["99.9"]), "99.9"),
    (lambda d: d["components"][7].update(flow_order=200), "Flow Order"),
    (lambda d: d["components"][1]["candidates"].update(frontier="GPT-6.1 Sol"), "primary, comparable and fallback"),
    (lambda d: d["components"][1].update(modality="Image"), "media component"),
    (lambda d: next(c for c in d["components"] if c["step"] == "NEW-22").pop("modality"), "media component"),
    (lambda d: d["components"][1].update(gate_when_run=True), "no gate"),
])
def test_validation(mutate, message):
    d = raw()
    mutate(d)
    with pytest.raises(OrderError, match=message):
        validate(d)


# ---------- what runs next ----------

def test_first_steps(W):
    names = [c.name for c in next_to_run(W, done=set())]
    assert names[0] == "Idea Intake"
    assert "Story Pitch" not in names                       # needs the adapted premise first


def test_next_steps_follow_inputs(W):
    done, ok = {"1", "2", "4.1", "3", "4", "NEW-02", "3.5"}, {"2", "4.1", "3", "3.5"}      # four gates approved
    names = [c.name for c in next_to_run(W, done=done, approved=ok)]
    assert names[:2] == ["Fact Base", "Target Audience"]
    assert "Story Pitch" not in names                       # reads the Reader Contract
    assert "Conflict Scoring" not in names                  # needs the pitch
    names = [c.name for c in next_to_run(W, done=done | {"NEW-13"}, approved=ok)]
    assert "Story Pitch" in names


def test_audience_pitch_and_tropes_are_separate_components_on_their_own_models(W):
    aud, pitch, tropes = W.by_step["NEW-13"], W.by_step["5"], W.by_step["NEW-14"]
    assert "NEW-13" in pitch.needs and aud.flow_order < pitch.flow_order

    assert {"5", "NEW-13", "19"} <= set(tropes.needs)       # after the Story Bible lock: characters and world complete
    assert aud.candidates["primary"].startswith("GPT-6.2 Sol")      # the restructured Target Audience Selector (D46)
    assert tropes.candidates["primary"].startswith("GPT-6.2 Sol") and pitch.candidates["primary"].startswith("GPT-6.2 Sol")   # D58


def test_the_reader_contract_comes_right_after_the_pen_name_and_feeds_the_intake(W):
    aud = W.by_step["NEW-13"]
    assert aud.flow_order == W.by_step["3"].flow_order + 1 and aud.phase == "A"
    for reader in ("4", "NEW-02", "3.5", "5"):                 # Writing Guide, POV and Reader, Premise Adapter, Story Pitch
        assert "NEW-13" in W.by_step[reader].needs and W.by_step[reader].flow_order > aud.flow_order


def test_on_demand_and_cross_cutting_are_not_queued(W):
    names = {c.name for c in next_to_run(W, done=set())}
    assert "Brainstorm" not in names and "Story Advisor" not in names


def test_chapter_loop_matches_the_chapter_pipeline(W):
    assert [c.name for c in chapter_loop(W)] == [
        "Chapter Brief", "Cast Picks", "World Picks", "Scene Plan", "Setting Notes",
        "Character State", "Character Direction", "Character Notes", "Timeline Check", "Scene Plan Fix", "Dialogue", "First Draft",
        "Continuity Check", "Voice and Style Check", "Structure Check", "Chapter Feel Check", "Rewrite", "Polish", "Character Changes Log",
        "Change Plausibility Check", "Change Canon Check", "Character Direction Fix", "Chapter Summary"]


def test_canon_updates_come_after_the_chapter_lock(W):
    lock = next(g for g in gates(W) if g[1] == "Chapter lock (Author)")
    assert W.by_step["37"].flow_order < lock[0].flow_order < W.by_step["36"].flow_order


def test_story_bible_lock_is_after_the_subtext_check(W):
    # D65: the lock follows the optional Subtext Check, which follows the Second Opinion
    g = next(g for g in gates(W) if "Story Bible lock" in g[1])
    assert g[0].name == "Subtext Check" and g[0].needs == ["19.4"] and not g[0].gate_when_run


# ---------- how each component runs: Swarm Tier and Jev (D18) ----------

def test_run_plan(W):
    assert run_plan(W.by_step["33"]) == {"models": 2, "cross_check": True, "jev": "settles"}       # a check
    assert run_plan(W.by_step["32"]) == {"models": 1, "cross_check": False, "jev": "advises"}      # the draft
    assert run_plan(W.by_step["PROP-03"]) == {"models": 0, "cross_check": False, "jev": "none"}    # code
    assert run_plan(W.by_step["PROP-02"]) == {"models": 1, "cross_check": False, "jev": "advises"}  # D107: light


def test_jev_settles_only_what_agents_may_settle(W, T):
    check = W.by_step["30"]                                  # Timeline Check: jev settles
    assert jev_role(check, "return_to_braindump", T) == "settles"
    assert jev_role(check, "core_pick", T) == "recommends"   # always the Author's
    assert jev_role(W.by_step["32"], "file_runner_up", T) == "recommends"   # an advising component
    assert jev_role(W.by_step["PROP-03"], "file_runner_up", T) is None


def test_every_model_component_has_candidates_and_code_has_none(W):
    for c in W.components:
        if c.task_type == "code":
            assert c.candidates is None and c.swarm == "none"
        else:
            assert c.candidates and c.candidates["primary"] and set(c.candidates) <= {"primary", "comparable", "fallback"}


# ---------- Author gates stop the queue (FR-FLOW-3) ----------

def test_nothing_past_a_gate_is_offered_until_the_author_approves_it(W):
    done = {"1", "NEW-03", "2"}                                # Story Setup is finished; its gate is not approved
    assert next_to_run(W, done) == []
    held = waiting_on(W, W.by_step["4.1"], done)
    assert [(g.name, g.gate_after) for g, _ in held] == [("Story Setup", "Author confirms manuscript type")]
    assert [c.name for c in next_to_run(W, done, approved={"2"})] == ["Genre Pack Builder"]


def test_a_gate_does_not_hold_back_its_own_component_or_anything_before_it(W):
    assert [c.name for c in next_to_run(W, done=set())] == ["Idea Intake", "Fact Base"]
    assert waiting_on(W, W.by_step["2"], done={"1"}) == []


def test_the_recipe_gate_applies_only_when_a_recipe_was_built(W):
    recipe, brief = W.by_step["22.6"], W.by_step["22.5"]
    assert recipe.gate_when_run and recipe.runs == "on_demand"
    book = {g.step for g, _ in gates(W) if not is_chapter_gate(W, g)} - {"22.6"}
    assert not any(g.step == "22.6" for g, _ in waiting_on(W, brief, done=set(), approved=book, chapter=1))
    assert [g.name for g, _ in waiting_on(W, brief, done={"22.6"}, approved=book, chapter=1)] == ["Recipe Builder"]


def test_a_step_that_needs_an_on_demand_tool_is_named_not_silently_skipped(W):
    # an on-demand tool is never queued, so a queued step that needs one would stop the queue without a word
    assert needs_author_run(W, set(), ()) == []                              # nothing in the book does today
    bad = copy.deepcopy(W)
    bad.by_step["8"].needs = bad.by_step["8"].needs + ["38.5"]               # suppose Plot Blueprint needed Brainstorm
    before = {c.step for c in bad.ordered() if c.runs == "sequence" and c.flow_order < bad.by_step["8"].flow_order}
    approved = {g.step for g, _ in gates(bad) if g.step in before}
    assert "8" not in [c.step for c in next_to_run(bad, before, approved)]
    assert [(c.name, t.name) for c, t in needs_author_run(bad, before, approved)] == [("Plot Blueprint", "Brainstorm")]
    assert next_to_run(bad, before | {"38.5"}, approved)[0].name == "Plot Blueprint"


def test_the_whole_book_stops_at_every_gate(W):
    """Run the book with two chapters, approving a gate only when the queue has stopped at it."""
    done, approved, stops, chapters = set(), set(), [], (1, 2)
    book_gates = [g for g, _ in gates(W) if not is_chapter_gate(W, g) and not g.gate_when_run]
    lock = next(g for g, _ in gates(W) if is_chapter_gate(W, g))
    per_chapter = [c for c in chapter_loop(W) if c.runs == "per_chapter"]

    def run_book():
        while True:
            nxt = next_to_run(W, done, approved)
            if nxt:
                done.add(nxt[0].step)
                continue
            over = passed_over(W, done, approved)           # nothing flagged the Subtext Check (D65)
            if over:
                done.add(over[0].step)
                continue
            tools = needs_author_run(W, done, approved)
            if tools:                                       # the queue waits for the Author to run a tool (D45)
                done.add(tools[0][1].step)
                stops.append(f"Author runs {tools[0][1].name}")
                continue
            waiting = [g for g in book_gates if g.step in done and g.step not in approved]
            if not waiting:
                return
            approved.add(waiting[0].step)                   # the queue was empty: this is a real stop
            stops.append(waiting[0].gate_after)

    run_book()                                              # everything up to the chapters
    assert "21.2" in approved and "NEW-12" not in done      # the outline is approved; finishing has not started
    for ch in chapters:
        while nxt := next_to_run(W, done, approved, chapter=ch):
            done.add((nxt[0].step, ch))
        assert ("36", ch) not in done                       # the canon update waits for this chapter's lock (FR-FLOW-4)
        approved.add((lock.step, ch))
        stops.append(f"{lock.gate_after} · chapter {ch}")
        while nxt := next_to_run(W, done, approved, chapter=ch):
            done.add((nxt[0].step, ch))
        assert all((c.step, ch) in done for c in per_chapter)
    done.update(c.step for c in per_chapter)                # every chapter has finished each per-chapter step
    approved.add(lock.step)                                 # every chapter is locked
    run_book()
    assert all(c.step in done for c in W.ordered() if c.runs == "sequence")
    assert len(stops) == len(book_gates) + len(chapters) == 29          # + the Book Constructor's conflict gate (D101)
    assert "Author approves the blurb set" in stops                  # + the Blurb Generator (D113)
    assert "Author approves all pricing, offers, ad spend and outward marketing claims" in stops   # + D114
    assert "Author approves the Positioning Bible and resolves every positioning conflict" in stops   # + Positioning (D110)
    assert "Author approves the Media Bible and every promotion to Media Canon" in stops   # + the Media Director (D108)
    assert not any(s.startswith("Author runs") for s in stops)       # no step waits on an on-demand tool
    assert stops[:4] == ["Author confirms manuscript type", "Author approves the genre", "Author picks the pen name",
                         "Author approves the adapted premise"]


def test_planning_runs_ahead_but_drafting_waits_for_the_previous_chapters_lock(W):
    book = {g.step for g, _ in gates(W) if not is_chapter_gate(W, g)}
    done = {c.step for c in W.ordered() if c.runs == "sequence" and c.phase < "K"}
    for _ in range(40):                                     # run chapter 2 as far as it will go
        nxt = next_to_run(W, done, approved=book, chapter=2)
        if not nxt:
            break
        done.add((nxt[0].step, 2))
    assert ("22.5", 2) in done and ("28", 2) in done        # Chapter Brief and Character Notes: planned ahead
    assert ("32", 2) not in done and ("NEW-45", 2) not in done   # Dialogue and First Draft wait (FR-GEN-5)
    held = waiting_on(W, W.by_step["32"], done, approved=book, chapter=2)
    assert [(g.gate_after, ch) for g, ch in held] == [("Chapter lock (Author)", 1)]
    assert "Dialogue" in [c.name for c in next_to_run(W, done, approved=book | {("38", 1)}, chapter=2)]
    held = waiting_on(W, W.by_step["NEW-45"], done, approved=book, chapter=2)
    assert [(g.gate_after, ch) for g, ch in held] == [("Chapter lock (Author)", 1)]


# ---------- D65: the optional Subtext Check and the Canon Change Event ----------

def _up_to(W, step):
    return {c.step for c in W.ordered() if c.flow_order < W.by_step[step].flow_order and c.runs == "sequence"}


def test_the_subtext_check_runs_only_when_the_second_opinion_flags_it(W):
    done = _up_to(W, "NEW-33")
    approved = {g.step for g, _ in gates(W) if g.step in done}
    assert next_to_run(W, done, approved) == []                       # never queued by itself
    assert [c.step for c in passed_over(W, done, approved)] == ["NEW-33"]
    assert [c.step for c in next_to_run(W, done, approved, flagged={"NEW-33"})] == ["NEW-33"]
    assert passed_over(W, done, approved, flagged={"NEW-33"}) == []
    # run or passed over, the Story Bible lock still holds the Outline until the Author approves it
    done.add("NEW-33")
    assert "NEW-34" not in [c.step for c in next_to_run(W, done, approved)]
    assert "NEW-34" in [c.step for c in next_to_run(W, done, approved | {"NEW-33"})]
    assert next_to_run(W, done, approved, chapter=1, flagged={"NEW-33"}) == [] or all(
        c.runs == "per_chapter" for c in next_to_run(W, done, approved, chapter=1, flagged={"NEW-33"}))


def test_a_check_that_runs_when_flagged_reads_one_component_and_its_gate_always_holds(W):
    raw = yaml.safe_load(COMPONENTS_PATH.read_text(encoding="utf-8"))
    sub = next(d for d in raw["components"] if d["step"] == "NEW-33")
    sub["needs"] = ["19.4", "19.3"]
    with pytest.raises(OrderError, match="runs when flagged"):
        validate(raw)
    sub["needs"], sub["gate_when_run"] = ["19.4"], True
    with pytest.raises(OrderError, match="runs when flagged"):
        validate(raw)


def test_a_canon_change_reaches_everything_that_reads_the_bible_and_reopens_its_audit(W):
    reach = [c.step for c in impact_of(W, "19")]
    assert {"19.3", "19.4", "NEW-33", "20", "NEW-32", "30", "33"} <= set(reach)
    assert "19" not in reach and "18" not in reach and "NEW-04" not in reach    # upstream is untouched
    assert [c.step for c in audit_chain(W, "19")] == ["19.3", "19.4", "NEW-33"]


def test_the_author_decision_queue_names_what_holds_the_work(W):
    # the Narrative Director page's Author Decision Queue, in the engine (D68)
    from eos_app.workflow import decision_queue
    done = _up_to(W, "20")                                   # everything before the Outline
    approved = {g.step for g, _ in gates(W) if g.step in done and g.step != "NEW-36"}
    q = decision_queue(W, done, approved)
    assert [(i["kind"], i["step"], i["decision"]) for i in q] == [("gate", "NEW-36", "Blueprint approval (Author)")]
    assert q[0]["label"] == "UNRESOLVED_QUESTION" and q[0]["blocking"] == ["20", "NEW-14"]     # the Outline and Fiction Tropes wait on it
    assert decision_queue(W, done, approved | {"NEW-36"}) == []

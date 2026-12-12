"""Model registry and router: experts per component, lanes, mature routing, and checkers never judging their own
model's text (D22, P8, P10)."""
from collections import Counter
from dataclasses import replace

import pytest

from eos_app.registry import Registry, RegistryError, candidate_name, least_gap, load_models
from eos_app.router import (checker_models, RoutingError, choose_checker, choose_writer, experts, load_routing, route,
                            mature_ok, same_model_report, writer_models)
from eos_app.workflow import load_components

# The pairings the router steps past at each call (P8): a checker whose Primary is also the Primary of a component it
# judges. The restructured Logic Critique page (D79) puts the Logic Check on GPT-6.2 Sol, the lead of the Synopsis and
# Character Arc it judges; its own schema lets Pass 1 run on DeepSeek V4 Pro 0813, and Pass 2 is cross-family. Any
# other pairing still fails. The restructured Emotional Critique page (D100) puts the Chapter Feel Check on Claude Fable
# 5.2, the lead of the chapter writers it judges, as a stateless adversarial audit with cross-model triangulation; the
# router steps past to its comparable, Kimi K3.1 Pro, for each of them.
STEPPED_PAST = ["Logic Check and Synopsis both have GPT-6.2 Sol as Primary",
                "Logic Check and Character Arc both have GPT-6.2 Sol as Primary",
                # D104: Chronology Check 1 leads on GPT-6.2 Sol like the Scene Plan it judges
                "Timeline Check and Scene Plan both have GPT-6.2 Sol as Primary",
                # D103: the Voice and Style Check now leads on Claude Fable 5.2 like the writers it judges
                "Voice and Style Check and First Draft both have Claude Fable 5.2 as Primary",
                "Voice and Style Check and Rewrite both have Claude Fable 5.2 as Primary",
                "Voice and Style Check and Polish both have Claude Fable 5.2 as Primary",
                "Voice and Style Check and Character Interview both have Claude Fable 5.2 as Primary",
                "Voice and Style Check and Dialogue both have Claude Fable 5.2 as Primary",
                "Voice and Style Check and Passage Composer both have Claude Fable 5.2 as Primary",
                "Chapter Feel Check and First Draft both have Claude Fable 5.2 as Primary",
                "Chapter Feel Check and Rewrite both have Claude Fable 5.2 as Primary",
                "Chapter Feel Check and Polish both have Claude Fable 5.2 as Primary",
                "Chapter Feel Check and Dialogue both have Claude Fable 5.2 as Primary",
                "Chapter Feel Check and Passage Composer both have Claude Fable 5.2 as Primary"]


@pytest.fixture(scope="module")
def W():
    return load_components()


@pytest.fixture(scope="module")
def R():
    return load_models()


@pytest.fixture(scope="module")
def RT():
    return load_routing()


def model(R, name):
    return [m for m in R.models if m.name == name][0]


def test_the_registry_holds_every_roster_model_with_a_provider(R):
    # the roster, with the models the three Notion catalogs and the register add (D33)
    # the live roster of 2026-11-25 (418 rows); ElevenLabs is not in it, but the proprietary catalog adds SFX v3
    # 2026-12-05: twelve models of Oct-Dec 2026 from the catalogs, nine on Concentrate AI and three on OpenRouter
    assert Counter(m.provider for m in R.models) == {"Hugging Face": 252, "Featherless AI": 85, "Concentrate AI": 59,
                                                      "OpenRouter": 26, "Unsloth Desktop": 8, "Comfy Cloud": 15,
                                                      "ElevenLabs": 1}        # SFX v3, from the proprietary catalog (2026-11-27)
    assert {m.modality for m in R.models} == {"", "Image", "Video", "Speech", "Music", "Sound"}
    assert len({m.key for m in R.models}) == len(R.models)


def test_mistyped_roster_rows_are_reported_not_guessed(R):
    # corrected in Notion (2026-11-25): three rows that held another model's ID, and a duplicate row removed
    assert sum("listed twice" in p for p in R.problems) == 0
    assert sum("disagree" in p for p in R.problems) == 0


@pytest.mark.parametrize("cell, name", [
    ("GPT-6.1 Sol", "GPT-6.1 Sol"),
    ("MiMo-V2.6-Pro (least-gap — not parity)", "MiMo-V2.6-Pro"),
    ("None genuinely comparable — least-gap: MiMo-V2.6-Pro (not parity)", "MiMo-V2.6-Pro"),
    ("None — open-weight primary (Author, 2026-10-22)", ""),
])
def test_model_cells_are_read_without_their_notes(cell, name):
    assert candidate_name(cell) == name


def test_spellings_from_both_databases_resolve_to_one_model(R):
    assert R.resolve("MiMo-V2.6-Pro (least-gap — not parity)") is R.resolve("MiMo-2.6-Pro") is model(R, "MiMo-V2.6 Pro")
    assert R.resolve("GLM-5.3-Flash") is model(R, "GLM 5.3 Flash")
    assert R.resolve("Kimi  K3") is model(R, "Kimi K3")
    assert least_gap("None genuinely comparable — least-gap: MiMo-V2.6-Pro (not parity)")


def test_every_model_component_has_a_line_of_experts(W, R):
    for c in W.components:
        if c.task_type != "code":
            assert experts(c, R), c.name


def test_experts_run_primary_then_comparable(W, R):
    assert [(s, m.name) for s, m in experts(W.by_step["6.5"], R)] == [("primary", "Claude Fable 5.1"), ("comparable", "Kimi K3")]
    # a lone open-weight primary still gets its catalog pairing as the second expert
    lone = replace(W.by_step["NEW-13"], candidates={"primary": "GLM 5.3 Flash", "comparable": None})
    assert [(s, m.name) for s, m in experts(lone, R)] == [("primary", "GLM 5.3 Flash"), ("fallback", "MiMo V2.6 Flash")]


def test_each_provider_has_its_route(R, RT):
    assert route(model(R, "Venice Uncensored"), RT) == "openrouter"
    assert route(model(R, "GLM 5.3 Flash"), RT) == "concentrate"
    unsloth = [m for m in R.models if m.provider == "Unsloth Desktop"][0]
    assert route(unsloth, RT) == "unsloth_desktop"


def test_a_checker_steps_past_the_model_that_wrote_the_text(W, R, RT):
    canon = W.by_step["19.3"]                     # Canon Check (D64): Gemini 4 Carbon, Kimi K3.1 Pro, then the fallbacks
    assert [m.name for _, m in experts(canon, R)] == ["Gemini 4 Carbon", "Kimi K3.1 Pro", "Muse Wonder", "MiniMax M4",
                                                      "Hy4"]
    assert choose_checker(canon, model(R, "Gemini 4 Carbon"), R, RT).name == "Kimi K3.1 Pro"
    # the Story Bible Builder leads on Gemini 4 Neon: a different model, so the Canon Check keeps its Primary
    assert choose_checker(canon, model(R, "Gemini 4 Neon"), R, RT).name == "Gemini 4 Carbon"


def test_mature_text_both_experts_refused_goes_to_venice(W, R, RT):
    cont = W.by_step["NEW-40"]                   # a per-chapter check whose Mature Fallback is Venice alone
    writer = model(R, "DavidAU/Qwen3.6-27B-F451-AND-TRI-Polar-Ultra-Pro-Writer-Uncensored-Heretic")
    refused = {m.key for _, m in experts(cont, R)}
    assert choose_checker(cont, writer, R, RT, mature=True, refused=refused).name == "Venice Uncensored"
    with pytest.raises(RoutingError):                                # Venice is only for mature text
        choose_checker(cont, writer, R, RT, mature=False, refused=refused)
    # with Venice down, the writer's own Comparable (an uncensored model on Featherless) judges it
    other = choose_checker(cont, writer, R, RT, mature=True, refused=refused, down={model(R, "Venice Uncensored").key})
    assert other.name == writer.comparable and other.ident != writer.ident
    # D104/D105: the Continuity Check now tries its page's local batch lane before Venice
    cont = W.by_step["33"]
    refused = {m.key for _, m in experts(cont, R)}
    assert choose_checker(cont, writer, R, RT, mature=True, refused=refused).name == "Qwen4 35B A3B"


def test_prose_writers_use_genre_fine_tunes_and_mature_text_needs_one(W, R, RT):
    draft = W.by_step["32"]
    assert draft.writes_prose and not W.by_step["33"].writes_prose
    assert choose_writer(draft, R, RT, genre="Epistolary Cookery").name == "Claude Fable 5.2"   # nothing fitted: stand-in
    with pytest.raises(RoutingError, match="no mature-tier model is fitted to Epistolary Cookery"):
        writer_models(draft, R, RT, genre="Epistolary Cookery", mature=True)
    tuned = replace(model(R, "DavidAU/Qwen3.6-27B-F451-AND-TRI-Polar-Ultra-Pro-Writer-Uncensored-Heretic"),
                    genres=("Epistolary Cookery",))
    reg = Registry(R.version, [tuned] + R.models, {**R.by_key, tuned.key: tuned}, [])
    pick = choose_writer(draft, reg, RT, genre="Epistolary Cookery", mature=True)
    assert pick is tuned and route(pick, RT) == "featherless"


def test_no_checker_shares_its_primary_with_what_it_judges(W, R):
    assert same_model_report(W, R) == STEPPED_PAST        # the 9 checkers and Edit Coach swapped (the Author, 2026-10-22)


def test_every_evaluation_component_has_a_mature_fallback_or_an_open_slot(W):
    evaluators = [c for c in W.components if c.is_evaluation]
    assert len(evaluators) == 31                # Act Structure Review (D70), the two Character Changes Log checks (D71),
    # the Structure Check (D78), the Chapter Feel Check (D100)
    assert {c.step for c in evaluators if c.mature_fallback is None} == {"NEW-20", "NEW-25"}   # left open
    # the Canon Check, its Second Opinion and the Subtext Check carry the Canon and Continuity Verification page's dark
    # lane (D64, D65)
    assert {c.step for c in evaluators if c.mature_fallback and c.mature_fallback != "Venice Uncensored"} == {
        "18", "19.3", "19.4", "NEW-33", "NEW-44", "CD-04", "16", "NEW-47", "34", "30", "33"}   # Name Check (D91), Chapter Feel Check (D100)
    assert {c.mature_fallback for c in evaluators if c.mature_fallback} == {"Venice Uncensored", (
        "DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP, Qwen4 35B A3B, "
            "DavidAU/Qwen3.5-40B-Claude-4.6-Opus-Deckard-Heretic-Uncensored-Thinking, Mistral Large 4"), (
        "DavidAU/Qwen3.5-40B-Claude-4.6-Opus-Deckard-Heretic-Uncensored-Thinking, Qwen4 35B A3B, "
            "DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP, Mistral Large 4"), (   # D78 and D82, the pages' order
        "GLM-5.3-FlashX-Legal, MiniMax M4, DavidAU/gemma-4-31B-it-Mystery-Fine-Tune-HERETIC-UNCENSORED-Thinking, "
            "DavidAU/Qwen3.5-40B-Claude-4.6-Opus-Deckard-Heretic-Uncensored-Thinking, Qwen4 35B A3B, Mistral Large 4"), (   # D79
        "DavidAU/Qwen3.5-40B-Claude-4.6-Opus-Deckard-Heretic-Uncensored-Thinking, "
            "DavidAU/gemma-4-31B-it-The-DECKARD-HERETIC-UNCENSORED-Thinking, "
            "DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP, Mistral Large 4"), (   # D91
        "Mistral Large 4, Grok 4.7, Qwen4 35B A3B, DavidAU/Qwen3.5-40B-Claude-4.5-Opus-High-Reasoning-Thinking, "
            "e-n-v-y/L3.3-Electra-R1-70b-Elarablated-v0.1"), (   # D100, the page's dark lane in its order
        "Mistral Large 4, Grok 4.7, Qwen4 35B A3B, DavidAU/Qwen3.5-40B-Claude-4.5-Opus-High-Reasoning-Thinking, "
            "e-n-v-y/L3.3-Electra-R1-70b-Elarablated-v0.1, Venice Uncensored"), (   # D103, ahead of the earlier lane
        "DavidAU/Qwen3.5-27B-Gemini3-Pro-High-Reasoning-Compact-Thinking, DavidAU/Qwen3.5-27B-Claude-4.6-OS-INSTRUCT, "
            "DavidAU/Qwen2.5-7B-Instruct-1M-Thinking-Claude-Gemini-GPT5.2-DISTILL, Qwen4 35B A3B, Venice Uncensored"), (   # D104
        "Qwen4 35B A3B, DavidAU/Qwen2.5-7B-Instruct-1M-Thinking-Claude-Gemini-GPT5.2-DISTILL, "
            "DavidAU/Qwen3.5-27B-Gemini3-Pro-High-Reasoning-Compact-Thinking, Hy4 Flash, "
            "DavidAU/Qwen3.5-27B-Claude-4.6-OS-INSTRUCT, Venice Uncensored")}   # D105, the Check 2 page's local lane
    # the Author's dark lanes (2026-12-05): Idea Intake, Note Taker, Story Pitch, Brainstorm and the five brief writers
    # carry a Mature Fallback too, and the Plot Selector, Target Audience and its re-check (2026-12-06, D44, D46, D47)
    # and Story Setup, the Genre Pack Builder and Synopsis (D48, D49, D50) and the Story Dossier and Story Bible (D53, D54) and the Style Card, Theme Selector and Fiction Tropes (D56, D57, D58) and Worldbuilding and World Picks (D59) and the Outline and the Function Map (D60, D61) and Outline Ledgers (D63) and the Story Advisor (D66) and the Narrative Blueprint (D68) and Act Structure (D70) and the Character Changes Log (D71) and Character Arc (D76) and Arc Beats (D77) and Cast Picks (D80) and Character Type (D81) and Inner Life (D83) and Personality Type (D84) and Character State (D85) and Character Profile (D86) and Character Sheet (D87) and Character Notes (D88) and Character Polish (D89) and the Character Voice Guide (D90) and Polish (D92) and First Draft and Dialogue (D97, D98) and the Passage Composer (D99) and the Book Constructor (D101)
    assert {c.step for c in W.components if c.mature_fallback and not c.is_evaluation} == {
        "0.5", "1", "1.1", "2", "4.1", "5", "9", "10", "11", "13", "15", "19", "20", "20.1", "22.5", "23", "24", "27", "28", "38.5", "29", "31", "NEW-13", "NEW-13.2",
            "25", "NEW-14", "NEW-30", "NEW-31", "NEW-32", "NEW-34", "NEW-38", "36",
            "NEW-42", "NEW-43", "35", "CD-05", "CD-03a", "CD-03b", "27.5", "CD-08", "CD-09", "CD-11", "CD-10", "37", "32", "NEW-45", "NEW-46", "NEW-48",
            "PROP-02",   # D107: the Word Count Estimator's local pipeline lane
            "NEW-49", "40", "NEW-08", "42", "41",   # D108: the Media Director and its text sub-roles (41 on Polish's lane)
            "NEW-50",   # D109: Market Research on its local lane
            "NEW-51",   # D110: the Positioning Moderator on its open-weight lane
            "NEW-09",   # D112: the Sales Pitch on its open-weight and local lane
            "NEW-10", "43",   # D114: the Marketing Director and Marketing Copy on the dark-ad and local lane
            "NEW-52"}   # D115: Creator Outreach on its open-weight cloud and local lane
    assert not any(c.mature_fallback for c in W.components if c.makes_media)


def test_a_writing_component_takes_mature_text_to_its_dark_lane(W, R, RT):
    # Restructured Note-Taker and Brief Generator (the Author, 2026-12-05). The lane's first model is a Hugging Face
    # fine-tune base, which the mature tier never calls, so the next models in the cell take the passage.
    notes = [m.name for m in writer_models(W.by_step["1.1"], R, RT, mature=True)]
    assert notes[:2] == ["DavidAU/gemma-4-31B-it-The-DECKARD-HERETIC-UNCENSORED-Thinking",
                     "DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP"]
    plan = writer_models(W.by_step["27"], R, RT, mature=True)
    assert [m.name for m in plan[:2]] == ["DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP",
                                          "DavidAU/Qwen3.5-27B-Claude-4.6-OS-Auto-Variable-Heretic-Uncensored-Thinking"]
    assert all(mature_ok(m, RT) for m in plan)
    # then the planning models appended in D72, then the 40B Deckard's own Fallback from the database (it is Hugging
    # Face only)
    assert [m.name for m in plan[2:]] == ["DavidAU/gemma-3-12b-it-vl-GLM-4.7-Flash-INSTRUCT-Thinking-Hybrid-Heretic-Uncensored", "DavidAU/Qwen3.5-9B-Claude-4.6-HighIQ-THINKING-HERETIC-UNCENSORED", "DavidAU/Qwen3.5-21B-Claude-4.6-Opus-Deckard-Heretic-Uncensored-Thinking"]
    assert len(plan) == 5                       # no subgenre given, so no genre-fitted models join (D52)
    assert choose_writer(W.by_step["27"], R, RT).name == "GPT-6.2 Sol"            # ordinary text: its own experts


def test_idea_intake_follows_the_braindump_engine(W, R, RT):
    # Restructured Braindump Engine (the Author, 2026-12-05): Mode 1 is the line, Mode 4 the Mature Fallback
    intake = W.by_step["1"]
    assert [m.name for m in writer_models(intake, R, RT)] == ["Claude Fable 5.2", "Qwen4-Max", "MiniMax M4",
                                                              "Qwen4 35B A3B"]
    # the 40B and 42B in the dark lane are Hugging Face fine-tune bases, never called: Fable-Fusion takes it
    dark = writer_models(intake, R, RT, mature=True)
    assert dark[0].name == "DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP"
    assert all(mature_ok(m, RT) for m in dark)


def test_brainstorm_follows_the_brainstorming_engine(W, R, RT):
    # Restructured Brainstorming Engine (the Author, 2026-12-05): controlled lateral divergence is the line
    bs = W.by_step["38.5"]
    assert [m.name for m in writer_models(bs, R, RT)] == ["GPT-6.2 Sol", "DeepSeek V4 Pro 0813", "GPT-6.1 Sol",
                                                          "GLM-5.4"]
    # its three named models are not callable (the 48B and 40B are Hugging Face fine-tune bases, the ERNIE 4.5 37B
    # Brainstorm20x is not in the Abliterated & Uncensored catalog, D36), so D72 appended three that are
    lane = R.resolve_all(bs.mature_fallback)
    assert not any(mature_ok(m, RT) for m in lane[:3])
    assert [m.name for m in lane if mature_ok(m, RT)] == ["DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP", "DavidAU/Qwen3.6-27B-Heretic2-Uncensored-Finetune-Thinking", "DavidAU/LFM2.5-1.2B-Thinking-SuperMinds-7x-Heretic-Uncensored-DISTILL"]
    dark = writer_models(bs, R, RT, mature=True, genre="Gothic Fiction")
    assert dark and all(mature_ok(m, RT) for m in dark)


def test_story_pitch_follows_the_story_pitch_generator(W, R, RT):
    # Restructured Story Pitch Generator (the Author, 2026-12-05): narrative extraction and structural pitches are the line
    sp = W.by_step["5"]
    assert [m.name for m in writer_models(sp, R, RT)] == ["GPT-6.2 Sol", "DeepSeek V4 Pro 0813", "GPT-6.1 Sol",
                                                          "GLM-5.4"]
    # its dark lane: the 40B Deckard is a Hugging Face fine-tune base and Grok 4.7 is not in the Abliterated &
    # Uncensored catalog (D36), so Fable-Fusion on Featherless AI writes the mature pitch, then the 9B Pro-Writer (D72)
    lane = R.resolve_all(sp.mature_fallback)
    assert [m.name for m in lane if mature_ok(m, RT)] == ["DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP", "DavidAU/Qwen3.5-9B-The-Deckard-Pro-Writer-Uncensored-Heretic"]
    dark = writer_models(sp, R, RT, mature=True)
    assert dark[0].name == "DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP"
    assert all(mature_ok(m, RT) for m in dark)


def test_plot_selector_follows_the_plot_selector_page(W, R, RT):
    # Restructured Plot Selector (the Author, 2026-12-06, D44): the THINK Team Lead is the line; the co-leads are recorded
    pp = W.by_step["23"]
    # it picks the book's plot structure once (the Author, 2026-12-06, D45): Structure Fit, after the arc, taken over
    # from Cast and Structure, now Cast Map, which drafts the arc entries on the chosen structure's beats
    cast = W.by_step["14"]
    assert (pp.name, pp.phase, pp.runs, pp.needs) == ("Plot Selector", "G", "sequence", ["13.4", "NEW-30"])
    assert pp.flow_order == cast.flow_order - 1 and "23" in cast.needs and cast.name == "Cast Map"
    assert pp.code == ["structure fit totals", "Kishotenketsu flag"] and cast.code == ["vacancy rule"]
    assert pp.gate_after is None and "structure" in W.by_step["15"].gate_after      # the Author approves it there
    assert [m.name for m in writer_models(pp, R, RT)] == ["GPT-6.2 Sol", "DeepSeek V4 Pro 0813", "GPT-6.1 Sol",
                                                          "GLM-5.4"]
    # its dark lane: the 40B Deckard is Hugging Face only and Qwen4 35B A3B is clean, so Fable-Fusion on
    # Featherless AI goes first (D69), then the two structural models appended in D72
    lane = R.resolve_all(pp.mature_fallback)
    assert [m.name for m in lane if mature_ok(m, RT)] == ["DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP", "DavidAU/gemma-3-12b-it-vl-Gemini-3-Pro-Preview-Heretic-Uncensored-Thinking", "DavidAU/gemma-3-12b-it-vl-Polaris-GLM-4.7-Flash-VAR-Thinking-Instruct-Heretic-Uncensored"]
    dark = writer_models(pp, R, RT, mature=True)
    assert dark[0].name == "DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP"
    assert all(mature_ok(m, RT) for m in dark)


def test_target_audience_follows_the_target_audience_selector(W, R, RT):
    # Restructured Target Audience Selector (the Author, 2026-12-06, D46): the THINK Team Lead replaces GLM 5.3 Flash
    ta = W.by_step["NEW-13"]
    assert [m.name for m in writer_models(ta, R, RT)] == ["GPT-6.2 Sol", "DeepSeek V4 Pro 0813", "GPT-6.1 Sol", "GLM-5.4"]
    # its dark/explicit audit lane: the 40B Deckard is Hugging Face only and Mistral Large 4 is not uncensored, so
    # Fable-Fusion on Featherless AI goes first, then Heretic2 for dark content across shelves (D72)
    lane = R.resolve_all(ta.mature_fallback)
    assert [m.name for m in lane if mature_ok(m, RT)] == ["DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP", "DavidAU/Qwen3.6-27B-Heretic2-Uncensored-Finetune-Thinking"]


def test_genre_pack_builder_follows_the_literary_genre_selector(W, R, RT):
    # Restructured Literary Genre Selector (the Author, 2026-12-06, D48): the THINK Primary Lead replaces GPT-6.1 Sol
    gp = W.by_step["4.1"]
    assert [m.name for m in writer_models(gp, R, RT)] == ["GPT-6.2 Sol", "DeepSeek V4 Pro 0813", "GPT-6.1 Sol", "GLM-5.4"]
    # its dark/uncensored genre audit lane: Fable-Fusion, then Heretic2 for the broadest shelf coverage (D72)
    lane = R.resolve_all(gp.mature_fallback)
    assert [m.name for m in lane if mature_ok(m, RT)] == ["DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP", "DavidAU/Qwen3.6-27B-Heretic2-Uncensored-Finetune-Thinking"]
    # the Author approves the genre at its own gate, before Pen Name and Style reads it (D48)
    assert gp.gate_after == "Author approves the genre" and "4.1" in W.by_step["3"].needs


def test_story_setup_follows_the_manuscript_type_selector(W, R, RT):
    # Restructured Manuscript Type Selector (the Author, 2026-12-06, D49): the THINK Team Lead replaces GPT-6.1 Sol
    ss = W.by_step["2"]
    assert [m.name for m in writer_models(ss, R, RT)] == ["GPT-6.2 Sol", "DeepSeek V4 Pro 0813", "GPT-6.1 Sol", "GLM-5.4"]
    # its dark format-architecture lane: the Deckard is Hugging Face only and Qwen4 35B A3B is clean, so Fable-Fusion
    lane = R.resolve_all(ss.mature_fallback)
    assert [m.name for m in lane[:3]] == ["DavidAU/Qwen3.5-40B-Claude-4.6-Opus-Deckard-Heretic-Uncensored-Thinking",
                                          "Qwen4 35B A3B", "DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP"]
    assert [m.name for m in lane if mature_ok(m, RT)] == ["DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP", "DavidAU/gemma-3-12b-it-vl-Gemini-3-Pro-Preview-Heretic-Uncensored-Thinking", "nightmedia/Qwen3.6-27B-Architect-Polaris2-Fable-B-F451-Tess"]       # two structural models, D72
    assert ss.gate_after == "Author confirms manuscript type"


def test_synopsis_follows_the_synopsis_generator(W, R, RT):
    # Restructured Synopsis Generator (the Author, 2026-12-06, D50): the THINK Team Lead replaces Claude Opus 5.5
    sy = W.by_step["11"]
    assert [m.name for m in writer_models(sy, R, RT)] == ["GPT-6.2 Sol", "DeepSeek V4 Pro 0813", "GPT-6.1 Sol", "GLM-5.4"]
    lane = R.resolve_all(sy.mature_fallback)
    assert [m.name for m in lane if mature_ok(m, RT)] == ["DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP", "DavidAU/Qwen3.6-27B-Heretic2-Uncensored-Finetune-Thinking", "DavidAU/Qwen3.5-9B-Claude-4.6-HighIQ-THINKING-HERETIC-UNCENSORED"]       # D72
    assert sy.gate_after == "Author approves Plot Blueprint and synopsis"


def test_pen_name_and_style_follows_the_pen_name_selector(W, R, RT):
    # Restructured Pen Name Selector (the Author, 2026-12-06, D51): the EXPERIENCE Team Lead replaces Claude Fable 5.1
    pn = W.by_step["3"]
    assert [m.name for m in writer_models(pn, R, RT)] == ["Claude Fable 5.2", "Qwen4-Max", "MiniMax M4", "MiMo-V2.6 Pro"]
    assert pn.mature_fallback is None and pn.gate_after == "Author picks the pen name"


def test_story_dossier_follows_the_story_dossier_scope(W, R, RT):
    # Restructured Story Dossier Scope (the Author, 2026-12-06, D53): the KNOW Team Lead replaces Claude Opus 5.5 / Kimi K3
    sd = W.by_step["9"]
    assert [m.name for m in writer_models(sd, R, RT)][:4] == ["Gemini 4 Carbon", "Kimi K3.1 Pro", "MiniMax M4", "Hy4"]
    # its dark dossier lane: the Deckard is Hugging Face only and Qwen4 35B A3B is clean, so Fable-Fusion
    lane = R.resolve_all(sd.mature_fallback)
    assert [m.name for m in lane][:3] == ["DavidAU/Qwen3.5-40B-Claude-4.6-Opus-Deckard-Heretic-Uncensored-Thinking",
                                          "Qwen4 35B A3B", "DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP"]
    assert [m.name for m in lane if mature_ok(m, RT)] == ["DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP"]
    assert sd.gate_after is None and sd.runs == "cross_cutting"


def test_story_bible_follows_the_story_bible_generator(W, R, RT):
    # Restructured Story Bible Generator (the Author, 2026-12-06, D54): the KNOW Team Lead keeps Gemini 4 Neon and gains
    # Kimi K3.1 Pro, Muse Wonder and MiniMax M4 in place of the least-gap MiMo-V2.6-Pro
    sb = W.by_step["19"]
    assert [m.name for m in writer_models(sb, R, RT)][:4] == ["Gemini 4 Neon", "Kimi K3.1 Pro", "Muse Wonder", "MiniMax M4"]
    lane = R.resolve_all(sb.mature_fallback)
    assert [m.name for m in lane if mature_ok(m, RT)] == ["DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP"]
    # the page's Author Final Canon Lock is the existing gate after the Canon Challenger
    assert sb.gate_after is None and W.by_step["NEW-33"].gate_after == "Story Bible lock (Author)"


def test_style_card_follows_the_literary_style_selector(W, R, RT):
    sc = W.by_step["15"]
    assert [m.name for m in writer_models(sc, R, RT)][:5] == ["Claude Fable 5.2", "Qwen4-Max", "MiMo-V2.6 Pro",
                                                              "MiniMax M4", "GLM-5.4"]
    lane = R.resolve_all(sc.mature_fallback)
    assert [m.name for m in lane][:2] == ["DavidAU/Qwen3.5-40B-Claude-4.6-Opus-Deckard-Heretic-Uncensored-Thinking",
                                          "Qwen4 35B A3B"]
    assert [m.name for m in lane if mature_ok(m, RT)] == ["DavidAU/Qwen3.5-9B-The-Deckard-Pro-Writer-Uncensored-Heretic"]
    assert sc.gate_after == "Author approves cast map, structure, style card"


def test_theme_selector_is_new_and_follows_the_theme_in_literature_selector(W, R, RT):
    ts = W.by_step["NEW-30"]
    assert (ts.name, ts.database_name, ts.phase, ts.runs, ts.swarm, ts.jev) == (
        "Theme Selector", "Theme in Literature Selector", "F", "sequence", "full", "advises")
    assert ts.flow_order == W.by_step["13.4"].flow_order + 1 == W.by_step["23"].flow_order - 1
    assert ts.needs == ["8", "13", "13.2", "13.3", "13.4"] and ts.gate_after == "Author owns the book's themes"
    assert "NEW-30" in W.by_step["23"].needs and "NEW-30" in W.by_step["19"].needs
    assert [m.name for m in writer_models(ts, R, RT)][:5] == ["Claude Fable 5.2", "Qwen4-Max", "MiMo-V2.6 Pro",
                                                              "MiniMax M4", "GLM-5.4"]
    lane = R.resolve_all(ts.mature_fallback)
    assert [m.name for m in lane if mature_ok(m, RT)] == ["DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP"]


def test_fiction_tropes_follows_the_fiction_tropes_generator(W, R, RT):
    ft = W.by_step["NEW-14"]
    assert [m.name for m in writer_models(ft, R, RT)][:4] == ["GPT-6.2 Sol", "DeepSeek V4 Pro 0813", "GPT-6.1 Sol", "GLM-5.4"]
    lane = R.resolve_all(ft.mature_fallback)
    assert lane[0].name == "DavidAU/Qwen3.5-40B-RoughHouse-Claude-4.6-Opus-Polar-Deckard-Uncensored-Heretic-Thinking"
    assert [m.name for m in lane if mature_ok(m, RT)] == ["DavidAU/Rocinante-X-12B-v1-Heretic-Uncensored"]
    assert ft.gate_after is None and ft.swarm == "full" and {"5", "NEW-13", "19"} <= set(ft.needs)


def test_worldbuilding_and_world_picks_follow_the_worldbuilding_selector(W, R, RT):
    # the restructured Worldbuilding Selector (2026-12-06, D59): one KNOW line for the book's world and the chapter picks
    for step in ("10", "25"):
        c = W.by_step[step]
        assert [m.name for m in writer_models(c, R, RT)][:4] == ["Gemini 4 Carbon", "Kimi K3.1 Pro", "MiniMax M4", "Hy4"]
        lane = R.resolve_all(c.mature_fallback)
        assert [m.name for m in lane][:2] == ["DavidAU/Qwen3-VL-32B-Gemini-Heretic-Uncensored-Thinking", "Qwen4 35B A3B"]
        assert [m.name for m in lane if mature_ok(m, RT)] == [
            "DavidAU/Qwen3-VL-32B-Gemini-Heretic-Uncensored-Thinking",
            "DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP"]
    wb, picks = W.by_step["10"], W.by_step["25"]
    assert (wb.runs, picks.runs) == ("sequence", "per_chapter") and wb.needs == ["14", "6"]
    assert W.by_step["10.5"].gate_after is not None          # the Author approves the world at the existing gate


def test_outline_follows_the_outline_generator(W, R, RT):
    # the restructured Outline Generator (2026-12-06, D60) and Narrative Outliner (2026-12-07, D62): a THINK
    # compiler, not an ideation step; D62 left the routed line and the dark lane as they were
    outline = W.by_step["20"]
    assert [m.name for m in writer_models(outline, R, RT)] == ["GPT-6.2 Sol", "DeepSeek V4 Pro 0813", "GPT-6.1 Sol",
                                                               "GLM-5.4"]
    lane = R.resolve_all(outline.mature_fallback)
    assert [m.name for m in lane][:2] == ["DavidAU/Qwen3.5-40B-Claude-4.6-Opus-Deckard-Heretic-Uncensored-Thinking",
                                          "Qwen4 35B A3B"]
    # the 40B Deckard is Hugging Face only and Qwen4 35B A3B is clean, so Fable Fusion takes mature text,
    # then the 40B Deckard's own Fallback from the database
    assert [m.name for m in writer_models(outline, R, RT, mature=True)] == [
        "DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP",
        "DavidAU/Qwen3.5-21B-Claude-4.6-Opus-Deckard-Heretic-Uncensored-Thinking"]
    # D63: the page's upstream inputs: Story Setup (Narrative Builder and Manuscript Type), the Genre Pack, Plot Blueprint,
    # the approved act structure (Act Structure since D70), the Function Map, the Story Bible and its lock
    assert outline.needs == ["2", "4.1", "8", "NEW-38", "NEW-31", "19", "19.4", "NEW-34"] and outline.runs == "sequence"
    assert W.by_step["23"].flow_order < outline.flow_order < W.by_step["22.5"].flow_order


def test_outline_runs_in_two_phases_and_the_author_locks_it_before_chapters(W, R, RT):
    # the Narrative Outliner applied (2026-12-07, D63): Outline is Phase 1 (macro arc, state transitions, 10-gate
    # audit); Outline Ledgers is Phase 2, the page's MEASURE lane, emitting the 10-ledger package right after it
    ledgers, outline = W.by_step["NEW-32"], W.by_step["20"]
    assert (ledgers.name, ledgers.phase, ledgers.runs, ledgers.needs) == ("Outline Ledgers", "J", "sequence", ["20"])
    assert ledgers.flow_order == outline.flow_order + 1 and ledgers.gate_after is None
    assert [m.name for m in writer_models(ledgers, R, RT)] == ["GPT-6.2 Sol", "Muse Ember", "Hy4 Flash", "GPT-6 Luna",
                                                               "Solar Mini 4"]
    # serializing a dark outline must not be refused: it carries the Outliner's own dark lane
    assert ledgers.mature_fallback == outline.mature_fallback
    assert writer_models(ledgers, R, RT, mature=True) == writer_models(outline, R, RT, mature=True)
    # the outline steps after it read the package, not Phase 1
    assert all(W.by_step[s].needs == ["NEW-32"] for s in ("20.2", "22"))
    assert W.by_step["20.1"].needs == ["NEW-32", "13", "13.4"]   # Arc Beats also reads the arc spec and setbacks (D77)
    # the lock: the audited, revised outline, after the Scorecard and before the chapter stage
    rev = W.by_step["21.2"]
    assert rev.gate_after == "Outline lock (Author)"
    assert W.by_step["21.1"].flow_order < rev.flow_order < W.by_step["22.6"].flow_order < W.by_step["22.5"].flow_order
    assert not any(c.gate_after for c in W.ordered() if outline.flow_order <= c.flow_order < rev.flow_order)


def test_function_map_is_new_and_follows_the_narrative_function_formulator(W, R, RT):
    # the restructured Narrative Function Formulator (2026-12-07, D61): no component did this work, so it is built.
    # It runs at design time, once plot, arcs, cast, structure, world and themes exist and before the Story Bible
    fm = W.by_step["NEW-31"]
    assert (fm.name, fm.database_name, fm.phase, fm.runs) == ("Function Map", "Narrative Function Formulator", "I",
                                                             "sequence")
    assert fm.needs == ["8", "13.4", "14", "23", "10.5", "NEW-30"] and fm.gate_after is None
    assert W.by_step["19.2"].flow_order < fm.flow_order < W.by_step["19"].flow_order
    assert "NEW-31" in W.by_step["19"].needs and "NEW-31" in W.by_step["20"].needs
    assert [m.name for m in writer_models(fm, R, RT)] == ["GPT-6.2 Sol", "DeepSeek V4 Pro 0813", "GPT-6.1 Sol", "GLM-5.4"]
    assert [m.name for m in writer_models(fm, R, RT, mature=True)][0] == (
        "DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP")


def test_target_audience_has_a_live_comp_check_and_a_post_draft_recheck(W, R, RT):
    # the Author switched on the Target Audience Selector's live comp lane and its re-run (2026-12-06, D47)
    comps, recheck = W.by_step["NEW-13.1"], W.by_step["NEW-13.2"]
    assert (comps.name, comps.runs, comps.flow_order, comps.needs) == ("Audience Comp Check", "on_demand", None, ["NEW-13"])
    assert [(m.name, m.provider) for m in writer_models(comps, R, RT)] == [("Sonar Deep Research", "OpenRouter"),
                                                                          ("Gemini 4 Carbon", "Concentrate AI"),
                                                                          ("Kimi K3.1 Pro", "Concentrate AI")]
    # the re-check runs on every book once the last chapter is summarized, first in Finishing, on the 1M-context lane
    # and on the Book Constructor's assembled book (D101)
    assert (recheck.name, recheck.runs, recheck.phase, recheck.needs) == ("Audience Re-check", "sequence", "M",
                                                                         ["36.5", "NEW-48"])
    assert recheck.flow_order == W.by_step["NEW-12"].flow_order - 1
    assert [m.name for m in writer_models(recheck, R, RT)] == ["Gemini 4 Carbon", "Kimi K3.1 Pro", "MiniMax M4", "Hy4"]
    # the sales family reads the updated Reader Contract
    assert "NEW-13.2" in W.by_step["40"].needs and "NEW-13.2" in W.by_step["NEW-09"].needs
    assert [m.name for m in R.resolve_all(recheck.mature_fallback) if mature_ok(m, RT)] == [
        "DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP"]


def test_comp_check_verifies_the_pitch_comps_live(W, R, RT):
    # the Author switched on the Story Pitch Generator's live comp lane (2026-12-05, D41): its own component, on demand
    cc = W.by_step["5.1"]
    assert cc.name == "Comp Check" and cc.runs == "on_demand" and cc.flow_order is None and cc.needs == ["5"]
    assert [(m.name, m.provider) for m in writer_models(cc, R, RT)] == [("Sonar Deep Research", "OpenRouter"),
                                                                       ("Gemini 4 Carbon", "Concentrate AI"),
                                                                       ("Kimi K3.1 Pro", "Concentrate AI")]
    assert cc.mature_fallback is None


def test_pitch_voice_and_pitch_check_carry_the_pitch_generators_other_lanes(W, R, RT):
    # the Author switched on the voice-forward lane and the integrity audit (2026-12-05, D42)
    voice, check = W.by_step["5.2"], W.by_step["5.3"]
    assert (voice.name, check.name) == ("Pitch Voice", "Pitch Check")
    assert voice.runs == "on_demand" and voice.flow_order is None and voice.needs == ["5"]
    # Pitch Check runs after every Story Pitch (the Author, 2026-12-06, D43): right after it, before Conflict Scoring
    assert check.runs == "sequence" and check.needs == ["5"]
    assert check.flow_order == W.by_step["5"].flow_order + 1 == W.by_step["6"].flow_order - 1
    assert [m.name for m in writer_models(voice, R, RT)] == ["Claude Fable 5.2", "Qwen4-Max", "MiniMax M4", "MiMo-V2.6 Pro"]
    assert voice.mature_fallback is None                       # mature pitches stay with Story Pitch's dark lane
    assert check.judges == ["5", "5.2"] and check.mature_fallback == "Venice Uncensored"
    assert [m.name for m in checker_models(check, R, RT)][:2] == ["Gemini 4 Carbon", "Kimi K3.1 Pro"]


def test_fact_base_follows_the_research_intelligence_engine(W, R, RT):
    # Restructured Narrative Research Intelligence Engine (the Author, 2026-12-05): the KNOW lead is the line
    fb = W.by_step["NEW-03"]
    assert [m.name for m in writer_models(fb, R, RT)] == ["Gemini 4 Carbon", "Kimi K3.1 Pro", "MiniMax M4", "Hy4"]
    assert fb.mature_fallback is None


def test_web_research_is_live_web_discovery_on_its_own(W, R, RT):
    # the Author lifted D13's no-web rule for research (2026-12-05, D39): Layer 2 is a component of its own
    web = W.by_step["NEW-03.1"]
    assert web.name == "Web Research" and web.runs == "cross_cutting" and web.flow_order is None and web.needs == []
    line = writer_models(web, R, RT)
    assert [(m.name, m.provider) for m in line] == [("Sonar Deep Research", "OpenRouter"),
                                                    ("Gemini 4 Carbon", "Concentrate AI"),
                                                    ("Kimi K3.1 Pro", "Concentrate AI")]
    # the search runs at the provider: the app's outbound calls stay on its model providers (§6.9)
    assert {m.provider for m in line} <= set(RT.general_providers)


def test_note_taker_sync_follows_the_note_taker(W, R, RT):
    sync = W.by_step["1.2"]
    assert sync.name == "Note Taker Sync" and sync.needs == ["1.1"] and sync.flow_order is None
    assert [m.name for m in writer_models(sync, R, RT)] == ["GPT-6.2 Sol", "Muse Ember", "Hy4 Flash", "GLM-5.4"]


def test_editing_tools_run_on_their_own_experts_not_the_genre_fine_tunes(W, R, RT):
    proof, reports, coach = W.by_step["NEW-15"], W.by_step["NEW-16"], W.by_step["NEW-17"]
    assert proof.category == coach.category == "Prose Writing" and not proof.writes_prose
    assert [m.name for m in writer_models(proof, R, RT, genre="Space Opera")] == ["GPT-6 Luna", "GLM 5.3 Flash"]
    assert reports.task_type == "code" and reports.candidates is None
    assert choose_checker(coach, model(R, "Claude Fable 5.1"), R, RT).name == "Kimi K3"    # never on the drafting model


def test_media_components_use_media_models_through_their_providers(W, R, RT):
    cover, narration = W.by_step["NEW-22"], W.by_step["NEW-24"]
    # D108: FLUX.2 Pro leads the cover render, Ideogram v4 sets the title lettering, then the page's stand-ins
    assert cover.makes_media and [m.name for m in writer_models(cover, R, RT)] == [
        "FLUX.2 Pro", "Ideogram v4: Text to Image", "Nano Banana Pro", "GPT Image 2", "Z-Image-Turbo Text to Image",
        "Qwen-Image: Text to Image"]
    assert [route(m, RT) for m in writer_models(cover, R, RT)] == ["comfy_cloud"] * 3 + ["openrouter"] + ["comfy_cloud"] * 2
    # narration (D108): Gemini 3.1 Flash TTS Preview, Fish Audio S2 Pro for full cast, Chatterbox (ElevenLabs left the roster)
    assert [route(m, RT) for m in writer_models(narration, R, RT)] == ["openrouter", "openrouter", "featherless"]


def test_mature_media_runs_only_on_open_models_on_comfy_cloud(W, R, RT):
    assert [m.name for m in writer_models(W.by_step["NEW-26"], R, RT, mature=True)] == [
        "Wan 3.0: Text to Video", "LTX-2.5: Text to Video"]
    assert [m.name for m in writer_models(W.by_step["NEW-22"], R, RT, mature=True)] == [
        "Z-Image-Turbo Text to Image", "Qwen-Image: Text to Image"]
    assert [m.name for m in writer_models(W.by_step["NEW-24"], R, RT, mature=True)] == ["Chatterbox"]
    assert [m.name for m in writer_models(W.by_step["NEW-18"], R, RT, mature=True)] == [
        "Qwen-Image: Text to Image", "Z-Image-Turbo Text to Image"]           # FLUX.2 Pro is not open-weight


def test_sound_effects_leads_with_stable_audio_and_mature_work_stays_on_the_open_one(W, R, RT):
    sfx = W.by_step["NEW-28"]
    assert [m.name for m in writer_models(sfx, R, RT)] == ["Stable Audio 2.5: Text to Audio",
                                                          "Stability Audio 2.5: Audio Inpainting",
                                                          "ElevenLabs SFX v3"]   # the Fallback off Comfy Cloud
    assert [m.name for m in writer_models(sfx, R, RT, mature=True)] == ["Stable Audio 2.5: Text to Audio"]


def test_music_leads_with_lyria_and_keeps_an_open_model_for_mature_work(W, R, RT):
    music = W.by_step["NEW-27"]
    assert [m.name for m in writer_models(music, R, RT)] == ["Lyria 3 Pro Preview", "MiniMax Music 3: Text to Music",
                                                            "ACE-Step 1.5 Music Generation AIO"]
    assert [route(m, RT) for m in writer_models(music, R, RT)] == ["openrouter", "comfy_cloud", "comfy_cloud"]
    assert [m.name for m in writer_models(music, R, RT, mature=True)] == ["ACE-Step 1.5 Music Generation AIO"]


def test_media_checkers_run_on_omni_models(W, R, RT):
    for step in ("NEW-20", "NEW-25"):
        assert [m.name for _, m in experts(W.by_step[step], R)] == ["Qwen3.8 Omni Flash", "MiMo V2.6 Flash", "Nemotron 3 Nano Omni"]
        assert [m.provider for m in checker_models(W.by_step[step], R, RT)][:2] == ["Concentrate AI", "OpenRouter"]


def test_media_is_called_on_comfy_cloud_first(W, R, RT):
    # the Author, 2026-11-25: a media model's Comfy Cloud version first, then Concentrate AI, then OpenRouter
    assert [m.provider for m in writer_models(W.by_step["NEW-18"], R, RT)] == ["Comfy Cloud"] * 3
    assert writer_models(W.by_step["NEW-18"], R, RT)[0].name == "FLUX.2 Pro"
    reg, twin = also_on(R, "GPT Image 2", "Comfy Cloud", "GPT Image 2")       # were it listed on Comfy Cloud too
    ms = writer_models(W.by_step["NEW-22"], reg, RT)
    assert ms[ms.index(twin) + 1] is model(R, "GPT Image 2")                  # its Comfy Cloud twin goes first


def test_an_open_mature_fallback_stops_mature_judging_with_a_reason(W, R, RT):
    vcc = W.by_step["NEW-20"]
    assert set(vcc.judges) >= {"NEW-18", "NEW-22", "NEW-26"}
    refused = {m.key for _, m in experts(vcc, R)}
    with pytest.raises(RoutingError, match="still open"):
        choose_checker(vcc, model(R, "GPT Image 2"), R, RT, mature=True, refused=refused)


# ---------- corrections of 2026-11-12 (fixes plan B1, B2, B4, B9, B10) ----------

def also_on(R, name, provider, model_id):
    """The registry with one more roster row: the same model on a second provider."""
    m = model(R, name)
    twin = replace(m, key=f"{provider.lower().replace(' ', '-')}-{model_id}", provider=provider, model_id=model_id)
    return Registry(R.version, R.models + [twin], {**R.by_key, twin.key: twin}, []), twin


def test_a_model_with_no_provider_id_is_never_chosen(W, R, RT):
    cover = W.by_step["NEW-22"]
    assert choose_writer(cover, R, RT).name == "FLUX.2 Pro"
    assert choose_writer(cover, R, RT, down={model(R, "FLUX.2 Pro").key}).name == "Ideogram v4: Text to Image"
    no_id = [replace(m, model_id="") if m.name in ("Ideogram v4: Text to Image", "Nano Banana Pro",
                                                    "Z-Image-Turbo Text to Image", "Qwen-Image: Text to Image") else m
             for m in R.models]
    reg = Registry(R.version, no_id, {m.key: m for m in no_id}, [])
    down = {model(R, "FLUX.2 Pro").key, model(R, "GPT Image 2").key}
    with pytest.raises(RoutingError, match="Ideogram v4: Text to Image has no provider model ID yet"):
        choose_writer(cover, reg, RT, down=down)


def test_an_outage_is_met_by_the_same_model_on_another_provider_first(W, R, RT):
    tropes = W.by_step["6.5"]                               # Character Pool Match: Claude Fable 5.1, then Kimi K3, on Concentrate AI
    with pytest.raises(RoutingError, match="Concentrate AI, which is down"):
        choose_writer(tropes, R, RT, down_providers={"Concentrate AI"})
    reg, twin = also_on(R, "Claude Fable 5.1", "OpenRouter", "anthropic/claude-fable-5.1")
    assert [(m.name, m.provider) for m in writer_models(tropes, reg, RT)] == [
        ("Claude Fable 5.1", "Concentrate AI"), ("Claude Fable 5.1", "OpenRouter"), ("Kimi K3", "Concentrate AI")]
    assert choose_writer(tropes, reg, RT).provider == "Concentrate AI"
    assert choose_writer(tropes, reg, RT, down_providers={"Concentrate AI"}) is twin      # same model, other route


def test_a_checker_never_judges_its_own_model_on_another_route(W, R, RT):
    canon = W.by_step["19.3"]                               # Gemini 4 Carbon, Kimi K3.1 Pro, ... (D64)
    reg, twin = also_on(R, "Gemini 4 Carbon", "OpenRouter", "google/gemini-4-carbon")
    assert twin.ident == model(R, "Gemini 4 Carbon").ident and twin.key != model(R, "Gemini 4 Carbon").key
    assert choose_checker(canon, twin, reg, RT).name == "Kimi K3.1 Pro"                       # the writer's model, skipped
    assert choose_checker(canon, model(R, "Kimi K3.1 Pro"), reg, RT, down_providers={"Concentrate AI"}) is twin


def test_a_tagged_fine_tune_leads_and_the_components_experts_stay_as_the_safety_net(W, R, RT):
    draft = W.by_step["32"]
    tuned = replace(model(R, "DavidAU/Qwen3.6-27B-F451-AND-TRI-Polar-Ultra-Pro-Writer-Uncensored-Heretic"),
                    genres=("Epistolary Cookery",))
    others = [m for m in R.models if m.ident != tuned.ident]                 # the same model on no other route
    reg = Registry(R.version, [tuned] + others, {m.key: m for m in [tuned] + others}, [])
    assert [m.name for m in writer_models(draft, reg, RT, genre="Epistolary Cookery")] == [tuned.name, "Claude Fable 5.2",
                                                                                              "Kimi K3.1 Pro", "Qwen4-Max", "MiMo-V2.6 Pro", "MiniMax M4",
                                                                                              "Qwen4 35B A3B"]
    assert choose_writer(draft, reg, RT, genre="Epistolary Cookery", down={tuned.key}).name == "Claude Fable 5.2"
    assert writer_models(draft, reg, RT, genre="Epistolary Cookery", mature=True) == [tuned]   # never the stand-ins


def test_a_model_on_a_provider_outside_the_lane_is_not_called(W, R, RT):
    tropes = W.by_step["6.5"]                               # Character Pool Match
    moved = [replace(m, provider="Hugging Face") if m.name == "Kimi K3" else m for m in R.models]
    reg = Registry(R.version, moved, {m.key: m for m in moved}, [])
    assert [m.name for m in writer_models(tropes, reg, RT)] == ["Claude Fable 5.1"]           # Kimi K3 left the general lane
    moved = [replace(m, provider="Hugging Face") if m.name in ("Kimi K3", "Claude Fable 5.1") else m for m in R.models]
    with pytest.raises(RoutingError, match="general-lane provider"):
        writer_models(tropes, Registry(R.version, moved, {m.key: m for m in moved}, []), RT)


def test_a_media_component_only_takes_models_that_make_what_it_makes(W, R, RT):
    cover = W.by_step["NEW-22"]
    assert cover.modality == "Image" and W.by_step["NEW-27"].modality == "Music"
    with pytest.raises(RoutingError, match="makes music, but FLUX.2 Pro makes image"):
        writer_models(replace(cover, modality="Music"), R, RT)


def test_two_models_that_read_alike_are_told_apart_or_refused(R):
    assert R.resolve("Command A").provider == "Concentrate AI" and R.resolve("Command A+").provider == "OpenRouter"
    assert R.resolve("command-a") is R.resolve("Command A")                                   # an exact provider ID
    with pytest.raises(RegistryError, match="could mean Command A or Command A\\+"):
        R.resolve("CommandA")


def test_a_cell_may_list_several_models():
    """Narrative Components cells can list more than one model ('Gemini 4 Carbon, Claude Fable 5.2'); each is an
    expert under that cell's slot, in the cell's order, and a model named twice is used once."""
    from eos_app.registry import split_cell
    assert split_cell("Gemini 4 Carbon, Claude Fable 5.2") == ["Gemini 4 Carbon", "Claude Fable 5.2"]
    assert split_cell("MiMo-V2.6-Pro (least-gap, not parity)") == ["MiMo-V2.6-Pro (least-gap, not parity)"]
    wf, reg = load_components(), load_models()
    line = experts(wf.by_name["Proofread"], reg)
    assert [(s, m.name) for s, m in line][:2] == [("primary", "Gemini 4 Carbon"), ("primary", "Claude Fable 5.2")]
    music = [m.name for _, m in experts(wf.by_name["Music"], reg)]
    assert len(music) == len(set(music))


def test_the_last_four_writers_have_checkers(W):
    """Voice and Style Check judges the character interview and the proof corrections (voice kept, nothing
    rewritten); Narration Check, on audio-reading models, judges the music and the sound effects."""
    assert {"38.3", "NEW-05b"} <= set(W.by_name["Voice and Style Check"].judges)
    assert {"NEW-24", "NEW-27", "NEW-28"} <= set(W.by_name["Narration Check"].judges)



NEW_MODELS = {   # the Author's assignment of 2026-12-05; IDs read from concentrate.ai/models and OpenRouter's list
    "MiniMax M4": ("Concentrate AI", "minimax-m4"), "GLM-5.4": ("Concentrate AI", "glm-5.4"),
    "GPT-6.2 Sol": ("Concentrate AI", "gpt-6.2-sol"), "GPT-6.2 Astra": ("Concentrate AI", "gpt-6.2-astra"),
    "Qwen4-Max": ("Concentrate AI", "qwen4-max"), "Muse Ember": ("Concentrate AI", "muse-ember"),
    "Hy4": ("Concentrate AI", "hy4"), "GLM-5.3-FlashX-Legal": ("Concentrate AI", "glm-5.3-flashx-legal"),
    "MiniMax M3.1 Flash": ("Concentrate AI", "minimax-m3-1-flash"),
    "Amazon Ergo": ("OpenRouter", "amazon/ergo-1.0"), "Qwen4 35B A3B": ("OpenRouter", "qwen/qwen4-35b-a3b"),
    "Hy4 Flash": ("OpenRouter", "tencent/hy4-flash")}


def test_the_oct_dec_2026_models_are_served_where_the_author_assigned_them(R, RT):
    for name, (provider, model_id) in NEW_MODELS.items():
        rows = [m for m in R.models if m.name == name]
        assert [(m.provider, m.model_id) for m in rows] == [(provider, model_id)], name
        assert route(rows[0], RT) == ("concentrate" if provider == "Concentrate AI" else "openrouter")


def test_canon_check_and_second_opinion_follow_canon_and_continuity_verification(W, R, RT):
    # the restructured Canon and Continuity Verification page (2026-12-07, D64): Stage 1, the KNOW Primary Verifier, is
    # the Canon Check; Stage 2, the cross-family THINK Adversarial Challenger, is the Canon Second Opinion
    check, second, bible = W.by_step["19.3"], W.by_step["19.4"], W.by_step["19"]
    assert [m.name for m in checker_models(second, R, RT)] == ["GPT-6.2 Sol", "DeepSeek V4 Pro 0813", "GPT-6.1 Sol",
                                                               "GLM-5.4"]
    # the challenger is cross-family to what it judges: the Canon Check and the Story Bible Builder lead on Gemini 4
    for step in second.judges:
        writer = experts(W.by_step[step], R)[0][1]
        assert writer.name.startswith("Gemini 4") and choose_checker(second, writer, R, RT).name == "GPT-6.2 Sol"
    # one dark lane for both, the bible's own: Fable Fusion (uncensored best-fit) first once every expert refused
    assert check.mature_fallback == second.mature_fallback == bible.mature_fallback
    for judge in (check, second):
        writer = experts(bible, R)[0][1]
        refused = {m.key for m in checker_models(judge, R, RT)}
        assert choose_checker(judge, writer, R, RT, mature=True, refused=refused).name == (
            "DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP")
    # the lock moved after the optional Subtext Check (D65), still before the Outline
    assert second.gate_after is None and check.gate_after is None
    assert W.by_step["NEW-33"].gate_after == "Story Bible lock (Author)"
    assert second.flow_order == check.flow_order + 1 == W.by_step["NEW-33"].flow_order - 1 < W.by_step["20"].flow_order


def test_subtext_check_and_the_chapter_checks_follow_canon_and_continuity_verification(W, R, RT):
    # D65: Stage 2b of Canon and Continuity Verification is the Subtext Check, after the Second Opinion
    sub, second = W.by_step["NEW-33"], W.by_step["19.4"]
    assert (sub.name, sub.database_name, sub.runs, sub.phase) == ("Subtext Check", "Canon Exception Adjudicator",
                                                                   "when_flagged", "I")
    assert [m.name for m in checker_models(sub, R, RT)] == ["Claude Fable 5.2", "Qwen4-Max", "MiniMax M4",
                                                            "MiMo-V2.6 Pro"]
    for step in sub.judges:                                  # nothing it judges leads on its models (P8)
        writer = experts(W.by_step[step], R)[0][1]
        assert choose_checker(sub, writer, R, RT).name == "Claude Fable 5.2"
    assert sub.mature_fallback == second.mature_fallback == W.by_step["19.3"].mature_fallback
    assert same_model_report(W, R) == STEPPED_PAST
    # the arithmetic checks are code: on the Bible, the scene briefs and the draft, each read against the Bible
    label = "dates, ages, elapsed time, travel math and entity IDs"
    for step in ("19.3", "30", "33"):
        assert label in W.by_step[step].code and "19" in W.by_step[step].needs


def test_story_advisor_follows_the_narrative_director(W, R, RT):
    # the restructured Narrative Director / Structural Orchestrator page (2026-12-07, D66): the Executive THINK lead
    adv = W.by_step["0.5"]
    assert (adv.name, adv.database_name, adv.runs) == ("Story Advisor", "Narrative Director (advisory)", "cross_cutting")
    assert [m.name for m in writer_models(adv, R, RT)] == ["GPT-6.2 Sol", "DeepSeek V4 Pro 0813", "GPT-6.1 Sol",
                                                           "GLM-5.4"]
    assert adv.mature_fallback.split(", ") == [
        "DavidAU/Qwen3.5-40B-Claude-4.6-Opus-Deckard-Heretic-Uncensored-Thinking", "Qwen4 35B A3B",
        "DavidAU/Qwen3-48B-A4B-Savant-Commander-Distill-12X-Closed-Open-Heretic-Uncensored"]
    # none of the lane can take mature text (two Hugging Face bases and a clean local model), so the mature tier's
    # own writers do
    assert [m.name for m in writer_models(adv, R, RT, mature=True)] == [
        "DavidAU/Qwen3.5-21B-Claude-4.6-Opus-Deckard-Heretic-Uncensored-Thinking",
        "DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP"]
    # it advises and never settles: the Author's calls stay the Author's (safeguard 1)
    assert adv.jev == "advises" and adv.gate_after is None and not adv.needs


def test_story_setup_already_carries_the_narrative_builders_line(W, R, RT):
    # the restructured Narrative Builder page (2026-12-07, D67): the Narrative Builder half of Story Setup already has
    # the page's THINK line and its dark lane in the Author's order, so nothing is rerouted
    setup = W.by_step["2"]
    assert setup.database_name == "Narrative Builder + Manuscript Type"
    assert [m.name for m in writer_models(setup, R, RT)] == ["GPT-6.2 Sol", "DeepSeek V4 Pro 0813", "GPT-6.1 Sol",
                                                             "GLM-5.4"]
    assert setup.mature_fallback.split(", ")[:3] == [
        "DavidAU/Qwen3.5-40B-Claude-4.6-Opus-Deckard-Heretic-Uncensored-Thinking", "Qwen4 35B A3B",
        "DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP"]
    # Story Setup stays at intake; the page's causal Blueprint is a component of its own since D68
    assert setup.flow_order < W.by_step["8"].flow_order < W.by_step["19"].flow_order < W.by_step["20"].flow_order


def test_narrative_blueprint_is_built_after_the_bible_lock_and_checked_before_the_outline(W, R, RT):
    # the Narrative Builder page applied (2026-12-07, D68): Construct, Attack and Validate, Experience-Test, Approve
    bp, canon, feel, outline = (W.by_step[s] for s in ("NEW-34", "NEW-35", "NEW-36", "20"))
    lock = W.by_step["NEW-33"]
    assert lock.flow_order + 1 == bp.flow_order == canon.flow_order - 1 == feel.flow_order - 2 == outline.flow_order - 5
    assert {"8", "NEW-31", "19", "NEW-33", "NEW-04"} <= set(bp.needs) and "NEW-34" in outline.needs
    assert [m.name for m in writer_models(bp, R, RT)] == ["GPT-6.2 Sol", "DeepSeek V4 Pro 0813", "GPT-6.1 Sol",
                                                          "GLM-5.4"]
    assert bp.mature_fallback == W.by_step["2"].mature_fallback
    # the page's Logic Critique leads on the Blueprint's own model, so the attack runs on the canon line (P8)
    writer = experts(bp, R)[0][1]
    assert choose_checker(canon, writer, R, RT).name == "Gemini 4 Carbon"
    assert choose_checker(feel, writer, R, RT).name == "Claude Fable 5.2"
    assert "dates, ages, elapsed time, travel math and entity IDs" in canon.code
    assert feel.gate_after == "Blueprint approval (Author)" and canon.gate_after is None and bp.gate_after is None
    assert same_model_report(W, R) == STEPPED_PAST


def test_the_story_advisor_never_certifies_itself(W, R, RT):
    # the Narrative Director page's Safeguard 5 applied (D68): an independent KNOW check on the Advisor's work
    chk, adv = W.by_step["NEW-37"], W.by_step["0.5"]
    assert chk.judges == ["0.5"] and chk.runs == adv.runs == "cross_cutting" and chk.flow_order is None
    assert choose_checker(chk, experts(adv, R)[0][1], R, RT).name == "Gemini 4 Carbon"
    assert "dates, ages, elapsed time, travel math and entity IDs" in chk.code


def test_plot_selector_keeps_the_plot_structure_and_its_dark_lane(W, R, RT):
    # the restructured Act Structure Recommender page (2026-12-07, D69): the Plot Selector keeps the THINK line and
    # the dark lane takes the Author's order; since D70 the act architecture is a component of its own
    pp = W.by_step["23"]
    assert [m.name for m in writer_models(pp, R, RT)] == ["GPT-6.2 Sol", "DeepSeek V4 Pro 0813", "GPT-6.1 Sol",
                                                          "GLM-5.4"]
    assert pp.mature_fallback.split(", ")[:3] == [
        "DavidAU/Qwen3.5-40B-Claude-4.6-Opus-Deckard-Heretic-Uncensored-Thinking", "Qwen4 35B A3B",
        "DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP"]
    assert same_model_report(W, R) == STEPPED_PAST


def test_act_structure_runs_after_the_blueprint_approval_and_the_author_approves_it_before_the_outline(W, R, RT):
    # D70, the D69 placement applied: the page's recommender after the Blueprint is approved, its Co-Lead 1 review,
    # then the Author's Accept / Modify / Combine / Reject gate; the Outline reads the approved spec
    feel, act, rev, outline = (W.by_step[s] for s in ("NEW-36", "NEW-38", "NEW-39", "20"))
    assert feel.flow_order + 1 == act.flow_order == rev.flow_order - 1 == outline.flow_order - 2
    assert act.needs == ["NEW-34", "23", "2", "4.1", "13", "NEW-30", "19"] and act.gate_after is None
    assert rev.needs == rev.judges == ["NEW-38"] and rev.gate_after == "Act structure approval (Author)"
    assert "NEW-38" in outline.needs and "23" not in outline.needs
    assert (act.phase, rev.phase, act.runs, rev.runs) == ("J", "J", "sequence", "sequence")
    assert [m.name for m in writer_models(act, R, RT)] == ["GPT-6.2 Sol", "DeepSeek V4 Pro 0813", "GPT-6.1 Sol",
                                                           "GLM-5.4"]
    assert act.mature_fallback == W.by_step["23"].mature_fallback
    # the review is the page's Co-Lead 1 on its own line, never the recommender's (P8)
    assert choose_checker(rev, experts(act, R)[0][1], R, RT).name == "Claude Fable 5.2"
    assert rev.mature_fallback == "Venice Uncensored"


def test_character_changes_log_follows_the_character_state_delta_analyst(W, R, RT):
    # the restructured Character State Delta Analyst page (2026-12-07, D71): the THINK line records each chapter's
    # deltas; the page's two co-leads check every record before the Chapter Summary updates canon
    log, feel, canon, summary = (W.by_step[s] for s in ("36", "NEW-40", "NEW-41", "36.5"))
    assert [m.name for m in writer_models(log, R, RT)] == ["GPT-6.2 Sol", "DeepSeek V4 Pro 0813", "GPT-6.1 Sol",
                                                           "GLM-5.4"]
    assert log.mature_fallback.split(", ") == [
        "DavidAU/Qwen3.5-40B-Claude-4.6-Opus-Deckard-Heretic-Uncensored-Thinking", "Qwen4 35B A3B",
        "DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP"]
    assert log.jev == "advises" and log.needs == ["37", "19"] and log.runs == feel.runs == canon.runs == "per_chapter"
    assert log.flow_order + 1 == feel.flow_order == canon.flow_order - 1 == summary.flow_order - 3
    assert feel.judges == canon.judges == ["36"] and summary.needs == ["36", "NEW-40", "NEW-41"]
    lead = experts(log, R)[0][1]
    assert choose_checker(feel, lead, R, RT).name == "Claude Fable 5.2"
    assert choose_checker(canon, lead, R, RT).name == "Gemini 4 Carbon"
    assert feel.mature_fallback == canon.mature_fallback == "Venice Uncensored"
    assert same_model_report(W, R) == STEPPED_PAST


def test_character_direction_runs_before_character_notes_and_its_fix_only_on_a_failed_delta_check(W, R, RT):
    # the restructured Character Director page (2026-12-07, D73): EXPERIENCE line directs each character per scene
    # from the latest approved delta; Character Notes reads the brief; Timeline Check is its KNOW partner; when a
    # delta check fails, the Fix diagnoses the discrepancy before the Chapter Summary (no silent identity mutation)
    state, direct, notes, timeline = (W.by_step[s] for s in ("27.5", "NEW-42", "28", "30"))
    fix, canon, summary = (W.by_step[s] for s in ("NEW-43", "NEW-41", "36.5"))
    assert state.flow_order + 1 == direct.flow_order == notes.flow_order - 1
    assert canon.flow_order + 1 == fix.flow_order == summary.flow_order - 1
    assert direct.needs == ["24", "27", "27.5", "19"] and notes.needs == ["27.5", "NEW-42", "27", "CD-09", "13"]
    assert fix.needs == ["NEW-40", "NEW-41"] and fix.gate_after is None
    assert (direct.runs, fix.runs, direct.jev, fix.jev) == ("per_chapter", "on_failure", "advises", "advises")
    line = ["Claude Fable 5.2", "Qwen4-Max", "MiMo-V2.6 Pro", "MiniMax M4", "Qwen4 35B A3B"]
    assert [m.name for m in writer_models(direct, R, RT)] == [m.name for m in writer_models(fix, R, RT)] == line
    assert direct.mature_fallback == fix.mature_fallback and direct.mature_fallback.split(", ") == [
        "DavidAU/Qwen3.5-40B-Claude-4.6-Opus-Deckard-Heretic-Uncensored-Thinking",
        "DavidAU/gemma-4-31B-it-The-DECKARD-HERETIC-UNCENSORED-Thinking",
        "DavidAU/MN-CaptainErisNebula-Chimera-v1.1-THINKING-ClaudeOpus4.5-12B-heretic-uncensored", "Grok 4.7"]
    assert "NEW-42" in timeline.needs and "NEW-42" in timeline.judges
    assert choose_checker(timeline, experts(direct, R)[0][1], R, RT).name != "Claude Fable 5.2"      # P8
    assert same_model_report(W, R) == STEPPED_PAST


def test_rewrite_is_the_controlled_revision_and_its_checks_verify_it(W, R, RT):
    # the restructured Controlled Revision page (2026-12-07, D74): the EXPERIENCE Team Lead makes the smallest
    # authorized edits under a locked contract; the checks that sent the chapter back verify the pass, on their own
    # lines (P8); code holds the contract, the diff and the negative constraints
    rw, cont, style = (W.by_step[s] for s in ("35", "33", "34"))
    # the restructured Rewrite page (2026-12-12, D106): Kimi K3.1 Pro is the comparable; the page's fallbacks, then
    # the prior comparable, lead the fallback list; the page's local and dark rewriter lane comes before the D74 lane
    assert [m.name for m in writer_models(rw, R, RT)] == ["Claude Fable 5.2", "Kimi K3.1 Pro", "Kimi K3", "GLM-5.3",
                                                          "Qwen4-Max", "MiMo-V2.6 Pro", "MiniMax M4", "Qwen4 35B A3B"]
    assert rw.runs == "on_failure" and rw.jev == "advises" and rw.needs == ["33", "34", "NEW-44", "NEW-47"]
    assert rw.mature_fallback.split(", ") == [
        "Qwen4 35B A3B", "DavidAU/Qwen3.5-40B-Claude-4.5-Opus-High-Reasoning-Thinking",
        "e-n-v-y/L3.3-Electra-R1-70b-Elarablated-v0.1", "Naphula/Goetia-26B-A4B-v1.7", "Mistral Large 4", "Hy4 Flash",
        "e-n-v-y/Legion-V2.1-LLaMa-70B-Elarablated-v0.8-hf",
        "DavidAU/Qwen3.5-40B-Claude-4.6-Opus-Deckard-Heretic-Uncensored-Thinking",
        "DavidAU/Qwen3.5-9B-The-Deckard-Pro-Writer-Uncensored-Heretic", "TheDrummer/UnslopNemo-12B-v4.1",
        "DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP"]
    lead = experts(rw, R)[0][1]
    assert "35" in cont.judges and "35" in style.judges
    assert choose_checker(cont, lead, R, RT).name != "Claude Fable 5.2"
    assert choose_checker(style, lead, R, RT).name != "Claude Fable 5.2"
    assert same_model_report(W, R) == STEPPED_PAST


def test_first_draft_routes_the_books_genre_category_to_its_specialists_first(W, R, RT):
    # the restructured Prose Realization page (2026-12-07, D75): First Draft writes under a Prose Contract that obeys
    # Character Direction; the book's genre category (A to H) sends it to the Author's specialists first, in order;
    # a model the lane cannot call (a Hugging Face fine-tune base) is skipped; mature text goes only to those of them
    # that may write it, then the mature tier; with no category the routing is unchanged
    draft = W.by_step["32"]
    assert draft.needs == ["30", "NEW-42", "NEW-45"]              # D98: integrated mode weaves the Dialogue
    plain = writer_models(draft, R, RT)
    assert writer_models(draft, R, RT, category=None) == plain
    dark = [m.name for m in writer_models(draft, R, RT, category="A")]
    # the Prose Architect page's matrix leads (D93), then the D75 specialists the lane can call
    assert dark[:7] == ["Grok 4.7", "Claude Opus 5.5", "Mistral Large 4", "Naphula/Goetia-26B-A4B-v1.7",
                        "e-n-v-y/Legion-V2.1-LLaMa-70B-Elarablated-v0.8-hf",
                        "DavidAU/gemma-4-31B-it-Grand-Horror-X-INTENSE-HERETIC-UNCENSORED-Thinking",
                        "Naphula/Goetia-26B-A4B-v1.3-Absolute-Heretic-ARA"]
    assert "DavidAU/Qwen3.5-40B-RoughHouse-Claude-4.6-Opus-Polar-Deckard-Uncensored-Heretic-Thinking" not in dark
    assert dark[7:] == [m.name for m in plain if m.name not in dark[:7]]       # then everything it had before
    romance = writer_models(draft, R, RT, category="C", mature=True)
    assert [m.name for m in romance][:3] == ["Mantis2024/Dirty-Muse-Writer-v01-Uncensored-Erotica-NSFW",
                                             "Vortex5/Shadow-Siren-26B-A4B",
                                             "DavidAU/MN-CaptainErisNebula-Chimera-v1.1-THINKING-ClaudeOpus4.5-12B"
                                             "-heretic-uncensored"]
    assert all(mature_ok(m, RT) for m in romance)
    assert "FallenMerick/MN-Violet-Lotus-12B" not in [m.name for m in romance]
    assert choose_writer(draft, R, RT, category="H").name == "Claude Fable 5.2"
    with pytest.raises(RoutingError):
        writer_models(draft, R, RT, category="Z")


def test_character_arc_builds_the_causal_spec_on_the_plot_and_inner_life(W, R, RT):
    # the restructured Character Arc Generator page (2026-12-07, D76): the THINK lead builds a causal, machine-verifiable
    # Arc Spec from the Plot Blueprint and the Psychological Structure; Ghost and Lie Check and Emotion Check judge it
    # on other models (P8); the dark lane's two 40B models are Hugging Face fine-tune bases, so mature arcs go to
    # Fable Fusion
    arc = W.by_step["13"]
    assert arc.needs == ["8", "CD-03a"]
    assert [m.name for m in writer_models(arc, R, RT)][:5] == ["GPT-6.2 Sol", "DeepSeek V4 Pro 0813", "GPT-6.1 Sol",
                                                               "GLM-5.4", "Amazon Ergo"]
    dark = [m.name for m in writer_models(arc, R, RT, mature=True)]
    assert dark[0] == "DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP"
    assert not any("40B" in n for n in dark)
    assert choose_writer(arc, R, RT, down_providers={"Concentrate AI"}).name == "Amazon Ergo"
    lead = experts(arc, R)[0][1]
    for s in ("13.1", "17"):
        assert "13" in W.by_step[s].judges and choose_checker(W.by_step[s], lead, R, RT).name != "GPT-6.2 Sol"
    assert same_model_report(W, R) == STEPPED_PAST


def test_arc_beats_unfolds_the_arc_spec_chapter_by_chapter_on_the_outline(W, R, RT):
    # the restructured Character Arc Developer page (2026-12-07, D77): the THINK lead turns the locked Arc Spec and its
    # setbacks into a chapter ledger on the outline's chapter map; the Outline Check (Gemini 4 Carbon, Co-Lead 2)
    # judges it on another model (P8); the dark lane is Character Arc's, so mature arcs go to Fable Fusion
    beats, arc = W.by_step["20.1"], W.by_step["13"]
    assert beats.name == "Arc Beats" and beats.needs == ["NEW-32", "13", "13.4"]
    assert W.by_step["NEW-32"].flow_order < beats.flow_order < W.by_step["21"].flow_order
    assert [m.name for m in writer_models(beats, R, RT)][:5] == ["GPT-6.2 Sol", "DeepSeek V4 Pro 0813", "GPT-6.1 Sol",
                                                                 "GLM-5.4", "Amazon Ergo"]
    assert beats.mature_fallback == arc.mature_fallback
    assert writer_models(beats, R, RT, mature=True) == writer_models(arc, R, RT, mature=True)
    assert choose_writer(beats, R, RT, down_providers={"Concentrate AI"}).name == "Amazon Ergo"
    check = W.by_step["21"]
    assert "20.1" in check.judges and choose_checker(check, experts(beats, R)[0][1], R, RT).name == "Gemini 4 Carbon"


def test_structure_check_audits_the_draft_read_only_before_the_rewrite(W, R, RT):
    # the restructured Prose Structural Auditor page (2026-12-07, D78): a new per-chapter check on the THINK line,
    # after the Voice and Style Check and before the Rewrite, which reads its findings; never on the drafter (P8)
    audit, draft = W.by_step["NEW-44"], W.by_step["32"]
    assert (audit.name, audit.phase, audit.runs, audit.gate_after) == ("Structure Check", "K", "per_chapter", None)
    assert W.by_step["34"].flow_order + 1 == audit.flow_order == W.by_step["NEW-47"].flow_order - 1  # D100
    assert audit.needs == ["32", "15", "27", "19"] and audit.judges == ["32", "35", "37", "38"]
    assert [m.name for m in checker_models(audit, R, RT)] == ["GPT-6.2 Sol", "DeepSeek V4 Pro 0813", "GPT-6.1 Sol",
                                                              "GLM-5.4", "Amazon Ergo"]
    lead = experts(draft, R)[0][1]
    assert choose_checker(audit, lead, R, RT).name == "GPT-6.2 Sol" != lead.name
    assert choose_checker(audit, lead, R, RT, down_providers={"Concentrate AI"}).name == "Amazon Ergo"
    assert audit.mature_fallback.split(", ")[1:] == ["Qwen4 35B A3B",
                                                      "DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP",
                                                      "Mistral Large 4"]
    assert same_model_report(W, R) == STEPPED_PAST


def test_logic_check_is_the_adversarial_logic_critique_and_never_grades_gpt_6_2_sols_own_work(W, R, RT):
    # the restructured Logic Critique page (2026-12-10, D79): Pass 1 on the THINK lead, stepping to DeepSeek V4 Pro 0813
    # (the page's own alternative Pass 1 auditor) where the work it judges leads on GPT-6.2 Sol; Pass 2 is cross-family
    # and recorded in the audit; the Emotion Check carries the deliberate-irrationality guard on the same steps
    logic = W.by_step["18"]
    assert logic.judges == ["8", "11", "13", "13.3", "14", "10"] and logic.judges == W.by_step["17"].judges
    assert [m.name for m in checker_models(logic, R, RT)] == ["GPT-6.2 Sol", "DeepSeek V4 Pro 0813", "GPT-6.1 Sol",
                                                              "GLM-5.4", "Amazon Ergo"]
    for step, expected in (("8", "GPT-6.2 Sol"), ("10", "GPT-6.2 Sol"), ("11", "DeepSeek V4 Pro 0813"),
                           ("13", "DeepSeek V4 Pro 0813")):
        assert choose_checker(logic, experts(W.by_step[step], R)[0][1], R, RT).name == expected
    lead = experts(W.by_step["13"], R)[0][1]
    assert choose_checker(logic, lead, R, RT, down_providers={"Concentrate AI"}).name == "Amazon Ergo"
    assert logic.mature_fallback.split(", ")[:3] == [
        "GLM-5.3-FlashX-Legal", "MiniMax M4", "DavidAU/gemma-4-31B-it-Mystery-Fine-Tune-HERETIC-UNCENSORED-Thinking"]
    assert same_model_report(W, R) == STEPPED_PAST


def test_cast_picks_is_the_character_selector_on_the_experience_line(W, R, RT):
    # the restructured Character Selector page (2026-12-11, D80): per chapter, the EXPERIENCE lead casts the
    # constellation from the Chapter Brief, the Cast Map's roles and the Story Bible's active cast; Stage 3 (the THINK
    # co-leader) is enforced in the constellation record; the dark lane's two 40B models are fine-tune bases
    picks = W.by_step["24"]
    assert (picks.name, picks.runs, picks.needs) == ("Cast Picks", "per_chapter", ["22.5", "14", "19"])
    assert [m.name for m in writer_models(picks, R, RT)] == ["Claude Fable 5.2", "Qwen4-Max", "MiMo-V2.6 Pro",
                                                             "MiniMax M4", "Qwen4 35B A3B"]
    assert choose_writer(picks, R, RT, down_providers={"Concentrate AI"}).name == "Qwen4 35B A3B"
    dark = [m.name for m in writer_models(picks, R, RT, mature=True)]
    assert not any("40B" in n for n in dark)
    assert dark[:2] == ["DavidAU/gemma-4-31B-it-The-DECKARD-HERETIC-UNCENSORED-Thinking",
                        "DavidAU/MN-CaptainErisNebula-Chimera-v1.1-THINKING-ClaudeOpus4.5-12B-heretic-uncensored"]


def test_character_type_is_the_type_classifier_on_the_think_line(W, R, RT):
    # the restructured Character Type Classifier page (2026-12-11, D81): a descriptive six-axis type profile on the
    # THINK line, kept apart from Archetype Check (CD-04), whose profile it references; its checks and the canon gate are
    # code, and the dark lane's 40B model is a fine-tune base
    ctype = W.by_step["CD-05"]
    assert (ctype.name, ctype.needs, ctype.judges) == ("Character Type", ["CD-04"], None)
    assert [m.name for m in writer_models(ctype, R, RT)] == ["GPT-6.2 Sol", "DeepSeek V4 Pro 0813", "GPT-6.1 Sol",
                                                             "GLM-5.4", "Amazon Ergo"]
    assert choose_writer(ctype, R, RT, down_providers={"Concentrate AI"}).name == "Amazon Ergo"
    dark = [m.name for m in writer_models(ctype, R, RT, mature=True)]
    assert not any("40B" in n for n in dark)
    assert dark[0] == "DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP"


def test_archetype_check_is_the_archetype_detector_on_the_think_line(W, R, RT):
    # the restructured Character Archetype Detector page (2026-12-11, D82): the Stage 2 THINK lead infers archetypes
    # from behaviour and still checks Inner Life (CD-03a); its 15-dimension profile, distance and modes and the
    # overdependence, collision and constellation diagnostics are code; Stage 1 reads the Claude-written profiles
    arch = W.by_step["CD-04"]
    assert (arch.name, arch.needs, arch.judges) == ("Archetype Check", ["CD-03b"], ["CD-03a"])
    assert [m.name for m in checker_models(arch, R, RT)] == ["GPT-6.2 Sol", "DeepSeek V4 Pro 0813", "GPT-6.1 Sol",
                                                              "GLM-5.4", "Amazon Ergo"]
    inner_life = experts(W.by_step["CD-03a"], R)[0][1]
    assert choose_checker(arch, inner_life, R, RT).name == "GPT-6.2 Sol"            # never the writer's model
    assert choose_checker(arch, inner_life, R, RT, down_providers={"Concentrate AI"}).name == "Amazon Ergo"


def test_inner_life_is_the_psychological_structure_architect_on_the_experience_line(W, R, RT):
    # the restructured Psychological Structure Architect page (2026-12-11, D83): the EXPERIENCE lead owns the
    # Psychological DNA; its Stage 1 and Stage 2 workers are internal, the QA gate and the anti-clinical safeguard are
    # code; Archetype Check still checks it, never on the writer's model; the dark lane's two 40B models are fine-tune bases
    inner = W.by_step["CD-03a"]
    assert (inner.name, inner.needs, inner.swarm) == ("Inner Life", ["CD-02"], "full")
    assert [m.name for m in writer_models(inner, R, RT)] == ["Claude Fable 5.2", "Qwen4-Max", "MiniMax M4",
                                                             "Qwen4 35B A3B"]
    assert choose_writer(inner, R, RT, down_providers={"Concentrate AI"}).name == "Qwen4 35B A3B"
    assert choose_checker(W.by_step["CD-04"], experts(inner, R)[0][1], R, RT).name == "GPT-6.2 Sol"
    dark = [m.name for m in writer_models(inner, R, RT, mature=True)]
    assert not any("40B" in n for n in dark)
    assert dark[0] == "DavidAU/gemma-4-31B-it-The-DECKARD-HERETIC-UNCENSORED-Thinking"


def test_personality_type_is_the_identifier_on_the_experience_line(W, R, RT):
    # the restructured Personality Type Identifier page (2026-12-11, D84): the EXPERIENCE lead types the character
    # probabilistically from the Psychological DNA it describes (bidirectional with Inner Life, CD-03a); Stage 1,
    # Stage 2 and longitudinal tracking are internal or code; the dark lane's two 40B models are fine-tune bases
    pers = W.by_step["CD-03b"]
    assert (pers.name, pers.needs) == ("Personality Type", ["CD-03a"])
    assert [m.name for m in writer_models(pers, R, RT)] == ["Claude Fable 5.2", "Qwen4-Max", "MiMo-V2.6 Pro",
                                                            "MiniMax M4", "Qwen4 35B A3B"]
    assert choose_writer(pers, R, RT, down_providers={"Concentrate AI"}).name == "Qwen4 35B A3B"
    dark = [m.name for m in writer_models(pers, R, RT, mature=True)]
    assert not any("40B" in n for n in dark)
    assert dark[0] == "DavidAU/gemma-4-31B-it-The-DECKARD-HERETIC-UNCENSORED-Thinking"


def test_character_state_is_the_personality_state_examiner_on_the_experience_line(W, R, RT):
    # the restructured Character Personality State Examiner page (2026-12-11, D85): per chapter, the EXPERIENCE lead
    # examines which version of the personality is operating now, from Personality Type's baseline and Inner Life's
    # machinery; its ledger and 23-field gate are code; the dark lane's two 40B models are fine-tune bases
    state = W.by_step["27.5"]
    assert (state.name, state.runs, state.needs) == ("Character State", "per_chapter", ["24", "27", "CD-03b", "CD-03a"])
    assert [m.name for m in writer_models(state, R, RT)] == ["Claude Fable 5.2", "Qwen4-Max", "GLM-5.4", "MiniMax M4",
                                                             "Qwen4 35B A3B"]
    assert choose_writer(state, R, RT, down_providers={"Concentrate AI"}).name == "Qwen4 35B A3B"
    dark = [m.name for m in writer_models(state, R, RT, mature=True)]
    assert not any("40B" in n for n in dark)
    assert dark[0] == "DavidAU/gemma-4-31B-it-The-DECKARD-HERETIC-UNCENSORED-Thinking"


def test_character_profile_is_the_profile_builder_on_the_experience_line(W, R, RT):
    # the restructured Character Profile Builder page (2026-12-11, D86): the EXPERIENCE lead synthesises the 12-layer
    # profile, Snapshot and Character DNA from Inner Life, Personality Type, Archetype Check and Character Type; the
    # THINK and KNOW co-leads are recorded, their schema and evidence gates are code; the 40B base is a fine-tune base
    profile = W.by_step["CD-08"]
    assert (profile.name, profile.swarm, profile.needs) == ("Character Profile", "full", ["CD-05", "CD-03a", "CD-03b",
                                                                                        "CD-04"])
    assert [m.name for m in writer_models(profile, R, RT)] == ["Claude Fable 5.2", "Qwen4-Max", "MiMo-V2.6 Pro",
                                                               "MiniMax M4", "Qwen4 35B A3B"]
    assert choose_writer(profile, R, RT, down_providers={"Concentrate AI"}).name == "Qwen4 35B A3B"
    dark = [m.name for m in writer_models(profile, R, RT, mature=True)]
    assert not any("40B" in n for n in dark)
    assert dark[:2] == ["DavidAU/gemma-4-31B-it-The-DECKARD-HERETIC-UNCENSORED-Thinking",
                        "DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP"]


def test_character_sheet_is_the_sheet_generator_on_the_experience_line(W, R, RT):
    # the restructured Character Sheet Generator page (2026-12-11, D87): the EXPERIENCE interface lead compresses the
    # approved Character Profile into the Quick Sheet, Writer's Sheet and Machine Character Record; the JSON and
    # extraction supports are recorded, their checks and the version history are code
    sheet = W.by_step["CD-09"]
    assert (sheet.name, sheet.swarm, sheet.needs) == ("Character Sheet", "light", ["CD-08"])
    assert [m.name for m in writer_models(sheet, R, RT)] == ["Claude Fable 5.2", "Qwen4-Max", "GLM-5.4", "MiniMax M4",
                                                             "Qwen4 35B A3B"]
    assert choose_writer(sheet, R, RT, down_providers={"Concentrate AI"}).name == "Qwen4 35B A3B"
    dark = [m.name for m in writer_models(sheet, R, RT, mature=True)]
    assert not any("40B" in n for n in dark)
    assert dark[0] == "DavidAU/gemma-4-31B-it-The-DECKARD-HERETIC-UNCENSORED-Thinking"


def test_character_notes_is_the_scene_brief_on_the_experience_line(W, R, RT):
    # the restructured Character Scene Brief page (2026-12-11, D88): Pass 1 and the Leader QA Gate on the EXPERIENCE
    # line; MiMo-V2.6 Pro, the page's second comparable, leads the fallbacks; the THINK Pass 2 auditor is code-checked
    notes = W.by_step["28"]
    line = ["Claude Fable 5.2", "Qwen4-Max", "MiMo-V2.6 Pro", "MiniMax M4", "GLM-5.4", "Qwen4 35B A3B"]
    assert [m.name for m in writer_models(notes, R, RT)] == line
    assert choose_writer(notes, R, RT, down_providers={"Concentrate AI"}).name == "Qwen4 35B A3B"
    assert notes.mature_fallback.split(", ") == [
        "DavidAU/Qwen3.5-40B-Claude-4.6-Opus-Deckard-Heretic-Uncensored-Thinking", "Qwen4 35B A3B",
        "DavidAU/Qwen3.5-40B-RoughHouse-Claude-4.6-Opus-Polar-Deckard-Uncensored-Heretic-Thinking", "Mistral Large 4"]
    assert writer_models(notes, R, RT, mature=True)        # the named 40B bases are never called; the tier stands behind
    assert same_model_report(W, R) == STEPPED_PAST


def test_character_polish_refines_on_the_experience_line(W, R, RT):
    # the restructured Fictional Character Refiner page (2026-12-11, D89): the EXPERIENCE Team Lead and Sub-Agents 1-4
    # refine on the line; the THINK and KNOW audit lanes are recorded, their verdicts and the canon delta are code
    polish = W.by_step["CD-11"]
    assert (polish.name, polish.swarm, polish.needs) == ("Character Polish", "full", ["CD-10", "CD-08"])
    line = ["Claude Fable 5.2", "Qwen4-Max", "MiMo-V2.6 Pro", "MiniMax M4", "Qwen4 35B A3B"]
    assert [m.name for m in writer_models(polish, R, RT)] == line
    assert choose_writer(polish, R, RT, down_providers={"Concentrate AI"}).name == "Qwen4 35B A3B"
    assert polish.mature_fallback.split(", ") == [
        "DavidAU/Qwen3.5-40B-Claude-4.6-Opus-Deckard-Heretic-Uncensored-Thinking",
        "DavidAU/Qwen3.5-40B-RoughHouse-Claude-4.6-Opus-Polar-Deckard-Uncensored-Heretic-Thinking",
        "DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP", "Mistral Large 4"]
    dark = [m.name for m in writer_models(polish, R, RT, mature=True)]
    assert not any("40B" in n for n in dark)
    assert dark[0] == "DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP"


def test_character_voice_guide_is_the_style_bible_on_the_experience_line(W, R, RT):
    # the restructured Character Style Bible page (2026-12-11, D90): the Team Lead on the EXPERIENCE line; the two
    # co-leaders and the JSON support are recorded; it specifies and never renders
    guide = W.by_step["CD-10"]
    assert (guide.name, guide.swarm, guide.needs) == ("Character Voice Guide", "full", ["CD-09", "CD-08"])
    line = ["Claude Fable 5.2", "Qwen4-Max", "MiMo-V2.6 Pro", "MiniMax M4", "Qwen4 35B A3B"]
    assert [m.name for m in writer_models(guide, R, RT)] == line
    assert choose_writer(guide, R, RT, down_providers={"Concentrate AI"}).name == "Qwen4 35B A3B"
    assert guide.mature_fallback.split(", ") == [
        "DavidAU/Qwen3.5-40B-Claude-4.6-Opus-Deckard-Heretic-Uncensored-Thinking",
        "DavidAU/gemma-4-19B-A4B-it-The-DECKARD-Heretic-Uncensored-Thinking",
        "DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP"]
    dark = [m.name for m in writer_models(guide, R, RT, mature=True)]
    assert not any("40B" in n or "19B" in n for n in dark)          # both named bases are recorded, never called
    assert dark[0] == "DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP"


def test_name_check_is_the_name_critique_on_the_experience_line(W, R, RT):
    # the restructured Character Name Critique page (2026-12-11, D91): still the G2 critique gate over Name Ideas, now
    # led on the EXPERIENCE line; the KNOW and THINK co-leads and the author-gated variants specialist are recorded
    check = W.by_step["16"]
    assert (check.name, check.is_evaluation, check.judges, check.gate_after) == ("Name Check", True, ["6.61"],
                                                                                "G2 · name")
    line = ["Claude Fable 5.2", "Qwen4-Max", "MiMo-V2.6 Pro", "MiniMax M4", "Qwen4 35B A3B"]
    assert [m.name for m in checker_models(check, R, RT)] == line
    ideas = experts(W.by_step["6.61"], R)[0][1]
    assert choose_checker(check, ideas, R, RT).name == "Claude Fable 5.2" != ideas.name     # never the writer (P8)
    assert choose_checker(check, ideas, R, RT, down_providers={"Concentrate AI"}).name == "Qwen4 35B A3B"
    assert check.mature_fallback.split(", ")[2:] == [
        "DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP", "Mistral Large 4"]
    assert same_model_report(W, R) == STEPPED_PAST


def test_polish_refines_to_the_seven_levels_on_the_experience_line(W, R, RT):
    # the restructured Prose Variation Style & Technique page (2026-12-11, D92): Polish works to the seven-level craft
    # standard on the Rewrite's line and dark lane; the Structure Check audits Levels 1-3 read-only on its own line (P8)
    polish, rewrite, audit = (W.by_step[s] for s in ("37", "35", "NEW-44"))
    assert (polish.runs, polish.needs) == ("per_chapter", ["33", "34", "NEW-44", "NEW-47"])
    line = ["Claude Fable 5.2", "Qwen4-Max", "MiMo-V2.6 Pro", "MiniMax M4", "Qwen4 35B A3B"]
    assert [m.name for m in writer_models(polish, R, RT)] == line
    assert choose_writer(polish, R, RT, down_providers={"Concentrate AI"}).name == "Qwen4 35B A3B"
    # D106 gave the Rewrite its own dark lane ahead of the shared one; Polish keeps the D92 lane, all of it still there
    assert set(polish.mature_fallback.split(", ")) < set(rewrite.mature_fallback.split(", "))
    assert "37" in audit.judges
    assert choose_checker(audit, experts(polish, R)[0][1], R, RT).name == "GPT-6.2 Sol"
    assert same_model_report(W, R) == STEPPED_PAST


def test_first_draft_is_the_prose_architect_on_its_registry_line(W, R, RT):
    # the restructured Prose Architect page (2026-12-11, D93): First Draft is the Prose Architecture & Realization
    # Engine on Claude Fable 5.2 with Kimi K3.1 Pro as the registry comparable; D75's comparable Qwen4-Max leads the
    # fallback; the page's genre matrix is tried first per category (a Hugging Face fine-tune base is skipped); the
    # drafting model never judges its own prose (Style Check, Continuity Check judge it on other models)
    draft = W.by_step["32"]
    assert [m.name for m in writer_models(draft, R, RT)][:4] == ["Claude Fable 5.2", "Kimi K3.1 Pro", "Qwen4-Max",
                                                                "MiMo-V2.6 Pro"]
    assert "prose plan and phase order" in draft.code and "creative delta and fidelity check" in draft.code
    lit = [m.name for m in writer_models(draft, R, RT, category="B")]
    assert lit[:6] == ["Claude Fable 5.2", "Claude Opus 5.5", "GPT-6.2 Sol", "Kimi K3.1 Pro", "DeepSeek V4 Pro 0813",
                       "Gemma 4 31B"]
    assert "DavidAU/Qwen3.5-40B-Claude-4.5-Opus-High-Reasoning-Thinking" not in lit
    assert choose_writer(draft, R, RT, category="G").name == "GPT-6.2 Astra"
    dark = writer_models(draft, R, RT, category="A", mature=True)
    assert dark[0].name == "Naphula/Goetia-26B-A4B-v1.7" and all(mature_ok(m, RT) for m in dark)
    lead = experts(draft, R)[0][1]
    for s in ("33", "34"):
        assert "32" in W.by_step[s].judges and choose_checker(W.by_step[s], lead, R, RT).name != lead.name
    assert same_model_report(W, R) == STEPPED_PAST


def test_first_draft_is_the_dramatic_realization_engine_with_its_dark_lane_on_record(W, R, RT):
    # the restructured First Draft page (2026-12-12, D97): the same line (Claude Fable 5.2, comparable Kimi K3.1 Pro);
    # the page's dark lane (Grok 4.7, Mistral Large 4, Electra-70B, Goetia v1.7) is its Mature Fallback for the
    # record, while prose still routes mature text by genre category and the mature tier, uncensored models only
    draft = W.by_step["32"]
    assert choose_writer(draft, R, RT).name == "Claude Fable 5.2"
    assert [m.strip() for m in draft.mature_fallback.split(",")][:2] == ["Grok 4.7", "Mistral Large 4"]
    assert "scene packet and dialogue mode" in draft.code and "realization rubric and manuscript gate" in draft.code
    dark = writer_models(draft, R, RT, category="A", mature=True)
    assert dark and all(mature_ok(m, RT) for m in dark)
    assert "Grok 4.7" not in [m.name for m in dark]          # on Concentrate AI, so never a mature route
    assert same_model_report(W, R) == STEPPED_PAST


def test_dialogue_is_a_new_prose_writer_between_the_briefs_and_first_draft(W, R, RT):
    # the restructured Dialogue Generator page (2026-12-12, D98): a new per-chapter component, Dialogue (NEW-45), on
    # the experience line (Claude Fable 5.2, comparable Kimi K3.1 Pro), after Scene Plan Fix and before First Draft,
    # which needs it; the genre categories route it as the page's matrix does (Grok 4.7 for dark and satire, Claude
    # Sonnet 5.5 for commercial and romance, Claude Fable 5.2 for literary); mature dialogue goes only to the mature
    # tier; the Continuity Check and the Voice and Style Check judge it on other models (P8)
    d, draft = W.by_step["NEW-45"], W.by_step["32"]
    assert d.writes_prose and d.flow_order == W.by_step["31"].flow_order + 1 == draft.flow_order - 1
    assert "NEW-45" in draft.needs and {"28", "29", "CD-10", "19"} <= set(d.needs)
    assert [m.name for m in writer_models(d, R, RT)][:2] == ["Claude Fable 5.2", "Kimi K3.1 Pro"]
    assert [choose_writer(d, R, RT, category=c).name for c in "ABCF"] == [
        "Grok 4.7", "Claude Fable 5.2", "Claude Sonnet 5.5", "Claude Fable 5.2"]
    dark = writer_models(d, R, RT, category="A", mature=True)
    assert dark and all(mature_ok(m, RT) for m in dark)
    assert [m.strip() for m in d.mature_fallback.split(",")][:2] == ["Grok 4.7", "Mistral Large 4"]
    lead = experts(d, R)[0][1]
    for s in ("33", "34"):
        assert "NEW-45" in W.by_step[s].judges and choose_checker(W.by_step[s], lead, R, RT).name != lead.name
    assert same_model_report(W, R) == STEPPED_PAST


def test_the_passage_composer_is_a_new_on_demand_prose_writer_after_first_draft(W, R, RT):
    # the restructured Scene Excerpt Composer page (2026-12-12, D99): a new on-demand component, Passage Composer
    # (NEW-46), a separate agent and contract from First Draft on the same experience line (Claude Fable 5.2,
    # comparable Kimi K3.1 Pro); it sits right after First Draft, whose prose plan it composes against, outside the
    # chapter loop; the genre categories route it as the page's matrix does (Grok 4.7 for dark, Claude Fable 5.2 for
    # literary, Claude Sonnet 5.5 for commercial); the page's dark lane is the Mature Fallback on record; the
    # Continuity Check and the Voice and Style Check judge it on other models (P8)
    from eos_app.workflow import chapter_loop
    pc, draft = W.by_step["NEW-46"], W.by_step["32"]
    assert pc.writes_prose and pc.runs == "on_demand" and pc.flow_order == draft.flow_order + 1
    assert pc not in chapter_loop(W) and {"32", "NEW-45", "30", "CD-10", "19"} <= set(pc.needs)
    assert [m.name for m in writer_models(pc, R, RT)][:2] == ["Claude Fable 5.2", "Kimi K3.1 Pro"]
    assert [choose_writer(pc, R, RT, category=c).name for c in "ABCF"] == [
        "Grok 4.7", "Claude Fable 5.2", "Claude Sonnet 5.5", "Claude Fable 5.2"]
    dark = writer_models(pc, R, RT, category="A", mature=True)
    assert dark and all(mature_ok(m, RT) for m in dark)
    assert [m.strip() for m in pc.mature_fallback.split(",")][:3] == ["Grok 4.7", "Mistral Large 4",
                                                                      "DeepSeek V4 Pro 0813"]
    lead = experts(pc, R)[0][1]
    for s in ("33", "34"):
        assert "NEW-46" in W.by_step[s].judges and choose_checker(W.by_step[s], lead, R, RT).name != lead.name
    assert same_model_report(W, R) == STEPPED_PAST


def test_the_chapter_feel_check_is_the_per_chapter_emotional_critique_before_the_rewrite(W, R, RT):
    # the restructured Emotional Critique page (2026-12-12, D100): a new per-chapter checker, Chapter Feel Check
    # (NEW-47), in the parallel diagnostic gate after the Structure Check and before Rewrite, which (with Polish) needs
    # its diagnosis; the story-stage Emotion Check (17) keeps its role and line. It leads on Claude Fable 5.2 as the
    # page says, so for the Fable-led chapter writers it judges the router steps past to Kimi K3.1 Pro (P8)
    from eos_app.workflow import chapter_loop
    feel, rw = W.by_step["NEW-47"], W.by_step["35"]
    assert feel.is_evaluation and feel in chapter_loop(W) and not feel.writes_prose
    assert W.by_step["NEW-44"].flow_order + 1 == feel.flow_order == rw.flow_order - 1
    assert "NEW-47" in rw.needs and "NEW-47" in W.by_step["37"].needs
    assert {"32", "13", "3", "19"} <= set(feel.needs)
    assert set(feel.judges) == {"32", "35", "37", "38", "NEW-45", "NEW-46"}
    assert [m.name for _, m in experts(feel, R)][:2] == ["Claude Fable 5.2", "Kimi K3.1 Pro"]
    for s in ("32", "35", "37", "NEW-45", "NEW-46"):
        lead = experts(W.by_step[s], R)[0][1]
        assert lead.name == "Claude Fable 5.2" and choose_checker(feel, lead, R, RT).name == "Kimi K3.1 Pro"
    assert W.by_step["17"].phase == "I" and W.by_step["17"].judges == W.by_step["18"].judges
    assert [m.strip() for m in feel.mature_fallback.split(",")][:2] == ["Mistral Large 4", "Grok 4.7"]


def test_the_book_assembly_is_the_book_constructor_opening_finishing(W, R, RT):
    # the restructured Book Constructor page (2026-12-12, D101): a new systems-integration step, Book Assembly
    # (NEW-48), first in Finishing once every chapter is locked and summarized. The Audience Re-check and the code-only
    # Assemble and Export (PROP-01) read the book it built; it never rewrites prose and stops for the Author on every
    # escalated conflict. GPT-6.2 Sol leads with the page's comparable Gemini 4 Neon and fallback GPT-6.1 Sol
    from eos_app.workflow import chapter_loop
    book = W.by_step["NEW-48"]
    assert (book.name, book.phase, book.runs, book.flow_order) == ("Book Assembly", "M", "sequence", 118)
    assert book not in chapter_loop(W) and not book.is_evaluation and not book.writes_prose
    assert W.by_step["NEW-13.2"].flow_order == 119 and W.by_step["NEW-13.2"].needs == ["36.5", "NEW-48"]
    assert "NEW-48" in W.by_step["PROP-01"].needs
    assert {"36.5", "36", "37", "19", "NEW-47"} <= set(book.needs)
    assert book.gate_after == "Author decides every escalated conflict"
    assert book.code == ["state propagation and entry gates", "book package and conflict escalation"]
    assert [m.name for m in writer_models(book, R, RT)] == ["GPT-6.2 Sol", "Gemini 4 Neon", "GPT-6.1 Sol",
                                                            "Gemini 4 Carbon", "DeepSeek V4 Pro 0813"]
    assert book.mature_fallback == W.by_step["36"].mature_fallback   # the page names no dark lane


def test_the_chapter_brief_is_the_chapter_generator_on_the_think_line(W, R, RT):
    # the restructured Chapter Generator page (2026-12-12, D102): the Chapter Brief (22.5) is the Chapter Architecture
    # & Beat Integration Engine, the first per-chapter step once the outline is approved. It compiles beats, never
    # prose. GPT-6.2 Sol leads with the page's comparable Gemini 4 Neon and fallback GPT-6.1 Sol, then the earlier
    # comparable DeepSeek V4 Pro 0813, Amazon Ergo (the page's ZDR open-weight lane, so it survives a Concentrate AI
    # outage) and MiniMax M4; its dark lane leads with the page's low-refusal pair
    from eos_app.workflow import chapter_loop
    brief = W.by_step["22.5"]
    assert brief in chapter_loop(W) and brief.runs == "per_chapter" and not brief.writes_prose
    assert brief.needs == ["21.2", "19", "13", "3"]
    assert brief.code == ["chapter architecture and state delta", "quality gates, removal test and anti-formula lock"]
    assert [(m.name, m.provider) for m in writer_models(brief, R, RT)] == [
        ("GPT-6.2 Sol", "Concentrate AI"), ("Gemini 4 Neon", "Concentrate AI"), ("GPT-6.1 Sol", "Concentrate AI"),
        ("DeepSeek V4 Pro 0813", "Concentrate AI"), ("Amazon Ergo", "OpenRouter"), ("MiniMax M4", "Concentrate AI")]
    assert [m.strip() for m in brief.mature_fallback.split(",")][:2] == ["Mistral Large 4", "GLM-5.3-FlashX-Legal"]
    assert {"22.5"} <= set(W.by_step["24"].needs)                # Cast Picks still reads the brief


def test_scene_plan_is_the_plot_scene_brief_on_the_think_line(W, R, RT):
    # the restructured Plot Scene Brief page (2026-12-11, D94): Scene Plan stays on GPT-6.2 Sol with the page's
    # comparable Gemini 4 Neon and fallback GPT-6.1 Sol ahead of the earlier line; Amazon Ergo keeps a route off
    # Concentrate AI; the page's low-refusal pair (Mistral Large 4, Grok 4.7) leads the dark lane but is not a
    # mature-writer route, so mature scenes go to the uncensored list that follows
    plan = W.by_step["27"]
    assert [m.name for m in writer_models(plan, R, RT)] == ["GPT-6.2 Sol", "Gemini 4 Neon", "GPT-6.1 Sol",
                                                            "DeepSeek V4 Pro 0813", "Amazon Ergo", "GLM-5.4"]
    assert choose_writer(plan, R, RT, down_providers={"Concentrate AI"}).name == "Amazon Ergo"
    assert plan.mature_fallback.startswith("Mistral Large 4, Grok 4.7")
    dark = [m.name for m in writer_models(plan, R, RT, mature=True)]
    assert dark[0] == "DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP"
    assert "Mistral Large 4" not in dark and "Grok 4.7" not in dark
    assert plan.code == ["plot scene brief checks", "scene contract and provenance audit"]
    assert same_model_report(W, R) == STEPPED_PAST


def test_setting_notes_is_the_world_scene_brief_on_gemini_4_neon(W, R, RT):
    # the restructured Worldbuilding Scene Brief page (2026-12-11, D95): Setting Notes moves its lead from Gemini 4
    # Carbon to Gemini 4 Neon (thinking level medium, routing.yaml), with Kimi K3.1 Pro and DeepSeek V4 Pro 0813;
    # Carbon becomes the canon audit counterpart; it now needs the Scene Plan (27) for its hooks and withholding locks;
    # the Timeline Check (30) judges it on another model (P8)
    notes = W.by_step["29"]
    assert notes.needs == ["25", "27"]
    assert [m.name for m in writer_models(notes, R, RT)] == ["Gemini 4 Neon", "Kimi K3.1 Pro", "DeepSeek V4 Pro 0813",
                                                             "MiniMax M4", "Hy4"]
    import yaml
    from pathlib import Path
    settings = yaml.safe_load((Path(__file__).resolve().parent.parent / "config" / "routing.yaml").read_text())
    assert settings["model_settings"]["gemini-4-neon"]["reasoning_effort"] == "medium"
    assert notes.mature_fallback.startswith("Mistral Large 4, Grok 4.7")
    assert writer_models(notes, R, RT, mature=True)[0].name == \
        "DavidAU/Qwen3.6-27B-Fable-Fusion-711-Uncensored-Heretic-NM-DAU-MTP"
    lead = experts(notes, R)[0][1]
    assert "29" in W.by_step["30"].judges and choose_checker(W.by_step["30"], lead, R, RT).name != lead.name
    assert same_model_report(W, R) == STEPPED_PAST


def test_scene_plan_fix_is_the_scene_brief_rewrite_on_the_experience_line(W, R, RT):
    # the restructured Scene Brief Rewrite page (2026-12-12, D96): Scene Plan Fix rewrites the Plot, Character and
    # Worldbuilding briefs (27, 28, 29) on the Timeline Check's (30) feedback; the page's line is Claude Fable 5.2 with
    # Kimi K3.1 Pro, and the earlier comparable Qwen4-Max leads the fallback; the dark lane follows the page's order,
    # so Goetia v1.7 (Featherless) is the first mature rewriter, and the Hugging Face 40B fine-tune base is skipped
    fix = W.by_step["31"]
    assert fix.needs == ["30", "27", "28", "29"]
    assert [m.name for m in writer_models(fix, R, RT)] == ["Claude Fable 5.2", "Kimi K3.1 Pro", "Qwen4-Max",
                                                           "MiMo-V2.6 Pro", "MiniMax M4"]
    dark = [m.name for m in writer_models(fix, R, RT, mature=True)]
    assert dark[0] == "Naphula/Goetia-26B-A4B-v1.7" and all(mature_ok(m, RT) for m in
                                                            writer_models(fix, R, RT, mature=True))
    assert "DavidAU/Qwen3.5-40B-Claude-4.5-Opus-High-Reasoning-Thinking" not in dark
    assert same_model_report(W, R) == STEPPED_PAST

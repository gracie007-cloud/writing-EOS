"""Readiness report (fixes plan B1, B2, B3, B7, B8, B11): which components could run today, and why the rest could
not. Nothing here calls a model."""
from dataclasses import replace

import pytest

from eos_app.readiness import component_readiness, render, report, stopped_by_outage
from eos_app.registry import Registry, load_models
from eos_app.router import load_routing
from eos_app.workflow import chapter_loop, load_components


@pytest.fixture(scope="module")
def W():
    return load_components()


@pytest.fixture(scope="module")
def R():
    return load_models()


@pytest.fixture(scope="module")
def RT():
    return load_routing()


@pytest.fixture(scope="module")
def rep(W, R, RT):
    return report(W, R, RT)


def names(rep, state):
    return [r.name for r in rep["components"] if r.state == state]


def test_every_component_has_a_state(rep):
    assert rep["counts"] == {"ready": 148, "code": 5}   # D115: Creator Outreach; D107: the Word Count Estimator calls a model; D108: the Media Director; D109: Market Research; D110: Positioning


def test_media_components_run_now_their_models_have_ids(rep):
    # the media models carry Comfy Cloud and OpenRouter IDs from the proprietary catalog (2026-11-25)
    assert names(rep, "blocked") == []


def test_nothing_is_degraded(rep):
    # every Full-tier component has its second expert (Target Audience's came from a catalog pairing until D46)
    assert names(rep, "degraded") == []


def test_a_component_running_on_a_later_expert_is_degraded(W, R, RT):
    no_id = [replace(m, model_id="") if m.name == "Claude Fable 5.1" else m for m in R.models]
    reg = Registry(R.version, no_id, {m.key: m for m in no_id}, [])
    r = component_readiness(W.by_step["6.5"], W, reg, RT)      # Character Pool Match
    assert r.state == "degraded"
    assert r.reasons == ("Claude Fable 5.1 has no provider model ID yet, so it would run on Kimi K3",
                         "the Full tier cross-checks with a second expert, and it has one")


def test_a_ready_component_still_says_what_it_lacks(rep):
    cover = next(r for r in rep["components"] if r.name == "Cover Art")
    assert cover.state == "ready"
    assert cover.notes == ()
    interview = next(r for r in rep["components"] if r.name == "Character Interview")
    assert interview.state == "ready" and interview.notes == ()      # Voice and Style Check now judges it


def test_one_provider_going_down_is_counted_component_by_component(W, R, RT, rep):
    stopped = rep["outage"]["Concentrate AI"]
    per_chapter = {c.step for c in chapter_loop(W)}
    # Idea Intake's local fallback (Qwen4 35B A3B on OpenRouter) keeps it running, and Audience Comp Check leads on
    # OpenRouter (Sonar Deep Research): 103, not 105; 104 with the Theme Selector (D57); 105 with the Function Map (D61); 106 with the Subtext Check (D65); 110 with the
    # Narrative Blueprint, its two checks and the Story Advisor Check (D68); 112 with Act Structure and its review (D70); 114 with the two
    # per-chapter checks of the Character Changes Log (D71); 113 once the Rewrite leads on Claude (D74); 112 once
    # Character Arc falls back to Amazon Ergo on OpenRouter (D76); 111 once Arc Beats does too (D77); 110 once the Logic Check does (D79);
    # 109, 14 of them in every chapter, once Cast Picks falls back to Qwen4 35B A3B on OpenRouter (D80); 108 once
    # Character Type falls back to Amazon Ergo (D81); 107 once Archetype Check does too (D82); 106 once Inner Life
    # falls back to Qwen4 35B A3B on OpenRouter (D83); 105 once Personality Type does too (D84); 104, 13 of them in
    # every chapter, once Character State does too (D85); 103 once Character Profile does too (D86); 102 once
    # Character Sheet does too (D87); 101, 12 of them in every chapter, once Character Notes does too (D88); 100 once
    # Character Polish does too (D89); 99 once the
    # Character Voice Guide does too (D90); 98 once
    # Name Check moves off Gemini 4 Carbon onto the experience line (D91); 97, 11 of them in every
    # chapter, once Polish does too (D92); 98, 12 of them in every chapter, with the new Dialogue on the experience line (D97);
    # 99 once the on-demand Passage Composer joins that line too (D99), still 12 in every chapter;
    # 100, 13 of them in every chapter, once the Chapter Feel Check leads on Claude Fable 5.2 too (D100);
    # 101, still 13 in every chapter, once the Book Constructor joins Finishing on GPT-6.2 Sol (D101); 100, 12 of them in
    # every chapter, once the Chapter Brief falls back to Amazon Ergo on OpenRouter (D102); 101, still 12 in every chapter,
    # once the cross-cutting Word Count Estimator budgets on GPT-6 Luna (D107); 102, still 12 in every chapter, once the
    # Media Director directs the sales phase on GPT-6.2 Sol (D108); 103 once the Positioning Moderator joins it (D110)
    assert len(stopped) == 104 and sum(c.step in per_chapter for c in stopped) == 12
    assert [len(rep["outage"][p]) for p in ("OpenRouter", "Featherless AI", "Comfy Cloud")] == [0, 0, 5]
    # media is called on Comfy Cloud first (the Author, 2026-11-25), so these have no expert elsewhere; Sound Effects
    # falls back to ElevenLabs SFX v3 (the Author, 2026-11-27)
    assert [c.name for c in rep["outage"]["Comfy Cloud"]] == ["Visual References", "Map Maker", "Interior Art",
                                                              "Marketing Visuals", "Trailer Video"]
    # a second route for the two workhorse models keeps their components running
    twins = [replace(m, key=f"openrouter-{m.model_id}", provider="OpenRouter")
             for m in R.models if m.name in ("Claude Fable 5.1", "Kimi K3")]
    reg = Registry(R.version, R.models + twins, {m.key: m for m in R.models + twins}, [])
    # (40 once Pen Name and Style moved to Claude Fable 5.2 / Qwen4-Max, D51; 39 once Story Dossier moved to Gemini 4 Carbon / Kimi K3.1 Pro, D53;
    # 38 once Style Card moved to Claude Fable 5.2 / Qwen4-Max, D56; the Theme Selector, D57, leads on
    # Claude Fable 5.2, so it adds one stopped component and no rescued one;
    # 37 once Fiction Tropes moved to GPT-6.2 Sol / DeepSeek V4 Pro 0813, D58; the Function Map, D61, leads on
    # GPT-6.2 Sol, so it adds one stopped component and no rescued one; so does the Subtext Check, D65, on Claude Fable 5.2;
    # 36 once the Rewrite moved to Claude Fable 5.2 / Qwen4-Max, D74; Character Arc, D76, and Arc Beats, D77, survive both ways;
    # 35 once the Logic Check left Kimi K3, D79: it now survives on Amazon Ergo either way; 34 once Cast Picks left
    # Claude Fable 5.1 / Kimi K3, D80: it survives on Qwen4 35B A3B; 33 once Character Type did too, D81: it survives
    # on Amazon Ergo; 32 once Archetype Check left Kimi K3 / Claude Fable 5.1, D82: it survives on Amazon Ergo too;
    # 31 once Inner Life left them, D83: it survives on Qwen4 35B A3B; 30 once Personality Type did too, D84; 29 once
    # Character State did too, D85; 28 once Character Profile did too, D86; 27 once
    # Character Sheet did too, D87; Character Notes, D88, was never on them but now survives on Qwen4 35B A3B; 26 once Character Polish left
    # them, D89: it survives on Qwen4 35B A3B; 25 once the Character Voice Guide did too, D90;
    # Name Check, D91, was never on them but now survives on Qwen4 35B A3B; 24 once Polish left them, D92;
    # the Dialogue, D98, leads on Claude Fable 5.2, so it adds one stopped component and no rescued one;
    # the Passage Composer, D99, the Chapter Feel Check, D100, and the Book Constructor, D101, do the same; the Chapter Brief, D102,
    # was never on them but now survives on Amazon Ergo)
    assert len(stopped_by_outage(W, reg, RT, "Concentrate AI")) <= 101 - 24


def test_open_items_are_named(rep, W):
    text = render(rep, W)
    assert not rep["jev_in_roster"] and "Jev (typesafe/jev-1.14) has no row in the roster" in text
    assert "Mature Fallback still open (2): Visual Consistency Check, Narration Check" in text
    assert "Writers nothing checks" not in text            # every writer and media component has a checker
    # D33: text hands mature passages to the tier; the media components now have open models for them
    assert "No route for mature material" not in text
    assert ("Mature tier: 62 models, 63 routes (Featherless AI 61, OpenRouter 2), fitted to 212 subgenres · "
            "40 fine-tune bases recorded, never called") in text
    assert "Concentrate AI: 104 components (12 of them run in every chapter)" in text

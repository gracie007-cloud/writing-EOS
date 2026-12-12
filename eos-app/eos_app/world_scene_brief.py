"""Worldbuilding Scene Brief checks (D95, the restructured Worldbuilding Scene Brief page, 2026-12-11, the Author).

Setting Notes (29) is the Narrative World-System Engine. It answers "what elements of the established world must
become active, observable, consequential or discoverable in this scene?", never "describe the setting". The north star
is World-to-Story Causality: a world fact earns its place only by changing what a character can do, cannot do,
believes, fears, wants or chooses. This module holds the parts that need no model:

* the worldbuilding_scene_brief schema, synced with the Scene Plan's Plot Scene Brief (same scene, location and time;
  every truth the plot brief withholds is withheld here too);
* exactly three sensory anchors, each on a named channel, none of them stock atmosphere;
* every world rule states why it matters here; every institution states its authority in the scene;
* the six mandatory tests (presence, visibility, interaction, consequence, revelation, continuity) all answered;
* anti-lore-dump: nothing in do_not_explain or the withholding locks surfaces in what the reader is given;
* one provenance taxonomy with the Plot Scene Brief (CANON is read as INHERITED, NEW as PROPOSED), and every
  PROPOSED item quarantined in proposed_world_additions until the Author approves it;
* the boundary lock (no prose paragraphs or dialogue script) and the handoff into the prose_contract (D93).

A finding is {"check", "description"}.
"""
from __future__ import annotations

import re
from copy import deepcopy

from eos_app.plot_scene_brief import GateRefused, TAGS, _blank, _f, _norm   # one taxonomy, one gate (D94)

LABELS = ("world scene brief checks", "six worldbuilding tests and lore locks")
HEADER = ("scene_id", "location", "time")
ALIASES = {"CANON": "INHERITED", "NEW": "PROPOSED"}
CHANNELS = ("smell", "sound", "tactile", "visual")
ANCHORS = 3
LORE_ANCHORS = (1, 2)
TESTS = ("presence", "visibility", "interaction", "consequence", "revelation", "continuity")
MAX_FIELD_WORDS = 60
GENERIC = re.compile(r"\b(?:the\s+air\s+was\s+(?:thick|heavy|still)|eerie\s+silence|smell\s+of\s+rain|"
                     r"sound\s+of\s+(?:birds|silence)|gentle\s+breeze|crisp\s+air|bustling|hustle\s+and\s+bustle|"
                     r"ancient\s+stones?|shadows\s+danced|cold\s+wind)\b", re.IGNORECASE)
_WORD = re.compile(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*")
_DIALOGUE = re.compile(r'"[^"]{25,}"|“[^”]{25,}”')


def tag(t: str | None) -> str | None:
    """CANON and NEW are the world aliases of INHERITED and PROPOSED."""
    return ALIASES.get(t, t)


def elements(b: dict) -> list:
    """Every tagged element, as (where, {"text", "provenance"})."""
    pe = b.get("physical_environment_and_layout") or {}
    sa = b.get("systemic_and_social_architecture") or {}
    wr = b.get("world_revelation_and_impact") or {}
    out = [(f"environmental_state[{i}]", x) for i, x in enumerate(pe.get("environmental_state") or [])]
    out += [(f"sensory_texture[{i}]", {"text": x.get("anchor"), "provenance": x.get("provenance")})
            for i, x in enumerate(b.get("sensory_texture") or [])]
    out += [(f"relevant_world_rules[{i}]", {"text": x.get("rule"), "provenance": x.get("provenance")})
            for i, x in enumerate(sa.get("relevant_world_rules") or [])]
    out += [(f"active_institutions[{i}]", {"text": x.get("institution"), "provenance": x.get("provenance")})
            for i, x in enumerate(sa.get("active_institutions") or [])]
    out += [(f"local_cultural_behavior[{i}]", x) for i, x in enumerate(sa.get("local_cultural_behavior") or [])]
    for k in ("worldbuilding_revelation", "world_consequence"):
        if isinstance(wr.get(k), dict):
            out.append((k, wr[k]))
    return out


def check_brief(b: dict, plot: dict | None = None) -> list:
    """Schema, causality, anchors, six tests, lore locks, provenance quarantine and boundary lock. plot: the Scene
    Plan's plot_scene_brief for the same scene."""
    out = [_f("header", f"no {h}") for h in HEADER if _blank(b.get(h))]
    found = elements(b)
    for where, el in found:
        if tag(el.get("provenance")) not in TAGS:
            out.append(_f("provenance", f"{where} carries no INHERITED, DERIVED or PROPOSED tag"))
        text = str(el.get("text") or "")
        if not text.strip():
            out.append(_f("blank", f"{where} is empty"))
        if len(_WORD.findall(text)) > MAX_FIELD_WORDS or _DIALOGUE.search(text):
            out.append(_f("boundary_lock", f"{where} reads as prose or dialogue script, not specification"))
    pe = b.get("physical_environment_and_layout") or {}
    if _blank(pe.get("spatial_boundaries_and_geometry")):
        out.append(_f("layout", "no spatial boundaries, exits or hazards"))
    sensory = b.get("sensory_texture") or []
    if len(sensory) != ANCHORS:
        out.append(_f("sensory_anchors", f"{len(sensory)} sensory anchors; the brief gives exactly {ANCHORS}"))
    for i, s in enumerate(sensory):
        if str(s.get("channel", "")).lower() not in CHANNELS:
            out.append(_f("sensory_channel", f"sensory_texture[{i}] is on no channel ({', '.join(CHANNELS)})"))
        if GENERIC.search(str(s.get("anchor") or "")):
            out.append(_f("generic_anchor", f"sensory_texture[{i}] is stock atmosphere, not this world: "
                                            f"{s.get('anchor')!r}"))
    sa = b.get("systemic_and_social_architecture") or {}
    for i, r in enumerate(sa.get("relevant_world_rules") or []):
        if _blank(r.get("why_it_matters_here")):
            out.append(_f("world_to_story", f"rule {r.get('rule')!r} says nothing about why it matters in this scene"))
    for i, r in enumerate(sa.get("active_institutions") or []):
        if _blank(r.get("authority_in_scene")):
            out.append(_f("world_to_story", f"institution {r.get('institution')!r} exerts no authority in the scene"))
    if _blank(sa.get("relevant_world_rules")) and _blank(sa.get("active_institutions")):
        out.append(_f("world_to_story", "no rule or institution acts on the scene: the world is wallpaper"))
    lore = (b.get("material_and_lore_anchors") or {}).get("lore_and_history_anchors") or []
    if not LORE_ANCHORS[0] <= len(lore) <= LORE_ANCHORS[1]:
        out.append(_f("lore_anchors", f"{len(lore)} lore anchors; the brief gives 1-2"))
    tests = b.get("six_tests") or {}
    out += [_f("six_tests", f"the {t} test is unanswered") for t in TESTS if _blank(tests.get(t))]
    wr = b.get("world_revelation_and_impact") or {}
    if len(wr.get("scene_world_interaction") or []) < 3:
        out.append(_f("interaction_chain", "the scene-world chain needs character, world element, rule and "
                                           "implication, in order"))
    scope = b.get("reader_scope_and_locks") or {}
    if _blank(scope.get("reader_needs_to_know")):
        out.append(_f("reader_scope", "no reader_needs_to_know: the line between author lore and scene need is unset"))
    given = " ".join(_norm(x) for x in scope.get("reader_needs_to_know") or [])
    given += " " + " ".join(_norm(el.get("text")) for _, el in found)
    for x in list(scope.get("do_not_explain") or []) + list(scope.get("withholding_constraints") or []):
        if _norm(x) and _norm(x) in given:
            out.append(_f("lore_dump", f"blocked lore surfaces in the brief: {x!r}"))
    proposed = {_norm(el.get("text")) for _, el in found if tag(el.get("provenance")) == "PROPOSED"}
    listed = {_norm(x) for x in b.get("proposed_world_additions") or []}
    out += [_f("quarantine", f"PROPOSED item missing from proposed_world_additions: {x!r}")
            for x in sorted(proposed - listed)]
    out += [_f("quarantine", f"proposed_world_additions lists an item no element proposes: {x!r}")
            for x in sorted(listed - proposed)]
    if plot is not None:
        out += check_sync(b, plot)
    return out


def check_sync(b: dict, plot: dict) -> list:
    """Same scene, place and time as the Plot Scene Brief; every truth it withholds is withheld here too."""
    out = [_f("sync", f"{k} differs from the Plot Scene Brief") for k in HEADER
           if _norm(b.get(k)) != _norm(plot.get(k))]
    held = {_norm(x) for x in (b.get("reader_scope_and_locks") or {}).get("withholding_constraints") or []}
    for x in (plot.get("information_architecture") or {}).get("information_withheld") or []:
        if _norm(x) not in held:
            out.append(_f("sync", f"the Plot Scene Brief withholds {x!r}; the world brief does not"))
    return out


def approve_addition(b: dict, item: str, approved_by: str) -> dict:
    """Promote one proposed world addition to canon. Only the Author promotes; returns a copy."""
    if approved_by != "Author":
        raise GateRefused("only the Author promotes a proposed world addition to canon")
    out = deepcopy(b)
    key = _norm(item)
    if key not in {_norm(x) for x in out.get("proposed_world_additions") or []}:
        raise GateRefused(f"{item!r} is not in proposed_world_additions")
    out["proposed_world_additions"] = [x for x in out["proposed_world_additions"] if _norm(x) != key]
    pe = out.get("physical_environment_and_layout") or {}
    sa = out.get("systemic_and_social_architecture") or {}
    wr = out.get("world_revelation_and_impact") or {}
    pools = [pe.get("environmental_state") or [], out.get("sensory_texture") or [],
             sa.get("relevant_world_rules") or [], sa.get("active_institutions") or [],
             sa.get("local_cultural_behavior") or [], [v for v in wr.values() if isinstance(v, dict)]]
    for pool in pools:
        for el in pool:
            text = el.get("text") or el.get("anchor") or el.get("rule") or el.get("institution")
            if tag(el.get("provenance")) == "PROPOSED" and _norm(text) == key:
                el["provenance"] = "INHERITED"
    out.setdefault("approved_canon", []).append(item)
    return out


def to_prose_contract(b: dict) -> dict:
    """The world fields of the Prose Architect's prose_contract (the page's section 2.3)."""
    pe = b.get("physical_environment_and_layout") or {}
    sa = b.get("systemic_and_social_architecture") or {}
    wr = b.get("world_revelation_and_impact") or {}
    scope = b.get("reader_scope_and_locks") or {}
    world = [pe.get("spatial_boundaries_and_geometry"), pe.get("weather_climate_lighting")]
    world += [x.get("text") for x in pe.get("environmental_state") or []]
    world += list(pe.get("environmental_variables") or [])
    world += [s.get("anchor") for s in b.get("sensory_texture") or []]
    world += list((b.get("material_and_lore_anchors") or {}).get("material_details") or [])
    rev = (wr.get("worldbuilding_revelation") or {}).get("text")
    return {
        "world_requirements": [x for x in world if x],
        "continuity_constraints": [r.get("rule") for r in sa.get("relevant_world_rules") or []]
        + [i.get("institution") for i in sa.get("active_institutions") or []],
        "dialogue_requirements": [x.get("text") for x in sa.get("local_cultural_behavior") or []],
        "required_revelations": [rev] if rev else [],
        "required_setup_payoff": list((b.get("material_and_lore_anchors") or {}).get("lore_and_history_anchors")
                                      or []),
        "forbidden_changes": list(scope.get("withholding_constraints") or []),
        "forbidden_inventions": list(scope.get("do_not_explain") or []),
    }

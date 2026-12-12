"""Scene Brief Rewrite checks (D96, the restructured Scene Brief Rewrite page, 2026-12-12, the Author).

Scene Plan Fix (31) is the Developmental Editorial Refinement Engine. It takes an existing scene brief (Plot 27,
Character 28 or Worldbuilding 29) and the Timeline Check (30) feedback or the Author's revision notes, and returns a
clearer brief that keeps every story decision the notes do not authorize changing. This is an editorial fidelity
problem, not generation. This module holds the parts that need no model:

* the three-layer mutability contract: CANON fields are immutable without an Author note; EDITABLE wording is free;
  OPTIONAL ENHANCEMENTS apply only when the run authorizes them;
* the 10-point Rewrite Fidelity Check, diffed field by field against the source, and its hard gate:
  unrequested changes must be 0;
* the embellishment locks that can be counted: no added beats (scenes), no new named characters, no silent
  promotion of a PROPOSED item;
* the packet's shape (2-3 changelog bullets, no prose or dialogue script);
* the routing after the rewrite: an editorial pass goes straight on to drafting; an authorized plot, chronology or
  lore change goes back through the Logic Check and Gemini 4 Carbon first.

A finding is {"check", "description"}.
"""
from __future__ import annotations

import re

from eos_app.plot_scene_brief import GateRefused, _blank, _f, _norm

LABELS = ("mutability contract and fidelity diff", "embellishment and provenance locks")
BRIEF_TYPES = ("Plot", "Character", "Worldbuilding", "Integrated")
# the 10-point check, each with the revised-brief field it diffs (None: checked from the source's own record)
FIDELITY = (("plot_objective", "dramatic_function"), ("character_objective", "character_objective"),
            ("conflict", "opposition"), ("pov", "pov"), ("chronology", "time"), ("world_rules", "world_rules"),
            ("required_revelation", "required_revelation"),
            ("information_withholding", "required_non_revelation"), ("ending_beat", "ending_beat"),
            ("word_count_target", "target_word_count"))
# CANON fields compared word for word: the facts, not the phrasing
CANON_EXACT = ("pov", "time", "target_word_count", "world_rules", "required_revelation", "required_non_revelation",
               "character_state_change")
EDITABLE = ("wording", "organization", "clarity", "dramatic_emphasis", "specificity", "terminology",
            "instruction_hierarchy")
ENHANCEMENTS = ("subtext", "behavioral_specificity", "emotional_transitions", "sensory_integration",
                "setup_payoff_articulation")
EMBELLISHMENTS = ("adding scenes", "inventing characters", "introducing new lore", "changing character motivations",
                  "increasing stakes", "adding twists", "melodramatizing dialogue", "resolving intentional ambiguity",
                  "explaining implicit subtext", "making a quiet scene cinematic")
STATUSES = ("Preserved", "Authorized Revision")
STRUCTURAL = ("plot_objective", "chronology", "world_rules", "required_revelation", "information_withholding",
              "ending_beat")
CHANGELOG = (2, 3)
_NAME = re.compile(r"\b[A-Z][a-z]{2,}(?:\s[A-Z][a-z]{2,})*\b")
_COMMON = {"The", "She", "His", "Her", "They", "Their", "This", "That", "Then", "When", "Guardrail", "Not"}
_DIALOGUE = re.compile(r'"[^"]{25,}"|“[^”]{25,}”')


def _names(text: str) -> set:
    """Capitalized tokens that are not at a sentence start: the candidates for a named character."""
    out = set()
    for sentence in re.split(r"(?<=[.!?:;])\s+", text or ""):
        for m in _NAME.finditer(sentence):
            if m.start() > 0 and m.group(0) not in _COMMON:
                out.add(m.group(0))
    return out


def check_packet(packet: dict, source: dict, authorized=(), enhancements=()) -> list:
    """The packet against its source brief. authorized: the fidelity points the Author's revision notes change;
    enhancements: the optional enhancements this run may apply."""
    out = []
    if packet.get("brief_type") not in BRIEF_TYPES:
        out.append(_f("brief_type", f"brief_type must be one of {', '.join(BRIEF_TYPES)}"))
    if _norm(packet.get("scene_id")) != _norm(source.get("scene_id")):
        out.append(_f("scene_id", "the packet's scene_id is not the source brief's"))
    log = packet.get("changelog_summary") or []
    if not CHANGELOG[0] <= len(log) <= CHANGELOG[1]:
        out.append(_f("changelog", f"{len(log)} changelog bullets; the packet gives 2-3"))
    rb = packet.get("revised_scene_brief") or {}
    for k, v in rb.items():
        if isinstance(v, str) and _DIALOGUE.search(v):
            out.append(_f("boundary_lock", f"{k} carries dialogue script; the rewrite returns a brief"))
    # the diff: CANON fields must match the source unless the Author authorized that point
    auth = set(authorized)
    diffed = []
    for point, field in FIDELITY:
        if field not in source and field not in rb:
            continue
        same = _norm(rb.get(field)) == _norm(source.get(field)) if field in CANON_EXACT else not _blank(rb.get(field))
        if not same and point not in auth:
            diffed.append(point)
            out.append(_f("unrequested_change", f"{point} changed without an Author revision note"))
    if "character_state_change" in source and _norm(rb.get("character_state_change")) != _norm(
            source.get("character_state_change")) and "character_state" not in auth:
        out.append(_f("unrequested_change", "the character-state delta changed without an Author revision note"))
        diffed.append("character_state")
    # the packet's own fidelity record must agree with the diff and with the gate
    fc = packet.get("rewrite_fidelity_check") or {}
    for point, _ in FIDELITY:
        status = fc.get(point)
        if status not in STATUSES:
            out.append(_f("fidelity_record", f"{point} has no Preserved or Authorized Revision status"))
        elif status == "Authorized Revision" and point not in auth:
            out.append(_f("fidelity_record", f"{point} claims an Author authorization the notes do not give"))
        elif status == "Preserved" and point in diffed:
            out.append(_f("fidelity_record", f"{point} is recorded Preserved but differs from the source"))
    if fc.get("unrequested_changes") != len(diffed):
        out.append(_f("fidelity_record", f"unrequested_changes says {fc.get('unrequested_changes')}, "
                                         f"the diff finds {len(diffed)}"))
    out += embellishments(rb, source)
    # provenance: nothing PROPOSED in the source is INHERITED in the rewrite
    before = {_norm(k): v for k, v in (source.get("provenance") or {}).items()}
    after = {_norm(k): v for k, v in (rb.get("provenance") or {}).items()}
    for k, v in before.items():
        if v == "PROPOSED" and after.get(k) == "INHERITED":
            out.append(_f("silent_promotion", f"PROPOSED item promoted to INHERITED in the rewrite: {k!r}"))
    if rb.get("provenance_status_preserved") is not True:
        out.append(_f("silent_promotion", "provenance_status_preserved is not confirmed"))
    used = [e for e in rb.get("sensory_and_subtext_upgrades") or []
            if (e.get("kind") if isinstance(e, dict) else None) not in set(enhancements)]
    for e in used:
        out.append(_f("enhancement", f"optional enhancement not authorized for this run: {e}"))
    return out


def embellishments(revised: dict, source: dict) -> list:
    """The countable embellishments: added beats (scenes) and newly named characters."""
    out = []
    if len(revised.get("escalation_beats") or []) > len(source.get("escalation_beats") or []):
        out.append(_f("embellishment", "the rewrite adds beats the source does not have (adding scenes)"))
    text = lambda d: " ".join(str(v) for v in d.values() if isinstance(v, str))
    new = sorted(_names(text(revised)) - _names(text(source)) - set(source.get("cast") or []))
    for n in new:
        out.append(_f("embellishment", f"a name the source and its cast do not have: {n!r} (inventing characters)"))
    return out


def gate(packet: dict, source: dict, authorized=(), enhancements=()) -> str:
    """The hard acceptance gate, then the route: 'draft' (editorial pass) or 're-audit' (an authorized plot,
    chronology or lore change goes through the Logic Check and Gemini 4 Carbon first)."""
    found = check_packet(packet, source, authorized, enhancements)
    if found:
        raise GateRefused("; ".join(f["description"] for f in found))
    return "re-audit" if set(authorized) & set(STRUCTURAL) else "draft"

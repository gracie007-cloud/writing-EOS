"""Character Direction Briefs (D73, the restructured Character Director page).

Character Direction (NEW-42) writes one brief per character per scene: how the established character behaves,
speaks and relates, never a rewrite of who the character is. This module holds the parts that need no model: the
brief's required sections, its inheritance from the character's latest APPROVED state delta (D71), the knowledge-state
leak check (the character cannot act on what it has not learned yet), the counterpart list and the AUTHOR DECISION
flags that send a brief to the Author.

    knowledge_state = {"known": ["..."], "not_yet": ["..."]}     per character, at this scene

A finding is {"check", "description"}. Nothing is repaired here; Character Direction Fix (NEW-43) diagnoses a failed
check before proposing a correction.
"""

from __future__ import annotations

import json

LABEL = "direction brief inheritance and knowledge checks"   # the code part, as component_inputs.yaml names it
SECTIONS = ("direction_brief_id", "project_id", "character_id", "chapter_and_scene_id", "inherited_delta_ref",
            "entering_character_state", "scene_objectives", "emotional_and_psychological_direction",
            "voice_and_embodiment", "canon_constraints", "direction_notes")
REQUIRED_TEXT = (("scene_objectives", "surface_objective"), ("scene_objectives", "behavioral_strategy"),
                 ("entering_character_state", "psychological_and_emotional"))
AUTHOR_FLAG = "AUTHOR DECISION"


def latest_approved_delta(deltas, character_id: str):
    """The id of the character's most recent APPROVED delta record (records in story order), or None."""
    approved = [d for d in deltas if d.get("canon_status") == "APPROVED"
                and d.get("event_identification", {}).get("character_id") == character_id]
    return approved[-1]["delta_record_id"] if approved else None


def _performance_text(brief: dict) -> str:
    """Everything the brief tells the writer to perform. Canon constraints are left out: they name what is forbidden."""
    body = {k: v for k, v in brief.items() if k != "canon_constraints"}
    return json.dumps(body, ensure_ascii=False).casefold()


def check_brief(brief: dict, deltas=(), knowledge_state=None) -> list:
    out = []

    def find(check, text):
        out.append({"check": check, "description": text})

    for key in SECTIONS:
        if key not in brief:
            find("schema", f"the brief has no {key}")
    if out:
        return out
    for section, field in REQUIRED_TEXT:
        if not str(brief[section].get(field, "")).strip():
            find("schema", f"{section}.{field} is empty")
    who = brief["character_id"]
    expected = latest_approved_delta(deltas, who)
    if brief["inherited_delta_ref"] != expected:
        find("delta inheritance", f"the brief inherits {brief['inherited_delta_ref']!r}; the latest approved delta "
                                  f"for {who} is {expected!r}")
    text = _performance_text(brief)
    for fact in (knowledge_state or {}).get("not_yet", []):
        if fact.strip() and fact.casefold() in text:
            find("knowledge leak", f"{who} does not know yet: {fact!r}")
    seen = set()
    for m in brief["emotional_and_psychological_direction"].get("relational_modulations", []):
        other = m.get("counterpart_character_id", "")
        if other == who:
            find("relationship dynamics", f"{who} is listed as its own counterpart")
        elif other in seen:
            find("relationship dynamics", f"counterpart {other} is directed twice")
        seen.add(other)
    return out


def author_decisions(brief: dict) -> list:
    """The unresolved AUTHOR DECISION flags in the brief's direction notes."""
    notes = brief.get("direction_notes", {})
    flags = list(notes.get("author_decisions", []))
    flags += [n for n in notes.get("mandatory_beats", []) + notes.get("permissible_variations", [])
              if AUTHOR_FLAG in n]
    return flags


def needs_author(brief: dict) -> bool:
    return bool(author_decisions(brief))

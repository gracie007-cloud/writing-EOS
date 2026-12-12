"""Character Sheet checks (D87, the restructured Character Sheet Generator page).

Character Sheet (CD-09) is the character interface, not another analysis engine: it compresses the approved
Character Profile (CD-08) into a reference an author can write from in thirty seconds, and it invents no canon. One
versioned record yields three synchronized views, the Quick Sheet (layer 1), the Writer's Sheet (layers 2-4) and the
Machine Character Record (the JSON), and it feeds Character Voice Guide (the Character Style Bible) and the drafting
agents. This module holds the parts that need no model:

* the record schema and its three views;
* epistemic status preservation: a field the profile holds as inferred or unknown is never promoted to fact;
* the anti-generic safeguard: behaviour over adjective lists ("intelligent, independent, loyal, and determined");
* the distinctiveness test: could another character in the manuscript plausibly receive this exact description?
* non-destructive versioning: an Act III sheet is a new version; the Act I state is never overwritten.
"""

from __future__ import annotations

import copy
import json
import re

LABELS = ("character sheet checks", "sheet version history")
QUICK = ("character_name", "aliases_or_titles", "age_and_pronouns", "story_role", "occupation_location_era",
         "one_sentence_identity", "defining_contradiction", "personality_signature", "archetype_and_type",
         "narrative_function", "current_arc", "signature_trait_behavior_object", "voice_signature")
BEHAVIOR = ("typical", "under_pressure", "when_angry_afraid_ashamed", "when_powerless_or_victorious", "when_alone")
DIALOGUE_STATES = ("calm", "angry", "afraid", "lying", "intimate", "embarrassed", "powerful_vs_powerless")
VERSIONING = ("character_id", "version", "created", "last_updated", "canonical_state", "current_narrative_state",
              "previous_version_ref", "changed_since_last_version", "approved_changes", "unresolved_changes",
              "author_decisions_required")
REQUIRED = ("versioning", "layer_1_quick_snapshot", "layer_2_human_dossier", "layer_3_relationship_and_narrative",
            "layer_4_writers_performance_sheet", "epistemic_field_statuses", "distinctiveness_test")
STATUSES = ("CANON", "ESTABLISHED", "PROVISIONAL", "INFERRED", "OPTION", "UNKNOWN", "CONTRADICTORY",
            "AUTHOR_DECISION_REQUIRED")
# how firmly each register bucket holds a field: a sheet may keep or lower a field's standing, never raise it
_SHEET_RANK = {"canon": 3, "established": 2, "provisional_or_inferred": 1, "unknown": 0}
_PROFILE_RANK = {"immutable_canon": 3, "established": 2, "provisional_or_inferred": 1, "unknown_do_not_invent": 0,
                 "author_decisions_required": 0}
# the fields the distinctiveness test compares across the cast
SIGNATURE = ("one_sentence_identity", "defining_contradiction", "personality_signature", "voice_signature")
_SUBJECT = re.compile(r"^(?:she|he|they|it|[a-z]+)\s+(?:is|are)\s+", re.I)


class SheetHistoryIsAppendOnly(Exception):
    """A sheet version may not be rewritten, reordered or replaced; a change is a new version."""


def _blank(v) -> bool:
    return v is None or (isinstance(v, (str, list, dict)) and not v)


def _f(check, description):
    return {"check": check, "description": description}


def is_generic(text: str) -> bool:
    """An adjective list rather than behaviour: every part, split on commas, "and" and "but", is a single word
    ("intelligent, independent, loyal, and determined"; "confident but insecure")."""
    body = _SUBJECT.sub("", str(text or "").strip().rstrip("."))
    parts = [p.strip() for p in re.split(r",|\band\b|\bbut\b", body) if p.strip()]
    return len(parts) >= 2 and all(len(p.split()) == 1 for p in parts)


def check_sheet(s: dict) -> list:
    findings = [_f("schema", f"missing {k}") for k in REQUIRED if _blank(s.get(k))]
    v = s.get("versioning") or {}
    findings += [_f("versioning", f"versioning needs {k}") for k in ("character_id", "version", "canonical_state",
                                                                    "current_narrative_state") if _blank(v.get(k))]
    q = s.get("layer_1_quick_snapshot") or {}
    findings += [_f("quick sheet", f"the Quick Sheet needs {k}") for k in QUICK
                 if _blank(q.get(k)) and k != "aliases_or_titles"]
    h = s.get("layer_2_human_dossier") or {}
    rules = h.get("behavioral_triggers_by_condition") or {}
    findings += [_f("behaviour", f"no behaviour for {k}") for k in BEHAVIOR if _blank(rules.get(k))]
    perf = s.get("layer_4_writers_performance_sheet") or {}
    by_state = perf.get("dialogue_by_state") or {}
    findings += [_f("dialogue", f"no dialogue guidance when {k}") for k in DIALOGUE_STATES if _blank(by_state.get(k))]
    sample = [ln for ln in str((perf.get("voice") or {}).get("dialogue_sample") or "").splitlines() if ln.strip()]
    if not 2 <= len(sample) <= 3:
        findings.append(_f("dialogue", f"the dialogue sample is 2-3 lines, got {len(sample)}"))
    texts = [(f"quick sheet {k}", q.get(k)) for k in ("one_sentence_identity", "defining_contradiction",
                                                     "personality_signature")]
    texts += [(f"behaviour {k}", rules.get(k)) for k in BEHAVIOR]
    texts += [("contradictions", c) for c in (h.get("psychological_profile") or {}).get("contradictions_and_defenses")
              or []]
    findings += [_f("anti-generic", f"{where} is an adjective list ({t!r}); write the behaviour")
                 for where, t in texts if isinstance(t, str) and is_generic(t)]
    return findings


def promoted(sheet: dict, profile: dict) -> list:
    """Epistemic status preservation: compared with the Character Profile's register, a sheet never turns an
    inference, an option or an unknown into fact."""
    reg = (((profile.get("layers") or {}).get("12_canon_and_evidence") or {}).get("field_status_register") or {})
    held = {f: _PROFILE_RANK[b] for b, fields in reg.items() if b in _PROFILE_RANK for f in fields or []}
    findings = []
    for bucket, fields in (sheet.get("epistemic_field_statuses") or {}).items():
        for f in fields or []:
            if f in held and _SHEET_RANK.get(bucket, 0) > held[f]:
                findings.append(_f("epistemic status", f"{f} is held lower upstream but the sheet files it as {bucket}"))
    return findings


def distinctiveness(cast: list) -> list:
    """Could another character plausibly receive this exact description? Pairs that share a signature field."""
    def norm(t):
        return re.sub(r"\W+", " ", str(t or "")).strip().casefold()
    out = []
    for i, a in enumerate(cast):
        for b in cast[i + 1:]:
            qa, qb = a.get("layer_1_quick_snapshot") or {}, b.get("layer_1_quick_snapshot") or {}
            for k in SIGNATURE:
                if norm(qa.get(k)) and norm(qa.get(k)) == norm(qb.get(k)):
                    out.append(_f("distinctiveness", f"{qa.get('character_name')} and {qb.get('character_name')} "
                                                     f"share the same {k}; isolate what is theirs alone"))
    return out


def views(sheet: dict) -> dict:
    """The three synchronized views of one record."""
    return {"quick": sheet.get("layer_1_quick_snapshot"),
            "writers": {k: sheet.get(k) for k in ("layer_2_human_dossier", "layer_3_relationship_and_narrative",
                                                  "layer_4_writers_performance_sheet")},
            "machine": json.dumps(sheet, sort_keys=True, ensure_ascii=False)}


def revise(history: list, sheet: dict) -> list:
    """Append a new version. The history is append-only: a version id is never reused, each new version names the
    one before it, and the stored states are copies, so the Act I sheet survives the Act III update."""
    v = sheet.get("versioning") or {}
    if any((h.get("versioning") or {}).get("version") == v.get("version") for h in history):
        raise SheetHistoryIsAppendOnly(f"version {v.get('version')!r} already exists; a change is a new version")
    last = (history[-1].get("versioning") or {}).get("version") if history else None
    if history and v.get("previous_version_ref") != last:
        raise SheetHistoryIsAppendOnly(f"the new version must follow {last!r}, not {v.get('previous_version_ref')!r}")
    return [*history, copy.deepcopy(sheet)]

"""Character State Delta Records (D71, the restructured Character State Delta Analyst page).

Character Changes Log (36) writes one record per character per relevant event, in the page's JSON schema; the two
co-lead checks fill its integrity checks. This module holds the parts that need no model: the schema's closed
vocabularies, the page's six safeguards as checks, the persistent changes waiting for the Author, and the Author's
approval, which is the only way a record leaves PROVISIONAL (no silent canon updates).
"""

from __future__ import annotations

import copy

LABEL = "delta record schema and safeguards"      # the code part, as component_inputs.yaml names it
DIMENSIONS = ("cognitive", "emotional", "motivational", "behavioral", "relational", "identity", "agency",
              "physical_situational", "narrative_knowledge")
MAGNITUDES = ("negligible", "minor", "moderate", "major", "transformative")
CHANGE_TYPES = ("temporary", "persistent", "cumulative", "unresolved")
EPISTEMIC = ("VERIFIED_IN_TEXT", "INFERRED", "AMBIGUOUS", "UNKNOWN", "AUTHOR_DECISION_REQUIRED")
INCONSISTENCY = ("NONE", "INTENTIONAL_CHARACTER_INCONSISTENCY", "UNEXPLAINED_NARRATIVE_ERROR")
LASTING = ("persistent", "cumulative")
SECTIONS = ("delta_record_id", "project_id", "canon_status", "event_identification", "before_state", "state_changes",
            "causal_explanation", "after_state", "integrity_checks")


def check_record(rec: dict, emitted: bool = True) -> list:
    """Every way a record breaks the schema or a safeguard. `emitted`: it has just been written, so it must be
    PROVISIONAL (an APPROVED record only comes from approve)."""
    out = []

    def find(safeguard, text):
        out.append({"safeguard": safeguard, "description": text})

    for key in SECTIONS:
        if key not in rec:
            find("schema", f"the record has no {key}")
    if out:
        return out
    if rec["canon_status"] not in ("PROVISIONAL", "APPROVED"):
        find("schema", f"canon_status {rec['canon_status']!r} is neither PROVISIONAL nor APPROVED")
    elif emitted and rec["canon_status"] != "PROVISIONAL":
        find("no silent canon updates", "a new record must be PROVISIONAL until the Author approves it")
    protected = set(rec["after_state"].get("unchanged_traits_and_immutable_facts", []))
    for n, ch in enumerate(rec["state_changes"], 1):
        where = f"change {n} ({ch.get('dimension')})"
        for field, allowed in (("dimension", DIMENSIONS), ("magnitude", MAGNITUDES), ("change_type", CHANGE_TYPES),
                               ("epistemic_label", EPISTEMIC)):
            if ch.get(field) not in allowed:
                find("schema", f"{where}: {field} {ch.get(field)!r} is not one of {', '.join(allowed)}")
        label = ch.get("epistemic_label")
        if not ch.get("textual_evidence", "").strip() and label not in ("UNKNOWN", "AUTHOR_DECISION_REQUIRED"):
            find("causal traceability", f"{where} cites no textual evidence")
        if ch.get("change_type") in LASTING and label != "VERIFIED_IN_TEXT":
            find("no invented change", f"{where} is called {ch['change_type']} but is {label}, not verified in text")
        if ch.get("change_type") == "persistent" and ch.get("dimension") == "emotional":
            find("no invented change", f"{where}: one emotional reaction is not a permanent shift; call it "
                                       f"temporary or cumulative, or move it to the dimension it changes")
        if ch.get("previous_state") in protected:
            find("stable identity protection", f"{where} changes {ch['previous_state']!r}, which is Level 1 canon")
    if any(ch.get("magnitude") in ("moderate", "major", "transformative") for ch in rec["state_changes"]) and \
            not rec["causal_explanation"].get("triggering_event", "").strip():
        find("causal traceability", "a moderate or larger change has no triggering event")
    ic = rec["integrity_checks"]
    kind = ic.get("inconsistency_type")
    if kind not in INCONSISTENCY:
        find("schema", f"inconsistency_type {kind!r} is not one of {', '.join(INCONSISTENCY)}")
    if ic.get("contradicts_existing_canon") and kind == "NONE":
        find("contradiction detection", "the record contradicts canon but names no inconsistency type")
    if kind == "UNEXPLAINED_NARRATIVE_ERROR" and not ic.get("author_resolution_required"):
        find("contradiction detection", "an unexplained narrative error must go to the Author")
    if ic.get("planned_but_unearned_flags") and ic.get("transition_sufficiently_earned"):
        find("no invented change", "a planned shift is flagged unearned, yet the transition is marked earned")
    return out


def needs_author(rec: dict) -> bool:
    """The record waits for an Author decision (uncertainty preserved, an unearned plan, or a lasting change)."""
    ic = rec.get("integrity_checks", {})
    return bool(ic.get("author_resolution_required") or ic.get("planned_but_unearned_flags")
                or any(ch.get("epistemic_label") == "AUTHOR_DECISION_REQUIRED" for ch in rec.get("state_changes", []))
                or (rec.get("canon_status") == "PROVISIONAL" and pending_canon_updates([rec])))


def pending_canon_updates(records) -> list:
    """The persistent and cumulative changes of PROVISIONAL records: what would enter the Story Bible on approval."""
    return [{"delta_record_id": r["delta_record_id"], "character_id": r["event_identification"]["character_id"],
             "scene_id": r["event_identification"].get("scene_id", ""), "dimension": ch["dimension"],
             "new_state": ch["new_state"]}
            for r in records if r.get("canon_status") == "PROVISIONAL"
            for ch in r.get("state_changes", []) if ch.get("change_type") in LASTING]


def approve(rec: dict) -> dict:
    """The Author's approval: a copy marked APPROVED. Refused while the record breaks a safeguard."""
    problems = check_record(rec)
    if problems:
        raise ValueError("cannot approve: " + "; ".join(p["description"] for p in problems))
    done = copy.deepcopy(rec)
    done["canon_status"] = "APPROVED"
    return done

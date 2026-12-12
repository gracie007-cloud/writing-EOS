"""Controlled Revision passes (D74, the restructured Controlled Revision page).

Rewrite (35) makes the smallest effective changes the Author authorized, under a locked Controlled Revision Contract,
and returns the revised passage with a Change Log, a Fidelity Report, a Regression Report and the issues left for the
Author. This module holds the parts that need no model: the contract's eight fields, its one primary mode of eleven,
the deterministic paragraph diff, the negative-constraint and protected-line checks, the traceability of every
material change to the Change Log, and the Author's disposition, which can always roll back to the original.

Mechanical constraints are written into the contract as plain entries:
    forbidden_changes:   "banned: <word or phrase>"   it must not appear in the revision unless the original had it
                         "locked: <exact text>"       a line that must survive byte for byte
    protected_strengths: "keep: <exact text>"         the same, for a strength the Author named
Other entries are for the models and the checkers; code does not judge them.
"""

from __future__ import annotations

import copy
import re

LABEL = "revision contract, diff and constraint checks"   # the code part, as component_inputs.yaml names it
MODES = ("Surgical", "Clarity", "Rhythm", "Voice", "Subtext", "Emotional precision", "Compression", "Expansion",
         "Continuity repair", "Structural repair", "Line polish")
INTENSITIES = ("Minimal", "Moderate", "Substantial")
DISPOSITIONS = ("PENDING", "ACCEPTED", "SELECTIVELY_RETAINED", "REJECTED_ROLLBACK")
CONTRACT_FIELDS = ("primary_mode", "revision_intensity", "original_passage", "revision_objective",
                   "protected_strengths", "immutable_constraints", "permitted_changes", "forbidden_changes",
                   "acceptance_criteria")


def paragraphs(text: str) -> list:
    return [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]


def changed_paragraphs(original: str, revised: str) -> list:
    """The original paragraphs that do not survive unchanged in the revision (the deterministic diff)."""
    kept = set(paragraphs(revised))
    return [p for p in paragraphs(original) if p not in kept]


def _entries(items, prefix):
    n = len(prefix)
    return [i[n:].strip() for i in items if i.lower().startswith(prefix)]


def check_contract(contract: dict) -> list:
    out = []
    for key in CONTRACT_FIELDS:
        value = contract.get(key)
        if value is None or (isinstance(value, str) and not value.strip()):
            out.append({"check": "contract", "description": f"the contract has no {key}"})
    if out:
        return out
    if contract["primary_mode"] not in MODES:
        out.append({"check": "contract", "description": f"primary mode {contract['primary_mode']!r} is not one of the "
                                                        f"eleven"})
    for m in contract.get("secondary_modes_authorized", []):
        if m not in MODES or m == contract["primary_mode"]:
            out.append({"check": "contract", "description": f"secondary mode {m!r} is not a second authorized mode"})
    if contract["revision_intensity"] not in INTENSITIES:
        out.append({"check": "contract", "description": f"intensity {contract['revision_intensity']!r} is not one of "
                                                        f"{', '.join(INTENSITIES)}"})
    if not contract["acceptance_criteria"]:
        out.append({"check": "contract", "description": "the contract has no acceptance criteria"})
    return out


def check_pass(rp: dict) -> list:
    """Every way a revision pass breaks its contract or misreports itself."""
    contract, outputs = rp.get("contract", {}), rp.get("outputs", {})
    out = check_contract(contract)
    if out:
        return out
    original, revised = contract["original_passage"], outputs.get("revised_passage", "")

    def find(check, text):
        out.append({"check": check, "description": text})

    if not revised.strip():
        find("outputs", "the pass returned no revised passage")
        return out
    low_orig, low_rev = original.casefold(), revised.casefold()
    for term in _entries(contract["forbidden_changes"], "banned:"):
        if term.casefold() in low_rev and term.casefold() not in low_orig:
            find("negative constraint", f"the revision introduces banned {term!r}")
    for line in _entries(contract["forbidden_changes"], "locked:") + _entries(contract["protected_strengths"], "keep:"):
        if line in original and line not in revised:
            find("protected text", f"{line!r} did not survive the revision")
    log = outputs.get("change_log", [])
    for c in log:
        if c.get("original_excerpt", "") not in original or c.get("revised_excerpt", "") not in revised:
            find("change log", f"change {c.get('change_id')} does not match the original and the revision")
        if not c.get("rationale", "").strip():
            find("change log", f"change {c.get('change_id')} gives no rationale")
    for p in changed_paragraphs(original, revised):
        if not any(c.get("original_excerpt") and c["original_excerpt"] in p for c in log):
            find("collateral change", f"a paragraph changed with no Change Log entry: {p[:60]!r}")
    if contract["primary_mode"] == "Surgical" and len(changed_paragraphs(original, revised)) > 1:
        find("scope", "a Surgical pass changed more than one paragraph")
    fidelity = outputs.get("fidelity_report", {})
    if out and fidelity.get("contract_compliant"):
        find("fidelity report", "the Fidelity Report claims compliance, but the pass breaks its contract")
    return out


def dispose(rp: dict, disposition: str, keep=()) -> dict:
    """The Author's disposition: a copy carrying it and the final text. Rollback restores the original exactly;
    Selectively retained applies only the kept Change Log entries to the original."""
    if disposition not in DISPOSITIONS[1:]:
        raise ValueError(f"disposition must be one of {', '.join(DISPOSITIONS[1:])}")
    done = copy.deepcopy(rp)
    original = rp["contract"]["original_passage"]
    if disposition == "ACCEPTED":
        problems = check_pass(rp)
        if problems:
            raise ValueError("cannot accept: " + "; ".join(p["description"] for p in problems))
        final = rp["outputs"]["revised_passage"]
    elif disposition == "REJECTED_ROLLBACK":
        final = original
    else:
        final = original
        for c in rp["outputs"].get("change_log", []):
            if c.get("change_id") in keep:
                if c["original_excerpt"] not in final:
                    raise ValueError(f"change {c['change_id']} no longer applies to the text")
                final = final.replace(c["original_excerpt"], c["revised_excerpt"], 1)
    done["outputs"]["author_disposition"] = disposition
    done["outputs"]["final_passage"] = final
    return done

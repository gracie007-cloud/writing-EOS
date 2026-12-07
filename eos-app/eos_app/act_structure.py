"""The arithmetic of an Act Structure Spec and its seal (D70, the restructured Act Structure Recommender page).

A model proposes 3 to 5 candidate architectures and never ranks them; code checks each one's sums and, once the
Author approves one, seals it so the Outline reads exactly what was approved (the page's immutable spec).

    spec = {"chapters": 30,
            "acts": [{"name": "Act 1", "start": 1, "end": 8}, ...],                 chapters, inclusive
            "pressure_points": [{"name": "Inciting disruption", "act": "Act 1", "chapter": 3}, ...]}

check_spec returns each act's share of the book (for the Candidate Card, never a score) and findings. A finding is
Probable: code cannot judge Structural Necessity, so a boundary closer than BOUNDARY_WINDOW chapters to the next is
sent to the Act Boundary Test, not called wrong. Nothing is repaired here.
"""

from __future__ import annotations

import copy
import hashlib
import json

LABEL = "act shares, coverage, boundary spacing and pressure points"   # the code parts, as component_inputs.yaml
SEAL_LABEL = "spec seal"                                                 # names them
BOUNDARY_WINDOW = 5          # the Act Boundary Test: a boundary that can move five chapters without consequence


def check_spec(spec: dict) -> dict:
    n, acts = spec["chapters"], spec.get("acts", [])
    findings = []

    def find(kind, text):
        findings.append({"finding_id": f"ACT-{len(findings) + 1:03d}", "kind": kind, "description": text,
                         "classification": "Probable"})

    if n < 1:
        find("coverage", f"the book has {n} chapters")
        return {"shares": {}, "findings": findings}
    names = [a["name"] for a in acts]
    for name in sorted({x for x in names if names.count(x) > 1}):
        find("document_consistency", f"act name {name} is used twice")
    expected = 1
    for a in acts:
        if a["end"] < a["start"]:
            find("coverage", f"{a['name']} ends (chapter {a['end']}) before it starts (chapter {a['start']})")
        if a["start"] > expected:
            find("coverage", f"chapters {expected} to {a['start'] - 1} belong to no act")
        elif a["start"] < expected:
            find("coverage", f"{a['name']} starts at chapter {a['start']}, inside the act before it")
        expected = max(expected, a["end"] + 1)
    if acts and acts[-1]["end"] != n:
        find("coverage", f"the last act ends at chapter {acts[-1]['end']}; the book has {n}")
    if not acts:
        find("coverage", "the spec has no acts")
    for a, b in zip(acts, acts[1:]):
        if 0 < b["start"] - a["start"] < BOUNDARY_WINDOW:
            find("act_boundary_test", f"{b['name']} starts {b['start'] - a['start']} chapters after {a['name']}: "
                                      f"test whether the boundary is structural or artificial")
    span = {a["name"]: (a["start"], a["end"]) for a in acts}
    for p in spec.get("pressure_points", []):
        if not 1 <= p["chapter"] <= n:
            find("pressure_point", f"{p['name']} sits at chapter {p['chapter']}, outside the book")
        elif p["act"] not in span:
            find("pressure_point", f"{p['name']} names {p['act']}, which is not an act of this spec")
        elif not span[p["act"]][0] <= p["chapter"] <= span[p["act"]][1]:
            find("pressure_point", f"{p['name']} sits at chapter {p['chapter']}, outside {p['act']} "
                                   f"(chapters {span[p['act']][0]} to {span[p['act']][1]})")
    shares = {a["name"]: round(100 * max(0, a["end"] - a["start"] + 1) / n, 1) for a in acts}
    return {"shares": shares, "findings": findings}


def _digest(spec: dict) -> str:
    body = {k: v for k, v in spec.items() if k not in ("seal", "status")}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def seal(spec: dict) -> dict:
    """The Author's approved spec, sealed: a copy with status APPROVED and the digest of its content."""
    sealed = copy.deepcopy(spec)
    sealed["status"], sealed["seal"] = "APPROVED", _digest(spec)
    return sealed


def verify(sealed: dict) -> bool:
    """True only for an APPROVED spec whose content still matches its seal."""
    return sealed.get("status") == "APPROVED" and sealed.get("seal") == _digest(sealed)

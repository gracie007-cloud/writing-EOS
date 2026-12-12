"""The Blurb Generator's mechanical parts (D113, the restructured Blurb Generator page, 2026-12-12).

Blurb (40) is the Narrative Compression & Blurb Engine: it compresses the finished book into the least a reader needs
to want it, "the most interesting thing the reader can know without knowing enough to stop needing the book". It is
outside-in: the drafting model never summarizes its own prose, and the engine reads the whole manuscript with its
ending, never a synopsis alone. It is distinct from the Book Sales Pitch (NEW-09), the Story Pitch (5) and the
synopsis (11), and it reads only an APPROVED Positioning Bible (NEW-51).

Code holds what can be checked without a model:
- the inputs (the full manuscript with its ending, the approved bible, the Author's spoiler policy);
- the Stage 1 compression spec and the four Stage 2 formats with their word ranges (the retail blurb in three
  paragraphs, hard maximum 175 words, no rhetorical-question ending);
- the spoiler firewall: the eight never-reveal elements, checked against the spec's boundary and the spoiler policy;
- the sentence-function audit (every retail sentence is PREMISE, CHARACTER, CONFLICT, STAKES or CURIOSITY);
- the 13-item anti-"AI blurb" ban list, passive constructions, and naming the shelf instead of signalling it;
- the bible's boundaries, staleness when the bible moves on, the bounded Stage 3 voice polish, and Author approval.
The Media Director's blurb contract (eos_app.media_director.check_blurb) stays its looser hand-off check.
A finding is {"check", "description"}.
"""
from __future__ import annotations

import re

from eos_app import positioning_bible
from eos_app.plot_scene_brief import GateRefused, _blank, _f, _norm
from eos_app.prose_contract import word_count

LABELS = ("two-stage compression and the four formats", "spoiler firewall, sentence-function audit and ban list")
STEP = "40"
UPSTREAM = ("36.5", "NEW-13.2", "NEW-49", "NEW-51", "NEW-48", "4.1")

ELEMENTS = ("Hook & Ordinary World", "Protagonist", "Disruption", "Impossible Choice & Stakes", "Curiosity Gap")
SPEC = ("core_promise", "protagonist", "inciting_incident", "central_conflict", "stakes", "primary_mystery",
        "genre_signals", "emotional_promise", "spoiler_boundary")
FORMATS = {   # format: (low, high, hard maximum)
    "one_line_logline": (20, 30, 30),
    "short_hook": (25, 40, 40),
    "retail_blurb": (100, 150, 175),
    "extended_blurb": (180, 250, 250),
}
RETAIL = "retail_blurb"
RETAIL_PARAGRAPHS = 3

NEVER_REVEAL = ("Final confrontation", "Final identity reveal", "Major betrayal", "Ultimate character transformation",
                "Resolution of central mystery", "Ending", "Late-act reversal", "Secret that drives the climax")
MAY_REVEAL = ("Premise", "Inciting incident", "Primary antagonist / opposing force", "Initial stakes",
              "Early complications", "The central unanswered question")
FUNCTIONS = ("PREMISE", "CHARACTER", "CONFLICT", "STAKES", "CURIOSITY")
BANNED = ("in a world where", "but everything changes", "little does she know", "as dark forces gather",
          "a gripping tale of", "an action packed rollercoaster", "unravel a web of secrets", "unravel the truth",
          "race against time", "will she have what it takes", "secrets will be revealed",
          "a journey that will change everything", "nothing will ever be the same")
GENRE_SIGNALS = {
    "Romantic Fantasy": ("relationship tension", "longing", "impossible choice"),
    "Psychological Thriller": ("uncertainty", "danger", "unreliable perception"),
    "Epic Fantasy": ("scale", "political stakes", "destiny", "world conflict"),
    "Literary Fiction": ("character dilemma", "interior conflict", "thematic tension"),
    "Horror": ("threat", "vulnerability", "dread", "unknown consequence"),
}
PASSIVE = re.compile(r"\b(?:is|was|were|are|been|being|be)\s+\w+(?:ed|en)\s+by\b")
STALE = "STALE — REQUIRES REVIEW"


def sentences(text: str) -> list:
    return [s for s in re.split(r"(?<=[.!?])\s+", str(text).strip()) if s.strip()]


def paragraphs(text: str) -> list:
    return [p for p in re.split(r"\n\s*\n", str(text).strip()) if p.strip()]


def _has(text: str, phrase: str) -> bool:
    return f" {_norm(phrase)} " in f" {_norm(text)} "


# ---- the inputs -----------------------------------------------------------------------------------------------------

def require_inputs(bible: dict, manuscript: dict, spoiler_policy: list) -> dict:
    """Refused until the bible is APPROVED and the engine holds the whole book, ending included."""
    view = positioning_bible.read_for("Blurb", bible)
    if manuscript.get("source") == "synopsis":
        raise GateRefused("never write a blurb from a synopsis alone; it needs the full manuscript (NEW-48)")
    if _blank(manuscript.get("text")) or _blank(manuscript.get("ending")):
        raise GateRefused("the engine needs the complete manuscript and its ending to know where the firewall lies")
    if spoiler_policy is None:
        raise GateRefused("the Author's spoiler policy is a required input (an empty list says nothing is locked)")
    return view


def build_packet(bible: dict, project_id: str) -> dict:
    return {"project_id": project_id, "positioning_bible_version": bible.get("version"),
            "stage_1_narrative_compression": {k: ([] if k in ("genre_signals", "spoiler_boundary") else "")
                                              for k in SPEC},
            "stage_2_deliverables": {k: "" for k in FORMATS}, "sentence_function_audit": [],
            "governance_checks": {"spoiler_firewall_passed": False, "banned_cliches_count": None,
                                  "rhetorical_question_ending": None, "positioning_boundaries_honored": False,
                                  "voice_polish_applied": False},
            "author_approved": False}


# ---- the checks -----------------------------------------------------------------------------------------------------

def check_spec(spec: dict) -> list:
    out = [_f("spec", f"Stage 1 needs its {k.replace('_', ' ')}") for k in SPEC if _blank(spec.get(k))]
    return out


def check_formats(deliverables: dict) -> list:
    out = []
    for name, (lo, hi, cap) in FORMATS.items():
        text = deliverables.get(name, "")
        n = word_count(text)
        if n == 0:
            out.append(_f("format", f"{name.replace('_', ' ')} is missing"))
        elif n > cap:
            out.append(_f("format", f"{name.replace('_', ' ')} runs {n} words; the maximum is {cap}"))
        elif n < lo or (name != RETAIL and n > hi):
            out.append(_f("format", f"{name.replace('_', ' ')} runs {n} words; it is {lo}–{hi}"))
    retail = deliverables.get(RETAIL, "")
    if retail and len(paragraphs(retail)) != RETAIL_PARAGRAPHS:
        out.append(_f("format", f"the retail blurb is {RETAIL_PARAGRAPHS} paragraphs: character and status quo, "
                                "inciting incident and rising stakes, the impossible choice"))
    if retail.strip().endswith("?"):
        out.append(_f("format", "the retail blurb ends on a rhetorical question"))
    return out


def firewall(deliverables: dict, boundary: list, policy: list) -> list:
    """Nothing past the spoiler boundary or locked by the Author's policy appears in any format."""
    locked = [s for s in list(boundary) + list(policy) if not _blank(s)]
    return [_f("spoiler", f"{name.replace('_', ' ')} reveals '{s}'") for name, text in deliverables.items()
            for s in locked if _has(text, s)]


def function_audit(retail: str, audit: list) -> list:
    n = len(sentences(retail))
    out = []
    if len(audit) != n:
        out.append(_f("function", f"the retail blurb has {n} sentences and the audit covers {len(audit)}"))
    out += [_f("function", f"sentence {a.get('sentence_index')} carries no function ({a.get('function')!r}); cut it")
            for a in audit if a.get("function") not in FUNCTIONS or a.get("passes_function_check") is False]
    return out


def cliches(deliverables: dict, ironic: tuple = ()) -> list:
    allowed = {_norm(x) for x in ironic}
    out = [_f("cliche", f"{name.replace('_', ' ')} uses the banned '{b}'") for name, text in deliverables.items()
           for b in BANNED if b not in allowed and _has(text, b)]
    out += [_f("passive", f"{name.replace('_', ' ')}: '{m.group(0)}' is passive") for name, text in deliverables.items()
            for m in PASSIVE.finditer(str(text).lower())]
    return out


def shelf_named(retail: str, labels) -> list:
    """The blurb signals the genre through tension and imagery; it never announces the shelf."""
    return [_f("genre", f"the retail blurb names the shelf '{x}' instead of signalling it")
            for x in labels if not _blank(x) and _has(retail, x)]


def audit(packet: dict, bible: dict, policy: list, ironic: tuple = ()) -> list:
    spec, d = packet["stage_1_narrative_compression"], packet["stage_2_deliverables"]
    spoil = firewall(d, spec.get("spoiler_boundary", []), policy)
    cl = cliches(d, ironic)
    bounds = positioning_bible.enforce_boundaries(" ".join(d.values()), bible)
    labels = {(bible.get("positioning") or {}).get("market_category", ""),
              (bible.get("manuscript_identity") or {}).get("subgenre", "")} | set(GENRE_SIGNALS)
    findings = check_spec(spec) + check_formats(d) + spoil + function_audit(d.get(RETAIL, ""),
                                                                           packet["sentence_function_audit"]) \
        + cl + bounds + shelf_named(d.get(RETAIL, ""), labels)
    if packet.get("positioning_bible_version") != bible.get("version"):
        findings.append(_f("version", STALE))
    packet["governance_checks"].update(
        spoiler_firewall_passed=not spoil, banned_cliches_count=sum(f["check"] == "cliche" for f in cl),
        rhetorical_question_ending=d.get(RETAIL, "").strip().endswith("?"), positioning_boundaries_honored=not bounds)
    return findings


# ---- after the draft ------------------------------------------------------------------------------------------------

def polish(packet: dict, polished: dict, bible: dict, policy: list) -> dict:
    """The optional Stage 3 voice pass: accepted only if every lock still holds and no format grows past its ceiling."""
    trial = dict(packet, stage_2_deliverables=dict(packet["stage_2_deliverables"], **polished),
                 governance_checks=dict(packet["governance_checks"]))
    findings = audit(trial, bible, policy)
    if findings:
        raise GateRefused(f"the voice polish breaks {len(findings)} lock(s): " + "; ".join(
            f["description"] for f in findings[:3]))
    trial["governance_checks"]["voice_polish_applied"] = True
    return trial


def flag_stale(packets: list, bible: dict) -> list:
    return [dict(p, status=STALE, author_approved=False) if p.get("positioning_bible_version") != bible.get("version")
            else p for p in packets]


def approve(packet: dict, findings: list, approved_by: str | None) -> dict:
    if _blank(approved_by):
        raise GateRefused("the Author approves the blurb set")
    g = packet.get("governance_checks") or {}
    if findings or not g.get("spoiler_firewall_passed") or g.get("banned_cliches_count") != 0:
        raise GateRefused(f"{len(findings)} finding(s) stand; the blurb set is not approved")
    return dict(packet, author_approved=True, approved_by=approved_by)

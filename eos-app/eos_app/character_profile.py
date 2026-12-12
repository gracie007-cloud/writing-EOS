"""Character Profile checks (D86, the restructured Character Profile Builder page).

Character Profile (CD-08) synthesises the upstream character analyses (Inner Life, Personality Type, Archetype Check,
Character Type) and the narrative evidence into three working artifacts: the 12-layer Character Profile, the
human-readable Character Snapshot and the compressed Character DNA. Its governing rule is Do Not Invent: a gap stays
UNKNOWN rather than being filled to make the profile feel complete, and imported analyses are carried over, never
silently reinterpreted. It answers "what is this character?" and never improves the character while profiling; the
arc layer documents an approved Arc Spec, it does not build one. This module holds the parts that need no model:

* the profile schema: the twelve layers, the snapshot and the fourteen Character DNA fields;
* behaviour written as actionable rules (situation -> response), never flat adjectives;
* causal history as event -> interpretation -> adaptation -> behavioural consequence -> arc relevance;
* the mandatory contradiction matrix ("believes X BUT does Y");
* the canon register: eight field statuses, and the Do Not Invent gate on every field marked UNKNOWN;
* agreement with the upstream analyses it imports, and the compressed Character DNA block.
"""

from __future__ import annotations

from eos_app.character_archetype import _norm

LABELS = ("character profile checks", "canon status register")
LAYERS = ("01_identity", "02_psychological_core", "03_personality_imported", "04_narrative_and_archetype_imported",
          "05_behavioral_rules", "06_emotional_system", "07_relationship_profiles", "08_voice_and_mannerisms",
          "09_causal_history", "10_contradiction_matrix", "11_arc_documented", "12_canon_and_evidence")
DNA_FIELDS = ("core", "wound", "desire", "need", "fear", "misbelief", "defense", "mask", "shadow", "contradiction",
              "archetype", "type", "personality", "arc_summary")
BEHAVIOR_RULES = ("under_uncertainty", "when_threatened", "when_emotionally_exposed", "when_angry_or_ashamed",
                  "when_powerless_or_powerful")
CAUSAL_CHAIN = ("event", "interpretation", "adaptation", "behavioral_consequence", "arc_relevance")
STATUSES = ("CANON", "ESTABLISHED", "PROVISIONAL", "INFERRED", "OPTION", "UNKNOWN", "CONTRADICTORY",
            "AUTHOR DECISION REQUIRED")
# The schema's register has five buckets for the eight statuses. OPTION sits with the provisional ones (a choice not
# yet made canon); CONTRADICTORY goes to the Author, since only the Author can say which version is canon.
REGISTER = {"CANON": "immutable_canon", "ESTABLISHED": "established", "PROVISIONAL": "provisional_or_inferred",
            "INFERRED": "provisional_or_inferred", "OPTION": "provisional_or_inferred",
            "UNKNOWN": "unknown_do_not_invent", "CONTRADICTORY": "author_decisions_required",
            "AUTHOR DECISION REQUIRED": "author_decisions_required"}
REQUIRED = ("character_profile_id", "project_id", "character_snapshot", "character_dna", "layers")
UNKNOWN = "UNKNOWN"


def _blank(v) -> bool:
    return v is None or (isinstance(v, (str, list, dict)) and not v)


def _f(check, description):
    return {"check": check, "description": description}


def _same(a, b) -> bool:
    return _norm(str(a or "")).casefold() == _norm(str(b or "")).casefold()


def _get(layers: dict, path: str):
    node = layers
    for part in path.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


def check_causal_history(history: list) -> list:
    findings = []
    for i, step in enumerate(history or []):
        missing = [k for k in CAUSAL_CHAIN if _blank(step.get(k))]
        if missing:
            findings.append(_f("causal history", f"entry {i + 1} is a bare fact, not a causal chain: "
                                                 f"missing {', '.join(missing)}"))
    return findings


def check_profile(p: dict) -> list:
    """The schema, the snapshot and DNA, actionable behaviour rules, causal chains and the contradiction matrix."""
    findings = [_f("schema", f"missing {k}") for k in REQUIRED if _blank(p.get(k))]
    dna = p.get("character_dna") or {}
    findings += [_f("character dna", f"Character DNA needs {k} (UNKNOWN when unestablished)")
                 for k in DNA_FIELDS if _blank(dna.get(k))]
    layers = p.get("layers") or {}
    findings += [_f("layers", f"missing layer {k}") for k in LAYERS if k not in layers]
    if _blank(_get(layers, "03_personality_imported.personality_identifier_ref")):
        findings.append(_f("personality", "the personality layer must cite the Personality Type profile it imports"))
    rules = layers.get("05_behavioral_rules") or {}
    for k in BEHAVIOR_RULES:
        v = rules.get(k)
        if _blank(v):
            findings.append(_f("behaviour", f"no behaviour rule for {k}"))
        elif v != UNKNOWN and len(str(v).split()) < 2:
            findings.append(_f("behaviour", f"{k} is a flat adjective ({v!r}); write what the character does"))
    findings += check_causal_history(layers.get("09_causal_history"))
    matrix = layers.get("10_contradiction_matrix") or []
    if not matrix:
        findings.append(_f("contradictions", "the contradiction matrix is mandatory"))
    findings += [_f("contradictions", f"{c!r} is not a contradiction (believes X BUT does Y)")
                 for c in matrix if " but " not in f" {str(c).casefold()} "]
    arc = layers.get("11_arc_documented") or {}
    if not _blank(arc.get("intended_arc_target")) and arc.get("current_state") == arc.get("intended_arc_target"):
        findings.append(_f("arc", "the current state must stay separate from the intended arc target"))
    canon = layers.get("12_canon_and_evidence") or {}
    reg = canon.get("field_status_register") or {}
    if (reg.get("immutable_canon") or reg.get("established")) and not canon.get("source_references"):
        findings.append(_f("evidence", "canon and established fields need source references"))
    return findings + invented(p)


def invented(p: dict) -> list:
    """Do Not Invent: a field the register marks unknown must still read UNKNOWN (or stay empty)."""
    layers = p.get("layers") or {}
    unknown = _get(layers, "12_canon_and_evidence.field_status_register.unknown_do_not_invent") or []
    findings = []
    for path in unknown:
        v = _get(layers, path)
        if not _blank(v) and v != UNKNOWN:
            findings.append(_f("do not invent", f"{path} is registered UNKNOWN but holds {v!r}"))
    return findings


def register(statuses: dict) -> dict:
    """Build the schema's field status register from per-field statuses ({"01_identity.age": "UNKNOWN", ...})."""
    out = {k: [] for k in dict.fromkeys(REGISTER.values())}
    for path, status in statuses.items():
        if status not in STATUSES:
            raise ValueError(f"{path}: {status!r} is not one of the eight field statuses")
        out[REGISTER[status]].append(path)
    return out


def agrees_with_upstream(p: dict, dna: dict | None = None, personality: dict | None = None,
                         type_profile: dict | None = None, archetype: dict | None = None) -> list:
    """Imported layers are preserved, never silently reinterpreted: each must match the analysis it came from."""
    findings, layers, d = [], p.get("layers") or {}, p.get("character_dna") or {}

    def same(check, label, mine, theirs):
        if not _blank(theirs) and not _same(mine, theirs):
            findings.append(_f(check, f"{label} reads {mine!r}, the upstream analysis says {theirs!r}"))

    if dna:
        found = dna.get("psychological_foundation") or {}
        same("inner life", "the defense", d.get("defense"), (found.get("primary_defense") or {}).get("mechanism"))
        same("inner life", "the misbelief", d.get("misbelief"), found.get("core_misbelief_the_lie"))
        same("inner life", "the core fear", _get(layers, "02_psychological_core.core_fear"),
             (dna.get("motivational_and_contradiction_matrix") or {}).get("core_fear"))
    if personality:
        fit = ((personality.get("probabilistic_framework_mappings") or {}).get("mbti") or {}).get("strong_fit")
        for label, mine in (("the personality layer", _get(layers, "03_personality_imported.type_and_traits")),
                            ("the DNA personality", d.get("personality"))):
            if fit and fit not in str(mine or ""):
                findings.append(_f("personality type", f"{label} drops the imported fit {fit}"))
    if type_profile:
        t = type_profile.get("taxonomy_stack") or {}
        same("character type", "the narrative position",
             _get(layers, "04_narrative_and_archetype_imported.narrative_position"),
             (t.get("narrative_position") or {}).get("primary"))
        same("character type", "the dramatic function",
             _get(layers, "04_narrative_and_archetype_imported.dramatic_function"),
             (t.get("dramatic_function") or {}).get("primary"))
        same("character type", "the agency type",
             _get(layers, "04_narrative_and_archetype_imported.agency_type"), t.get("agency_type"))
    if archetype:
        primary = (archetype.get("archetype_stack") or {}).get("primary_archetype")
        same("archetype", "the DNA archetype", d.get("archetype"), primary)
        stack = str(_get(layers, "04_narrative_and_archetype_imported.archetype_primary_secondary_shadow") or "")
        if primary and _norm(primary).casefold() not in stack.casefold():
            findings.append(_f("archetype", f"the archetype layer drops the imported primary {primary}"))
    return findings


def render_dna(dna: dict) -> str:
    """The compressed Character DNA block, four lines, in the page's order."""
    v = {k: dna.get(k) or UNKNOWN for k in DNA_FIELDS}
    return "\n".join((
        f"CORE: {v['core']} | WOUND: {v['wound']} | DESIRE: {v['desire']} | NEED: {v['need']}",
        f"FEAR: {v['fear']} | MISBELIEF: {v['misbelief']} | DEFENSE: {v['defense']}",
        f"MASK: {v['mask']} | SHADOW: {v['shadow']} | CONTRADICTION: {v['contradiction']}",
        f"ARCHETYPE: {v['archetype']} | TYPE: {v['type']} | PERSONALITY: {v['personality']} | ARC: {v['arc_summary']}",
    ))

"""Character style bible checks (D90, the restructured Character Style Bible page).

The Character Voice Guide (CD-10) is the Character Appearance, Fashion, Grooming & Vocal Identity Architect: style is
characterization, not decoration. Psychology routes into four systems (visual identity, fashion, hair/makeup/grooming,
vocal identity) and four mandatory deliverables (Style DNA, Fashion & Outfit System, Grooming System, Vocal Identity &
Performance Map). The bible specifies and never renders: image, video and TTS engines downstream consume it through
the Media Bible, and nothing they generate may overwrite canon. This module holds the parts that need no model:

* the unified schema and the eight-field Style DNA;
* one persistent Voice ID linking audiobook, trailer and promotional audio;
* the thirteen contextual outfit categories and the Outfit ID continuity ledger ("what is the character wearing in
  this scene?" answered from the ledger, never guessed by a renderer);
* accessories as narrative objects, each with an origin and a canon tier;
* the eight-state vocal performance map and the TTS prompt template;
* the temporal style change ledger, each shift tied to an arc reason;
* the four canon tiers (immutable, structural, flexible, optional) and the prohibited changes, so generated media
  cannot canonize a random outfit;
* the Author approval lock.

A finding is {"check", "description"}.
"""

from __future__ import annotations

import copy
import re

LABELS = ("style bible checks", "style continuity ledgers")
SECTIONS = ("character_id", "version", "persistent_voice_id", "character_style_dna", "visual_identity",
            "fashion_designer_dossier", "stylist_dossier", "vocalist_dossier", "temporal_style_change_ledger",
            "canon_tiers_and_provenance")
DNA = ("signature_aesthetic_theme", "visual_impression", "palette_primary_and_accent", "silhouette_and_materials",
       "signature_accessory_and_anti_style", "hair_and_makeup_summary", "vocal_and_cadence_summary",
       "psychological_function")
VISUAL = ("age_and_apparent_age", "height_build_proportions", "posture_and_movement_quality",
          "face_and_distinguishing_features", "hair_baseline")
OUTFIT_CATEGORIES = ("signature", "everyday", "professional", "formal", "social", "intimate", "travel", "seasonal",
                     "high_stress", "vulnerable", "ceremonial", "disguise", "transformation")
VOCAL_STATES = ("calm", "excited", "angry", "afraid", "intimate", "lying", "grieving", "dominant")
VOCAL_IDENTITY = ("voice_type_and_perceived_age", "pitch_timbre_resonance_texture", "pacing_cadence_articulation",
                  "accent_dialect_and_vocal_tics")
HAIR = ("cut_part_styling_products", "stress_behavior", "transformation_rules")
MAKEUP = ("skin_finish", "lip_eye_brow_palette", "signature_detail", "formal_stress_and_disguise_shifts")
TIERS = ("immutable", "structural", "flexible", "optional")
TIER_STATUS = tuple(t.upper() for t in TIERS)
GUARDED = ("immutable", "structural")            # changing these needs the Author; generated media never may
CANON_STATUSES = ("DRAFT", "LOCKED")
# the bible is a specification: rendered media never lives in it
RENDERED = re.compile(r"(image|audio|video|render)_(url|bytes|base64|file|path)$|^(base64|data_uri)$")
_HEX = re.compile(r"#[0-9A-Fa-f]{6}\b")


class GateRefused(Exception):
    """The Author approval lock needs a clean bible and the Author's approval."""


def _blank(v) -> bool:
    return v is None or (isinstance(v, (str, list, dict)) and not v) or (isinstance(v, str) and not v.strip())


def _f(check, description):
    return {"check": check, "description": description}


def _key(s) -> str:
    return str(s or "").strip().casefold()


def _rendered_keys(node, path="") -> list:
    out = []
    if isinstance(node, dict):
        for k, v in node.items():
            here = f"{path}.{k}" if path else k
            if RENDERED.search(str(k)):
                out.append(here)
            out += _rendered_keys(v, here)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            out += _rendered_keys(v, f"{path}[{i}]")
    return out


def check_bible(b: dict) -> list:
    """Every way the style bible breaks the schema or the page's rules."""
    out = [_f("schema", f"the bible has no {k}") for k in SECTIONS if k not in b]
    if out:
        return out
    if _blank(b["persistent_voice_id"]):
        out.append(_f("voice id", "no persistent Voice ID: audiobook, trailer and promo audio cannot share a voice"))
    dna = b["character_style_dna"]
    out += [_f("style dna", f"the Style DNA has no {k}") for k in DNA if _blank(dna.get(k))]
    palette = dna.get("palette_primary_and_accent") or []
    out += [_f("style dna", f"palette entry {p!r} has no hex value") for p in palette if not _HEX.search(str(p))]
    vis = b["visual_identity"]
    out += [_f("visual identity", f"no {k}") for k in VISUAL if _blank(vis.get(k))]
    fd = b["fashion_designer_dossier"]
    psych = fd.get("fashion_psychology") or {}
    if _blank(psych.get("psychological_function")):
        out.append(_f("fashion psychology", "the wardrobe has no psychological function: style is decoration"))
    if _blank(psych.get("avoids")):
        out.append(_f("fashion psychology", "no anti-style: nothing the character would never wear"))
    outfits = fd.get("contextual_outfits") or []
    ids = [o.get("outfit_id") for o in outfits]
    if len(set(ids)) != len(ids):
        out.append(_f("outfits", "Outfit IDs repeat"))
    if not any(o.get("context_category") == "signature" for o in outfits):
        out.append(_f("outfits", "no signature outfit"))
    for o in outfits:
        if o.get("context_category") not in OUTFIT_CATEGORIES:
            out.append(_f("outfits", f"{o.get('outfit_id')}: category {o.get('context_category')!r} is not one of "
                                     "the thirteen"))
        if _blank(o.get("prompt_ready_image_description")):
            out.append(_f("outfits", f"{o.get('outfit_id')} has no prompt-ready description for the renderers"))
    for a in fd.get("narrative_accessories") or []:
        if _blank(a.get("origin_and_who_gave_it")) or _blank(a.get("emotional_social_symbolic_significance")):
            out.append(_f("accessories", f"{a.get('object')!r} is decoration: it needs an origin and a significance"))
        if a.get("continuity_status") not in TIER_STATUS:
            out.append(_f("accessories", f"{a.get('object')!r} has no canon tier"))
    st = b["stylist_dossier"]
    out += [_f("hair", f"no {k}") for k in HAIR if _blank((st.get("hair_system") or {}).get(k))]
    out += [_f("makeup", f"no {k}") for k in MAKEUP if _blank((st.get("makeup_and_grooming") or {}).get(k))]
    vo = b["vocalist_dossier"]
    out += [_f("voice", f"no {k}") for k in VOCAL_IDENTITY if _blank((vo.get("vocal_identity") or {}).get(k))]
    pm = vo.get("emotional_performance_map") or {}
    out += [_f("voice", f"the performance map has no {s} state") for s in VOCAL_STATES if _blank(pm.get(s))]
    if _blank(vo.get("tts_voice_prompt_template")):
        out.append(_f("voice", "no TTS voice prompt template"))
    for row in b["temporal_style_change_ledger"]:
        if _blank(row.get("linked_psychological_arc_reason")):
            out.append(_f("style change", f"{row.get('chapter_ref')}: {row.get('style_shift')!r} has no arc reason"))
    out += check_tiers(b)
    out += [_f("specification only", f"{k} holds rendered media; the bible specifies, it never renders")
            for k in _rendered_keys(b)]
    return out


def check_tiers(b: dict) -> list:
    """The four canon tiers: immutable canon exists, no item sits in two tiers, an essential accessory's tier matches."""
    ct = b["canon_tiers_and_provenance"]
    out = []
    if _blank(ct.get("immutable")):
        out.append(_f("canon tiers", "nothing is immutable: any renderer could rewrite the character"))
    seen = {}
    for t in TIERS:
        for item in ct.get(t) or []:
            if _key(item) in seen and seen[_key(item)] != t:
                out.append(_f("canon tiers", f"{item!r} is both {seen[_key(item)]} and {t}"))
            seen.setdefault(_key(item), t)
    for a in b["fashion_designer_dossier"].get("narrative_accessories") or []:
        t = seen.get(_key(a.get("object")))
        if t and a.get("continuity_status") != t.upper():
            out.append(_f("canon tiers", f"{a.get('object')!r} is {t} in the tiers but "
                                         f"{a.get('continuity_status')} on the accessory"))
    return out


def tier_of(b: dict, item: str):
    """The canon tier an item sits in, or None."""
    ct = b["canon_tiers_and_provenance"]
    return next((t for t in TIERS if _key(item) in {_key(i) for i in ct.get(t) or []}), None)


def canon_violations(b: dict, changes, approved=()) -> list:
    """Proposed changes (from a draft revision or from generated media) that touch guarded or prohibited canon. Only
    the Author can approve those; `approved` lists the ones the Author has."""
    ct = b["canon_tiers_and_provenance"]
    prohibited = {_key(p) for p in ct.get("prohibited_changes") or []}
    ok = {_key(a) for a in approved}
    out = []
    for c in changes:
        if _key(c) in prohibited:
            out.append(_f("prohibited change", f"{c!r} may never change"))
        elif tier_of(b, c) in GUARDED and _key(c) not in ok:
            out.append(_f("canon tiers", f"{c!r} is {tier_of(b, c)} canon: only the Author can change it"))
    return out


def check_continuity(b: dict) -> list:
    """The Outfit ID continuity ledger: every row names a known outfit, and no scene has two outfits."""
    fd = b["fashion_designer_dossier"]
    known = {o.get("outfit_id") for o in fd.get("contextual_outfits") or []}
    out, scene = [], {}
    for row in fd.get("outfit_continuity_ledger") or []:
        oid, cs = row.get("outfit_id"), _key(row.get("chapter_scene"))
        if oid not in known:
            out.append(_f("outfit ledger", f"{row.get('chapter_scene')}: Outfit ID {oid!r} is not in the wardrobe"))
        if _blank(row.get("character_state")):
            out.append(_f("outfit ledger", f"{row.get('chapter_scene')}: no character state"))
        if cs in scene and scene[cs] != oid:
            out.append(_f("outfit ledger", f"{row.get('chapter_scene')} has two outfits: {scene[cs]} and {oid}"))
        scene.setdefault(cs, oid)
    return out


def outfit_for(b: dict, chapter_scene: str):
    """What the character wears in a scene, from the ledger, or None: renderers never guess."""
    fd = b["fashion_designer_dossier"]
    row = next((r for r in fd.get("outfit_continuity_ledger") or [] if _key(r.get("chapter_scene")) == _key(
        chapter_scene)), None)
    if row is None:
        return None
    return next((o for o in fd.get("contextual_outfits") or [] if o.get("outfit_id") == row.get("outfit_id")), None)


def lock(b: dict, approve: bool, by: str = "author") -> dict:
    """The Author approval lock. Returns a LOCKED copy with every immutable item recorded as Author-approved; the bible
    that came in is not changed."""
    problems = check_bible(b) + check_continuity(b)
    ct = b.get("canon_tiers_and_provenance") or {}
    unknown = [i for i in ct.get("inferred_or_unknown") or [] if tier_of(b, i) in GUARDED]
    problems += [_f("provenance", f"{i!r} is guarded canon but only inferred") for i in unknown]
    if problems:
        raise GateRefused("; ".join(p["description"] for p in problems))
    if by != "author" or not approve:
        raise GateRefused("only the Author can lock the style bible")
    out = copy.deepcopy(b)
    tiers = out["canon_tiers_and_provenance"]
    tiers["author_approved"] = list(dict.fromkeys([*tiers.get("author_approved", []), *tiers["immutable"]]))
    out["canon_status"] = "LOCKED"
    return out

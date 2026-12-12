import pytest

from eos_app import character_style_bible as sb
from eos_app.workflow import load_components


def bible():
    """Person A's style bible: control without ostentation."""
    return {
        "character_id": "person-a", "version": "1", "persistent_voice_id": "voice-person-a",
        "character_style_dna": {
            "signature_aesthetic_theme": "quietly aristocratic", "visual_impression": "composed, distant",
            "palette_primary_and_accent": ["charcoal #36454F", "cream #FFFDD0", "muted green #6B8E6B"],
            "silhouette_and_materials": "structured, elongated; natural luxury",
            "signature_accessory_and_anti_style": "antique watch; no logos, trends or ornament",
            "hair_and_makeup_summary": "controlled natural wave; minimal, precise",
            "vocal_and_cadence_summary": "low, warm, measured; deliberate",
            "psychological_function": "control without ostentation"},
        "visual_identity": {"age_and_apparent_age": "41, reads 38", "height_build_proportions": "tall, lean",
                            "posture_and_movement_quality": "upright, economical",
                            "face_and_distinguishing_features": ["scar through the left brow"],
                            "hair_baseline": {"natural_color": "dark brown", "texture": "wavy"}},
        "fashion_designer_dossier": {
            "fashion_psychology": {"status_signaling": "understated luxury", "avoids": ["logos", "trends"],
                                   "psychological_function": "emotional distance"},
            "contextual_outfits": [
                {"outfit_id": "A-01", "context_category": "signature", "top_and_bottom_layers": "charcoal suit",
                 "footwear_and_outerwear": "oxfords", "accessories": ["antique watch"],
                 "prompt_ready_image_description": "tall woman in a charcoal tailored suit, antique watch"},
                {"outfit_id": "A-02", "context_category": "high_stress", "top_and_bottom_layers": "creased shirt",
                 "footwear_and_outerwear": "flats", "accessories": [],
                 "prompt_ready_image_description": "same woman, shirt creased, hair loose, no watch"}],
            "narrative_accessories": [
                {"object": "antique watch", "origin_and_who_gave_it": "her grandmother",
                 "material_and_appearance": "gold, scratched crystal",
                 "emotional_social_symbolic_significance": "the one inheritance she keeps",
                 "when_acquired_and_removed": "ch1 worn; ch12 removed; ch25 returns", "continuity_status": "IMMUTABLE"}],
            "outfit_continuity_ledger": [
                {"outfit_id": "A-01", "chapter_scene": "ch14 sc3", "time_location_weather": "noon, office, rain",
                 "character_state": "guarded"},
                {"outfit_id": "A-02", "chapter_scene": "ch18 sc1", "time_location_weather": "night, flat",
                 "character_state": "overwhelmed"}]},
        "stylist_dossier": {
            "hair_system": {"cut_part_styling_products": "shoulder length, side part",
                            "stress_behavior": "stops maintaining the waves", "transformation_rules": "only on arc"},
            "makeup_and_grooming": {"skin_finish": "matte", "lip_eye_brow_palette": "neutral",
                                    "signature_detail": "groomed brows", "formal_stress_and_disguise_shifts": "none"}},
        "vocalist_dossier": {
            "vocal_identity": {"voice_type_and_perceived_age": "alto, forties", "pitch_timbre_resonance_texture": "low",
                               "pacing_cadence_articulation": "deliberate", "accent_dialect_and_vocal_tics": "none"},
            "emotional_performance_map": {s: f"{s} modulation" for s in sb.VOCAL_STATES},
            "tts_voice_prompt_template": "low warm alto, measured, [pause] before verdicts"},
        "temporal_style_change_ledger": [
            {"chapter_ref": "ch12", "style_shift": "jewelry dropped", "linked_psychological_arc_reason": "grief"}],
        "canon_tiers_and_provenance": {
            "immutable": ["scar through the left brow", "antique watch", "low alto voice"],
            "structural": ["signature palette", "tailored silhouette"],
            "flexible": ["individual outfits"], "optional": ["background coats"],
            "prohibited_changes": ["eye color"], "author_approved": [], "inferred_or_unknown": []},
    }


def test_the_voice_guide_is_wired_to_the_style_bible_page():
    c = load_components().by_step["CD-10"]
    assert (c.needs, c.swarm, c.code) == (["CD-09", "CD-08"], "full", list(sb.LABELS))
    assert len(sb.OUTFIT_CATEGORIES) == 13 and len(sb.VOCAL_STATES) == 8 and len(sb.TIERS) == 4
    b = bible()
    assert sb.check_bible(b) == [] and sb.check_continuity(b) == []


def test_style_is_characterization_with_a_voice_and_a_full_performance_map():
    b = bible()
    b["persistent_voice_id"] = ""
    b["character_style_dna"]["palette_primary_and_accent"].append("ink blue")
    b["fashion_designer_dossier"]["fashion_psychology"].update(psychological_function="", avoids=[])
    b["fashion_designer_dossier"]["contextual_outfits"][0]["context_category"] = "everyday"
    b["fashion_designer_dossier"]["contextual_outfits"][1]["context_category"] = "party"
    b["fashion_designer_dossier"]["narrative_accessories"][0]["origin_and_who_gave_it"] = ""
    del b["vocalist_dossier"]["emotional_performance_map"]["lying"]
    b["temporal_style_change_ledger"][0]["linked_psychological_arc_reason"] = ""
    b["visual_identity"]["portrait_image_url"] = "x"
    found = {f["description"] for f in sb.check_bible(b)}
    assert {"no persistent Voice ID: audiobook, trailer and promo audio cannot share a voice",
            "palette entry 'ink blue' has no hex value",
            "the wardrobe has no psychological function: style is decoration",
            "no anti-style: nothing the character would never wear", "no signature outfit",
            "A-02: category 'party' is not one of the thirteen",
            "'antique watch' is decoration: it needs an origin and a significance",
            "the performance map has no lying state", "ch12: 'jewelry dropped' has no arc reason",
            "visual_identity.portrait_image_url holds rendered media; the bible specifies, it never renders"} <= found


def test_the_outfit_ledger_answers_what_the_character_wears():
    b = bible()
    assert sb.outfit_for(b, "CH14 SC3")["outfit_id"] == "A-01"
    assert sb.outfit_for(b, "ch2 sc1") is None                     # never guessed
    b["fashion_designer_dossier"]["outfit_continuity_ledger"] += [
        {"outfit_id": "A-02", "chapter_scene": "ch14 sc3", "character_state": "guarded"},
        {"outfit_id": "A-09", "chapter_scene": "ch20 sc2", "character_state": ""}]
    found = {f["description"] for f in sb.check_continuity(b)}
    assert found == {"ch14 sc3 has two outfits: A-01 and A-02", "ch20 sc2: Outfit ID 'A-09' is not in the wardrobe",
                     "ch20 sc2: no character state"}


def test_generated_media_cannot_canonize_or_overwrite_guarded_canon():
    b = bible()
    assert sb.tier_of(b, "Antique Watch") == "immutable" and sb.tier_of(b, "background coats") == "optional"
    found = [f["description"] for f in sb.canon_violations(b, ["eye color", "signature palette", "individual outfits",
                                                               "antique watch"], approved=["antique watch"])]
    assert found == ["'eye color' may never change", "'signature palette' is structural canon: only the Author can "
                                                     "change it"]
    b["canon_tiers_and_provenance"]["flexible"].append("antique watch")
    b["fashion_designer_dossier"]["narrative_accessories"][0]["continuity_status"] = "OPTIONAL"
    found = {f["description"] for f in sb.check_tiers(b)}
    assert {"'antique watch' is both immutable and flexible",
            "'antique watch' is immutable in the tiers but OPTIONAL on the accessory"} <= found


def test_only_the_author_locks_the_bible():
    b = bible()
    with pytest.raises(sb.GateRefused, match="only the Author"):
        sb.lock(b, approve=True, by="team lead")
    locked = sb.lock(b, approve=True)
    assert locked["canon_status"] == "LOCKED"
    assert locked["canon_tiers_and_provenance"]["author_approved"] == b["canon_tiers_and_provenance"]["immutable"]
    assert "canon_status" not in b                                     # the input is not changed
    b["canon_tiers_and_provenance"]["inferred_or_unknown"] = ["low alto voice"]
    with pytest.raises(sb.GateRefused, match="guarded canon but only inferred"):
        sb.lock(b, approve=True)

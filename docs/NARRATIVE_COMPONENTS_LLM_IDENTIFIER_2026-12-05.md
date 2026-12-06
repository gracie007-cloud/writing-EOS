# LLM Identifier Creative Writing: Narrative Components

Source: the Author's Google Doc *LLM Identifier Creative Writing: Narrative Components*
(https://docs.google.com/document/d/1atjupUHnu9n8SpBNI50OvgCHrRiYN6tO3azpYUpfcCo/edit), copied 2026-12-05.
The Notion database *Narrative Components* is the source of truth; this file records the recommendations it was
updated from. Where Notion differs from the Doc is listed at the end.

---

Here are the **Best-Fit**, **Comparable**, and **Backup/Fallback** model recommendations for each of your four
pipeline components, mapped primarily to models already in your 3-database catalog (with one external gap-fill
flagged for Sound Effects).

### Quick Reference Table

| Component | What It Makes | Current Models | Best-Fit Model(s) | Comparable Equivalent | Backup / Fallback Model |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Character Interview** | On-demand interview text in a character's voice | `Claude Fable 5.1`*, `Kimi K3` | **`Claude Fable 5.2`** *(cloud flagship)*; **`gemma-4-31B-it-The-DECKARD`** *(local/uncensored voice)* | **`Kimi K3.1 Pro Highspeed`** / **`Grok 4.7`** | **`MiniMax-M3`** *(OpenRouter, 1M ctx)*; **`Gemma 4 26B-A4B`** *(fast/low-cost)* |
| **Proofread** | Proofreading fixes on typeset pages | `Claude Fable 5.1`*, `Kimi K3` | **`Gemini 4 Carbon`** *(strict scope + page vision)*; **`Claude Fable 5.2`** *(text copy-edit)* | **`Kimi K3.1 Pro`** / **`Mistral Large 4`** *(1M ctx + vision)* | **`GPT-6.1 Sol`** *(high precision, 1/5th cost)*; **`Pareto Latest`** *(OpenRouter)* |
| **Music** | Music for marketing | `Lyria 3 Pro Preview`, `MiniMax Music 3`, `ACE-Step 1.5` | **`Lyria 3 Pro Preview`** *(instrumental scores)*; **`MiniMax Music 3`** *(vocal/lyrical tracks)* | **`ACE-Step 1.5 Music Generation AIO`** *(local/LoRA-trainable)* | **`ACE-Step 1.5`** *(if OpenRouter down)*; **`Lyria 3 Pro Preview`** *(if Comfy Cloud down)* |
| **Sound Effects** | Sound effects | `Stable Audio 2.5`, `Stability Audio 2.5 Inpainting` | **`Stable Audio 2.5: Text to Audio`** *(generation)* + **`Audio Inpainting`** *(editing/blending)* | **`ElevenLabs SFX v3`** *(external—multi-sound scene prompts)* | **`ElevenLabs SFX v3`** *(external cross-provider)*; **`LTX-2.5` / `Wan 3.0`** *(in-catalog synced trailer SFX)* |

*\*Note: Your CSV lists `Claude Fable 5` and `Claude Fable 5.2` (not `5.1`), so recommendations below upgrade `5.1` → `5.2`.*

---

### Component-by-Component Rationale

#### 1. Character Interview *(On-demand interview text in a character's voice)*

* **Why these fit:** On-demand interviews require **distinct character voice, zero AI clichés, fast turnaround, and long context** (so the model can hold the character's story bible/manuscript without breaking canon).
* **Best-Fit:**
  * **Cloud Flagship:** **`Claude Fable 5.2`** *(Concentrate AI)* — Strongest literary voice control and persona fidelity.
  * **Local / Uncensored Voice:** **`DavidAU/gemma-4-31B-it-The-DECKARD-HERETIC-UNCENSORED-Thinking`** *(or **`TheDrummer/UnslopNemo-12B-v4.1`** for lighter/wittier genres)* — Use when interviewing morally grey, dark-romance, or horror characters where aligned models might soften the voice.
* **Comparable:** **`Kimi K3.1 Pro Highspeed`** *(Concentrate AI — 1M context for full-series character memory at interactive speed)* or **`Grok 4.7`** *(sharp, unvarnished conversational banter)*.
* **Backup:** **`MiniMax-M3`** *(OpenRouter — cross-provider 1M-context fallback if Concentrate AI has an outage)* or **`Gemma 4 26B-A4B`** *(fast, clean, low-cost backup)*.

#### 2. Proofread *(Proofreading fixes on typeset pages)*

* **Why these fit:** Proofreading *typeset pages* requires **strict scope adherence** (fixing typos, punctuation, and layout errors without rewriting the author's prose) plus **native vision/OCR** to inspect rendered PDF/page images.
* **Best-Fit:**
  * **Typeset Page / Vision Proofing:** **`Gemini 4 Carbon`** *(Concentrate AI)* — Specifically engineered for strict scope adherence, reduced overreach, and surfacing discrepancies rather than hallucinating rewrites, with native multimodal page reading.
  * **Text-Layer Copy-Editing:** **`Claude Fable 5.2`** or **`GPT-6 Astra`** *(Concentrate AI)* — Best editorial judgment for subtle syntax and voice preservation.
* **Comparable:** **`Kimi K3.1 Pro`** *(1M context + native vision)* or **`Mistral Large 4`** *(1M context + Pixtral vision, concise non-bloated edits)*.
* **Backup:** **`GPT-6.1 Sol`** *(near-Astra accuracy at 1/5th the cost for multi-pass proofing)* or **`Pareto Latest`** *(OpenRouter — cross-provider 1.05M-context fallback)*. For fast mechanical typo sweeps on long manuscripts, **`Solar Mini 4`** *(OpenRouter, 524K ctx)* is an ultra-cheap secondary pass.

#### 3. Music *(Music for marketing)*

* **Why these fit:** Your three catalog models already form a complete, complementary stack—split by **instrumental vs. vocal** and **cloud vs. local**.
* **Best-Fit:**
  * **Instrumental / Cinematic Trailer Scores:** **`Lyria 3 Pro Preview`** *(OpenRouter)* — Structurally aware (intro/verse/chorus/bridge) up to 3-minute polished soundtracks.
  * **Vocal / Lyrical Marketing Tracks:** **`MiniMax Music 3: Text to Music`** *(Comfy Cloud)* — Up to 5-minute songs with expressive vocals for Reels/TikTok hooks and character theme songs.
* **Comparable:** **`ACE-Step 1.5 Music Generation AIO`** *(Comfy Cloud / Local)* — Open-source peer (up to 10 min, 48kHz stereo, <4GB VRAM) that supports LoRA fine-tuning if you want a consistent sonic signature across a series or imprint.
* **Backup:** Cross-route by provider—use **`ACE-Step 1.5`** *(Comfy Cloud / Local)* when OpenRouter (`Lyria 3 Pro`) is unavailable, and **`Lyria 3 Pro Preview`** *(OpenRouter)* when Comfy Cloud is down.

#### 4. Sound Effects *(Sound effects)*

* **Why these fit:** In your current catalog, `Stable Audio 2.5: Text to Audio` (generation) and `Stability Audio 2.5: Audio Inpainting` (repair, extension, and seamless looping) are **complementary tools, not redundant backups**—and both depend on Stability AI + Comfy Cloud.
* **Best-Fit:** **`Stable Audio 2.5: Text to Audio`** for generating custom foley/ambiences + **`Stability Audio 2.5: Audio Inpainting`** for blending, looping, and fixing seams.
* **Comparable & True Cross-Provider Backup (Recommended Addition):** **`ElevenLabs SFX v3`** *(ElevenLabs API / ElevenCreative)* — Excels at multi-sound scene prompts (layering foreground action + background ambience in one pass) and seamless loops, giving you a true non-Stability, non-Comfy Cloud backup.
* **In-Catalog Fallback:** If you must stay strictly inside your existing CSV during an outage, **`LTX-2.5: Text to Video`** and **`Wan 3.0`** *(Comfy Cloud)* generate native synchronized foley/SFX directly with trailer clips, and **`ACE-Step 1.5`** can cover musical stingers/drones.

---

### Notion-Ready CSV Snippet

```csv
Component,What it makes,Best-Fit Models,Comparable Equivalent Models,Backup / Fallback Models
Character Interview,On-demand interview text in a character's voice,"Claude Fable 5.2, DavidAU/gemma-4-31B-it-The-DECKARD-HERETIC-UNCENSORED-Thinking","Kimi K3.1 Pro Highspeed, Grok 4.7","MiniMax-M3, Gemma 4 26B-A4B"
Proofread,The proofreading fixes on the typeset pages,"Gemini 4 Carbon, Claude Fable 5.2","Kimi K3.1 Pro, Mistral Large 4","GPT-6.1 Sol, Pareto Latest"
Music,Music for marketing,"Lyria 3 Pro Preview, MiniMax Music 3: Text to Music","ACE-Step 1.5 Music Generation AIO","ACE-Step 1.5 Music Generation AIO, Lyria 3 Pro Preview"
Sound Effects,Sound effects,"Stable Audio 2.5: Text to Audio, Stability Audio 2.5: Audio Inpainting","ElevenLabs SFX v3 (external)","ElevenLabs SFX v3 (external), LTX-2.5: Text to Video"
```

---

## Where Notion and the app differ from this Doc

Notion holds the CSV snippet above, with two of the Author's decisions (2026-12-05) applied:

| Component | Column | The Doc | Notion and the app | Why |
| :--- | :--- | :--- | :--- | :--- |
| Character Interview | Frontier Model | adds `DavidAU/gemma-4-31B-it-The-DECKARD-HERETIC-UNCENSORED-Thinking` | `Claude Fable 5.2` only | a Hugging Face GGUF is a fine-tune base and is never called |
| Sound Effects | Fallback Model | adds `LTX-2.5: Text to Video` | `ElevenLabs SFX v3 (external)` only | a sound component falls back to sound models; LTX-2.5 makes video |

The Doc's other second options (`GPT-6 Astra`, `Solar Mini 4`, `UnslopNemo`, `Wan 3.0`) are commentary, not in the
CSV snippet, and are not in Notion's cells.

Checkers (the app's own `component_inputs.yaml`; Notion has no column for them): **Voice and Style Check** judges
Character Interview and Proofread (voice kept, prose not rewritten); **Narration Check**, on audio-reading models,
judges Music and Sound Effects.

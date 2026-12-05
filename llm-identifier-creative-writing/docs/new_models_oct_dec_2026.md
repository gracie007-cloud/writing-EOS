# New Models, October–December 2026: Overviews, Creative Writing Suitability and Notion Import

Source: the Author's Google Doc *Part 1 & 2: Model Overviews & Creative Writing Suitability*
(https://docs.google.com/document/d/1y6ZPeBPY2KcCxPOX2q5_UzOej8QT1UReomCtHgyHW5E/edit), copied 2026-12-05.
The Notion databases are the source of truth. All 12 models are in Notion: GPT-6.2 Astra, GPT-6.2 Sol, GLM-5.4,
Muse Ember and Qwen4-Max in the Proprietary database, and the other seven in the Open-Weight database. On 2026-12-05
each row's Provider was set to one service the app routes to, replacing this Doc's pairs such as `OpenRouter / Z.ai`:
OpenRouter for the seven `OpenRouter / …` rows, Concentrate AI for GPT-6.2 Astra, GPT-6.2 Sol, Muse Ember and Qwen4-Max,
and Hugging Face for Amazon Ergo. The repository catalogs (`../../llm-identifier-creative-writing-proprietary/`,
`../../llm-identifier-creative-writing-open-weight/`) follow Notion. Part 3's CSV, as the Doc gives it, is saved beside
this file as `new_models_oct_dec_2026.csv`.

Here is the 3-part analysis and Notion-ready CSV for all **12 newly released (Oct–Dec 2026) models**, aligned to your manuscript formats, pen names, genre categories, and existing 215-model catalog.

---
# Part 1 & 2: Model Overviews & Creative Writing Suitability
### 1. `MiniMax M4` *(Released Dec 3, 2026)*
* **Overview:** Flagship natively multimodal MoE (**2.74T total / 66B active**, 384 routed experts, **1M context**, 262K max output) with Text + Image + Video input via a 631M ViT and SSD-backed KV cache (`MSA2` + `MFlashKV`). Priced at **$0.80 / 0.05 cached) on OpenRouter (`minimax/minimax-m4`), with open weights promised. Outperformed open-weight rivals on 27/30 benchmarks and topped Frontier Finance (64.1 vs. Claude Opus 5.5's 57.2). Reasoning is always on (`low` to `max`).
* **Suitability:** Elite long-horizon series architect, financial/corporate thriller powerhouse, and East Asian historical/wuxia saga writer.
* **Genre Category:** Category F; Category D; Category G; Category H
* **Manuscript Format:** Novel, Series, Trilogy, Codex, Screenplay, Graphic Novel, Essay, Biography
* **Pen Name:** MJ Montrose, R.S. Rhys, Ch'an Lee, H.J. Hakimi, Christine Leigh, Beatrix Holm, Amos Trevelyan
### 2. `GLM-5.4` *(Released Nov 23, 2026)*
* **Overview:** Z.ai's first flagship **Loop Transformer** (750B scale; loops 28 layers twice via gated progressive updates + hybrid KV cache) reaching 2T–3T-class reasoning depth. Supports **1M context**, 128K output, and Video/Image/Text/File input at **$1.40 / 0.26 cached; 70–200 tok/s). Open weights planned after safety hardening.
* **Suitability:** Deep-reasoning Hard Sci-Fi, LitRPG/game-world systems, Wuxia/Xianxia, and philosophical fiction. 
**Caveat:** Can enter overly long "marathon thinking" loops; thinking stays enabled.
* **Genre Category:** Category D; Category G; Category B; Category H
* **Manuscript Format:** Novel, Series, Trilogy, Codex, Screenplay, Essay, Biography
* **Pen Name:** R.S. Rhys, Ch'an Lee, H.J. Hakimi, Marcel Moreau, Kai Koan, Beatrix Holm, Amos Trevelyan
### 3. `GPT-6.2 Sol` *(Released Nov 17, 2026)*
* **Overview:** OpenAI's efficient everyday frontier model (`gpt-6.2-sol`), **1.05M context** (922K in / 128K out), Text + Image input, Ultrafast mode supported. Priced at **$2 / 0.10 cached)—one-quarter of Astra's price while landing within 0.5 points of Astra on FrontierCode 2.0. Reasoning effort cannot be set to `none`.
* **Suitability:** Primary daily workhorse for full-length novels, series editing, thrillers, and structured nonfiction.
* **Genre Category:** Category B; Category D; Category F; Category H
* **Manuscript Format:** Novel, Series, Novella, Codex, Essay, Biography, Self-Help, Book Proposal, Screenplay
* **Pen Name:** Marcel Moreau, R.S. Rhys, MJ Montrose, H.J. Hakimi, Amos Trevelyan, Beatrix Holm, Ruth Calloway
### 4. `GPT-6.2 Astra` *(Released Nov 17, 2026)*
* **Overview:** OpenAI's flagship reasoning model (`gpt-6.2-astra`, **1.05M context**, 128K output, Text + Image, Ultrafast supported) at **$8 / 0.40 cached—20% cheaper than GPT-6 Astra). Highest judgment on multi-step research, 3D/spatial design (#1 AA-3D), and complex deliverables with fewer output tokens.
* **Suitability:** Prestige literary fiction, multi-layered mysteries, historical epics, and research-heavy biographies/essays. 
**Caveat:** Meets Critical Cybersecurity and High Bio/Chem Preparedness thresholds—default restrictions are tightened, so avoid for explicit cyber-exploit or bioweapon thriller details.
* **Genre Category:** Category B; Category D; Category G; Category H
* **Manuscript Format:** Novel, Series, Trilogy, Essay, Biography, Memoir, Screenplay, Theatrical Script
* **Pen Name:** Marcel Moreau, Hanif J. Hakimi, R.S. Rhys, H.J. Hakimi, Sebastian V. Somerset, Amos Trevelyan, Beatrix Holm, June Callender
### 5. `Qwen4-Max` *(Released Nov 16, 2026)*
* **Overview:** Alibaba's closed flagship (**2.4T backbone / 71B active** + 328B N-gram embeddings, hybrid linear + sparse attention, **1M context**, native vision, ~118 tok/s) at **$1.50 / $4.50 per 1M**. Built for multi-hour autonomous deliverables in finance, law, science, and knowledge work.
* **Suitability:** Cost-effective flagship for legal/financial/medical thrillers, East Asian historical/wuxia epics, and research-grade nonfiction. *(Note: lags US flagships on terminal coding and chart/video analysis.)*
* **Genre Category:** Category B; Category G; Category F; Category H
* **Manuscript Format:** Novel, Series, Trilogy, Essay, Biography, Book Proposal, Codex
* **Pen Name:** Ch'an Lee, H.J. Hakimi, Marcel Moreau, MJ Montrose, Christine Leigh, Beatrix Holm, Amos Trevelyan
### 6. `Muse Ember` *(Released Nov 9, 2026)*
* **Overview:** Meta's smallest, most cost-efficient multimodal model (`muse-ember-1.0`, **1M context**, **512K max output**, Text + Image + Audio/Video inputs) at **$0.10 / 0.004 cached). Distilled from Muse Wonder Full; matches `Claude Haiku 5.5` at ~1/3rd the cost and beats `GPT-6 Luna` across all reasoning settings.
* **Suitability:** High-volume execution layer ("Muse Wonder plans, Muse Ember handles the volume")—ideal for long-document parsing, story-bible extraction, chapter books, cozy/slice-of-life drafting, and graphic-novel script formatting.
* **Genre Category:** Category E; Category F; Category C; Category H
* **Manuscript Format:** Short Story, Chapter Book, Codex, Comic Book, Graphic Novel, Book Proposal, Unfinished Manuscript
* **Pen Name:** CeeCee Chestervale, Gabby Gabriel, Noelle Noir, Cassidy Cavendish, Gigi Gable, Ruth Calloway, Odessa Marchetti
### 7. `Hy4` *(Full Release Nov 4, 2026)*
* **Overview:** Tencent's full multimodal MoE (**770B total / 49B active**, **1M context**—262K recommended starting point, Text + Image + Computer Use) at **$0.83 / 0.042 cached). Topped real-world financial professional evaluations (3.04 avg vs. DeepSeek-V4.1-Flash 2.97, Kimi K3.1 Pro 2.68, GLM-5.3 2.68) and scored 42/43 on Plotly DataAnalyticsBench.
* **Suitability:** Financial/corporate thrillers, East Asian historical/wuxia epics (integrated into WeRead), and chart/document-heavy nonfiction.
* **Genre Category:** Category F; Category G; Category D; Category H
* **Manuscript Format:** Novel, Series, Trilogy, Codex, Essay, Biography, Book Proposal
* **Pen Name:** MJ Montrose, Ch'an Lee, H.J. Hakimi, Christine Leigh, R.S. Rhys, Beatrix Holm, Amos Trevelyan
### 8. `GLM-5.3-FlashX-Legal` *(Released Oct–Nov 2026)*
* **Overview:** Z.ai's closed-source legal-domain fine-tune of `GLM-5.3-FlashX` (320B total / 18B active, ~200 tok/s, **1M context**, **131K output**, Text + Image + Video input) at **$0.37 / $1.25 per 1M**. Purpose-built for legal research, contract review, and case-file analysis (41.83 on Vals AI Legal Research Bench).
* **Suitability:** Dedicated legal-authenticity specialist—unbeatable at this price for *Legal Thriller, Courtroom Drama, Historical Legal Drama, Legal Social Commentary,* and *Documentary Theatre* transcripts.
* **Genre Category:** Category F; Category B; Category H
* **Manuscript Format:** Novel, Novella, Codex, Essay, Theatrical Script, Screenplay, Book Proposal
* **Pen Name:** MJ Montrose, K.K. Kenyatta, Noelle Noir, August Reinhardt, Amos Trevelyan
### 9. `Amazon Ergo` *(Released Dec 1, 2026)*
* **Overview:** Amazon Frontier Model Research's open-weights reasoning MoE (**1.1T total / 55B active**, 256 experts, **1M context**, 128K output, **Text-only**—no vision). Runs at **400+ tok/s** on Amazon Bedrock (up to 2,200 tok/s in Turbo preview) at **$1.00 / 0.03 cached) with Zero Data Retention. #1 US open-weights coding/agentic model (65.4% FMR-Bench vs. Kimi K3.1 Pro 58.6%). Self-hosting requires 626 GB (MXFP4).
* **Suitability:** Blazing-fast, zero-retention text-only powerhouse for Hard Sci-Fi/Cyberpunk/LitRPG systems architecture, heist/conspiracy logic, and rapid manuscript-scale refactoring.
* **Genre Category:** Category D; Category F; Category H
* **Manuscript Format:** Novel, Series, Codex, Book Proposal, Unfinished Manuscript, Essay
* **Pen Name:** R.S. Rhys, Kai Koan, MJ Montrose, Amos Trevelyan, Ruth Calloway
### 10. `MiniMax M3.1 Flash` *(Released Oct 19–22, 2026)*
* **Overview:** Open-weight (Community License) native multimodal MoE (~**428B total / 23B active**, Text + Image, **1M context**, MSA + NVFP4 QAT + DSpark speculative decoding, 5 reasoning effort levels). Priced at **$0.15 / 0.015 cached)—3× faster and 70% cheaper than M3.
* **Suitability:** High-speed, low-cost workhorse for cyberpunk, techno-thrillers, wuxia, and multimodal graphic-novel scripting.
* **Genre Category:** Category D; Category F; Category C; Category G
* **Manuscript Format:** Novel, Novella, Short Story, Graphic Novel, Codex, Screenplay
* **Pen Name:** R.S. Rhys, MJ Montrose, Ch'an Lee, Cassidy Cavendish, Gigi Gable
### 11. `Qwen4 35B A3B` *(Released Dec 3–4, 2026)*
* **Overview:** Alibaba's first **Apache 2.0** open-weight Qwen4 model (**35B MoE / 3B active** + 20B N-gram table + 2B MTP = 57B checkpoint, hybrid linear + sparse attention, **1M native context**, **Text + Image + Video**, toggleable reasoning). Priced at **$0.04 / $0.30 per 1M** on OpenRouter, and runs **locally on 24–32GB laptops** (~18–25 GB RAM with SSD N-gram offload at 138–206 tok/s on Apple Silicon). Sits on the Artificial Analysis Pareto frontier—highest-scoring model under 150B total or 5B active parameters, beating dense `Qwen3.8-27B`.
* **Suitability:** Standout local + cloud all-rounder for full-book 1M-context continuity, multimodal story bibles, and clean literary/speculative/cozy drafting.
* **Genre Category:** Category B; Category D; Category G; Category E
* **Manuscript Format:** Novel, Series, Novella, Short Story, Codex, Graphic Novel, Chapter Book, Essay
* **Pen Name:** R.S. Rhys, Marcel Moreau, Ch'an Lee, H.J. Hakimi, Noelle Noir, Ellis Leigh, CeeCee Chestervale
### 12. `Hy4 Flash` *(Released Nov 16, 2026)*
* **Overview:** Tencent's open-weight (Hy License) high-efficiency MoE (**220B–224B total** including 64B Engram table / **12B active**, **1M context**, 64K–66K output, Text + Image, DFly2 drafter, >150 tok/s) at **$0.070 / 0.003 cached; 0.14 on Novita). Outperforms the larger `Hy4 Preview` (770B) at 1/20th the cost of full `Hy4`, with RL cutting output bloat by 50% and matching `GLM-5.4` (39/43) on DataAnalyticsBench for $0.13 vs. $6.40.
* **Suitability:** Tuned on WorkBuddy for Markdown co-writing and document editing—exceptional value for high-volume commercial drafting, cozy/contemporary fiction, guidebooks, and self-help.
* **Genre Category:** Category E; Category H; Category F; Category G
* **Manuscript Format:** Novel, Novella, Short Story, Codex, Book Proposal, Essay, Self-Help, Chapter Book
* **Pen Name:** Odessa Marchetti, Ruth Calloway, Amos Trevelyan, Ch'an Lee, Noelle Noir, Gabby Gabriel

---
## Part 3: Notion-Ready Import CSV (All 12 Models)

```csv
Model Name,Can Run Locally,Comparable Equivalent Model,Fallback Model,Fine-Tuned Model,Genre Category,Genres,Manuscript Format,Modality,Notes,Open-Weights Model,Open/Near Frontier Model,Pen Name,Proprietary Model,Provider,Provider Model ID,Via Aggregator,Via Inference Providers
Amazon Ergo,No,Kimi K3.1 Pro Highspeed,DeepSeek V4 Pro 0813,No,"Category D: Speculative Fiction / Sci-Fi / Cyberpunk & LitRPG, Category F: Mystery / Noir Crime / Espionage & High-Stakes Thrillers, Category H: Nonfiction / Essays / Biography / Memoir / Travel & Self-Help","Hard Science Fiction, Cyberpunk, Techno-Thriller, Lit RPG/Gamelit, Corporate Science Fiction, Conspiracy Thriller, Heist Fiction, Expository, Self-Help","Novel, Series, Codex, Book Proposal, Unfinished Manuscript, Essay","Text-to-Text","1.1T-A55B open-weights MoE (1M ctx, 128K out, text-only—no vision). 400+ tok/s on Bedrock (2,200 tok/s Turbo preview), 3 per 1M, Zero Data Retention. #1 US open-weights coder/agent; self-hosting needs 626 GB (MXFP4).",Yes,Yes,"R.S. Rhys, Kai Koan, MJ Montrose, Amos Trevelyan, Ruth Calloway",No,Amazon Bedrock / Hugging Face,Amazon-FMR/Ergo,Yes,Yes
GLM-5.3-FlashX-Legal,No,Claude Sonnet 5.5,Mistral Large 4,Yes,"Category F: Mystery / Noir Crime / Espionage & High-Stakes Thrillers, Category B: High-End Literary Prose / Complex Drama / Poetry & Atmospheric Narrative, Category H: Nonfiction / Essays / Biography / Memoir / Travel & Self-Help","Legal Thriller, Courtroom Drama, Legal Drama, Historical Legal Drama, Legal Social Commentary, Financial Thriller, Corporate Science Fiction, Conspiracy Fiction, Documentary Theatre, Argumentative","Novel, Novella, Codex, Essay, Theatrical Script, Screenplay, Book Proposal","Image-Video-Text-to-Text","Z.ai closed legal-domain fine-tune of GLM-5.3-FlashX (320B-A18B, ~200 t/s, 1M ctx, 131K out, 1.25 per 1M). Purpose-built for legal research, contract review, and authentic courtroom/legal drafting; reasoning always on.",No,No,"MJ Montrose, K.K. Kenyatta, Noelle Noir, August Reinhardt, Amos Trevelyan",Yes,OpenRouter / Z.ai,z-ai/glm-5.3-flashx-legal,Yes,No
GLM-5.4,No,MiniMax M4,GLM-5.3,No,"Category D: Speculative Fiction / Sci-Fi / Cyberpunk & LitRPG, Category G: Epic Fantasy / Wuxia/Xianxia / Historical Adventure & Mythic Sagas, Category B: High-End Literary Prose / Complex Drama / Poetry & Atmospheric Narrative, Category H: Nonfiction / Essays / Biography / Memoir / Travel & Self-Help","Hard Science Fiction, Space Opera, Cyberpunk, Lit RPG/Gamelit, Wuxia Fantasy, Xianxia Fantasy, Historical Epic Drama, Philosophical Fiction, Speculative Fiction, Critical Essay, Historical Biography","Novel, Series, Trilogy, Codex, Screenplay, Essay, Biography","Image-Video-Text-to-Text","Z.ai flagship Loop Transformer (750B base looping 28 layers twice for 2T-3T-class reasoning; 1M ctx, 128K out, 4.40 per 1M; open weights planned). Caveat: can enter overly long marathon-thinking loops; thinking stays enabled.",No,Yes,"R.S. Rhys, Ch'an Lee, H.J. Hakimi, Marcel Moreau, Kai Koan, Beatrix Holm, Amos Trevelyan",Yes,OpenRouter / Z.ai,glm-5.4,Yes,No
GPT-6.2 Astra,No,Claude Fable 5.2,GPT-6.2 Sol,No,"Category B: High-End Literary Prose / Complex Drama / Poetry & Atmospheric Narrative, Category D: Speculative Fiction / Sci-Fi / Cyberpunk & LitRPG, Category G: Epic Fantasy / Wuxia/Xianxia / Historical Adventure & Mythic Sagas, Category H: Nonfiction / Essays / Biography / Memoir / Travel & Self-Help","General Literary Fiction, Literary Realism, Philosophical Fiction, Hard Science Fiction, Alternate History, Historical Epic Drama, Literary Mystery, Literary Thriller, Critical Essay, Historical Biography, Memoir","Novel, Series, Trilogy, Essay, Biography, Memoir, Screenplay, Theatrical Script","Image-Text-to-Text","OpenAI frontier flagship (1.05M ctx, 128K out, 40 per 1M, Ultrafast mode, #1 AA-3D). Reasoning cannot be set to none. Caveat: tightened cyber/bio/chem restrictions—avoid for explicit exploit or bioweapon thriller details.",No,No,"Marcel Moreau, Hanif J. Hakimi, R.S. Rhys, H.J. Hakimi, Sebastian V. Somerset, Amos Trevelyan, Beatrix Holm, June Callender",Yes,OpenAI / Concentrate AI,gpt-6.2-astra,Yes,No
GPT-6.2 Sol,No,MiniMax M4,GPT-6.1 Sol,No,"Category B: High-End Literary Prose / Complex Drama / Poetry & Atmospheric Narrative, Category D: Speculative Fiction / Sci-Fi / Cyberpunk & LitRPG, Category F: Mystery / Noir Crime / Espionage & High-Stakes Thrillers, Category H: Nonfiction / Essays / Biography / Memoir / Travel & Self-Help","General Literary Fiction, Hard Science Fiction, Techno-Thriller, Legal Thriller, Conspiracy Fiction, Mystery Thriller, Contemporary Fiction, Multi-generational Saga, Essay, Historical Biography, Self-Help","Novel, Series, Novella, Codex, Essay, Biography, Self-Help, Book Proposal, Screenplay","Image-Text-to-Text","OpenAI everyday frontier workhorse (1.05M ctx, 128K out, 10 per 1M, $0.10 cached, Ultrafast mode). Near-Astra quality at 1/4th the price; reasoning cannot be set to none (defaults to Light/Medium).",No,No,"Marcel Moreau, R.S. Rhys, MJ Montrose, H.J. Hakimi, Amos Trevelyan, Beatrix Holm, Ruth Calloway",Yes,OpenAI / Concentrate AI,gpt-6.2-sol,Yes,No
Hy4,No,MiniMax M4,Hy4 Flash,No,"Category F: Mystery / Noir Crime / Espionage & High-Stakes Thrillers, Category G: Epic Fantasy / Wuxia/Xianxia / Historical Adventure & Mythic Sagas, Category D: Speculative Fiction / Sci-Fi / Cyberpunk & LitRPG, Category H: Nonfiction / Essays / Biography / Memoir / Travel & Self-Help","Financial Thriller, Corporate Science Fiction, East Asian Historical Fiction, Wuxia Fantasy, Xianxia Fantasy, Historical Epic Drama, Hard Science Fiction, Conspiracy Thriller, Expository, Historical Biography","Novel, Series, Trilogy, Codex, Essay, Biography, Book Proposal","Image-Text-to-Text","Tencent full 770B-A49B multimodal MoE (1M ctx, start at 262K recommended, 2.50 per 1M, computer use). Topped real-world finance evals and scored 42/43 on DataAnalyticsBench; strong East Asian literary/historical fluency.",Yes,Yes,"MJ Montrose, Ch'an Lee, H.J. Hakimi, Christine Leigh, R.S. Rhys, Beatrix Holm, Amos Trevelyan",No,OpenRouter / Together AI,tencent/Hy4,Yes,Yes
Hy4 Flash,Yes,Muse Ember,DeepSeek V4.1 Flash 1017,No,"Category E: Humor / Satire / Slice-of-Life / Cozy & Children's/Middle Grade, Category H: Nonfiction / Essays / Biography / Memoir / Travel & Self-Help, Category F: Mystery / Noir Crime / Espionage & High-Stakes Thrillers, Category G: Epic Fantasy / Wuxia/Xianxia / Historical Adventure & Mythic Sagas","Contemporary Fiction, Cozy Mystery, East Asian Historical Fiction, Wuxia Fantasy, Mystery Thriller, Expository, Guidebook, Self-Help, Slice-of-Life Fiction","Novel, Novella, Short Story, Codex, Book Proposal, Essay, Self-Help, Chapter Book","Image-Text-to-Text","Tencent 224B-A12B LatentMoE + 64B Engram table (1M ctx, 64K-66K out, >150 t/s, 0.28 per 1M). Tuned for WorkBuddy Markdown co-writing & doc editing; 50% less output bloat; fits 128GB Mac locally via SSD table offload.",Yes,Yes,"Odessa Marchetti, Ruth Calloway, Amos Trevelyan, Ch'an Lee, Noelle Noir, Gabby Gabriel",No,OpenRouter / Hugging Face,tencent/Hy4-flash,Yes,Yes
MiniMax M3.1 Flash,No,DeepSeek V4.1 Flash 1017,MiniMax-M3,No,"Category D: Speculative Fiction / Sci-Fi / Cyberpunk & LitRPG, Category F: Mystery / Noir Crime / Espionage & High-Stakes Thrillers, Category C: Romance / Erotica / Character Drama & Manga/Graphic Novels, Category G: Epic Fantasy / Wuxia/Xianxia / Historical Adventure & Mythic Sagas","Cyberpunk, Techno-Thriller, Hard Science Fiction, Wuxia Fantasy, Mystery Thriller, Graphic Novel Scripting, Contemporary Fiction","Novel, Novella, Short Story, Graphic Novel, Codex, Screenplay","Image-Text-to-Text","428B-A23B multimodal MoE (1M ctx, MSA + NVFP4 QAT + DSpark, 5 reasoning effort levels, 0.60 per 1M). 3x faster & 70% cheaper than M3; strong for fast sci-fi/cyberpunk drafting and graphic-novel scripts.",Yes,Yes,"R.S. Rhys, MJ Montrose, Ch'an Lee, Cassidy Cavendish, Gigi Gable",No,OpenRouter / NVIDIA NIM,minimax/minimax-m3.1-flash,Yes,Yes
MiniMax M4,No,Kimi K3.1 Pro,Hy4,No,"Category F: Mystery / Noir Crime / Espionage & High-Stakes Thrillers, Category D: Speculative Fiction / Sci-Fi / Cyberpunk & LitRPG, Category G: Epic Fantasy / Wuxia/Xianxia / Historical Adventure & Mythic Sagas, Category H: Nonfiction / Essays / Biography / Memoir / Travel & Self-Help","Financial Thriller, Corporate Science Fiction, Hard Science Fiction, Space Opera, Wuxia Fantasy, Xianxia Fantasy, East Asian Historical Fiction, Multi-generational Saga, Conspiracy Thriller, Expository, Historical Biography","Novel, Series, Trilogy, Codex, Screenplay, Graphic Novel, Essay, Biography","Image-Video-Text-to-Text","2.74T-A66B multimodal flagship (1M ctx, 262K max out / 131K rec, MSA2 + MFlashKV, 3.10 per 1M, open weights promised). #1 open-weight on 27/30 benchmarks & Frontier Finance (64.1); reasoning always on.",Yes,Yes,"MJ Montrose, R.S. Rhys, Ch'an Lee, H.J. Hakimi, Christine Leigh, Beatrix Holm, Amos Trevelyan",No,OpenRouter / MiniMax,minimax/minimax-m4,Yes,No
Muse Ember,No,Claude Haiku 5.5,GPT-6 Luna,No,"Category E: Humor / Satire / Slice-of-Life / Cozy & Children's/Middle Grade, Category F: Mystery / Noir Crime / Espionage & High-Stakes Thrillers, Category C: Romance / Erotica / Character Drama & Manga/Graphic Novels, Category H: Nonfiction / Essays / Biography / Memoir / Travel & Self-Help","Cozy Mystery, Slice-of-Life Fiction, Middle Grade, Chapter Books, Police Procedural, Contemporary Fiction, Graphic Novel Scripting, Guidebook, Expository, Self-Help","Short Story, Chapter Book, Codex, Comic Book, Graphic Novel, Book Proposal, Unfinished Manuscript","Omni (Text-Image-Video-Audio)","Meta lightweight multimodal executor (1M ctx, 512K max out, 0.50 per 1M, $0.004 cached). Beats Haiku 5.5 at 1/3rd cost & outperforms GPT-6 Luna; pair with Muse Wonder for high-volume parsing/drafting.",No,No,"CeeCee Chestervale, Gabby Gabriel, Noelle Noir, Cassidy Cavendish, Gigi Gable, Ruth Calloway, Odessa Marchetti",Yes,Meta / Google Cloud,meta/muse-ember-1.0,Yes,No
Qwen4 35B A3B,Yes,Gemma 4 26B-A4B,Hy4 Flash,No,"Category B: High-End Literary Prose / Complex Drama / Poetry & Atmospheric Narrative, Category D: Speculative Fiction / Sci-Fi / Cyberpunk & LitRPG, Category G: Epic Fantasy / Wuxia/Xianxia / Historical Adventure & Mythic Sagas, Category E: Humor / Satire / Slice-of-Life / Cozy & Children's/Middle Grade","General Literary Fiction, Speculative Fiction, Dystopian Fiction, Alternate History, Wuxia Fantasy, Literary Mystery, Cozy Fiction, Slice-of-Life Fiction, Graphic Novel Scripting, Expository","Novel, Series, Novella, Short Story, Codex, Graphic Novel, Chapter Book, Essay","Image-Video-Text-to-Text","Apache 2.0 35B-A3B MoE (+20B N-gram + 2B MTP, 1M native ctx, toggleable reasoning, 0.30 per 1M). Runs locally on 24-32GB laptops (~18-25GB RAM w/ SSD N-gram offload); top AA Intelligence model under 150B total / 5B active.",Yes,Yes,"R.S. Rhys, Marcel Moreau, Ch'an Lee, H.J. Hakimi, Noelle Noir, Ellis Leigh, CeeCee Chestervale",No,OpenRouter / Hugging Face,qwen/qwen4-35b-a3b,Yes,Yes
Qwen4-Max,No,MiniMax M4,Qwen4 35B A3B,No,"Category B: High-End Literary Prose / Complex Drama / Poetry & Atmospheric Narrative, Category G: Epic Fantasy / Wuxia/Xianxia / Historical Adventure & Mythic Sagas, Category F: Mystery / Noir Crime / Espionage & High-Stakes Thrillers, Category H: Nonfiction / Essays / Biography / Memoir / Travel & Self-Help","General Literary Fiction, Historical Epic Drama, East Asian Historical Fiction, Wuxia Fantasy, Xianxia Fantasy, Legal Thriller, Financial Thriller, Medical Thriller, Hard Science Fiction, Critical Essay, Historical Biography","Novel, Series, Trilogy, Essay, Biography, Book Proposal, Codex","Image-Text-to-Text","Alibaba closed flagship (2.4T backbone / 71B active + 328B N-gram embeddings, 1M ctx, ~118 t/s, 4.50 per 1M). Strong in long-horizon law/finance/science deliverables; trails US flagships on terminal coding & chart/video analysis.",No,No,"Ch'an Lee, H.J. Hakimi, Marcel Moreau, MJ Montrose, Christine Leigh, Beatrix Holm, Amos Trevelyan",Yes,Alibaba QwenCloud,qwen4-max,Yes,No
```


---

## Gemini 4 Argon is deprecated: shutdown on 2026-12-15

From the same Doc, re-read on 2026-12-05. After 2026-12-15, Google routes `gemini-4-argon` calls to `gemini-4-carbon` and bills them at Carbon's rates: $4.00 in and $20.00 out per 1M tokens. Carbon also spends more thinking tokens on complex prompts.

### What the Doc recommends as replacements

| Use | Replacement | Note |
| :-- | :-- | :-- |
| Same family, balanced and fast | Gemini 4 Neon | Neon defaults to `high` thinking where Argon used `medium`. Set `thinking_level: medium` to keep token spend down. |
| Deep literary work and strict checking | Gemini 4 Carbon | This is Google's automatic redirect. |
| High-volume drafting | Gemini 4 Hydrogen | |
| Outside Google | GPT-6.2 Sol or Claude Fable 5.2 | |
| Open-frontier value | MiniMax M4 or Kimi K3.1 Pro Highspeed | |
| Legal drafting | GLM-5.3-FlashX-Legal or Claude Sonnet 5.5 | |

### What was changed (the Author's ruling, 2026-12-05, Notion first, then the repo)

Notion's Narrative Components database had 19 assignments to Gemini 4 Argon. All 19 now point at other models:

- **Checkers go to Gemini 4 Carbon.** These are the 6 components where Argon was the primary model (steps 16, 18.5, 13.1, 21, 21.1 and 33) and the 4 where it was the comparable model (steps 18, 17, 18.6 and 30).
- **Writers and planners go to Gemini 4 Neon.** These are steps NEW-03, 10, 10.3, 10.4, 19, 25, 29, 38.2 and NEW-06.
- **The Argon row** stays in the catalog, marked DEPRECATED. Its comparable model is now Gemini 4 Neon and its fallback is Gemini 4 Carbon.
- **The Kimi K3.1 Pro Highspeed row's comparable model** is now Gemini 4 Neon.

Argon stays in the registry so that old runs can still be read. The app has no deprecation flag yet, so genre routing can still choose Argon until 2026-12-15. After that date, Google redirects any such call to Carbon.

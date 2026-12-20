---
name: video-master-studio
description: "Use for any video/animation (Short/long, 2D/3D/Blender/Three.js/Remotion/HyperFrames/Manim/FFmpeg), YouTube packaging/hooks/retention, anti-slop copy, or YT factory content refill (/factory-run)."
---

# Video Master Studio — Unified Two-Tier Edition

Names below are module folders: open `modules/<name>/SKILL.md`, or `modules/<name>/GUIDE.md` when it has no `SKILL.md`. Families (start here): `ads`, `ai-generation`, `audio-voice`, `blender`, `blog`, `creator-pipeline`, `data-viz`, `editing`, `gsap`, `hyperframes`, `manim`, `marketing`, `motion-graphics`.

One **100% self-contained** master skill uniting two tiers: **(1) Turnkey Autonomous Engines** (`engines/claude-animator`, `engines/ultra-hybrid-shorts`, `engines/anim-hybrid`) and **(2) Consolidated Craft Playbooks, YouTube Creator Pipeline (`modules/creator-pipeline`, `modules/yt-*`), Copywriting/Humanizer/Motion Hub (`modules/writing-video`, `modules/video-studio`, flattened `modules/*`), 13 Specialist Agents, and the Viral Engine** (§16-§18) for always-good, algorithm-boosted results. Nothing is outsourced to external skills or repositories.

> **ALWAYS READ FIRST → `PREFLIGHT.md`** (§18) before ANY render. **Quality > Token Saving. NEVER use premade scenes, generic stages, or cookie-cutter backgrounds.**

## Quality-First & Smart Token Efficiency Protocol (First-Try Zero-Waste)
Every video's world, props, lighting, and staging MUST be authored specifically for its story. **Quality > Token Saving**: save tokens ONLY by eliminating retries and non-visual boilerplate — **never** by cutting visual craft or reusing premade stages:
1. **Pick the Highest-Visual-Ceiling Engine (Blender 5.3 RTX GPU first for 3D)**:
   - **2D-in-Toon-3D Stories (`@RicksClips3000` / `@Lumiveils` / `@YouChangeHistory`)**: **`python -X utf8 engines/claude-animator/scripts/studio.py`** (bespoke per-story sets from 92 `bmesh` + `custom` multi-part builders, AO crease shading, Fresnel rim light, quality-normal 2.6 px hull ink, optical DOF) or **`engines/ultra-hybrid-shorts/code/`**.
   - **Pure 3D Cutaways, Low-Poly Dioramas & Volumetric Noir (`@zackdfilms` / `@LowPolyShorts` / `@fern-tv`)**: **Headless Blender 5.3 `bpy`** importing **`templates/3d-blender/bespoke_blender_lib.py`** (Eevee Next raytracing/Fast GI, AgX, clearcoat/subsurface, beveled edges, boolean cross-sections, volumetric fog, real camera bokeh). Use Three.js (`templates/3d-threejs/studio_engine.mjs`) only for web/UI/chart hybrids.
2. **First-Try Zero-Waste Token Protocol (Save ~80% Retry Tokens Without Losing 1% Quality)**:
   - **Lock Voice Clock & Shotbook First**: Build `words.json` (`scripts/align_script.py` / `edge-tts`) and snap `shots.json` BEFORE writing scene code — zero timing re-renders.
   - **Query Selectively**: Run `studio.py sets` / `studio.py schema` or `python -X utf8 scripts/query_skill.py "<topic>" --limit 5` instead of loading entire docs.
   - **Reuse Plumbing, NEVER Premade Scenes**: Import `templates/3d-blender/bespoke_blender_lib.py` (shader/lighting/bevel/cutaway/DOF plumbing) so tokens go 100% into story-specific bespoke geometry, props, and acting — NEVER generic stages or raw smooth `SphereGeometry` + `CylinderGeometry` snowmen.
   - **Gate on Stills BEFORE Full Render (G4)**: Run `studio.py storyboard spec.json sheet.png` (or Blender `--stills` + `scripts/sheet.py`) and inspect contrast (`>= 50`), hero size (`40–70%` CU/MCU), closed-world horizon, and text ONCE before rendering 1,000 frames.
   - **Non-Visual Post-Glue (`scripts/finish_render.py`)**: Once your bespoke Blender/code render outputs `work/video_muted.mp4`, run **one command** (`python -X utf8 scripts/finish_render.py --video-muted work/video_muted.mp4 --script input/script.txt --out-dir .`) to auto-fit VO (`ALIGN: PASS`), mix `-14 LUFS`, burn BT.709 captions, and verify G6 + G7.

---

## Contents
- §0 Progressive Disclosure Architecture
- §1 Engine & Lane Routing Matrix
- §2 Non-Negotiable Engineering & Doctrine Gates
- §3 Eight-Stage Production Pipeline
- §4 Ideation, Hooks, Story Formulas & YouTube Growth ← **UPGRADED**
- §5 2D Stickman, Cartoon, Cel & Puppet Engines
- §6 3D Engines: Three.js / R3F, Blender bpy, Claymation & Voxels
- §7 Explainers, Maps, Vox, Blueprint, Whiteboard, Manim & Motion Graphics
- §8 Director Craft, Camera Grammar, Beat Grids & shots.json
- §9 Audio, Voice Timing, Procedural SFX, Mastering, FFmpeg & Captions
- §10 Anti-Flicker, Determinism, Eight-Gate System (G1-G8) & Fresh-Eyes Critic Loop
- §11 AI-Hybrid Dioramas & Prompt Engineering
- §12 Bundled Self-Contained Scripts
- §13 Specialist Agent Role Protocols
- §14 Copy-Ready Master Prompt Library
- §15 Copy-Ready Engine & FFmpeg Technical Recipes
- §16 **[NEW] Viral Mechanics & Retention Engineering**
- §17 **[NEW] Platform-Specific Optimization (Shorts / TikTok / Reels / Long-Form)**
- §18 **[NEW] Always-Good-Results Pre-Flight System**

---

## Project-canonical routing (2026-12-06)

The YT factory skills are canonical for these topics; the matching VMS modules are pointer stubs. Read the project
skill (`~/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/<name>/SKILL.md` and its `modules/`), not the stub. Map: `docs/SKILLS-MERGE-MAP.md` in the factory repo.

| Topic | Canonical project skill |
|---|---|
| scripts, narration word budget | `script` |
| hooks, hook formulas (`hookscore.py` stays in VMS) | `hooks` |
| retention curves, cut rhythm, Shorts arc (`retention.py` stays in VMS) | `retention` |
| anti-slop, AI tells, edit sweeps | `anti-slop`; plain words: `cz-en-style` |
| titles, thumbnails, descriptions, chapters, comments | `packaging-seo` |
| viral mechanics, Shorts from long, channel audit | `youtube-growth` |
| outliers, ideation | `ideation` |
| captions and overlays | `captions` |
| edit/master: cut pacing, ducking, SFX levels, loudness, ffmpeg, long-to-short | `editing` |
| SFX/music cue names | `audio-cues` |
| motion principles, easing, Disney 12 | `motion-principles` |
| motion graphics recipes, GSAP API, seams, data viz | `motion-graphics` |
| storyboard, director, QA critic | `storyboard`, `video-director` |
| explainers, 2D styles | `explainer`, `film-styles` |
| Remotion | `remotion`; HyperFrames: `hyperframes`; three.js: `threejs`; Manim: `fmt-manim-explainer` |
| Blender production, assets, anim QC | `blender-3d`; rigs: `fmt-stickman-short` |
| `bpy` technique reference (rigging, materials, lighting, sim, export, asset QA; Blender 5.2/5.3). Factory rules above win | `modules/blender-*` (start: `modules/blender-core`) |

VMS keeps: engines, `studio.py`, `bespoke_blender_lib.py`, `query_skill.py`, `finish_render.py`, `PREFLIGHT.md`
(G1-G8), scripts indexed in `MANIFEST.json`, and non-project content (ads, blog, marketing, paid-API generators).

## 0. Progressive Disclosure Architecture

This skill works identically in **Claude Code, Antigravity, Codex, Cursor, Windsurf, Gemini CLI, and any LLM**:
- **Master Router (`SKILL.md`)**: Universal decision matrix, craft laws, viral engine, prompt library, QA gates.
- **Turnkey Engines (`engines/`)**: Drop-in automated studios — `claude-animator` (JSON/Wikipedia → Blender toon + 2D cast + edge-tts + closed-world QA) and `ultra-hybrid-shorts` (Three.js + Remotion + InkBeat postFX + critic loop).
- **Viral Engine (`~/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/youtube-growth/modules/viral.md`)**: Full retention curve, re-watch loop, share trigger, and platform algorithm systems.
- **Pre-Flight Checklist (`PREFLIGHT.md`)**: Mandatory always-good-results gate before any render.
- **12 Specialist Agents (`agents/`)**: Distilled role contracts (`01-director-strategist.md` ... `12-noter-fleet-animator.md`).
- **Domain Modules (`modules/`)**: 9 consolidated craft playbooks + `writing-video` (copywriting, anti-slop humanizer, motion doctrine, ads/CRO) + `video-studio` (3D stack & audio export).
- **Video Skills Catalog (`modules/video-skills-catalog.md`)**: 623 security-graded open-source video skills by type, mapped to our kits/formats, with not-allowed flags and selection rules.
- **On-Demand Retrieval**: `python -X utf8 scripts/query_skill.py "<keywords>" [--domain <domain>] [--snippet]`

---

## 1. Engine & Lane Routing Matrix

### 1.0 Turnkey Autonomous Engines (Check First)
| Goal | Engine Entrypoint | What You Get |
|---|---|---|
| Narrated cartoon/stickman Short (`<=60s`) or chaptered Long-form (`>=8 min`, `>=1,500w`) from topic or JSON brief | `engines/claude-animator/SKILL.md` (`python -X utf8 engines/claude-animator/scripts/studio.py auto "<topic>"`) | 2-source Wikipedia fact-check, 8-round hook/script `>=85` rewrite loop, 92 Blender toon set pieces, Pillow 2D cast, fitted `edge-tts`, chapter stereo music + auto-foley, closed-world & QA gates |
| Access 115+ animation kits or ship MP4s to `noter2` channels | `engines/claude-animator/SKILL_KIT_ROUTER.md` (`animator-ultimate.py` / `animator.py`) | Catalog search (`index.json`), kit templates, `noter2` shipping pipeline |
| Premium 2D-in-3D animated story Short in Three.js + Remotion | `engines/ultra-hybrid-shorts/SKILL.md` (`engines/ultra-hybrid-shorts/code/`) | 20 characters & environments, InkBeat DOF/bloom/ink postFX, anti-flicker gates, `-14 LUFS` sound chain, fresh-eyes critic loop, Czech quickstart (`README_CZ.md`) |
| Blender Grease Pencil 2D-in-3D hero figure (`gp-hybrid`) + cross-engine picker + Noterino shipper | `engines/anim-hybrid/SKILL.md` (`python -X utf8 engines/anim-hybrid/scripts/hybrid.py ...`) | Hero stick figure in Grease Pencil + Blender toon world, `pick` scorer across all 16 engines, `-14 LUFS` mux, ASS captions, QA & Noterino ship |

### 1.1 Custom / Domain Lane Matrix

| Request / Format | Primary Engine | Active Sections |
|---|---|---|
| **2D Stickman / Cartoon / Rules Horror / What-If (2D)** | Canvas2D / SVG / Skia / Pillow+NumPy / Remotion | §2, §4, §5, §8, §9, §10, §16 |
| **2D-in-3D Toon Shorts (RicksClips / Bridge / Bean-Head)** | Three.js + R3F + Remotion or HyperFrames | §2, §4, §5, §6, §8, §9, §10, §16 |
| **3D Blender Worlds / Blocky / Claymation / FPV / Product** | Headless Blender `bpy` (Cycles / EEVEE / Toon) | §2, §6, §8, §10, §16 |
| **Vox Collage / Kurzgesagt / Maps / Blueprint / STEM** | HyperFrames (HTML+GSAP), Remotion, Manim, Mapcast | §2, §4, §7, §8, §9, §10, §16 |
| **Launch Films / Brand Motion / Kinetic Type / UI Demos** | HyperFrames (HTML+CSS+GSAP+Three.js) or Remotion | §2, §7, §8, §9, §10 |
| **Talking-Head / Reel Edit / Silence Cut / Captions / Beat-Sync** | Python + FFmpeg + HyperFrames / Remotion overlays | §2, §7G, §9, §10, §17 |
| **AI-Hybrid Diorama / Flow / Veo 3.1 / Seedance 2.0–2.5** | Google Flow / Nano Banana / Veo / Seedance + FFmpeg | §2, §4, §9, §10, §11, §16 |
| **Hook Audit / Packaging / Titles / Thumbnails / Retention** | `modules/creator-pipeline/GUIDE.md` + `modules/yt-*` + Viral Engine | §4, §16, §17, §18 |
| **Copywriting / Anti-Slop Humanizer / Motion Doctrine / Ads** | `modules/writing-video/GUIDE.md` (`modules/humanizer`, `modules/copywriting`, `modules/cut-the-curve`, `modules/motion-doctrine`) | §2.11, §4 |
| **Viral Short (Algorithm Optimized)** | Any engine + Viral Engine overlay | §4, §16, §17, §18 |

### 1.2 The 75-Channel Viral & Authenticity Matrix (`modules/viral/CHANNEL_BENCHMARKS_75.md` + `AUTHENTICITY.md`)
All **75 audited channels** collapse into **11 Master Archetypes** across **Tier A (High-Velocity Shorts)** and **Tier B (Authentic Voice, Long-Form & Authorial Craft)**. Tier A targets: `contrast_std` 54–65, median shot `2.1 s`, `4.65` hard cuts / `5.7` view changes per `10 s`, hero `40–70%` of frame, shot mix `35% CU / 25% macro prop-board / 25% two-shot / 15% wide-topdown`, `98%` captions at `y=1345 px` (`--preset ricks-1word`), `3.5–4.1 wps`. Tier B prioritizes authorial voice, visual-verbal counterpoint, and rhythmic pauses (`2.2–3.6 wps`).

| Tier | Archetype | Reference Channels | Engine / `studio_engine.mjs` Builder | Key Visual & Voice Signature |
|---|---|---|---|---|
| **A** | `ricks-toon` | `@RicksClips3000` (32M), `@TheRealWhy-1` (14M), `@YouChangeHistory` (12M), `@QuirkyShift`, `@HypotheticallyVid`, `@Lumiveils`, `@PigeonsClip`, `@Celyxi`, `@Revilclipps` | `studio.py` / `ultra-hybrid-shorts` / `scaffold_project.py --archetype ricks-toon` (`makeRicksToonActor` + `makeSpeechBubble3D` + `makeDiegeticBoard3D`) | Warm-lit toon 3D sets (`ricks_day`), 2x cel 2D cast (`#201628` plum ink), speech bubbles on jabs, unlit number boards |
| **A** | `zack-cutaway` | `@zackdfilms` (9.2M), `@nykentertain` (7.4M), `@zeckfelms` (5.2M), `@shirusekaii` (3.5M), `@sky3dfilms`, `@Uncoveringwhy` | Blender 5.3 `bespoke_blender_lib.py` (`mat_glossy_cutaway`, `add_boolean_cutaway`) / `zach3d` | Glossy `clearcoat`/subsurface 3D shells, boolean cross-sections, `zack_cutaway` studio lighting (`contrast_std ~65`), real optical DOF |
| **A** | `lowpoly-story` | `@LowPolyShorts` (5.4M), `@herytstory` (2.1M), `@ethers-3d` (1.8M), `@hisytstory` (1.6M), `@kubefilms24`, `@cubedimensions` | Blender 5.3 `bespoke_blender_lib.py` (`mat_lowpoly_bevel`, `apply_bevel`) / bespoke `bpy` | Tactile beveled low-poly characters & story dioramas + warm GI bounce (`lowpoly_sun`) |
| **A** | `fern-doc` | `@fern-tv` (11M), `@segmentzero` (4.3M) | Blender 5.3 `bespoke_blender_lib.py` (`mat_fern_fresnel`, `volumetric_density=0.015`) | `fern_noir` volumetric god-rays (`contrast_std ~61`), Fresnel rim shader, bespoke 3D evidence rooms |
| **A** | `paint-2d` | `@Japanimationz` (10M), `@tony_animations` (3.5M), `@ThePaintExplainer` (2.4M), `@SimplePaintOfficial` (1.2M), `@That-StickmanExplains`, `@StykAnimate`, `@RicoAnimations` | `stick2d` / `stickman-director` / `p5brush` / `2d-canvas` | High-saturation (`sat ~165`) bold 2D silhouettes, rapid pose snaps, clean strokes |
| **A** | `archival-edit` | `@Timeless_Momentz` (19M), `@Zenn` (16M), `@Mack`, `@theblurb` | `modules/editing-ffmpeg/PLAYBOOK.md` | Real footage + bold kinetic inserts (contrast reference) |
| **B** | `deadpan-stick` | `@OverSimplified` (69M), `@samonellaacademy` (14M), `@CasuallyExplained` (4.1M), `@bluejayyt` (2.9M), `@Dovahhatty` (2M), `@Tapakapa`, `@sticklyexplains`, `@EverythingProfessor`, `@PaintGuy`, `@ZelvaStudios` | `stickman-remotion` / `codedraw` / `reachmora` | Deadpan Absurdist or Sardonic Chronicler voice (`2.9–3.6 wps`), `0.35–0.80 s` comedic beat drops, ink-on-paper minimalism or sharp high-contrast snap poses |
| **B** | `bespoke-vector-essay` | `@Kurzgesagt` (24M), `@AsapSCIENCE` (8.6M), `@CGPGrey` (4.1M), `@TEDEd` (4M), `@MinuteEarth` (3M), `@MinutePhysics` (1.3M), `@TheInfographicsShow`, `@LifeNoggin`, `@1MinuteAnimals`, `@MindfulThinks`, `@Factomer` | `hyperframes` / `manim` / `remotion` | Systems Thinker (`2.4–2.8 wps`), lineless saturated gradients (`sat ~205`) or crisp editorial diagrams + unique per-episode visual motif (avoid generic stock-vector flatness) |
| **B** | `tactical-map-history` | `@HistoriaCivilis` (3.3M), `@ExtraHistory` (2.7M), `@Knowledgia` (1.3M), `@GeneralKnowledge`, `@GranKhelafa`, `@Kelevin` | `docukit` / `mapcast` / `manim` | Measured tactical chronicle (`2.3–2.7 wps`), `0.6–1.2 s` silent map holds, colored unit blocks (`contrast ~53`), `<= 3` labels |
| **B** | `atmospheric-doc` | `@CuriousArchive` (2.5M), `@Brew` (2.5M), `@BrickImmortar` (2.5M), `@ExtinctZoo` (2.4M), `@NORTH02` (2.2M), `@VoranStories`, `@UnsolvedOdyssey`, `@LyingPie`, `@JubileeWhispers` | `codedraw` / Blender / `hyperframes` | Calm primary-source investigator (`2.2–2.6 wps`), moody slate palette, blueprints/logs, zero hype adjectives |
| **B** | `uncanny-auteur` | `@someunfilteredguy` (3.9M), `@HighBoii`/`@HighBoi` (976K), `@Cool3DWorld` (862K), `@Axen`, `@WhatGives` | Blender / `hyperframes` / custom 3D | Unfiltered human commentary OR intentionally uncanny/surreal 3D that subverts corporate template polish |

---

## 2. Non-Negotiable Engineering & Doctrine Gates

1. **Pure Function of Time (`t` or `f`)**: Every code-rendered frame must derive deterministically from frame `f` (`useCurrentFrame()`, `window.seek(t)`, `window.renderFrame(f)`). Never use unseeded `Math.random()`, `Date.now()`, `performance.now()`, `requestAnimationFrame`, `setTimeout`, or CSS transitions/animations.
2. **Audio & Loudness Master**:
   - Master every final MP4 to **-14.0 LUFS integrated** (`±0.5 LU`) and **<= -1.0 dBTP true peak** (`-1.5 dBTP` preferred safe ceiling), `48 kHz` stereo AAC (`192 kbps`).
   - Never apply destructive noise reduction, gating, reverb or heavy EQ to clean speech; the VO chain is input gain → HPF 80 Hz → de-esser → gentle 3:1 compression → two-pass `loudnorm` + true-peak limiter (exactly what `scripts/audio_studio.py mix` does).
   - **Bed ratios**: Punchy narrative Shorts: music sits `-6 to -8 dB` under voice (`--mode short`: bed -8 dB, sidechain ratio 4; SFX peaks capped at `0.7x` voice peak). Explainers: music ducks `-10 to -14 dB` under speech (`--mode explainer`: bed -12 dB, ratio 6).
   - **No stream-copy drift**: Render muted picture (`-an`), mix stems to 24-bit WAV (`48 kHz`), mux in one clean pass.
3. **No Local Heavy AI Models**: Never launch local Whisper, Ollama, llama-server, or ComfyUI. Use `scripts/align_script.py`, TTS-native timestamps, or user-supplied `.srt`/`.json`.
4. **Anti-Slideshow & Frame-0 Rule**: Frame 0 must show the concrete visual subject/action. Never hold an unchanged picture `> 4.0 s` on vertical (`> 9 s` long-form) — measured by `viral_check.py`; target a cut/event every `2–3.5 s`. Apply continuous subtle camera drift (`3–9%` push-in/pan) or secondary environmental motion.
5. **Safe Zones (`1080x1920` Vertical 9:16)**: Top `y >= 220 px`, bottom `y <= 1500 px` (caption baseline `y = 1320–1420 px`), right `x <= 930 px`, left `x >= 60 px`.
6. **Evidence Before Completion**: All eight gates G1-G8 (§10) must log PASS in `gate_log.md` — at minimum G4 (`scripts/sheet.py`), G5 (`scripts/audio_studio.py` → `AUDIO: PASS`), G6 (`scripts/qa_check.py` → `QA GATE: PASS`) and G7 (`scripts/viral_check.py` → `VIRAL GATE: PASS`) — before declaring any render ready. No exceptions.
7. **Anti-Cheap-Art / Zero Premade Stages / Zero Snowman Primitives**:
   - **NEVER Premade Scenes or Generic Stage Reuse**: Every video's 3D world, props, lighting, and staging MUST be authored specifically for that story. Never drop characters onto a generic reused street/box template.
   - **Zero Snowman Primitives**: Strictly FORBID raw smooth `SphereGeometry` + `CylinderGeometry` stick-dolls. Use Blender 5.3 (`engines/claude-animator/scripts/studio.py` + 92 `bmesh` builders, or `templates/3d-blender/bespoke_blender_lib.py` with bevels/clearcoat/subsurface/volumetrics) or `engines/ultra-hybrid-shorts` / GLB kits.
   - Never ship untextured flat-color 3D primitives. Every surface must carry PBR maps + `scene.environment` reflections + `PCFSoftShadowMap`; aim for `contrast_std >= 50` (matching the 31-channel leaders) and `hero = 40–70%` of frame height in CU/MCU shots.
   - Use **unlit/self-lit** `makeDiegeticBoard3D` for odd numbers (`10,000`, `$80 -> $40`) so sunlight never washes text grey, and `makeSpeechBubble3D` (`<= 14 words`) on spoken mocking quotes.
   - Three.js renders MUST use `StudioPostFX` (HalfFloat MSAA -> Bloom -> ACES Filmic -> Split-Tone Grade -> Vignette -> Grain, plus optional `inkStrength` & `dofBlur`).
   - 2D characters must render at **2× supersampling** with two-tone cel shadows, articulated limbs/hands/shoes, eye catchlights, and phoneme lip-sync.
   - Use `scripts/captions_burn.py` (`--preset bold-pop` or `--preset ricks-1word` at `y=1345 px`, `WrapStyle: 1`).
8. **Viral Gate (G1)**: Before scripting, every idea must pass the **5-Signal Viral Score** in §16.1. Score `< 12/20` → iterate idea, don't script yet.
9. **Blocked Paid / Heavy Local AI Models**: Never invoke paid cloud media generation (`elevenlabs`, `runpod`, `ltx2`, `ideogram4`, `qwen-edit`, `acestep`) or heavy local AI (`Ollama`, `ComfyUI`, `WhisperX`, `CosyVoice`, `llama-server`). Allowed voice: user recording, `edge-tts`, or Kokoro TTS.
10. **Two-Source Fact & Proven-Number Gate**: Every spoken statistic or historical fact must trace to verified primary/secondary sources (`stickstudio/facts.py` enforces this in `studio.py auto`). Never invent metrics or testimonials.
11. **Anti-Slop & Humanizer Copy Gate**: Follow `modules/writing-video` (`PAS` / `AIDA` + `humanizer`): 8th-grade clarity, active voice, concrete numbers (`$14,280` not `"over $10k"`), zero AI slop (*unleash, delve, game-changer, tapestry, robust, leverage, synergy*), plus `seam-craft` and `cut-the-curve` motion continuity.
12. **Closed-World 3D Horizon Gate**: Every 3D/Blender/Three.js camera angle must frame closed ground and set dressing to the horizon — zero exposed void or skybox seams.
13. **Windows & Czech (`cs-CZ`) Runtime Rules**: Run Python with `python -X utf8` (avoid `python3` MS Store stub), use `npx.cmd` on Windows, `git -C <abs_path>` (never `cd && git`), verify Latin-Ext glyphs (`ěščřžýáíéůúťďň`) before caption/title renders, and retry once if `chrome-headless-shell` first-run triggers a Windows Defender scan.

---

## 3. Eight-Stage Production Pipeline

Each stage is owned by one agent and closes with a gate (§10). A stage never starts until the previous gate logged PASS in `gate_log.md`.

| # | Stage | Owner | Key outputs | Gate |
|---|---|---|---|---|
| 1 | **Intake & Viral Score** — lock platform, aspect, fps, duration, lane; score the idea (§16.1) | 01 | `viral_score.json` | **G1** ≥ 12/20 |
| 2 | **Hook & Script** (§4, §16.2-16.3) — hook-first, word budget, C0-C5, `[PI]` markers, Stranger Test | 01 | `bible.md`, `input/script.txt`, `beatgrid.json`, `script_qa.md` | — |
| 3 | **Voice clock** — record/TTS VO, align words | 08 | `input/vo.wav`, `work/words.json` | **G2** `ALIGN: PASS` + VERDICT APPROVE |
| 4 | **Director shotbook** (§8) — shots snapped to `words.json`, interrupts, share-trigger, safe zones | 02 | `shots.json` | **G3** (spec half) |
| 5 | **World, cast & render code** (§5-§7, §11) — deterministic engine | 03-07 | project source | **G3** (code half) |
| 6 | **Stills / look-dev** — 1 still per shot at 45 % → `scripts/sheet.py` | 03-07 → 10 | `work/stills_sheet.jpg` | **G4** |
| 7 | **Full render + audio master** — muted picture, SFX on every cut, master & mux | 03-07, 08 | `work/video_muted.mp4`, `work/master.wav`, `work/final_nocap.mp4` | **G5** `AUDIO: PASS` |
| 8 | **Captions, edit, QA, viral & critic** (§10, §16.5) — burn captions, viral pre-check, final QA, 7-axis critic, post-render Viral Score | 09 → 10 | `out/final.mp4`, `out/qa_report.json`, `out/viral_report.json`, `critic.md` | **G6** QA · **G7** Viral · **G8** Critic |

Shortcut commands for every gate are in §12; the failure protocol (3 attempts per gate, then escalate) is in `AGENTS.md`.

---

## 4. Ideation, Hooks, Story Formulas & YouTube Growth

### Core Story Formulas

1. **Hidden-Physics / Underdog Paradox (Shorts `30–65 s`, `100–205 words`)**:
   - **HOOK (5–18 words)**: Statement, never a question. Opens on a person named by role doing a strange action with one specific odd number. Never start with *How, What, Why, Did you, Imagine, Ever*.
   - **SETUP (Sentence 2)**: Both sides, place, stakes in present tense.
   - **DOUBT**: Rival/boss laughs (`<= 14 words`); hero refuses to explain.
   - **ESCALATE (2–3 beats)**: Rival appears to win; one subtle visible clue hints hero is right.
   - **TURN**: Real physical threat/test arrives.
   - **REVEAL**: `"You see,"` + real physical/historical mechanism in one plain true sentence.
   - **BUTTON (`<= 25 words`)**: Final payoff where doubters suffer the exact flaw they mocked. No outro, no CTA.
   - **VIRAL UPGRADE**: End on a visual that loops back to the hook image — the hero's paradoxical action from the opening now makes visual sense. This creates a rewatch impulse.

2. **"What If" Extreme Human Dial (Shorts `25 s` or Longform `7–10 min`, `900–1,050 words`)**:
   - **Title**: `"What If [You / Your / Universal Unit] [Extreme Number]?"` (6–8 words, Title Case, single dial changed).
   - **7-Beat Arc**: Cold Open -> Baseline vs Extreme + **one limiting rule** -> Consequence Montage (`6–10` beats mixing `Plus:`/`Minus:`) -> Hidden Biological/Psychological Cost -> The Heart (key relationship + planted detail) -> Crisis & Binary Choice -> Resolution + optional ground-truth beat.
   - **VIRAL UPGRADE**: Plant a "wait, what?" detail in beat 2 that re-surfaces as the solution in beat 6. This is the "rewatch trigger" — viewers rewatch to find the planted detail.

3. **Rules Horror / Survival Engine (`1–10 min`, `150 wpm`)**:
   - **Title**: `"If [ordinary thing becomes wrong]... [2–4 WORD ALL-CAPS COMMAND]"`
   - **VIRAL UPGRADE**: Rule #3 must be the most counterintuitive and emotionally costly rule (friends/family in danger). "Pay close attention to rule 3" is the classic retention spike.

4. **"Born in Lore" Life-Story (`7–14 min`, 9 chapters)**: Prologue + 9 chronological chapters in 2nd person, planting one recurring flaw/prop early that pays off at the end.

5. **Micro-Story (`800–900 chars`) / Finance Contrast / Vox Editorial**.

6. **[NEW] The Paradox-First Short (`15–30 s`)** ← highest virality potential:
   - Open with the RESOLUTION of a paradox (show the most surprising frame first — then explain how we got there).
   - Structure: `[Shocking result shown] → [Wait how?] → [3-beat causal chain] → [Restate opening frame with new meaning]`
   - Target: 85%+ completion rate because the hook IS the reveal, and the story explains itself backward.

7. **[NEW] The Pattern-Interrupt Chain (`20–45 s`)**:
   - Every `4–6 s` introduces one new unexpected element that re-hooks the drifting viewer.
   - Structure: Hook → Element A (surprising) → Element B (contradicts A) → Element C (explains both) → Payoff
   - Each element must be 1 concrete visual/number/character, never abstract.

8. **Deadpan Tangent / Absurdist Essay (`@samonellaacademy`, `@CasuallyExplained`, `@OverSimplified`)**:
   - Lock a Dry/Sardonic Voice Persona (`AUTHENTICITY.md §2`). Lead with a blunt premise, weave 1–2 bizarrely specific similes or historical absurdities, and use `0.35–0.80 s` silent beat drops + visual-verbal counterpoint (calm voice vs chaotic stick drawing).

9. **Tactical Chronicle / Spatial Drama (`@HistoriaCivilis`, `@Knowledgia`, `@ExtraHistory`)**:
   - Frame politics, battles, or negotiations through physical geography and unit geometry. Let key arrow/block shifts play for `0.6–1.2 s` in quiet tension before naming the fatal mistake.

10. **Calm Primary-Source Investigation (`@BrickImmortar`, `@Brew`, `@NORTH02`, `@ExtinctZoo`)**:
   - Zero sensational adjectives (`"terrifying"`, `"insane"`). Anchor every beat in ship logs, blueprints, fossils, or transcripts (`2.2–2.6 wps`); let measured facts build dread or awe organically.

11. **Metaphor-Engine Systems Essay (`@Kurzgesagt`, `@CGPGrey`, `@TEDEd`)**:
   - Invent ONE bespoke episode visual metaphor (e.g., bureaucracy as a conveyor belt, immune cells as night-shift bouncers) and trace system incentives from first principles.

### Hook Gate, Speaking Pace & Anti-Generic Rules (`AUTHENTICITY.md`)
- Reject any opening with `"Today we're going to"`, `"Have you ever wondered"`, `"In this video"`, `"Welcome back"`.
- Pass the **Stranger Test** (clear stakes with sound off), **1am Bored-Scroller Gate** (`0.0–1.5 s`), and **5-Point Authenticity Gate (`>= 7/10`)** (`AUTHENTICITY.md §5`: Voice Fingerprint, Eccentric Specificity, Visual-Verbal Counterpoint, Rhythmic Contrast, Bespoke Visual Signature).
- **Never stamp one `"You see,"` template across every video**: vary openings, vary visual metaphors, and ensure visuals *add irony or spatial subtext* rather than drawing every spoken noun 1:1.
- **[NEW] The 3-Second Whisper Test**: If you read the hook aloud to someone in a whisper with zero context, do they lean in or look away? Must lean in.
- **Archetype-Calibrated Speaking Rates**: High-velocity Shorts `3.5–4.1 wps` (median `3.7 wps`); Deadpan stick/comedy `2.9–3.6 wps` (with `0.35–0.80 s` comedic pauses); Systems essays `2.4–2.8 wps`; Calm investigative/tactical docs `2.2–2.6 wps` (`135–160 wpm`).

### Anti-Slop Word-Level Rules
- Strip: "delve", "landscape", "game-changer", "fascinating", "incredible", "journey", "unpack", "it's worth noting", "at the end of the day", "in conclusion".
- Replace every abstract adjective with a **concrete physical object or measured number**.
- Every sentence that uses "very", "really", or "so" → rewrite without them.
- No sentence ending in a rhetorical question unless it immediately answers itself in the next sentence.

### Factual Ledger, Packaging & Growth
- Tag every factual claim `verified`, `inferred`, or `conceptual`.
- **Title + Thumbnail Pairing**: Never repeat identical words on both. Title = curiosity/number gap; Thumbnail = visual anomaly + `2–4 words`.
- **[NEW] The Thumbnail Smell Test**: Cover the title. Can a stranger identify the video's core tension from the thumbnail alone in 0.5s? If no, redo.
- **Outlier Scouting**: Rank niche winners by `views / channel_subscribers`. Apply the **30% Adaptation Rule**.
- **YouTube Chapters**: First chapter MUST be `00:00`, `>= 3` chapters, each `>= 10 s`, monotonically increasing.
- **[NEW] Title Formula Upgrade**:
  - Best performing: `"[Specific Person/Role] [did/found/discovered] [specific thing] [specific outcome]"` (e.g. "An engineer carved gaps in railroad tracks every 39 feet. This is why.")
  - Add a number whenever possible: numbers increase CTR by `~15–25%` (measured).
  - Use `"This is why"` / `"Here's why"` / `"Here's what happens"` as curiosity closers.

---

## 5. 2D Stickman, Cartoon, Cel & Puppet Engines

### Proportions & Visual Systems
- **Bean-Head / Toon Card**: Author on `600x1000` canvas (soles at `y = 975`). Round/bean head (`w:h ~ 1.18`, head `32–40%` of body), off-white fill (`#fdf9f6`), thick warm dark ink outline (`#241726`), dot eyes, expressive curved eyebrows.
- **2x Supersampling**: Draw 2D raster frames at `2x` resolution and downscale with Lanczos.
- **Night-Illustration Depth-by-Luminance**: Main subject brightest (`RGB 240,240,240`) + soft white halo; far-side limbs `70%` brightness; midground solid fills (`RGB 225 -> 150`); background dark greys (`RGB 70–150`). **Fixed Grain**: One static noise tile (amplitude `2–3` levels) reused across all frames.
- **Cel & Stickman Rim Light**: Lock `4–5` flat colors, diagonal two-tone cel shadows, one saturated signature prop (`2–4%` frame area). Dark scenes: `4–5 px` colored rim light so pure-black figures pop.
- **39+ Code-Drawn Looks**: Whiteboard marker, chalkboard, blueprint, sepia ink-wash, pen-and-watercolor, risograph, woodcut, newspaper collage, papercut diorama, vintage cel, 1930s rubber-hose, pixel art, glassmorphism, Swiss grid, and more.

### Rigging, Living Motion & Lip-Sync
- **Quantized Redraw Key (`q()`)**: Cache character textures keyed by quantized pose/expression values.
- **Poses**: `idle`, `walk`, `run`, `hang`, `point`, `up`, `wave`, `hip`, `belly`, `temple`, `lift`, `reach`, `cheek`, `shield`, `cross`, `thumb`.
- **Expressions (16)**: `neutral`, `happy`, `worried`, `shocked`, `angry`, `determined`, `squint`, `stubborn`, `snore`, `scared`, `exhausted`, `relieved`, `smirk`, `sad`, `panic`, `deadpan`.
- **Anti-Freeze Rules**: Breathing `idle(f, seed)`, scheduled blinks every `2.5–4.5 s`, foot-plant walk cycles with `3–7%` vertical bob.
- **6–8 Shape Lip-Sync**: Map phonemes (`closed`, `mbp`, `ee`, `ah`, `oh`, `oo`, `fv`, `th`) when characters speak.
- **2D Parallax**: Sky `0.1x`, distant skyline `0.3x`, midground `0.6x`, stage `1.0x`, foreground `1.3x`.

---

## 6. 3D Engines: Three.js / R3F Toon, Blender `bpy`, Claymation & Voxels

### Three.js / R3F (2D-in-3D & Full 3D Toon)
- **9:16 Narrow Frame Math**: `hfov = 2 * atan(tan(vfov / 2) * 0.5625)`. At `d = 4 m, vfov = 40 deg`, stage characters in Z-depth, not side-by-side.
- **Multi-Pass Toon Pipeline**: Color pass (MSAA `samples: 4`, linear HalfFloat RT) -> Normal+Depth pass -> Ink + Grade + Bloom -> 48-tap per-sample CoC DOF.
- **Ink Contract**: Draw outlines on near side of depth jumps + normal-dot creases (`~2.5 px` at `1080p`), fade `140–520 m`.
- **2D Billboard Cards in 3D**: Yaw-only rotation, soft contact shadow blob.
- **Shader & Headless Rules**: `#include <fog_vertex>` / `<fog_fragment>` on own lines; dispose geometries/materials/RTs cleanly; headless Chromium with `--use-angle=swiftshader`.

### Headless Blender (`bpy`) 4.x / 5.x & Specialized 3D
- **CLI**: `blender --background --factory-startup [scene.blend] --python script.py -- --arg val`
- **4.x / 5.x API Safety**: Never use `bpy.context.copy()` (removed in 4.0). Never call `bpy.ops` inside creation loops; build meshes via `bmesh`. Principled BSDF removed `Subsurface Color` in 4.x.
- **Stop-Motion Claymation (`12 fps` on twos)**: Key every frame with `CONSTANT` interpolation, add deterministic seeded clay boil, constant-volume squash `12–18%` / stretch `8–15%`.
- **Voxels & Low-Poly Budgets**: Small prop `200–1,200`, weapon `600–2,000`, character `3,000–15,000`.

---

## 7. Explainers, Maps, Vox, Blueprint, Whiteboard, Manim & Motion Graphics

### HyperFrames vs Remotion
- **HyperFrames**: Apache-2.0, zero licensing; best for launch films, kinetic type, CSS-3D. Register paused timelines on `window.__timelines` / `window.seek(t)`.
- **Remotion**: Best for React component libraries, R3F 3D, caption packs. Drive from `useCurrentFrame()` + `fps`.

### Motion Craft Laws
1. **Anti-Slideshow**: Never fade scenes with identical ease ramps. Use continuous spatial camera or motivated cuts.
2. **Stagger & Hold**: Lead enters `t = 0`, subhead `+60–120 ms`, cards `+40–80 ms`; leave `>= 0.8–3.0 s` reading hold.
3. **Spring Dials**: Crisp UI (`damping: 22–28, stiffness: 220–300`), playful (`damping: 12–15, stiffness: 180`), heavy (`damping: 30, stiffness: 120, mass: 1.5`).
4. **Anti-Overlap**: Centralize tokens in `tokens.json`/`theme.ts`; audit DOM bounding boxes for zero overlap.

### Format Playbooks
- **Vox Paper-Collage**: Warm newsprint (`#F3ECD9`), torn-edge cutouts, one bold accent (`#E5352A`/`#F0C860`), `10 fps` stepped motion.
- **Kurzgesagt (`60 fps`)**: Flat geometric shapes, inner rim gradients, deep cosmic backdrops; avoid two equal circles side-by-side.
- **Animated Maps (`mapcast`)**: 3D globe dive -> satellite basemap -> traced borders -> choropleth -> moving vectors -> `<= 3` labels.
- **Blueprint / Patent**: Dark grid (`#0B2A4A`), white/cyan drafting lines, numbered badges with leader lines.
- **Whiteboard**: Finished isolated illustrations revealed via animated serpentine mask path with transparent hand photo.
- **ManimCE STEM**: `Text` + Unicode math (`∑, ∫, →, ≈, Δ`); 6-act pedagogical arc; `0.4–0.8 s` fast transforms, `1.5–2.5 s` holds.
- **Talking-Head Graphics**: Alternate 3 modes — full-screen speaker -> circular PiP avatar -> matte cutout with kinetic words behind head.

---

## 8. Director Craft, Camera Grammar, Beat Grids & `shots.json`

### 12 Principles (Code-Adapted)
Constant-volume squash (`12–18%`) & stretch (`8–15%`) | `2–4 f` anticipation | Silhouette legible at `320x180` | Snap (`4–10 f` overshoot) then hold (`10–30 f`) | `2–5 f` follow-through lag | Never linear-ease physical motion | Catmull-Rom arcs | Ambient secondary motion | Pacing contrast | `3–5 deg` drama rolls & `7 f` impact shakes | 2-frame footstep dip + dust | Saturated signature prop.

### Shot Ladder & Camera Distribution
Never repeat same framing `> 2` consecutive shots. Cycle: **Hook MCU** -> **Wide Establishing** (after 3–4 tight shots) -> **Two-Shot** -> **Insert CU** (`0–3 f` before keyword) -> **Reaction CU** -> **Environment Pull-Out**.
- Held micro-creep (`66%`, `<3%` zoom, `~1.45 s`), Pull-out (`12%`, `-12%`, `easeOutQuad`, `1.17 s`), Push-in (`10%`, `+11.8%`, `1.12 s`), Shake (`6%`, `0.98 s`), Pan/Tilt (`6%`, `1.47 s`).

### Shared Beat Grid & Word-Anchored `shots.json`
Lock ONE timeline read by both visuals and audio. Reference cues symbolically (`"c05:keyword+0.4"`).

```json
{
  "id": "S03_impact",
  "start": 8.4,
  "end": 11.2,
  "line": "The rival's hull cracked right at the corner.",
  "shot_size": "insert_cu",
  "camera": { "type": "push_in", "from": 1.0, "to": 1.14, "ease": "easeOutCubic" },
  "light": "golden",
  "actors": [{ "id": "rival", "pose": "shocked", "facing": "camera_left" }],
  "sfx": [{ "at": 0.94, "name": "impact", "gain": -6 }],
  "amb": { "name": "wind", "gain": -22 }
}
```

---

## 9. Audio, Voice Timing, Procedural SFX, Mastering, FFmpeg & Captions

- **Voice Protection**: Keep clean speech dry/unfiltered (linear gain + limiter only). Split TTS into `<= 12–15 word` breath phrases.
- **Word Alignment**: `scripts/align_script.py voice.wav script.txt` -> `words.json` + `captions.srt`.
- **SFX Sync**: SFX transient `0–3 frames` before visual contact; never stack `> 2` SFX at same instant.
- **Mastering**: `scripts/audio_studio.py mix --mode short|explainer` -> `-14 LUFS` / `-1.0 dBTP`.
- **FFmpeg Recipes**: Silence cut, beat-synced B-roll, conformance (`yuv420p`, `BT.709`, `setsar=1`).
- **Caption Presets**:
  1. *1–3 Word Kinetic Pop*: `Anton`/`Montserrat ExtraBold`, `84–108 px`, white + `6–8 px` dark outline, keyword `#FFD23F`, `y = 1320–1420 px`.
  2. *Spatial Editorial*: `2–5 words`, mixed-case support, heavy hero word in negative space.
  3. *Clean Strip*: Single-line `RGB 225,225,225`, `30 px`, `3–8 words`, broken at clause boundaries.
  4. *Chroma Export*: Pure `#00FF00` background for external NLE compositing.
- **[NEW] Viral Caption Rules**:
  - Never let captions block the main subject's face.
  - Every caption line must be visually distinct from the previous (alternating size/color/weight is fine).
  - For Shorts: caption every word, never leave dead silent frames without text movement.

---

## 10. Anti-Flicker, Determinism, Eight-Gate System & Fresh-Eyes Critic Loop

### 7 Flicker Root Causes & Fixes
1. Unseeded `Math.random()` / `Date.now()` -> `mulberry32(seed)` or Hoskins hash keyed by `f`.
2. CSS transitions / `requestAnimationFrame` -> bind to `t = f / fps`.
3. Stateful frame accumulation (`pos += vel`) -> closed-form analytic `f(t)`.
4. Subpixel shimmer -> quantize card redraws (`q()`), clamp minimum ink threshold.
5. Per-frame random noise -> one static tile at startup, shifted deterministically.
6. Z-fighting -> offset coplanar decals `>= 0.005–0.02 m`.
7. Camera-flip backward walk -> character facing dot-product against live camera view vector.

### Measured Parity Targets
- **Shorts**: `0%` frozen spans `>= 0.4 s`; visual event/cut every `2.0–3.5 s` (hard max `4 s` static); narrative interrupt every `6–9 s` (TikTok `4–6 s`); hook/voice starts `frame 1–4` (`<= 0.30 s`); `-14.0 LUFS`.
- **Long-form**: no static `> 9 s`; re-hook every `60–90 s`; narrative interrupt every `15–25 s`.

### Eight-Gate System (G1-G8) — every gate is binary PASS/FAIL
| Gate | Owner | Tool / evidence | PASS threshold |
|---|---|---|---|
| **G1 Viral Idea** | 01 | `viral_score.json` (§16.1) | total `>= 12/20`, no signal = 0 |
| **G2 Script & Hook** | 01 + 08 | `align_script.py` → `ALIGN: PASS`; `script_qa.md` | `3.5–4.1 wps` Shorts (`2.5–2.8` explainer, `2.3–2.8` long); first word `<= 0.30 s`; `>= 6` words in first 3 s; Stranger-Test VERDICT `APPROVE` |
| **G3 Code / Spec** | 02 + 03-07 | code grep, `shots.json` | 0 non-deterministic APIs; md5-identical re-render of 3 frames; `shots.json` end = VO `±0.5 s`; no shot/static `> 4 s` vertical (`> 9 s` long-form) |
| **G4 Stills** | 03-07 → 10 | `sheet.py` → `SHEET: PASS`, `work/stills_sheet.jpg` | 1 still per shot; hero `>= 15%` of frame; 0 clipped/mirrored text; 0 elements in UI zones (§17) |
| **G5 Audio Master** | 08 | `audio_studio.py mix` → `AUDIO: PASS` | `-14.0 LUFS ±0.5`, `<= -1.0 dBTP`, 48 kHz; music `-6/-8 dB` (short) or `-10/-14 dB` (explainer) under VO; SFX on `>= 90%` of cuts |
| **G6 Final Media QA** | 10 | `qa_check.py --platform <p>` → `QA GATE: PASS` | exact WxH/fps, H.264 yuv420p, CFR, AAC 48 kHz, A/V Δ `<= 0.2 s`, 0 black `>= 0.2 s`, 0 freeze `>= 0.4 s`, `-14 LUFS ±1.0`, `craft_score_10 >= 6.5` |
| **G7 Viral Gate** | 09 pre-check, 10 final | `viral_check.py --platform <p> --words work/words.json` → `VIRAL GATE: PASS` | `retention_score >= 75`, 0 HARD fails, caption coverage `>= 85%` |
| **G8 Critic + Post Viral + Authenticity** | 10 | `critic.md` | all 8 axes `>= 8/10` (table below); Authenticity Gate `>= 7/10` (`AUTHENTICITY.md`); post-render Viral Score `>= 15/20` and `>=` G1 score; sound-off `>= 4 of 5` (§16.6) |

Failure protocol: the owning agent gets **3 attempts per gate** (one fix per attempt, logged in `gate_log.md`), then escalates — concept/script problems → 01, everything else → 10 for routing. Never skip, reorder or relax a gate. Full protocol: `AGENTS.md`.

### 8-Axis Critic Scoring
| Axis | What it checks | Min score |
|---|---|---|
| Hook (0–2 s) | Thumb-stopper, visual anomaly, no opener cliché | 8/10 |
| Mobile Readability (320x180) | All text legible at phone size | 8/10 |
| Motion Craft | No slideshow, continuous motion, spring physics | 8/10 |
| Visual Variety | Cut rate, shot size alternation, shot variety | 8/10 |
| Composition / Safe Zones | No clipping, faces clear, captions in zone | 8/10 |
| Text / Fact Accuracy | No mirrored text, fact ledger aligned | 8/10 |
| Audio-Visual Sync | SFX before impact, music bed level, LUFS | 8/10 |
| Authenticity / Anti-Generic | Locked Persona (`AUTHENTICITY.md`), counterpoint, beat pauses (`>= 7/10` gate) | 8/10 |

---

## 11. AI-Hybrid Dioramas & Prompt Engineering

### Model Routing & Continuity Iron Laws
- **Google Flow**: Batch `20` numbered prompts per turn; generate stills first; animate only hook scenes.
- **Veo 3.1**: Native ambient physics (`4–8 s` clips); ambient sound only when layering external VO.
- **Seedance 2.0 / 2.5**: Up to `9` image refs + `3` video refs + `3` audio refs; timeline-stamped segments.
- **4 Continuity Laws**:
  1. Paste verbatim `40–60 word` character identity paragraph into every shot.
  2. One clean single-pose full-body still as hero reference (never a multi-pose grid).
  3. Lock location layout, palette, and prop/damage state across consecutive clips.
  4. Never rely on `"exactly 10 seconds"` text — match native clip durations and conform in FFmpeg.

### Prompt Templates & Surgical Repair
- **Still Keyframe**: `[Reference anchor] -> [Style sheet] -> [Character block + position/pose] -> [Framing] -> [Opening frame BEFORE action] -> [Negative tail]`.
- **I2V Subtle Loop**: `"Animate this exact image for [N]s. Static locked tripod. Very subtle slow motion (~20%). Only [ONE prop] moves. Everything else frozen."`
- **I2V Failure Fixes**: Face drifts → `"Face stays frozen identical to start frame; only eyes blink."` | Camera wanders → `"Tripod shot, zero zoom/pan/shake."`.

---

## 12. Bundled Self-Contained Scripts (`scripts/`)

Every script validates its inputs, explains every flag in `--help`, exits non-zero on failure and ends with a `<NAME>: PASS|FAIL` line. Never continue the pipeline after a FAIL line.

```bash
# Scaffold a runnable deterministic project (writes shots.json retention skeleton, README with all gate commands)
python scripts/scaffold_project.py projects/my-film --title "My Short" --platform shorts --fps 30 --duration 30 --engine 3d-studio --style dusk

# Measure a reference video for numeric style-cloning (cuts/min, mean shot, silence ratio, clone_targets)
python scripts/style_measure.py input/reference.mp4 --out-dir work/ref                      # STYLE MEASURE: PASS

# G2 — align narration to audio (no local Whisper) + pacing check + authenticity gate
python scripts/align_script.py input/vo.wav input/script.txt --out-dir work --format short   # ALIGN: PASS
python -X utf8 scripts/authenticity_gate.py --script input/script.txt --bible bible.md --words work/words.json --archetype auto  # AUTHENTICITY GATE: PASS

# Procedural SFX + G5 master (-14 LUFS ±0.5, <= -1 dBTP) muxed onto the muted render
python scripts/audio_studio.py sfx impact --dur 0.6 --out work/sfx/impact.wav
python scripts/audio_studio.py mix --voice input/vo.wav --music input/bed.mp3 --mode short \
  --out-wav work/master.wav --video-in work/video_muted.mp4 --video-out work/final_nocap.mp4  # AUDIO: PASS

# Burn safe-zone captions (baseline y=1380 on 9:16, <= 18 chars/cue)
python scripts/captions_burn.py work/words.json --preset bold-pop --video-in work/final_nocap.mp4 --video-out out/final.mp4  # CAPTIONS: PASS

# G2.5 / G3 — pre-render literal-staging & richness gate (cuts, props, casts, numbers, determinism)
python -X utf8 scripts/scene_fidelity_gate.py --shots shots.json --script input/script.txt --src-dir src/  # SCENE FIDELITY: PASS

# G4 — contact sheet of per-shot stills
python scripts/sheet.py work/preview_stills --out work/stills_sheet.jpg --cols 4 --width 360  # SHEET: PASS

# G6 — final media & loudness QA (use --json > out/qa_report.json for the report)
python scripts/qa_check.py out/final.mp4 --platform shorts --expected-fps 30 --sheet out/qa_sheet.png   # QA GATE: PASS

# G7 — viral retention gate (hook motion <= 0.5 s, static <= 4 s, dead air, duration window, loop seam, caption coverage)
python scripts/viral_check.py out/final.mp4 --platform shorts --words work/words.json --out out/viral_report.json --verbose  # VIRAL GATE: PASS

# Search the skill (live index; --build-manifest regenerates MANIFEST.json)
python scripts/query_skill.py "quality gate" --snippet
```

| Platform | `qa_check.py` / `viral_check.py` flag | `align_script.py` | `audio_studio.py` |
|---|---|---|---|
| YouTube Shorts | `--platform shorts` | `--format short` | `--mode short` |
| TikTok | `--platform tiktok` | `--format short` | `--mode short` |
| Instagram Reels | `--platform reels` | `--format short` | `--mode short` |
| YouTube long-form | `--platform youtube` (+ `--format long` for viral_check) | `--format long` | `--mode explainer` |
| Explainer Short | `--platform shorts` | `--format explainer` | `--mode explainer` |

### 12B. Turnkey Engine Commands (`engines/`)
```bash
# 1) claude-animator (JSON spec or 2-source Wikipedia auto-research -> Blender toon MP4)
python -X utf8 engines/claude-animator/scripts/studio.py doctor
python -X utf8 engines/claude-animator/scripts/studio.py schema
python -X utf8 engines/claude-animator/scripts/studio.py brief-form > form.txt
python -X utf8 engines/claude-animator/scripts/studio.py auto "Emu War Australia"
python -X utf8 engines/claude-animator/scripts/studio.py auto --brief my-brief.json

# 2) claude-animator kit catalog & noter2 shipper
python -X utf8 engines/claude-animator/scripts/animator-ultimate.py catalog
python -X utf8 engines/claude-animator/scripts/animator-ultimate.py search "<keywords>"

# 3) ultra-hybrid-shorts (Three.js + Remotion 2D-in-3D Shorts, see engines/ultra-hybrid-shorts/README_CZ.md)
# Run render.bat (Windows) / render.command (Mac) inside engines/ultra-hybrid-shorts/code/

# 4) anim-hybrid (Blender Grease Pencil 2D-in-3D hero + cross-engine picker + Noterino ship)
python -X utf8 engines/anim-hybrid/scripts/hybrid.py doctor
python -X utf8 engines/anim-hybrid/scripts/hybrid.py pick "<brief>"
python -X utf8 engines/anim-hybrid/scripts/hybrid.py render spec.json --out out_dir
```

---

## 13. Specialist Agent Role Protocols

These are the condensed role duties; the binding contracts (INPUTS / OUTPUTS / QUALITY GATES / NEVER DO / HANDOFF / ON FAILURE) live in `agents/01-10` and the orchestration + failure protocol in `AGENTS.md`. Execute sequentially (or in parallel across isolated artifacts):

1. **Researcher & Fact-Ledger Agent**: Rank references by `views/subscribers`. Tag every claim `verified` / `inferred` / `conceptual`. Apply `>= 30%` structural originality.
2. **Scriptwriter & Hook-Doctor Agent**: Never write past line 1 until opening passes Stranger Test + 1am Scroller Gate. Hit exact speaking-rate budgets. Strip AI-slop filler.
3. **Art Director & Character Continuity Agent**: Write ONE immutable `40–60 word` character identity paragraph per actor. Render `5-style comparison grid` before committing. Maintain explicit outgoing -> incoming continuity ledger.
4. **Cinematographer & Motion Director Agent**: Lock `beatgrid.json` BEFORE animation. Enforce shot-size alternation. Apply anti-slideshow law.
5. **Sound Designer & Mastering Engineer Agent**: Clean speech dry (HPF + de-ess + gentle 3:1 only, no reverb). SFX `0–3 frames` before visual impact. Mix to `-14.0 LUFS` / `-1.0 dBTP`.
6. **Lazy-Viewer & Fresh-Eyes Critic Agent**: Inspect `sheet.jpg` + `qa_sheet.jpg` without author bias. Score 7 axes. Report top 3 worst defects as `<timestamp> — <measurable defect px/dB/frames> -> <exact fix>`. Re-render until all axes `>= 8/10` and G6 + G7 print PASS (G8).
7. **Packaging & Growth Agent**: Pair Title + Thumbnail without duplicating exact copy. Validate YouTube chapters. Audit retention drops vs transcript.

---

## 14. Copy-Ready Master Prompt Library

### A. Rick's Clips / Underdog 2D-in-3D Shot Prompt
```text
Flat 2D cartoon characters with simple round heads, dot eyes, thick clean black outlines and flat colours,
animated on a detailed stylised 3D-rendered background with soft daylight, warm saturated colours, shallow DOF.
Vertical 9:16. Smooth, expressive cartoon acting. No captions, subtitles, logos, watermarks.
[VERBATIM_CHARACTER_SENTENCE(S)]
Setting & Camera: [Location, exact camera angle and shot size].
Action (literal, visible only, 4-6s): [Exact movement with specific direction + prop interaction].
Sound: ambient sound effects only. No dialogue, narration, music.
```

### B. Historical Stickman Character Sheet + 10s Beat Animation
```text
CHARACTER REFERENCE SHEET: 2D flat-animation reference on plain warm off-white (#F7F4EC), uniform black ink outlines,
slim stick limbs, round head, dot eyes, expressive eyebrows, period-accurate costume [COSTUME+HEX_PALETTE], holding [PROP].
Row 1 = full-body front/three-quarter/side/back. Row 2 = 6 expressions. Row 3 = headwear CU + prop CU.
No background, no other characters, no 3D, no extra limbs, no labels.
```

### C. I2V Subtle Loop (saves credits, prevents morphing)
```text
"Animate this exact image for [N]s. Static locked tripod camera, no zoom, no pan. Very subtle slow motion (~20%):
eyes blink, gentle breathing, mouth stays exactly as drawn. Only [ONE prop] moves in a smooth loop.
Everything else frozen. Same face, outfit, colors, background. No morphing, no new objects, no text."
```

### D. Rules Horror Night-Illustration & Thumbnail
- Background `RGB(10,10,10)` + static film grain + vignette; Hero `RGB(240,240,240)` + 25% white glow + `"YOU"` tag `RGB(255,204,51)`; threat dark silhouette `RGB(25,25,25)` with glowing eyes.
- **Thumbnail**: Flat red ground `RGB(255,38,56)` | Left 55%: command word white `150–170 px` cap height + dark-red 3D shadow | Right 45%: threat character with 6–8 px black outline, red-glow irises | White curved arrow pointing text → face.

### E. Finance Cartoon (`Office Climber` + 8s Loop)
- 2D flat vector, oversized round-rectangle head, stocky body, friendly confident half-smile, navy t-shirt, gray jeans, white sneakers. 8s subtle loop: eyes blink, one prop moves in smooth loop, everything else frozen.

### F. Google Flow Batch-of-20 Diorama
```text
STYLE: Flat 2D vector, clean ligne claire graphic-novel style, uniform black ink, flat cel-shaded colors,
moody gradient lighting, glowing lamps/screens/windows, subtle vignette. No people unless named.
Generate 20 numbered scenes: 1. [scene] ... 20. [scene]
```

### G. Seedance Multimodal Timeline
```text
[9:16|16:9], [VISUAL_STYLE], @Image1 as character ref, @Image2 as environment.
Shot 1 [0-3s]: [camera + move], [character action], <SFX>, (Music).
Shot 2 [3-6s]: [cut + insert CU], [prop state change].
Shot 3 [6-10s]: [pull-out reveal], [outcome pose], <SFX impact>.
Constraints: preserve @Image1 facial structure, outfit, proportions; no morphing, no extra fingers.
```

### H. Veo 3.1 Ambient-Only Physics
```text
[Shot size & lens], [subject + verbatim appearance], [single clear physical action with realistic weight],
[motivated lighting + palette]. Smooth cinematic camera. Sound: ambient environment and foley only. No dialogue, narration, music, captions, watermarks.
```

### I. Reference Style-Clone Measurement Prompt
```text
Inspect sampled reference frames (1 fps contact sheet). Output numeric style spec ONLY (no adjectives):
1. Palette hexes + outline stroke width (px at 1080w). 2. Cuts per 10s, mean shot duration, static/push/pull/shake shares.
3. Font class, cap height (px), baseline Y (%), max words per cue, outline px.
4. Speaking rate (wps), integrated LUFS, LRA, bed level below speech (dB).
Reconstruct our story using ONLY these numbers — never copy reference characters or designs.
```

---

## 15. Copy-Ready Engine & FFmpeg Technical Recipes

### A. Deterministic PRNG & Quantized Card Key (JS/TS)
```js
export function mulberry32(seed) {
  let a = seed >>> 0;
  return () => {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
export const q = (v, step = 0.02) => Math.round(v / step) * step;
```

### B. Three.js `9:16` Framing Math
```js
const hfov = 2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(vfovDeg) / 2) * 0.5625);
const halfWidthAtD = d * Math.tan(hfov / 2); // e.g. ±0.8m at d=4m, vfov=40deg
```

### C. LUFS-Compliant FFmpeg Mux
```bash
# Step 1: render muted video
remotion render --muted --output work/muted.mp4

# Step 2: mix stems to WAV (normalize to -14 LUFS in audio_studio.py first)
python scripts/audio_studio.py mix --voice voice.wav --music bed.mp3 --mode short --out-wav work/mix.wav

# Step 3: clean single-pass mux
ffmpeg -i work/muted.mp4 -i work/mix.wav \
  -c:v copy -c:a aac -b:a 192k -ar 48000 \
  -movflags +faststart out/final.mp4
```

### D. FFmpeg Conformance Recipe
```bash
ffmpeg -i in.mp4 \
  -vf "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:-1:-1,fps=30,setsar=1,format=yuv420p" \
  -colorspace bt709 -color_trc bt709 -color_primaries bt709 \
  -c:v libx264 -crf 18 -preset slow -c:a aac -b:a 192k -ar 48000 \
  -movflags +faststart out/conform.mp4
```

### E. Silence-Cut Talking-Head (FFmpeg)
```bash
# Detect silence
ffmpeg -i input.mp4 -af "silencedetect=noise=-40dB:d=0.3" -f null - 2>&1 | grep silence

# Apply cut with 50ms pad on each side
# (parse silence_start/end from above output, then use ffmpeg concat demuxer)
```

---

## 16. Viral Mechanics & Retention Engineering ← NEW

> **Full deep-dive in `~/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/youtube-growth/modules/viral.md`.** This section is the actionable summary.

### 16.1 Five-Signal Viral Score (Run before scripting — gate: >= 12/20 to proceed)

Score each signal 0–4:

| Signal | 0 (Skip) | 2 (OK) | 4 (Viral) |
|---|---|---|---|
| **Paradox / Pattern Break** | No surprise | One mild unexpected element | Opening frame violates viewer's mental model in <1s |
| **Emotional Intensity** | Neutral / informational | Mild interest or curiosity | Triggers genuine surprise, laugh, fear, or awe |
| **Identity / "That's me" Mirror** | Generic audience | Broad demographic | Hyper-specific audience who will share to prove their identity |
| **Shareable Punchline** | No clear peak | One decent beat | One undeniable moment someone would text to a friend |
| **Re-watch Loop** | Linear, nothing to re-find | Mild curiosity to rewatch | A detail planted in frame 1 that only makes sense at the end |

**Score interpretation**:
- `0–7`: Rework the concept before scripting
- `8–11`: Acceptable, needs strengthening in 2+ weak signals
- `12–15`: Greenlit, standard production
- `16–20`: Priority production, allocate best assets

### 16.2 Retention Curve Architecture

Every video must pass the **Checkpoint System** — if any checkpoint fails, viewers leave:

| Checkpoint | Time | What must happen | Failure = |
|---|---|---|---|
| **C0 Thumb-Stop** | `0.0–0.5 s` | First frame is a visual anomaly or mid-action | -50% completion |
| **C1 Hook Commit** | `1.5–3.0 s` | Viewer has implicit question they need answered | -30% completion |
| **C2 First Payoff** | `8–12 s` | First "reward" (surprising fact, funny beat, visual reveal) | -25% completion |
| **C3 Mid-Point Re-hook** | `50% of duration` | New unexpected element or escalation | -20% completion |
| **C4 Pre-End Tease** | `80–90% of duration` | "And there's one more thing..." / visual cue that best is coming | -15% completion |
| **C5 Payoff / Button** | Final `5–8 s` | Satisfying resolution that delivers on C1's promise | -10% rewatch |

**Completion rate targets by format**:
- YouTube Shorts (< 60s): `>= 85%` completion
- TikTok (< 30s): `>= 90%` completion
- YouTube Long-Form (3–10 min): `>= 55%` average view duration

### 16.3 Pattern Interrupt Frequency

Two separate rules — do not confuse them:
- **Visual change (hard, measured)**: something on screen must change at least every `4 s` on vertical (`9 s` long-form); the first change by `0.5 s`. `viral_check.py` fails `pattern_interrupts` / `hook_first_motion` otherwise.
- **Narrative interrupt (planned in script/shots)**: one of the types below every `6–9 s` on Shorts, `4–6 s` on TikTok, `5–7 s` on Reels, `15–25 s` on long-form; each carries an SFX hit:

| Interrupt Type | Method | Cost |
|---|---|---|
| **Cut interrupt** | Hard cut to new shot/location | Low |
| **Audio interrupt** | Unexpected SFX or music shift | Low |
| **Caption interrupt** | Oversized word appears on screen | Low |
| **Visual interrupt** | Zoom punch / crash zoom | Medium |
| **Information interrupt** | Surprising fact or number revealed | Medium |
| **Stakes interrupt** | Raise or change the question being answered | High |

### 16.4 Share Trigger Moments

Build ONE of these deliberately into every video. Mark in `shots.json` as `"share_trigger": true`:

1. **The Punchline Moment**: A single sentence or image that is so condensed and true it feels like a quote. Viewers screengrab or share to say "this is so real."
2. **The Identity Mirror**: A moment so specific to the viewer's niche/job/experience that they tag a friend with "this is literally us."
3. **The Shocking Reversal**: The reveal is so counterintuitive it creates cognitive dissonance. Viewers share to test if others see what they see.
4. **The Skill Demo**: A technique or insight so immediately useful that the viewer bookmarks to use it. Works best in tutorials and finance.
5. **The Absurdist Peak**: A visual or line so unexpected and specific it creates a "wait WHAT" moment. Works in comedy.

### 16.5 Re-Watch Loop Engineering

For Shorts and < 60s videos, engineer a closed loop:

1. **Plant a visual detail in frame 1** that is only understandable after the reveal (e.g., the hero is holding the solution prop in the hook but it's out of focus / small).
2. **Ending frame echoes opening frame** with new meaning — same composition, same props, different understanding.
3. **Add a diegetic sound or word at the end** that is an echo of the opening (viewer realizes "oh that's what that was").
4. **For Shorts: DO NOT use a formal outro/CTA** — let the video loop silently. The loop itself is the engagement signal.

### 16.6 Sound-Off Watchability (Critical for all platforms)

Test: watch your video muted. **PASS = at least 4 of these 5 checks are true** (G8):

- [ ] Opening frame communicates the topic/tension without audio
- [ ] All captions are readable at 1/4 screen size  
- [ ] The "reveal" moment is visualized (not just said)
- [ ] The emotional arc is visible (character faces, action, props)
- [ ] The punchline/button has a visual payoff, not just a voiceover line

**If fewer than 4/5 pass**: add on-screen text/visual payoff to every failing beat (09 for overlays, 02 for re-staging) and re-test.

### 16.7 Comment Bait Engineering

Engineer one of these at the end of every video to trigger comments (which signal the algorithm):

1. **The Binary Question** (fastest): `"Would you have done the same thing?"` / `"Team A or Team B?"`
2. **The Blank-Fill** (high engagement): `"The engineer did this because _____"` (intentionally left incomplete in audio — viewers complete it in comments)
3. **The Disagreement Bait** (controversial): End with a defensible but contentious conclusion. Leave the door open for the opposing view.
4. **The Hidden Detail** (community): `"One person knows why this actually worked. Reply if you got it."` — plant a verifiable real detail.
5. **The Continuation Hook** (series): `"Part 2 only drops if this hits [X] views. We'll see."` ← use sparingly.

### 16.8 Thumbnail A/B System

Always create 2 thumbnail variants. Launch with Variant A. After 24h, if CTR < 4%, switch to Variant B.

**Variant A** (Character-led): Big face with strong emotion (fear/shock/joy) + 2–4 word label + high-contrast background.
**Variant B** (Scene-led): The most visually interesting frame from the video + minimal text overlay.

**Mandatory thumbnail rules**:
- Face (if present): >= 40% of frame height, eyes at upper third, looking toward text
- Max 2 colors in background (not counting face/character)
- Text: max 4 words, all legible at 320x180px (phone notification size)
- Never recreate the thumbnail in post — build it into the stills pass as a dedicated shot with clean separation

---

## 17. Platform-Specific Optimization ← NEW

### 17.1 YouTube Shorts

| Spec | Value |
|---|---|
| Aspect Ratio | 9:16 (`1080x1920`) |
| FPS | 30 (60 for action/gameplay) |
| Duration | Up to 3 min allowed; best ≤ 58 s. Sweet spots `13–20 s` / `25–35 s` / `45–58 s`; avoid the `61–89 s` dead zone (`viral_check --platform shorts`) |
| Encode | H.264 High, yuv420p, BT.709, CRF 18 (≥ 8 Mbps @ 1080p30), AAC 48 kHz 192 kbps, `+faststart` |
| UI safe zone | Keep clear: top 220 px, bottom 420 px, right 150 px (x > 930); caption baseline `y = 1320–1420` |
| Gate flags | `qa_check.py --platform shorts`, `viral_check.py --platform shorts` |
| Optimal upload time | 6–9 PM local audience timezone |
| Caption style | Kinetic 1–3 word pop, `y = 1320–1420 px`, active word gold |
| Algorithm trigger | Completion rate > 80% → push; CTR > 7% → surface to new audiences |
| First 24h goal | 1,000 views minimum; 10% like rate |
| Title format | `[Specific person] [specific action] [specific number]. This is why.` |
| Hashtags | 3–5 max: 1 niche (#engineering), 1 broad (#science), 1 Shorts-specific (#shorts) |
| Loop engineering | End frame must work as the first frame; no black end card |

**Algorithm signals (ranked by weight)**:
1. Average view duration (`AVD`) — most important for Shorts
2. Rewatch loops (viewer watches again without swiping)
3. Like rate within first 10 views
4. Comment rate (even more weighted than likes on Shorts)
5. Share rate

### 17.2 TikTok

| Spec | Value |
|---|---|
| Aspect Ratio | 9:16 (`1080x1920`) or 1:1 for FYP variety |
| FPS | 30 |
| Duration | Sweet spots `7–15 s` / `21–34 s` (highest reach); 60–180 s for comment/discussion formats (soft max 60 s in `viral_check`, hard max 600 s) |
| Encode | 1080x1920, 30 fps, H.264, ≥ 6 Mbps, AAC 48 kHz |
| UI safe zone | Keep clear: right rail x > 900, bottom 320 px, top 160 px |
| Gate flags | `qa_check.py --platform tiktok`, `viral_check.py --platform tiktok` |
| Sound strategy | Use trending audio for first 24h visibility boost; original sound for long-tail |
| Caption style | Same as Shorts; TikTok auto-captions OK if correct |
| Algorithm trigger | Watch rate > 90% in first 2h → push to For You Page |
| Duet/Stitch bait | Leave a 2–3 s "reaction window" at the end if aiming for duet engagement |
| Hook rule | First 1 second must be the most visually intense frame in the video |
| Text overlays | Bold, inside x 60–900, never in the bottom 320 px or under the right rail |
| Trending hook | Use TikTok's trending formats (POV, day-in-my-life, surprising facts) but subvert expectations |

**Viral trigger formula for TikTok**: `(Completion Rate × 2) + (Share Rate × 5) + (Comment Rate × 3) = FYP Score`
- FYP Score > 15 → algorithm pushes to wider audience

### 17.3 Instagram Reels

| Spec | Value |
|---|---|
| Aspect Ratio | 9:16 (`1080x1920`) |
| Duration | Sweet spots `7–15 s` / `15–30 s`; soft max 90 s, hard max 180 s in `viral_check` |
| Encode | 1080x1920, 30 fps, H.264, ≥ 6 Mbps, AAC 48 kHz |
| UI safe zone | Keep clear: top 220 px, bottom 420 px, right 150 px |
| Gate flags | `qa_check.py --platform reels`, `viral_check.py --platform reels` |
| Cover frame | Frame 1 is the Reels cover — must be visually compelling, not mid-transition |
| Caption style | Same as Shorts; baseline `y = 1320–1400`, never in the bottom 420 px |
| Remix bait | Build a visual "template" moment that others can easily remix/duet |
| Share target | Instagram shares > saves for algorithmic push; saves = long-tail |

### 17.4 YouTube Long-Form (3–20 min)

| Spec | Value |
|---|---|
| Aspect Ratio | 16:9 (`1920x1080`) |
| FPS | 24 (cinematic), 30 (default), 60 (gaming/tutorials) |
| Chapters | First at `00:00`, >= 3, each >= 10s, monotonically increasing |
| Duration | Sweet spot 8–20 min (≥ 8 min enables mid-rolls); `viral_check --platform youtube --format long` |
| Encode | 1920x1080, H.264 High, 8–12 Mbps (1080p30), AAC 48 kHz 192 kbps, `+faststart` |
| Static limit | No unchanged picture > 9 s |
| Gate flags | `qa_check.py --platform youtube`, `viral_check.py --platform youtube --format long` |
| Re-hook frequency | Every 60–90 s (never go 2+ minutes without a payoff) |
| Pattern interrupt | Every 15–25 s (cut, zoom, graphic change, caption burst) |
| CTR target | >= 4% from suggested / >= 6% from search |
| AVD target | >= 50% average view duration |
| Cards | Place at retention drop points (pre-identified from similar video analytics) |

---

## 18. Always-Good-Results Pre-Flight System ← NEW

> **This is the mandatory gate that separates "probably good" from "always good."**
> Run every check in `PREFLIGHT.md` before any render. No exceptions.

### 18.1 Idea Pre-Flight (before scripting)

- [ ] **Viral Score >= 12/20** (§16.1): Score the idea. If < 12, strengthen or change.
- [ ] **Existing angle check**: Search the top 5 results for this topic. Does our angle differ in >= 30% of surface elements?
- [ ] **Platform fit**: Is the concept right for the target platform's dominant format? (Paradox = Shorts; Tutorial = Long-Form)
- [ ] **Fact ledger started**: Is at least one claim pre-verified before scripting begins?
- [ ] **Character uniqueness**: If using recurring characters, are they visually distinct from any existing popular character?

### 18.2 Script Pre-Flight (before any animation/rendering)

- [ ] **Hook passes Stranger Test**: Read hook aloud to someone with zero context. Do they lean in?
- [ ] **Hook passes 1am Scroller Gate**: Is the first visual a mid-action scene or visual anomaly (not a fade-in or static title)?
- [ ] **Speaking rate is on target**: Word count ÷ duration = `3.5–4.1 wps` (Shorts) or `2.5–2.8 wps` (explainer)?
- [ ] **Retention checkpoints are marked**: C0–C5 from §16.2 all have a corresponding script beat?
- [ ] **Share trigger is designed** (§16.4): One deliberate "text this to a friend" moment is planned?
- [ ] **Re-watch loop planned** (§16.5): End frame echoes opening frame?
- [ ] **Comment bait at the end** (§16.7): One mechanism to generate comments is in the script?
- [ ] **No AI slop**: Zero instances of "delve", "landscape", "game-changer", "fascinating", "journey"?
- [ ] **Numbers written as words**: "thirty-nine" not "39" (for clean TTS pronunciation)?

### 18.3 Visual Pre-Flight (before full render)

- [ ] **Style comparison grid done** (§13): 3–5 looks rendered on actual project shots before committing?
- [ ] **G4 stills passed** (§10): 1 still per shot reviewed; no clipped text, mirrored text, or hero < 15%?
- [ ] **Safe zones respected** (§2): All captions at `y = 1320–1420 px`; nothing essential outside margins?
- [ ] **Sound-off test passed** (§16.6): Muted watch passes ≥ 4 of 5 checks?
- [ ] **Anti-cheap-art check**: No untextured 3D primitives, no MS-Paint characters, no ungraded WebGL?
- [ ] **Frame 0 check**: First frame is NOT a blank, fade-in, or title card — it is the main subject in action?
- [ ] **Cut rate on target**: ≥ 1 visual event every 2–3.5 s for Shorts (hard max 4 s static; 9 s long-form)?

### 18.4 Audio Pre-Flight (before mux)

- [ ] **LUFS measured**: Integrated LUFS = `-14.0 ± 0.5 LU`?
- [ ] **True peak measured**: <= `-1.0 dBTP`?
- [ ] **Bed ratio correct**: Music bed ducked >= 6 dB below speech (Shorts) / >= 10 dB (explainers)?
- [ ] **SFX timing**: Each SFX transient `0–3 frames` before corresponding visual impact?
- [ ] **No destructive processing on speech**: Clean speech path = gain → HPF 80 Hz → de-ess → 3:1 comp → master (no reverb/gate/NR)?
- [ ] **G5**: `audio_studio.py mix` printed `AUDIO: PASS`?
- [ ] **48 kHz / AAC**: Output audio `48000 Hz`, `aac`, `192 kbps`?

### 18.5 Final Export Pre-Flight (before upload)

- [ ] **G6 passed** (`scripts/qa_check.py --platform <p>`): `QA GATE: PASS`, `craft_score_10 >= 6.5`?
- [ ] **G7 passed** (`scripts/viral_check.py --platform <p> --words work/words.json`): `VIRAL GATE: PASS`, retention_score >= 75, 0 HARD?
- [ ] **G8 passed** (`critic.md`): all 7 axes >= 8/10, sound-off ≥ 4/5?
- [ ] **Viral Score post-check** (§16.1): Score >= 15/20 on completed video?
- [ ] **yuv420p + BT.709**: Confirmed by `ffprobe`?
- [ ] **No frozen spans >= 0.4s**: Confirmed by `qa_check.py`?
- [ ] **No black frames >= 0.2s**: Confirmed by `qa_check.py`?
- [ ] **Title written** using formula from §4 / §17?
- [ ] **Two thumbnail variants** designed (§16.8)?
- [ ] **Description with timestamps** (long-form) or relevant hashtags (Shorts)?
- [ ] **Platform upload spec matched**: Correct aspect ratio, FPS, codec for target platform?

### 18.6 Self-Correction Loop

If any gate fails, follow this priority order:

1. **If Viral Score < 12 at script stage**: Stop. Rework the concept, not the production.
2. **If Hook fails Stranger Test**: Rewrite only sentence 1 — do not rewrite the whole script.
3. **If G4 stills fail**: Fix only the failing shots — do not re-render everything.
4. **If G6/G7/G8 fail**: Apply the single top fix from `qa_report.json` / `viral_report.json` / the critic verdict, re-run the failed gate only.
5. **Retry budget**: max 3 attempts per gate per agent, then escalate (concept/script → 01, otherwise → 10). Log every attempt in `gate_log.md`.
6. **If LUFS is off by > 0.5 LU at G5 (or > 1 LU at G6)**: Re-mix the audio, not re-render the video.
7. **Never rebuild from scratch unless 3+ critical gates fail simultaneously.**

---

## 19. YT Factory Runway Refill (`/factory-run` — Claude Code & Antigravity)

When refilling content or running the YT factory (`~/Desktop\chackere\!_AI\uzvicneplsnotere`), both **Claude Code** and **Antigravity** use this merged skill alongside `RUN.md` and `.agents/skills/factory-run/SKILL.md`:

1. **Orchestrate (`orchestrator`)**: `uv run factory sync-editors` → `uv run factory skills-validate` → `uv run factory doctor` → `uv run factory run [--channel ...] [--days ...] [--formats ...]` → loop `uv run factory work --once` + `llm-claim`/`llm-submit` by role until `runs/<YYYY-MM-DD>/REPORT.md` exists.
2. **Format → 75-Channel Archetype Routing (`modules/viral/CHANNEL_BENCHMARKS_75.md` + `AUTHENTICITY.md`)**:
   - `fmt-cartoon-short` → `ricks-toon` (`@RicksClips3000`, `@TheRealWhy-1`, `@YouChangeHistory`, `@QuirkyShift`, `@HypotheticallyVid`, `@Lumiveils`, `@PigeonsClip`, `@Celyxi`, `@Revilclipps`): `contrast_std >= 54`, `craft_score_10 >= 7.0`, hero `40–66%`, unlit `makeDiegeticBoard3D` + `makeSpeechBubble3D`.
   - `fmt-what-if`, `fmt-3d-stick` → `zack-cutaway` (`@zackdfilms`, `@nykentertain`, `@zeckfelms`, `@shirusekaii`, `@sky3dfilms`, `@Uncoveringwhy`): `contrast_std 60–65`, Blender 5.3 `bespoke_blender_lib.py` (`mat_glossy_cutaway`, `add_boolean_cutaway`), dark cyclorama, real bokeh.
   - `fmt-blocky-story` → `lowpoly-story` (`@LowPolyShorts`, `@herytstory`, `@ethers-3d`, `@hisytstory`, `@kubefilms24`, `@cubedimensions`): beveled low-poly dioramas (`mat_lowpoly_bevel`, `apply_bevel`) + warm GI bounce.
   - `fmt-rules-horror` → `fern-doc` or `atmospheric-doc` (`@fern-tv`, `@segmentzero`, `@BrickImmortar`, `@Brew`, `@NORTH02`, `@ExtinctZoo`, `@CuriousArchive`): `contrast_std 53–61`, volumetric god-rays or calm primary-source blueprints, Fresnel rim (`mat_fern_fresnel`), bespoke 3D evidence rooms.
   - `fmt-stickman-short`, `fmt-talking-explainer` → `paint-2d` or `deadpan-stick` (`@Japanimationz`, `@tony_animations`, `@samonellaacademy`, `@CasuallyExplained`, `@OverSimplified`, `@bluejayyt`, `@Tapakapa`): bold 2D silhouettes OR deadpan ink-on-paper irony with `0.35–0.80 s` comedic beat drops.
   - `fmt-historical-stickman`, `fmt-vox-maps-explainer` → `tactical-map-history` or `deadpan-stick` (`@HistoriaCivilis`, `@ExtraHistory`, `@Knowledgia`, `@GeneralKnowledge`, `@Dovahhatty`): colored unit blocks, `0.6–1.2 s` tactical map holds, `2.3–2.7 wps` measured pace.
   - `fmt-faceless-2d-longform`, `fmt-manim-explainer`, `fmt-kinetic-text` → `bespoke-vector-essay` (`@Kurzgesagt`, `@CGPGrey`, `@TEDEd`, `@MinuteEarth`, `@MinutePhysics`, `@AsapSCIENCE`): bespoke episode visual metaphor (`2.4–2.8 wps`), zero `@TheInfographicsShow`-style stock flatness.
3. **Enforce `PREFLIGHT.md`, `AUTHENTICITY.md`, First-Try Zero-Waste Protocol & G1–G8 across roles**:
   - `ideator` / `validator` → **G1** (5-Signal Viral Score `>= 12/20`, `>= 30%` adaptation rule, two-source fact check).
   - `scriptwriter` / `script-doctor` (cross-editor separation) → **G2** (lock `words.json` + `shots.json` first; lock **1 Voice Persona** + **5-Point Authenticity Gate `>= 7/10`** + Visual-Verbal Counterpoint; Stranger Test `APPROVE`, 1am Scroller, 3-Second Whisper Test, C0–C5, `[PI]`, 1 share trigger, rewatch loop, comment trigger, archetype-calibrated `wps`).
   - `animator` → **G2.5 + G3 + G4** (`scene_fidelity_gate.py` -> `SCENE FIDELITY: PASS`, 0 non-deterministic APIs, md5-identical re-render, `sheet.py` contact sheet before full render, bespoke sets via Blender 5.3 `studio.py` / `bespoke_blender_lib.py` / `ultra-hybrid-shorts`, zero premade stages or snowman primitives, `contrast_std >= 50` for 3D/toon, closed-world horizon).
   - `editor` → **G5** (`-14.0 LUFS ±0.5`, `<= -1.0 dBTP`, 48 kHz AAC, SFX `0–3 f` before cut, safe-zone captions `y=1320–1420 px`, or `scripts/finish_render.py`).
   - `qc` → **G6 + G7 + G8** (`qa_check.py`, `viral_check.py`, 8-axis critic `>= 8/10` incl. Authenticity, sound-off `>= 4/5`, post-render Viral Score `>= 15/20`).
   - `packager` → Thumbnail Smell Test (`0.5 s`), title/thumb non-duplication, §4/§17 title formula, valid chapters.

---

*This skill consolidates 372 repositories and is updated continuously. For detailed viral mechanics, see `~/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/youtube-growth/modules/viral.md`. For the complete always-good-results checklist, see `PREFLIGHT.md`.*

# Video Master Studio — Universal 2D & 3D Skill Index

- **Indexed Files**: `1,985` (`MANIFEST.json` — `13` agents, `5` core docs, `4` turnkey engine docs, `9` domain playbooks, `1,654` domain/module guides, `96` scripts, `204` templates/configs)
- **Quality system**: Eight-Gate System G1-G8 (SKILL.md §10) — every script ends with a `<NAME>: PASS|FAIL` line
- **Turnkey Engines**: `3` (`engines/claude-animator/`, `engines/ultra-hybrid-shorts/`, `engines/anim-hybrid/`)
- **Specialist Agents**: `13` (`agents/`)
- **Domain Playbooks & Hubs**: `9` craft playbooks + `viral` + `creator-pipeline` (`yt-*`) + `writing-video` (copy/humanizer/motion/ads hub) + `video-studio` (`modules/<domain>/`)
- **Instant CLI Search**: `python -X utf8 scripts/query_skill.py "<keywords>" [--domain <dom>] [--snippet] [--limit N]` (live scan; falls back from a stale `MANIFEST.json` automatically)

## Universal Entrypoints
- [`scripts/finish_render.py`](scripts/finish_render.py) — Non-visual post-production finisher (`ALIGN: PASS` + `-14 LUFS` + BT.709 captions + `QA GATE: PASS` + `VIRAL GATE: PASS` on any bespoke `video_muted.mp4`)
- [`templates/3d-blender/bespoke_blender_lib.py`](templates/3d-blender/bespoke_blender_lib.py) — **Pure-3D Blender 5.3 Toolkit** (Eevee Next raytracing/Fast GI, AgX, clearcoat/subsurface, bevels, boolean cutaways, volumetric noir, optical DOF)
- [`SKILL.md`](SKILL.md) — Master decision router, 2D/3D craft laws, prompts, technical recipes, QA gates & **Viral Mechanics (§16-§18)**
- [`PREFLIGHT.md`](PREFLIGHT.md) — **Always-good-results 5-stage binary checklist** (every item PASS/FAIL with a → Fix) + emergency fixes
- [`modules/viral/VIRAL.md`](modules/viral/VIRAL.md) — **Viral Engine**: 5-signal scoring rubric, retention benchmarks, pattern interrupts, share/comment/thumbnail engineering
- [`modules/viral/AUTHENTICITY.md`](modules/viral/AUTHENTICITY.md) — **Authenticity & Anti-Generic Playbook**: 6 Authorial Voice Personas, Visual-Verbal Counterpoint, rhythmic silence/contrast, 5-Point Authenticity Gate (`>= 7/10`)
- [`modules/viral/CHANNEL_BENCHMARKS_75.md`](modules/viral/CHANNEL_BENCHMARKS_75.md) — **75-Channel Viral & Authenticity Benchmarks**: 75 audited channels across **11 Master Archetypes** (Tier A High-Velocity Shorts + Tier B Authorial Long-Form & Essays)
- [`modules/viral/CHANNEL_BENCHMARKS_31.md`](modules/viral/CHANNEL_BENCHMARKS_31.md) — *(Legacy subset, superseded by `CHANNEL_BENCHMARKS_75.md`)* 31-channel Shorts/3D benchmark audit ([`archetypes_proof_sheet.jpg`](modules/viral/archetypes_proof_sheet.jpg))
- [`modules/video-skills-catalog.md`](modules/video-skills-catalog.md) — **Open-source video skills catalog** (623 security-graded repos by type) mapped to our kits/formats; flags local-model/paid-API repos as not allowed
- [`AGENTS.md`](AGENTS.md) — Pipeline & file contract, failure protocol (3 attempts per gate, escalation, routing) & 13-agent roster
- [`CLAUDE.md`](CLAUDE.md) — Claude Code adapter: load order, gate table, done-criteria
- [`.cursorrules`](.cursorrules) — Thin adapter for Cursor / Windsurf
- [`MANIFEST.json`](MANIFEST.json) — Machine-readable catalog (regenerate with `python scripts/query_skill.py --build-manifest` after editing files)
- [`templates/3d-threejs/studio_engine.mjs`](templates/3d-threejs/studio_engine.mjs) — **Drop-in 3D Studio Engine** (PBR + PMREM + Bloom/Ink/DOF `StudioPostFX` + 4 Archetype Rigs: `makeRicksToonActor`, `makeLowPolyCharacter`, `makeZackCutawayRig`, `makeFernMannequin`, `makeSpeechBubble3D`, `makeDiegeticBoard3D`)

## Turnkey Autonomous Engines (`engines/`)
| Engine | Entrypoint | What it does |
|---|---|---|
| `claude-animator` | [`engines/claude-animator/SKILL.md`](engines/claude-animator/SKILL.md) (`scripts/studio.py`) | JSON spec or 2-source Wikipedia auto-research → 8-round hook/script `>=85` loop → Blender toon world (92 set pieces) + 2D Pillow cast + `edge-tts` + stereo chapter music + closed-world QA (Shorts & `>=8 min` long-form) |
| `claude-animator` (Kit Router) | [`engines/claude-animator/SKILL_KIT_ROUTER.md`](engines/claude-animator/SKILL_KIT_ROUTER.md) (`scripts/animator-ultimate.py`, `animator.py`) | Search 115+ animation kits (`references/index.json`) and ship MP4s to `noter2` channels |
| `ultra-hybrid-shorts` | [`engines/ultra-hybrid-shorts/SKILL.md`](engines/ultra-hybrid-shorts/SKILL.md) ([`README_CZ.md`](engines/ultra-hybrid-shorts/README_CZ.md)) | Three.js + Remotion 2D-in-3D Shorts (`code/`), 20 characters & environments (`library/`), InkBeat postFX (`references/inkbeat/`), anti-flicker gates, `-14 LUFS` sound chain, critic loop |
| `anim-hybrid` | [`engines/anim-hybrid/SKILL.md`](engines/anim-hybrid/SKILL.md) (`scripts/hybrid.py`) | Blender Grease Pencil 2D-in-3D hero figure (`gp-hybrid`), engine ranker across 16 engines, ASS captions, `-14 LUFS` mux, Noterino shipping |

## 13 Specialist Agents (`agents/`)
| # | Agent | Role | Primary Domain |
|---:|---|---|---|
| 1 | [`director-strategist`](agents/01-director-strategist.md) | Showrunner, Niche Strategist & Hook/Script Architect | `direction-qa` |
| 2 | [`storyboard-cinematographer`](agents/02-storyboard-cinematographer.md) | Storyboard Artist, Continuity Supervisor & Camera Grammar Lead | `direction-qa` |
| 3 | [`2d-animator`](agents/03-2d-animator.md) | 2D Stickman, Bean-Head Cartoon, Hand-Drawn & Stop-Motion Animator | `2d-animation` |
| 4 | [`3d-blender-artist`](agents/04-3d-blender-artist.md) | Headless Blender 4.x/5.x Artist (bpy, Claymation, Grease Pencil, Rigging) | `3d-blender` |
| 5 | [`3d-threejs-webgl-artist`](agents/05-3d-threejs-webgl-artist.md) | Three.js / R3F / WebGL2 & GLSL Toon Pipeline Engineer | `3d-threejs` |
| 6 | [`motion-graphics-designer`](agents/06-motion-graphics-designer.md) | HyperFrames (HTML/GSAP) & Remotion (React/TSX) Motion Designer | `motion-graphics` |
| 7 | [`explainer-educator`](agents/07-explainer-educator.md) | ManimCE, Vox Paper-Collage, Mapcast, Whiteboard & Blueprint Specialist | `explainers` |
| 8 | [`audio-voice-composer`](agents/08-audio-voice-composer.md) | Voice Alignment, Procedural SFX & -14 LUFS Mastering Engineer | `audio-sound` |
| 9 | [`editor-compositor`](agents/09-editor-compositor.md) | FFmpeg Conformance, Talking-Head Cutter, Compositor & Caption Burner | `editing-ffmpeg` |
| 10 | [`qa-critic-verifier`](agents/10-qa-critic-verifier.md) | Final Gatekeeper (G6 Media QA, G7 Viral Gate, G8 Critic) | `direction-qa` |
| 11 | [`claude-animator-director`](agents/11-claude-animator-director.md) | Autonomous Narrated Cartoon / Blender-Toon & 115+ Kit Director | `claude-animator` |
| 12 | [`noter-fleet-animator`](agents/12-noter-fleet-animator.md) | Noter2 Fleet Multi-Channel Animator & Shipper | `claude-animator` |
| 13 | [`animator-kit-producer`](agents/13-animator-kit-producer.md) | 18-Engine Code-Animation & 115+ Kit Producer (`noter2`) | `claude-animator` |

## 9 Consolidated Domain Modules (`modules/` & `templates/`)
| Domain | Raw Mined | Merged Guides | Curated Templates | Playbook |
|---|---:|---:|---:|---|
| `2d-animation` | 966 | 4 | 12 | [`PLAYBOOK.md`](modules/2d-animation/PLAYBOOK.md) |
| `3d-blender` | 992 | 4 | 12 | [`PLAYBOOK.md`](modules/3d-blender/PLAYBOOK.md) |
| `3d-threejs` | 1553 | 3 | 12 | [`PLAYBOOK.md`](modules/3d-threejs/PLAYBOOK.md) |
| `motion-graphics` | 2158 | 3 | 12 | [`PLAYBOOK.md`](modules/motion-graphics/PLAYBOOK.md) |
| `explainers` | 1225 | 3 | 12 | [`PLAYBOOK.md`](modules/explainers/PLAYBOOK.md) |
| `editing-ffmpeg` | 896 | 3 | 12 | [`PLAYBOOK.md`](modules/editing-ffmpeg/PLAYBOOK.md) |
| `audio-sound` | 311 | 3 | 12 | [`PLAYBOOK.md`](modules/audio-sound/PLAYBOOK.md) |
| `direction-qa` | 1711 | 3 | 12 | [`PLAYBOOK.md`](modules/direction-qa/PLAYBOOK.md) |
| `viral` (UPGRADED) | — | 3 | — | [`VIRAL.md`](modules/viral/VIRAL.md) · [`AUTHENTICITY.md`](modules/viral/AUTHENTICITY.md) · [`CHANNEL_BENCHMARKS_75.md`](modules/viral/CHANNEL_BENCHMARKS_75.md) |
| `ai-video-prompts` | 77 | 2 | 10 | [`PLAYBOOK.md`](modules/ai-video-prompts/PLAYBOOK.md) |
| `writing-video` (MERGED) | — | 190+ modules | — | [`SKILL.md`](modules/writing-video/SKILL.md) · [`MODULES.md`](modules/writing-video/MODULES.md) |
| `video-studio` (MERGED) | — | 3 | — | [`SKILL.md`](modules/video-studio/SKILL.md) · [`MODULES.md`](modules/video-studio/MODULES.md) |

## Bundled Production Scripts (`scripts/`)
All scripts: `--help` on every flag, input validation (exit 2 on bad input), final `<NAME>: PASS|FAIL` line; audio/video outputs are verified with `ffprobe`.
| Script | Gate | What it does | Final line |
|---|---|---|---|
| `query_skill.py` | — | Live search over all skill files (title/kind/domain inference), `--build-manifest` writes `MANIFEST.json` | `QUERY: PASS` |
| `scaffold_project.py` | G3 | Project scaffolder: `--platform`, retention beat skeleton in `shots.json`, `bible.md` Viral Score table, 2D/3D deterministic renderers → `work/video_muted.mp4`, README with all gate commands | `SCAFFOLD: PASS` |
| `style_measure.py` | — | Reference analysis: cuts/min, shot lengths, LUFS, silence ratio, `clone_targets`, contact sheet | `STYLE MEASURE: PASS` |
| `align_script.py` | G2 | Script-to-audio alignment → `words.json` + `captions.srt`; pacing check per `--format` (`short`/`deadpan`/`explainer`/`long`/`doc`), first word ≤ 0.30 s | `ALIGN: PASS` |
| `authenticity_gate.py` | G2/G8 | Anti-generic voice & slop gate: checks AI-slop, banned openers, template clones, rhythmic cadence/beat pauses, locked Voice Persona & shots variety | `AUTHENTICITY GATE: PASS` |
| `audio_studio.py` | G5 | Procedural SFX; VO chain + sidechain-ducked bed + two-pass loudnorm + true-peak limiter → −14 LUFS ± 0.5 / ≤ −1 dBTP; muxes onto muted video | `AUDIO: PASS` |
| `captions_burn.py` | — | Safe-zone ASS karaoke captions (baseline y 1380 on 9:16, ≤ 18 chars/cue), burn or chroma export | `CAPTIONS: PASS` |
| `sheet.py` | G4 | Contact sheet from a stills folder or a video | `SHEET: PASS` |
| `qa_check.py` | G6 | Final media QA: `--platform` WxH/duration, codec, yuv420p, SAR, CFR, AAC 48 kHz, A/V Δ, black/freeze, LUFS/true peak, visual craft | `QA GATE: PASS` |
| `viral_check.py` | G7 | Viral Gate: `--platform` duration windows, hook motion by 0.5 s, static ≤ 4 s, hook dead air/loudness, interrupt density, loop seam, caption coverage → `retention_score` + specific fixes (`--verbose`, `--json`) | `VIRAL GATE: PASS` |

# AGENTS.md — Universal Cross-AI Multi-Agent Roster (Video Master Studio)

Compatible with **Claude Code, Antigravity, Codex, Cursor, Windsurf, OpenCode, Gemini CLI, and ChatGPT Projects**.

## How Any AI Agent Uses This Skill
1. Read [`SKILL.md`](SKILL.md) for the master router, 2D/3D engine matrix, **Anti-Cheap-Art Studio Production Floor** (§2.7), and **Viral Mechanics** (§16-§18).
1b. Before scripting, the director scores the idea with the **5-Signal Viral Score** ([`modules/viral/VIRAL.md`](modules/viral/VIRAL.md)) — `>= 12/20` or pick a new angle. Before any render, walk [`PREFLIGHT.md`](PREFLIGHT.md).
2. Check [`INDEX.md`](INDEX.md) or run `python scripts/query_skill.py "<topic>" --snippet` to load only the needed consolidated guide, agent contract, or curated template.
3. For all Three.js / 2D-in-3D projects, start from `python scripts/scaffold_project.py <dir> --engine 3d-studio` which bundles [`templates/3d-threejs/studio_engine.mjs`](templates/3d-threejs/studio_engine.mjs) (PBR maps, PMREM reflections, `StudioPostFX` HalfFloat MSAA + Bloom + ACES + Grade, volumetric cones, particles, and 2× supersampled cel-shaded characters).
4. Execute the 10 specialist contracts in [`agents/`](agents/) in the order of the pipeline table below (sequentially or via subagents). Every agent file has the same sections: ROLE · INPUTS · OUTPUTS · QUALITY GATES · ANTI-PATTERNS · PLATFORM RULES · HANDOFF · ON FAILURE.
5. Use the 9 bundled scripts in `scripts/` (stdlib + `ffmpeg`/`ffprobe`/`node`, zero cloud keys required). Every script ends with a `<NAME>: PASS|FAIL` line and a non-zero exit code on failure. Never ship without all eight gates G1-G8 PASS (SKILL.md §10) — in particular G6 `qa_check.py` → `QA GATE: PASS` and G7 `viral_check.py` → `VIRAL GATE: PASS`.

## Pipeline & File Contract
| Step | Agent | Inputs | Outputs | Gate |
|---:|---|---|---|---|
| 1 | 01 director-strategist | brief, platform, duration, optional `input/reference.mp4` | `viral_score.json`, `bible.md`, `input/script.txt`, `beatgrid.json`, `script_qa.md` | **G1** Viral Score ≥ 12/20 |
| 2 | 08 audio-voice-composer (phase A) | `input/script.txt`, VO recording/TTS | `input/vo.wav`, `work/words.json`, `work/captions.srt` | **G2** `ALIGN: PASS` + Stranger Test APPROVE |
| 3 | 02 storyboard-cinematographer | `bible.md`, `beatgrid.json`, `work/words.json` | `shots.json` | **G3** spec: end = VO ± 0.5 s, no static > 4 s |
| 4 | 03 / 04 / 05 / 06 / 07 renderer | `shots.json`, `bible.md`, `work/words.json` | `work/preview_stills/`, `work/stills_sheet.jpg`, then `work/video_muted.mp4` | **G3** code (deterministic) · **G4** stills (`SHEET: PASS` + review by 10) |
| 5 | 08 audio-voice-composer (phase B) | `work/video_muted.mp4`, `shots.json` sfx cues, `input/bed.mp3` | `work/master.wav`, `work/final_nocap.mp4` | **G5** `AUDIO: PASS` (−14 ± 0.5 LUFS, ≤ −1 dBTP) |
| 6 | 09 editor-compositor | `work/final_nocap.mp4`, `work/words.json` | `out/final.mp4`, `out/viral_precheck.json` | pre-check `VIRAL GATE: PASS` |
| 7 | 10 qa-critic-verifier | `out/final.mp4` + all artifacts | `out/qa_report.json`, `out/viral_report.json`, `out/qa_sheet.png`, `critic.md` | **G6** `QA GATE: PASS` · **G7** `VIRAL GATE: PASS` · **G8** 7 axes ≥ 8, Viral Score ≥ 15/20, sound-off ≥ 4/5 |

All gate results are appended to `gate_log.md` as `<UTC time> <agent> <gate> attempt <n>: PASS|FAIL <measured values> [→ fix applied]`.

## Failure Protocol (binding for every agent)
1. **Never skip, reorder or relax a gate.** A downstream agent refuses input whose gate is not logged PASS.
2. **One fix per attempt.** On FAIL, the owning agent applies the single highest-priority fix (HARD fails first; script reports list them in order) and re-runs only that gate.
3. **Retry budget: 3 attempts per gate per agent.** After the third FAIL the agent stops and escalates:
   - concept, hook, pacing or density problems → **01 director-strategist** (rewrite the affected section, re-run from G2);
   - everything else → **10 qa-critic-verifier**, who decides the owner and the ONE fix (routing table below).
4. **Re-run downstream gates after any upstream change**: a new `script.txt` invalidates G2-G8; a re-render invalidates G4-G8; a re-master invalidates G5-G7.
5. **Global cap: 8 REJECT rounds at G8.** If still failing, do not publish: deliver the best version labelled `NOT APPROVED` with the last verdict, and record the lesson in `lessons.md`.
6. **Tool failures are not quality failures**: if ffmpeg/ffprobe/node is missing or a script exits with code 2 (bad input), fix the environment or input and re-run — do not count it as an attempt and never mark the gate PASS.

### Defect → owner routing (used by 10)
| Defect | Owner |
|---|---|
| Weak idea, hook, payoff, pace FAIL, sound-off story gap, fact error | 01 |
| Static span > 4 s, shot-size repetition, safe-zone violation in composition | 02 |
| Flicker, cheap art, low craft score, clipped text in render | 03-07 (active renderer) |
| Loudness, true peak, dead air, missing SFX, music too loud | 08 |
| Caption zone/coverage, conform/VFR, codec/export, duration trim | 09 |

## 13 Specialist Agents (`agents/`)
- [`agents/01-director-strategist.md`](agents/01-director-strategist.md) — **Showrunner, Niche Strategist & Hook/Script Architect** (`direction-qa`)
- [`agents/02-storyboard-cinematographer.md`](agents/02-storyboard-cinematographer.md) — **Storyboard Artist, Continuity Supervisor & Camera Grammar Lead** (`direction-qa`)
- [`agents/03-2d-animator.md`](agents/03-2d-animator.md) — **2D Stickman, Bean-Head Cartoon, Hand-Drawn & Stop-Motion Animator** (`2d-animation`)
- [`agents/04-3d-blender-artist.md`](agents/04-3d-blender-artist.md) — **Headless Blender 4.x/5.x Artist (bpy, Claymation, Grease Pencil, Rigging)** (`3d-blender`)
- [`agents/05-3d-threejs-webgl-artist.md`](agents/05-3d-threejs-webgl-artist.md) — **Three.js / R3F / WebGL2 & GLSL Toon Pipeline Engineer** (`3d-threejs`)
- [`agents/06-motion-graphics-designer.md`](agents/06-motion-graphics-designer.md) — **HyperFrames (HTML/GSAP) & Remotion (React/TSX) Motion Designer** (`motion-graphics`)
- [`agents/07-explainer-educator.md`](agents/07-explainer-educator.md) — **ManimCE, Vox Paper-Collage, Mapcast, Whiteboard & Blueprint Specialist** (`explainers`)
- [`agents/08-audio-voice-composer.md`](agents/08-audio-voice-composer.md) — **Voice Alignment, Procedural SFX & -14 LUFS Mastering Engineer** (`audio-sound`)
- [`agents/09-editor-compositor.md`](agents/09-editor-compositor.md) — **FFmpeg Conformance, Talking-Head Cutter, Compositor & Caption Burner** (`editing-ffmpeg`)
- [`agents/10-qa-critic-verifier.md`](agents/10-qa-critic-verifier.md) — **Final Gatekeeper (G6 Media QA, G7 Viral Gate, G8 Critic), Anti-Flicker Auditor** (`direction-qa`)
- [`agents/11-claude-animator-director.md`](agents/11-claude-animator-director.md) — **Autonomous Narrated Cartoon / Blender-Toon & 115+ Kit Director** (`claude-animator`)
- [`agents/12-noter-fleet-animator.md`](agents/12-noter-fleet-animator.md) — **Noter2 Fleet Multi-Channel Animator & Shipper** (`claude-animator`)
- [`agents/13-animator-kit-producer.md`](agents/13-animator-kit-producer.md) — **18-Engine Code-Animation & 115+ Kit Producer (`noter2`)** (`claude-animator`)

## Viral Engine
- [`modules/viral/VIRAL.md`](modules/viral/VIRAL.md) — Viral scoring rubric, retention benchmarks & drop diagnosis, pattern-interrupt catalog, share/comment engineering, thumbnails, algorithm signals
- [`PREFLIGHT.md`](PREFLIGHT.md) — 5-stage binary always-good-results checklist (G1-G8) with a remediation per item + emergency fixes

## 9 Domain Playbooks (`modules/`)
- [`modules/2d-animation/PLAYBOOK.md`](modules/2d-animation/PLAYBOOK.md) — 2D Animation (Stickman, Bean-Head Cartoon, Hand-Drawn, Pixel, Stop-Motion) (4 guides, 12 templates)
- [`modules/3d-blender/PLAYBOOK.md`](modules/3d-blender/PLAYBOOK.md) — 3D Blender Headless (bpy 4.x/5.x, Claymation, Grease Pencil, Rigging, Lightmaps) (4 guides, 12 templates)
- [`modules/3d-threejs/PLAYBOOK.md`](modules/3d-threejs/PLAYBOOK.md) — 3D Three.js / R3F / WebGL / GLSL (2D-in-3D Toon, Normal+Depth Ink, Shaders) (3 guides, 12 templates)
- [`modules/motion-graphics/PLAYBOOK.md`](modules/motion-graphics/PLAYBOOK.md) — Motion Graphics (HyperFrames HTML/GSAP, Remotion TSX, Kinetic Type, Lottie) (3 guides, 12 templates)
- [`modules/explainers/PLAYBOOK.md`](modules/explainers/PLAYBOOK.md) — Explainers & Maps (ManimCE, Vox Paper-Collage, Kurzgesagt, Mapcast, Whiteboard, Blueprint) (3 guides, 12 templates)
- [`modules/editing-ffmpeg/PLAYBOOK.md`](modules/editing-ffmpeg/PLAYBOOK.md) — Editing, FFmpeg & Captions (Silence Cut, Beat Sync, Safe-Zone ASS Captions, Conformance) (3 guides, 12 templates)
- [`modules/audio-sound/PLAYBOOK.md`](modules/audio-sound/PLAYBOOK.md) — Audio, Voice & Mastering (Alignment, Procedural SFX, -14 LUFS / -1.0 dBTP Mastering) (3 guides, 12 templates)
- [`modules/direction-qa/PLAYBOOK.md`](modules/direction-qa/PLAYBOOK.md) — Direction, Storyboard, Script & QA (Hook Gate, Shot Ladder, Anti-Flicker, 7-Axis Critic) (3 guides, 12 templates)
- [`modules/ai-video-prompts/PLAYBOOK.md`](modules/ai-video-prompts/PLAYBOOK.md) — AI Video & Hybrid Dioramas (Google Flow, Veo 3.1, Seedance 2.0/2.5, Continuity Laws) (2 guides, 10 templates)

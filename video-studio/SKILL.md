---
name: video-studio
description: One entry point for every video/animation job made in code - animated stats and graphs, 3D map routes, exploded-view teardowns, stick-figure and 3D cartoon "what if" explainers, talking-head editing (cut silences/mistakes, captions, motion graphics), HyperFrames/GSAP/Remotion compositions, product promos from a webpage, styled code-made short films, long explainers, Three.js 3D scenes (path tracing, bloom, particles, physics), beat-synced animation, ffmpeg export, plus un-slopping UI and prose. Use for any "make a video/reel/short/animation/motion graphic" request or when picking a video tool.
---

# /video-studio

> **Noter2 channel videos & code-animation mega-library (`~/.claude/animator-lib`, 115+ kits):** Route to [`claude-animator`](../claude-animator/SKILL.md) (`python ~/.claude/skills/claude-animator/scripts/animator.py engines | search | new | voice | stills | render | qa | ship`) for unified multi-engine scaffolding, deterministic linters, bot TTS timings, gated-RMS mix, and `production.ingest_external`.

One router over 13 vendored repos. Read this file, pick ONE module from the table, then open that module's own SKILL.md and follow it. Never load several modules up front.

`M` = this skill's folder + `/modules` (junctions into `~/.claude/vendor/<repo>`; edit the vendor repo, not a copy).

## Pick the module

| Goal | Module (open its SKILL.md) | Engine |
|---|---|---|
| Animated growth chart / "0 to 100K" counter | `M/claude-animation-skills/skills/graph` | HyperFrames, ~15 s |
| A to B route on a 3D city map | `M/claude-animation-skills/skills/map-route` | HyperFrames + three.js |
| Exploded "what's inside" device view | `M/claude-animation-skills/skills/breakdown` | HyperFrames + three.js |
| Calm black/white line-art motion | `M/claude-animation-skills/skills/minimalistic-graphics` | HyperFrames |
| Stick-figure explainer reel 30-45 s | `M/claude-animation-skills/skills/stick-figure` | Playwright + Kokoro |
| 3D cartoon "what if" short | `M/claude-animation-skills/skills/zach-d-films` | three.js + Playwright |
| Edit raw talking-head video end to end | `M/herk-edit-kit/.claude/skills/edit-video` | HyperFrames |
| Only cut silences / only cut mistakes | `M/herk-edit-kit/.claude/skills/cut-silences`, `.../cut-mistakes` | ffmpeg |
| Talking-head footage to Short/reel/ad | `M/herk-edit-kit/.claude/skills/short-form-edit` | HyperFrames |
| Motion showreel / brand reel 10-30 s | `M/herk-edit-kit/.claude/skills/motion-showreel` | HyperFrames |
| Any HTML video composition, captions, transitions | `M/herk-edit-kit/.claude/skills/hyperframes` (+ `gsap`, `hyperframes-cli`) | HyperFrames |
| Website to video | `M/herk-edit-kit/.claude/skills/website-to-hyperframes` | HyperFrames |
| Product promo from a frontend/webpage | `M/video-shotcraft` | Remotion |
| Product demo without screen recording | `M/claude-code-video-toolkit/.claude/skills/synthetic-ui-demo` | Remotion |
| Remotion patterns / API | `M/claude-code-video-toolkit/.claude/skills/remotion-official` | Remotion |
| Video look: colour, type scale, layout, render critique | `M/claude-code-video-toolkit/.claude/skills/video-design` | - |
| Record a browser flow as video | `M/claude-code-video-toolkit/.claude/skills/playwright-recording` | Playwright |
| Compositing text over clips in Python | `M/claude-code-video-toolkit/.claude/skills/moviepy` | moviepy |
| 3D scene / character shots in Blender | `M/claude-code-video-toolkit/.claude/skills/blender` | Blender |
| Comedy short about a group's own life | `M/claude-code-video-toolkit/.claude/skills/parody-short` | Remotion |
| Short film in a painted/ukiyo-e/satellite/etc. style | `M/lemo-opuscar/plugin/skills/lemo-opuscar` | code-only |
| 3-5 min black MG explainer with VO, chapters, progress bar | `M/anything2explainer` | Remotion |
| Narrated diagram explainer 60-90 s, same project as 16:9 + 9:16 Short, free local Kokoro (EN/ES/FR/IT/PT/HI/JA/ZH, no CS) | `M/explainroo/skills/explainroo` (read `M/explainroo/AGENTS.md` first; CLI `node M/explainroo/bin/explainroo.js`). Autonomous in noter: `python explainer_auto.py "<topic>"` | explainroo (Chrome + ffmpeg) |
| Script → storyboard → scene build method for any short explainer | `M/explainer-video-skills/skills/explainer-video` | method, any engine |
| Wrapped-style per-row recap videos from a CSV | `M/explainer-video-skills/skills/wrapped-video` | Remotion |
| Node/edge reveal, growing bars, count-ups | `M/explainer-video-skills/skills/diagram-animation` | method |
| Hand-drawn whiteboard draw-on explainer | `M/explainer-video-skills/skills/whiteboard-animation` | method |
| Isometric / 2.5D exploded scenes | `M/explainer-video-skills/skills/isometric-animation` | method |
| Custom Three.js scene (path tracing, bloom, particles, physics, live sliders) | `references/3d-stack.md` | `M/video-3d-kit` |
| Beat sync, captions, export, cut without re-encode | `references/audio-export.md` | librosa, ffmpeg |
| UI looks AI-generated, needs character | `M/unslop/skills/unslop` | - |
| Prose/script sounds like AI | `M/unslop-clay` | - |
| "Is there a skill for X?" | `M/awesome-claude-video-skills/README.md`, `M/awesome-opus5-5-videos/README.md` (catalogs, 500+ graded repos; install nothing from them without reading it) | - |

Herk skills assume the herk-edit-kit root as working project (`style-library/`, `style-templates/`, `video-projects/`): copy a project there or run from that root.

## Blocked modules (house rules: no paid APIs, no local AI models)
Do not use, even if a module tells you to: `elevenlabs`, `runpod`, `ltx2`, `ideogram4`, `qwen-edit`, `acestep` (paid/cloud GPU or model generation), ComfyUI, WhisperX, CosyVoice (local models). Voice: the user's own recording, or Kokoro already used by the pipeline. Word timings in noter: the existing pipeline. Never clone a real person's voice or use real faces.

## Shared setup (once, Windows-tested 2026-11-15)
- `~/.claude/vendor/claude-animation-skills` is on local branch `windows-czech`: `npx.cmd` resolution, UTF-8 file I/O, `python3` Store-stub detection, `.venv/Scripts` paths, latin-ext fonts (Czech diacritics), `locale` in `/graph` (`cs-CZ` gives `100 000`). Kit is installed; `/graph` renders in ~13 s.
- In SKILL.md snippets, `python3` may be the Microsoft Store stub: use `python`.
- First HyperFrames render can time out on `chrome-headless-shell --version` while antivirus scans it; just run again.
- Voice extras (`setup.sh --voice`, ~1 GB Kokoro + Parakeet) are not installed; stick-figure/zach-d-films need them.

## Gotcha
Never chain `cd <dir> && git ...` for vendor repos: if `cd` fails, git runs in the current repo. Use `git -C <abs path>`.

All modules (full list): `MODULES.md`.

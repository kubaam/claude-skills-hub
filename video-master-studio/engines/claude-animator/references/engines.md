# Engines & Kit Families in `~/.claude/animator-lib/` (125+ Kits)

Paths are relative to `~/.claude/animator-lib/` (or `~/.claude/vendor/` where noted).
Run `python ~/.claude/skills/claude-animator/scripts/animator.py engines` for registered runnable templates, or `animator.py search <query>` to query all kits, `SKILL.md` guides, `STYLE.md` presets, and prompt packs.

Voice and word timings ALWAYS come from `animator.py voice <slug> <channel_key>` (noter2 bot TTS).
Finished MP4s ALWAYS pass `animator.py qa` and enter the queue via `animator.py ship`.

---

## 1. Registered Runnable Engines (`animator.py new <slug> --engine <id>`)

### Stick Figures & 2D Hand-Drawn (House Style)
| Engine ID | Path in `animator-lib` | Tech | Aspect / Format | Best for |
|---|---|---|---|---|
| `stick2d` *(default)* | `claude-animation-skills/.../stick-figure/engine` | HTML Canvas + Playwright | 9:16 `short` | Verified 30-45 s explainer Shorts, thick ink outlines, whip cuts |
| `stickman-director` | `stickman-video-director` | HTML/SVG/Remotion B1-B8 | 9:16 & 16:9 | 16 battle-tested stickman styles (B1-B8 code engines: minimal, retro TV, noir, meme, pixel) |
| `whatif` | `what-if-animation/what-if-animation-main` | Remotion + SVG | 9:16 & 16:9 `short` | Dusk-lit 15-25 s "What If" stories, 7-beat formula (`references/formula.md`, `traps.md`) |
| `stick3d` | `Stick3D-Pack-v4/Stick3D-Pack` | Remotion + Three.js | 9:16 `short` | 2D stick figures inside a 3D toon world (`rules/ACTION-LIBRARY.md`) |
| `aitrends2d` | `aitrends-2d-studio/skills/make-2d-video/kit` | Canvas 2D + Three.js | 9:16 & 16:9 | Rim-lit moody 2.5D stick figures, giant face close-ups, 5 colour styles |
| `p5brush` | `claude-animation-base` | p5.js + p5.brush | 9:16 & 16:9 | Hand-painted gouache/watercolour cartoon characters, 31 acted emotions |

### Toon 3D, Voxel & Procedural Worlds
| Engine ID | Path in `animator-lib` | Tech | Aspect / Format | Best for |
|---|---|---|---|---|
| `cartoon3d` | `cartoon-short-kit/cartoon-short-kit` | Three.js + Canvas Cards | 9:16 `short` | Flat bean-head cards in painted 3D worlds, ink pass, DOF, `-6 dB` gated RMS mix |
| `riks3d` | `claude-3d-animated-shorts/claude-3d-animated-shorts-main` | Three.js + 140 GLB props | 9:16 `short` | RicksClips-style 3D deadpan characters, office/home/street sets |
| `zach3d` | `claude-animation-skills/.../zach-d-films/engine` | Three.js + Playwright | 9:16 `short` | Zack D. Films procedural 3D cutaway & physics "what if" Shorts |
| `inkbeat3d` | `inkbeat-shorts/inkbeat-shorts` | Remotion + React Three Fiber | 9:16 & 16:9 | Toon-shaded 3D Shorts and calm 16:9 films with flicker/determinism QA |
| `whatif3d` | `WhatIf/WhatIf` | Three.js + Remotion | 16:9 `short,long` | 1-15 min Toon-3D "What If" stories with black ball-head characters |

### Long-Form 2D & Narrative Explainers (`nightferry`, `main`, `learning_cz`, 16:9 >= 480 s)
| Engine ID | Path in `animator-lib` | Tech | Aspect / Format | Best for |
|---|---|---|---|---|
| `long2d` | `reachmora-2d-longform/reachmora-2d-longform` | Python 2D Renderer | 16:9 `long` | 3/5/10/15 min flat ink-on-paper cartoon stories |
| `robbi2d` | `RobbiSkill/RobbiSkill` | HTML Canvas | 16:9 `long` | 8-15 min hand-drawn paper explainers with animated cash/fire/balloon metaphors |
| `anything2explainer` | `anything2explainer` | Remotion Dark MG | 16:9 & 9:16 | Dark canvas MG explainer with TTS sync, subtitles & chapter progress bar |
| `explainer-board` | `youtube-ai-motion-graphics` | HTML + Chrome + FFmpeg | 16:9 & 9:16 | 74 animated HTML explainer boards (charts, Venn, timeline, heatmap) |

### Motion Graphics, GTA 6 & Continuous Camera
| Engine ID | Path in `animator-lib` | Tech | Aspect / Format | Best for |
|---|---|---|---|---|
| `gta-hud` | `gta-components` | HyperFrames + GSAP + Three.js | 9:16 & 16:9 | 126 GTA 6 video components: HUDs, maps, weapon/radio wheels, counters, splits |
| `onetake` | `onetake` | HTML + GSAP | 16:9 & 9:16 | Continuous-camera films with zero hard slide cuts + continuity oracle |
| `claude-video-2` | `claude-video-2` | HyperFrames + GSAP | 16:9 & 9:16 | 21 curated studio looks (`swiss-grid`, `editorial-paper`, `blueprint`, `risograph`, etc.) |

---

## 2. Extended Library Categories (`animator.py search <keyword>`)

### Stickman & 2D Character Animation Kits
- `claude-stickman-shorts`: "You Decide" A/B branching Shorts, `CLONE-ANY-VIDEO.md`, 162 synthesized SFX
- `line-art-animation`: SVG ink figures that walk, react, day/night cycle
- `buildwithhanif-animation`, `doodle-anim`: Pure Canvas 2D hand-drawn character rigs & synthesized audio
- `pdoom-video`: Hand-painted brushstroke code music video pipeline
- `huashu-art-motion`: 35 art animation styles + 9 narration grammars
- `reelmimic`, `reverse-video`: Decompose reference videos into pacing, shot list, transitions & colours
- `krishnagoswami-stickman`, `devassistant-stickman-shorts`, `stickman-story-reels`, `rocketmandrey-stickman-director`
- `cartoon-shorts-skill`, `skill-multik`, `artemiimillier-cartoon-skill`, `story-animator`, `cinecode`, `claude-animation-studio`
- `story-to-handdrawn-video`, `story-handdrawn-remotion`, `hand-drawn-video-prompts`
- `in-this-town-kit`, `stickman-studio`, `stykanimate`

### Pixel Art, Stop-Motion, Cut-Paper & 3D Kits
- `pixelfx` (244 procedural pixel-art effects), `pixel-studio`, `gary-pixel-diary`
- `lemo-animi` (stop-motion in 8 material styles), `lemo-wake` (5 s seamless loops)
- `chrishkai-vinyl-3d`, `shorts-animados-3d`, `vuxxe-cartoon-3d-short`, `siddique-3d-video-studio`, `fahniazz-shorts-skills`
- `claude-animated-shorts` (bean-head cards + `toon.ts` Pen API)
- `claude-animation-skills` extras: `low-poly` (PS1/N64), `minecraft` (voxel cottage), `kurzgesagt`, `dan-koe`, `graph`, `map-route`, `breakdown`, `minimalistic-graphics`
- `paper-reel`, `papercut-explainer`, `pasteup`, `riso-windowseat` (risograph single-HTML films)
- `threejs-skills` (13 deep Three.js reference manuals), `el4cteo-blender-skills`, `claude-blender-skills`, `beta-toon-studio`, `beta-blox-studio`, `espaco-em-codigo`

### Explainers, Diagrams, Manim & Documentaries
- `manim-skill`, `3brown1blue` (21 rule files), `iart-manim-skills` (3Blue1Brown math/science)
- `explainer-video-skills` (`diagram-animation`, `isometric-animation`, `whiteboard-animation`, `wrapped-video`, `explainer-video`)
- `cinematic-skill`, `parallax-doc` (2.5D layered documentary camera), `wallstreet-explainer`
- `nikola-hand-drawn-explainer`, `blueprint-animation`, `dashi-animationstyle`, `khan-explainer`, `whiteboard-video-skill`
- `busybee-animated-explainer` (Kurzgesagt GSAP + overlap auditor), `paper2video-threejs`
- `lanshu-arch-diagram`, `live-panel-skill` (Excalidraw/JSON -> animated architecture)
- `WarExplained` (10-20 min comic-still war/history documentary; image generation -> noter2 `flow.*`)

### Motion Graphics, Style Atlases & Anti-Slop QA
- `iart-motion-skills` (56 skills across 19 packs), `iart-js-animation`, `iart-motion-design`, `iart-data-animation`, `iart-map-animation`, `iart-kinetic-typography`, `iart-tiktok-video`, `iart-text-message-video`
- `animation-styles` (39 code-drawn looks), `mg-styles-15` (15 Opus 5.5 motion styles), `code-animation-prompts` (341 style prompts + 196 stills), `opus-86-styles` (86 styles), `rajaska-motion-craft` (43 styles + C1 spline camera), `brief2mp4` (82 art forms), `opus-video-prompts`, `opus-video-skills`
- `motionmaxxing`, `genjutsu`, `motion-video-kit`, `hugh-motion-kit`, `reanimate`, `product-launch-motion`
- `bang-motion`, `rossark-motion-skill`, `claude-motion-design`, `charlie-motion-graphics`, `code-video-showcase`, `kinetograph`, `vibe-motion-skills`, `barty-motion-graphics`
- `remotion-dev-skills`, `remotion-claude-skill`, `claude-remotion-skill`, `remotion-shorts-skill`, `remotion-captions-themes`, `video-talkcraft`
- Editing existing footage: `openchatcut` (31 skills), `claude-shorts` (never use local Whisper; use `animator.py voice`)

### Prompt Packs (`_prompts/*.md`)
`STICKMAN-SURVIVAL-VIDEO-ENGINE`, `Ricks-Clips-Master-Prompt-v3`, `3D-stick-figure-master-prompt`,
`What-IF-Prompts`, `AI-Cartoon-Step-by-Step-Every-Prompt`, `Make-Animated-Films-With-Claude-Every-Prompt`,
`PROMPT-1-OF-2-`, `Untitled-document`, `cartoon-audio-short.SKILL`.

> **House rules:** Paid generator APIs (ElevenLabs, Atlas Cloud, Seedream, Higgsfield) and local Whisper/Ollama/ComfyUI are BLOCKED. Always replace them with `animator.py voice` (bot TTS), local code rendering (Canvas/SVG/Three.js/Remotion/HyperFrames), and `animator.py ship`.

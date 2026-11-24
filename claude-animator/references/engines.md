# Engines in `~/.claude/animator-lib/` and when to use each

Paths are relative to `~/.claude/animator-lib/`. Open the kit's own SKILL.md / README before using it.
Voice and word timings always come from `animator.py voice` (bot TTS); finished MP4 goes through
`animator.py ship --media`.

## Stick figures (the house style of all six channels)
| Engine | Path | Tech | Best for |
|---|---|---|---|
| **stick2d** (default, verified on this PC) | `claude-animation-skills/claude-animation-skills-main/skills/stick-figure` | HTML canvas + Playwright | 9:16 explainer Shorts 30-45 s, bright cartoon world, whip cuts |
| stick-figure-shorts | `stick-figure-shorts/stick-figure-shorts-main` | Remotion + SVG | Moody one-light story films 20-60 s, 16:9 or 9:16, "you" dilemmas; `references/visual-grammar.md` is the best acting guide |
| what-if-animation | `what-if-animation/what-if-animation-main` | Remotion + SVG | 15-25 s "What if" episodes, seven-beat formula (`references/formula.md`), storyboard-first, `references/traps.md` |
| claude-stickman-shorts | `claude-stickman-shorts/claude-stickman-shorts-main` | Remotion + SVG | "You Decide" A/B branching series, cloning any reference format (`references/CLONE-ANY-VIDEO.md`, `FORMATS.md`), 162 synthesized SFX |
| Stick3D-Pack | `Stick3D-Pack-v4/Stick3D-Pack` | Remotion + three.js | 2D stick figures in a toon 3D world; `rules/ACTION-LIBRARY.md`, `QUALITY-CHECKLIST.md` |
| aitrends-2d-studio | `aitrends-2d-studio` | canvas + three.js | Cinematic rim-lit stick figures from a voiceover, 16:9/9:16, long videos, 5 colour styles |
| stickman-studio | `stickman-studio/Stickman-Studio-main` | Python | Script-to-stickman app (reference) |
| stickman-video-director | `stickman-video-director` | (partial download) | README only: director workflow ideas |
| stykanimate | `stykanimate/StykAnimate-App-main` | Tauri desktop app | Manual stick animation editor (reference) |

## Toon 3D and cartoon worlds
| Engine | Path | Best for |
|---|---|---|
| inkbeat-shorts | `inkbeat-shorts/inkbeat-shorts` | Toon-shaded R3F Shorts and calm 16:9 films; flicker, determinism and pacing QA scripts |
| claude-3d-animated-shorts | `claude-3d-animated-shorts/claude-3d-animated-shorts-main` | 9:16 story Shorts, 3D deadpan characters, 140 GLB props |
| claude-animated-shorts | `claude-animated-shorts/claude-animated-shorts-main` | 55-70 s, flat 2D bean-head cards in a painted 3D world |
| cartoon-short-kit | `cartoon-short-kit/cartoon-short-kit` + `_prompts/cartoon-audio-short.SKILL.md` | Same look, voiceover-in, `mix.py` level lock |
| WhatIf | `WhatIf/WhatIf` | Toon-3D "What If" stories 1-15 min, 16:9 |
| zach-d-films, low-poly, minecraft | `claude-animation-skills/.../skills/<name>` | 3D "what if" explainer Shorts, PS1 look, voxel builds |
| threejs-skills | `threejs-skills/threejs-skills-main/skills` | 13 three.js references (materials, lighting, postprocessing, R3F) |
| claude-blender-skills | `claude-blender-skills/claude-blender-skills-main/skills` | Blender films (needs Blender; reference) |

## Long-form 2D (nightferry, main longs; 16:9, >= 480 s)
| Engine | Path | Best for |
|---|---|---|
| reachmora-2d-longform | `reachmora-2d-longform/reachmora-2d-longform` | 3/5/10/15 min flat ink-on-paper cartoon, Python renderer |
| RobbiSkill | `RobbiSkill/RobbiSkill` | 8-15 min hand-drawn "paper" explainer with animated metaphors |
| WarExplained | `WarExplained/WarExplained` | 10-20 min history documentary on comic stills (image step -> bot `flow.*`) |
| in-this-town-kit | `in-this-town-kit/in-this-town-kit` | Python town-story kit |

## Explainers and motion graphics
| Engine | Path | Best for |
|---|---|---|
| explainer-video-skills | `explainer-video-skills/explainer-video-skills-main/skills` | diagram, isometric, whiteboard, wrapped-video, explainer |
| animation-styles | `animation-styles/animation-styles-main` | 39 code-drawn looks (whiteboard, chalk, blueprint...) with preview MP4s |
| anything2explainer | `anything2explainer/anything2explainer-main` | Dark motion-graphics explainer 3-5 min with chapters (partial download) |
| video-talkcraft | `video-talkcraft/video-talkcraft-main` | Voiceover -> shotbook -> cinematic Remotion film |
| bang-motion | `bang-motion/bang-motion-main` | HTML + GSAP promos, kinetic typography |
| claude-video-2 | `claude-video-2/claude-video-2-main` | 21 motion-graphics looks (partial download) |
| reel shots | `claude-animation-skills/.../skills/{graph,map-route,breakdown,kurzgesagt,dan-koe,minimalistic-graphics}` | Single premium inserts |
| vox-director, vox-explainer-skill | `vox-director/...`, `vox-explainer-skill/...` | Paper-collage explainers on paid APIs (reference; script and collage rules) |

## Remotion knowledge
`remotion-dev-skills/skills-main/skills` (official: best-practices, captions, markup, render),
`remotion-claude-skill`, `claude-remotion-skill`, `remotion-shorts-skill`, `remotion-captions-themes`
(caption themes), `remotion/remotion-main` (monorepo, partial download).

## Editing existing footage
`openchatcut/OpenChatCut-main` (editor app + 31 agent skills: beat-sync, long-to-shorts, talking head,
thumbnails), `claude-shorts/claude-shorts-main` (long -> Shorts; its faster-whisper step is not allowed
here).

## Prompt packs (`_prompts/*.md`)
`STICKMAN-SURVIVAL-VIDEO-ENGINE`, `Ricks-Clips-Master-Prompt-v3`, `3D-stick-figure-master-prompt`,
`What-IF-Prompts`, `AI-Cartoon-Step-by-Step-Every-Prompt`, `Make-Animated-Films-With-Claude-Every-Prompt`,
`PROMPT-1-OF-2-`, `Untitled-document`, `cartoon-audio-short.SKILL`.

## Not animation
`shiroksh-skills` (Roblox Studio), `awesome-*` (link lists with preview GIFs).

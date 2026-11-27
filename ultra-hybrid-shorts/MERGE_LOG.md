# Merge log: every item in FIND MORE and what happened to it

Legend: **core** = merged into code/references; **module** = optional route in `modules/`; **dup** = duplicate,
merged into the one named; **ref** = reference only.

## Core sources
| Item | Status | Taken | Left out, and why |
|---|---|---|---|
| animated-shorts-kit.zip | core (base) | whole engine, 20 characters, grocery + downtown sets, camera takes, framing/logic checkers, gates, timeline.py, sheet.py, sbs.py, library/, refs 03/04/05 base text | `align.py` (superseded by words.py + timeline.py), basic-only `07_BASIC_LIGHT` (folded into 07_LOOK) |
| inkbeat-shorts | core | post pipeline (ink, DOF, bloom, grade, vignette), look presets, flicker.py, analyze_pacing.py, measured targets, flicker causes, references/inkbeat | its R3F 9 / React 19 / three 0.186 template: the core stays on the tested R3F 8 / React 18 / three 0.170 stack; upgrading would rewrite the whole rig for no visual gain. Its 3D character system → `modules/3d-characters.md` |
| cartoon-short-kit + root SKILL.md (cartoon-audio-short) | core (rewritten) | level-locked mix idea, synthesized stems, finish to -14 LUFS + QA, twist sting, ink+DOF look targets | no licence file → no code copied; mix/finish rewritten in Python. Its headless three.js engine (no Remotion) not used: two render engines in one kit = two sets of bugs. Bed level -6 dB replaced by -14 dB (inkbeat + animated-shorts-kit reference measurements: -6 masks the voice on phone speakers) |
| make-short.zip | core (adapted, MIT) | critic rubric, fresh-critic rule, fix loop, lessons log, numbers-and-eyes rule | Blender engine → `modules/blender.md` |
| Rick's Clips Master Prompt v3.pdf | core | story formula: hidden-physics underdog, 30/45/60 s word counts, beat order | ChatGPT-only output format |
| MASTER_PROMPT.md | dup → SKILL.md | 4-step method, "wait for OK" gates, versions rule | superseded by SKILL.md + 01_WORKFLOW |
| claude-animated-shorts (+ -main) | ref / dup | original source of the 2D-cards-in-3D idea and the ink look; bridge formula in 02_STORY | code already contained in animated-shorts-kit; `-main` copy merged |
| claude-3d-animated-shorts (+ -main) | module | RicksClips view data and 8 beats (02_STORY); 3D characters → `modules/3d-characters.md` | `-main` copy merged |
| threejs-skills-main | ref | r160→r186 change notes, cited in 07_LOOK for a future upgrade | no code needed by the core |
| skills-main (official Remotion skills) | ref | Remotion rules followed in code (no Math.random, frame-driven only) | installable separately with `npx remotion skills add` |

## Modules
| Item | Module | Notes |
|---|---|---|
| claude-stickman-shorts-main, stick-figure-shorts-main, Stick3D-Pack, aitrends-2d-studio.plugin, Stickman-Studio-main | stickman.md | Stick3D-Pack "(1)" copies merged into one; QA lists folded into 06_CHECKS |
| StykAnimate-App-main | stickman.md | GPL-3.0: separate desktop app only, no code copied |
| WhatIf, what-if-animation-main, What IF (Prompts).docx | what-if.md | second-person hook variant in 02_STORY |
| RobbiSkill, WarExplained, reachmora-2d-longform (+ 2 zips in 2D-Animation*), explainer-video-skills-main, Untitled document.pdf (finance), Historical_Stickman pdf | explainers.md | the two reachmora zips are the same kit → one entry |
| vox-director-main, vox-explainer-skill-main | vox-collage.md | paid image/video APIs; costs listed in the module |
| bang-motion-main, claude-remotion-skill (+ -main), remotion-claude-skill-main, remotion-shorts-skill-main, remotion-captions-themes-main, animation-styles-main, claude-animation-skills-main | motion-graphics.md | caption styles rc/pop/clean in Video.tsx inspired by these (own code); remotion-shorts-skill's auto-posting NOT used: the user uploads |
| claude-shorts-main, OpenChatCut-main, video-talkcraft-main | editing.md | OpenChatCut AGPL-3.0 and video-talkcraft PolyForm Noncommercial: separate tools only |
| claude-blender-skills-main, in-this-town-kit, make-short (Blender part) | blender.md | Blender 5.x + GPU |
| 3D stick figure master prompt.docx, STICKMAN SURVIVAL VIDEO ENGINE.pdf, PROMPT 1 OF 2 .pdf, AI Cartoon Step by Step, Make Animated Films With Claude, prompt for zip folder claude code.docx | prompt-routes.md (+ tutorials as background) | PROMPT 1 OF 2 is missing its second half: the route says so instead of inventing it |

## Not merged
| Item | Why |
|---|---|
| CATALOG.md | indexes `~/.claude/animator-lib` on the PC, not this folder |
| awesome-agent-skills-main, awesome-claude-video-skills-main, awesome-video-skills-main | link lists only |

## Conflict decisions
| Conflict | Decision | Why |
|---|---|---|
| Music bed -6 dB (cartoon-short) vs -14 dB (inkbeat, ask-kit references) | -14 dB, `--bed-db` to change | voice intelligibility on phone speakers; two of three sources measured it |
| SFX level | peak 0.4× voice peak | inkbeat measurement; keeps hits audible without clipping the master |
| Film grain (some styles) vs none (inkbeat) | none | grain changes every frame → codec smears it and flicker QA fails |
| Length 30-60 s (Rick's) vs 45-65 s (ask-kit) | 45-65 s default, 30 s allowed | ask-kit data from its own 16-35 M view shorts |
| One caption style vs many | 4 styles (`rc` default) | different series need different looks; default from the best-performing reference |
| Engine versions | R3F 8 / React 18 / three 0.170 | the only stack where the full kit is tested end to end |
| Auto-posting (remotion-shorts-skill) | removed | the user uploads; nothing is published by Claude |

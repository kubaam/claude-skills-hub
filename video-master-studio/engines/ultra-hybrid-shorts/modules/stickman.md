# Module: stick figures (2D SVG, 2D-in-3D, series formats)

Sources merged: `claude-stickman-shorts-main` (MIT, "You Decide" series), `stick-figure-shorts-main` (no licence),
`Stick3D-Pack` (no licence; every file is duplicated as "(1)", same content), `aitrends-2d-studio.plugin`
(no licence), `Stickman-Studio-main` (Python app, no licence), `StykAnimate-App-main` (GPL-3 desktop app),
`STICKMAN SURVIVAL VIDEO ENGINE.pdf`, `Historical_Stickman_Video_Instructions.docx.pdf`, `3D stick figure master prompt.docx`.

## Three sub-styles
| Sub-style | Look | Best source to run |
|---|---|---|
| Plain 2D stickman | white round head (r 62 px), 7 px ink outline, dot eyes, brows carry the mood, 9 px single-line limbs; dark desaturated sets + one motivated light + the hero's costume colour as the only saturated hue | `stick-figure-shorts-main` (Remotion SVG, 16:9 default) |
| Stick-in-3D | thick bean body, thin stick limbs, big head and eyes, in a stylised 3D toon world with ink outlines | `Stick3D-Pack` (Remotion + three.js, 720x1280) or the CORE engine with stick-limbed LOOKS |
| Rim-lit cinematic | black stick figures with glowing rim light in moody 2.5D sets, 5 looks (Cinematic Dusk, Midnight Blue, Golden Hour, Neon Noir, Soft Storybook) | `aitrends-2d-studio.plugin` (install as a plugin) |
| Interactive "You Decide" series | Part 1 / Part 2 story shorts with a choice at the end | `claude-stickman-shorts-main` |

## Rules worth keeping for ANY stickman video
- Animation first: every idea is acted out by characters, props, light and camera; facts are never put on a card
  (stick-figure-shorts). The only always-on text is plain subtitles (core caption style `clean`).
- Never: fact cards, full-screen typography, chips, stamps, meters, floating labels, title cards ("AI slop").
- Real physics, no cheating (Stick3D-Pack): feet on a surface with a shadow; walk phase = distance travelled (no foot
  sliding); jumps = anticipation squash -> stretch -> landing squash; objects held, never glued.
- Acting is the product: a full-body vocabulary per emotion (nervous: sweat drops, darting pupils, hunch, gulp;
  shock: anticipation -> jump back -> hands to head). Tremble only on tense beats.
- Creative freedom: per scene write 3 visual ideas, pick the most unexpected one that serves the words; adjacent scenes
  must not share layout, camera move or transition (keep a ledger).
- SFX sparse and quiet (< 8 per 20 s), -14 dB under the voice.
- Survival/history series (PDF engines): original stories only, non-graphic, no real tragedies; clothing follows
  season and weather; colour mood follows weather and time of day.

## What the core took from here
Yaw-only billboards, the door rule, sparse SFX, the `clean` caption style, the creative-freedom ledger idea
(05_AGENT_TEAM contract), "no frozen hold" checks.
StykAnimate (GPL-3) and Stickman-Studio are hand-animation apps: useful for the user to pose a figure manually, never
copied into this kit.

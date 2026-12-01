# Module: motion graphics, art styles, captions

Sources merged: `bang-motion-main` (MIT; HTML motion design, written in Indonesian), `claude-remotion-skill`
(= `claude-remotion-skill-main`, duplicate; MIT), `remotion-claude-skill-main` (no licence), `remotion-shorts-skill-main`
(MIT; vertical text shorts + posting), `animation-styles-main` (MIT; 39 styles of one 5 s film),
`claude-animation-skills-main` (MIT; map routes and reel animations, HyperFrames), `remotion-captions-themes-main`
(MIT; npm caption themes), `skills-main` (MIT; official Remotion agent skills), `threejs-skills-main` (MIT; three r186
knowledge), `Make Animated Films With Claude_ Every Prompt.docx` (Remotion setup tutorial).

## Rules worth keeping (all merged into the core where they apply)
- It is a video, not slides: one continuous world and camera; new information = a new visual response; lists become
  visuals, not three tiles (bang-motion).
- Deterministic or dead: every animation from `useCurrentFrame()`; CSS animations/transitions are forbidden in
  Remotion (they flicker in render) (remotion skills, claude-remotion-skill).
- Motion layering: primary action + secondary follow-through + tertiary breathing; springs over linear; 50-120 ms
  staggers (remotion-claude-skill).
- Style is born from the theme, not the starter: write a style brief before code; two projects must differ in skin AND
  structure (bang-motion).
- Text-heavy shorts: every scene timed to reading speed, every word clear of the app's own buttons and captions
  (remotion-shorts-skill safe zones).
- Six-beat micro story for 5 s films: comes in -> gets ready -> main action -> result grows -> finishes and leaves ->
  aftermath (animation-styles).
- Three.js API drift r160 -> r186: RGBELoader -> HDRLoader, Clock -> Timer, PostProcessing -> RenderPipeline. Check
  `threejs-skills-main` before writing three code for a newer three version.

## What the core took
Caption styles `pop` and `clean` next to `rc`; the deterministic-frame rule (LESSONS 4); the official Remotion skills
are recommended for any Remotion question: `npx remotion skills add` inside `code/`.

## Running it
| Want | Run |
|---|---|
| promo / opener / kinetic type as one index.html | `bang-motion-main/` |
| motion-graphics clips in Remotion | `claude-remotion-skill/` |
| text/stat/list shorts + optional posting | `remotion-shorts-skill-main/` (posting only after the user says yes) |
| one idea in 39 art styles | `animation-styles-main/` (`npm run list`, `npm run render -- 33`) |
| map routes, reel animations | `claude-animation-skills-main/` (macOS/Linux) |
| fancy caption themes | `npm install remotion-captions-themes` in `code/` (MIT; peer deps react/remotion) |

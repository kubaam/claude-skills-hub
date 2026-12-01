# Modules: every other kit in FIND MORE, as optional styles and routes

The core engine (`code/`) makes ONE format: flat 2D characters in a 3D toon world, Three.js + Remotion, 45-65 s
vertical story shorts. Everything else in FIND MORE runs on other engines (pure SVG Remotion, Blender, Python/skia,
paid image/video APIs, desktop apps). Merging those engines into one project would break all of them, so each one is a
**module**: the rules that make it work (in our own words, with the numbers), what the core already took from it, and
how to run the original when the user wants that format.

How to use: when the user asks for a format that is not the core one, open the matching module, say which route it is
and what it needs (tools, accounts, costs), and follow it. Original kits stay in `C:\Users\jakub\Desktop\FIND MORE\`
(paths below are relative to that folder). Licences matter: MIT kits may be copied with their notice; AGPL/GPL and
non-commercial kits are used as separate tools only; kits with no licence are the user's private material and are
only described here, never redistributed.

| Module | Format | Engine | Cost | File |
|---|---|---|---|---|
| Core | 2D cards in a 3D toon world, 45-65 s, 9:16 | Remotion + R3F (this kit) | free | `../SKILL.md` |
| 3D characters | real 3D toon characters (RicksClips-like, inkbeat family) | three.js / R3F | free | `3d-characters.md` |
| Stickman | stick figures: 2D SVG, 2D-in-3D, survival/history series | Remotion SVG / R3F / Python app | free (+ElevenLabs opt.) | `stickman.md` |
| What If | second-person "What if you..." episodes, 15 s - 15 min | Remotion SVG / Three.js | free (+ElevenLabs opt.) | `what-if.md` |
| Explainers + documentary | diorama explainers, war history, finance cartoons, long-form 2D | Remotion / Python skia / Google Flow | free / Flow credits | `explainers.md` |
| Vox collage | paper-collage editorial explainers | image + video AI APIs + ffmpeg | paid API | `vox-collage.md` |
| Motion graphics + styles | kinetic type, promos, 39 art styles, reel animations, caption themes | Remotion / HTML / HyperFrames | free | `motion-graphics.md` |
| Editing + repurposing | long video -> clips, agent video editor, talking-head motion | Python + Remotion / desktop app | free (licence limits) | `editing.md` |
| Blender | painted Blender worlds, Roblox-like town, realistic shots | Blender 5.x | free (GPU) | `blender.md` |
| Prompt routes (no code) | ChatGPT / Google Flow prompt packs | chat + Flow | Flow credits | `prompt-routes.md` |

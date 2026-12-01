# 3D Three.js / R3F / WebGL / GLSL (2D-in-3D Toon, Normal+Depth Ink, Shaders)

- **Domain ID**: `3d-threejs`
- **Consolidated Guides**: `3` focused markdown guides (distilled from `1553` raw docs across `88` repos)
- **Curated Production Templates**: `12` best-of-all templates in `templates/3d-threejs/`

## Quick Query
```bash
python scripts/query_skill.py "<keyword>" --domain 3d-threejs --snippet
```

## Consolidated Domain Guides
- [`2d-in-3d-toon-pipeline.md`](2d-in-3d-toon-pipeline.md) — 9 top-scored deduplicated sections (42 KB)
- [`shaders-and-postfx.md`](shaders-and-postfx.md) — 11 top-scored deduplicated sections (45 KB)
- [`cameras-and-r3f.md`](cameras-and-r3f.md) — 11 top-scored deduplicated sections (44 KB)

## Top Curated Templates & Code Recipes
- [`templates/3d-threejs/01_craft-forms.js`](../../templates/3d-threejs/01_craft-forms.js) — craft-forms.js (`54 lines`, from `viettranx`)
- [`templates/3d-threejs/02_engine.js`](../../templates/3d-threejs/02_engine.js) — Shared render core: renderer, camera, HDR post stack, frame loop. (`213 lines`, from `VisualxIntelligence`)
- [`templates/3d-threejs/03_parallax.js`](../../templates/3d-threejs/03_parallax.js) — Photo parallax: one photo, rebuilt as depth meshes, filmed with a moving camera. (`167 lines`, from `VisualxIntelligence`)
- [`templates/3d-threejs/04_harness3.js`](../../templates/3d-threejs/04_harness3.js) — 「真实感开关」的 three.js 外壳。原版的外壳是给片元着色器用的，这里换成网格场景，约定不变： (`164 lines`, from `syydaniel`)
- [`templates/3d-threejs/05_world.js`](../../templates/3d-threejs/05_world.js) — world.js: the 3D side of storyreel. Builds sets and characters, and draws any frame of a timeline. (`259 lines`, from `playlikeboy`)
- [`templates/3d-threejs/06_macro.js`](../../templates/3d-threejs/06_macro.js) — Three.js r181 (licencia MIT) desde CDN, con versión exacta. (`371 lines`, from `henderbastidasv-roofer`)
- [`templates/3d-threejs/07_scenes_a.js`](../../templates/3d-threejs/07_scenes_a.js) — } from '/engine/core.js'; (`410 lines`, from `SunandBean`)
- [`templates/3d-threejs/08_building-kit.js`](../../templates/3d-threejs/08_building-kit.js) — building-kit.js - the shared vocabulary of Emberfall: curled-eave roofs, timber-framed walls, (`109 lines`, from `viettranx`)
- [`templates/3d-threejs/09_studio.js`](../../templates/3d-threejs/09_studio.js) — The shared studio every explainer scene stands in: one renderer, a softbox environment for the (`477 lines`, from `ctskool`)
- [`templates/3d-threejs/10_materials.js`](../../templates/3d-threejs/10_materials.js) — Shared materials and small builders. (`108 lines`, from `codewithsiddique-04`)
- [`templates/3d-threejs/11_framing.ts`](../../templates/3d-threejs/11_framing.ts) — Framing checks for a vertical short: safe area, head size, cut-off foreground blobs. (`328 lines`, from `alifmahmudashik`)
- [`templates/3d-threejs/12_07-lidar.js`](../../templates/3d-threejs/12_07-lidar.js) — uniform float uTime, uR, uD, uBase, uSeam, uGP, uGH, uSz, uGain, uZB; (`236 lines`, from `nocodehack`)


## Production Recipe (agent 05)
1. Scaffold: `python scripts/scaffold_project.py projects/<slug> --engine 3d-studio --platform shorts --duration 30 --style dusk` (bundles `studio_engine.mjs`).
2. Build the scene on `StudioPostFX` + `setupStudioLighting` (PCFSoftShadowMap, PMREM environment) + procedural PBR maps; 2D cards yaw-only with ground shadow blobs.
3. Drive everything from `window.renderFrame(f)` / `seek(f / fps)`; no `requestAnimationFrame` or `clock.getDelta()`.
4. Stills: `node render.mjs --preview-stills` → `python scripts/sheet.py work/preview_stills --out work/stills_sheet.jpg` (G4).
5. Render: `node render.mjs` → `work/video_muted.mp4` (BT.709, `+faststart`, no audio).

## Quality Gates (measurable)
| # | Check | PASS |
|---|---|---|
| 1 | Time-based APIs in render path | 0 |
| 2 | Post chain order (MSAA → bloom → ACES + grade → output) | present |
| 3 | Untextured hero materials | 0 |
| 4 | Ink widths near / mid / far | 3.4 / 2.8 / 2.2 px ± 0.3 |
| 5 | Frame count | = duration × fps exactly |
| 6 | First visual change / longest static | ≤ 0.5 s / ≤ 4 s |
| 7 | Hero size per still | ≥ 15 % |

## Viral Rules (from [`modules/viral/VIRAL.md`](../viral/VIRAL.md))
- Camera is already moving at frame 0 (micro-creep ≥ 3 %) — never a static establishing wide (VIRAL.md §2 C0, §9).
- Use camera grammar as interrupts: push-in on the reveal, whip-pan to a new location, crash-zoom on the punchline (§3).
- Light the share-trigger shot differently (rim/colour shift) so it reads as the peak (§4).
- Loop: last camera pose = first camera pose (§5 Recipe 2).

## Anti-Patterns — NEVER
1. Real-time screen capture instead of deterministic per-frame capture.
2. Raw ungraded WebGL or `MeshBasicMaterial` heroes.
3. Splitting `#include <fog_*>` lines in custom GLSL.
4. Telemetry/HUD boxes on story or comedy Shorts.
5. Side-by-side staging of 3+ actors in 9:16 (use Z-depth).

## Worked Example
*2D-in-3D toon Short "The bridge that sang", 32 s, golden preset.*
- 9 shots; s01 starts with a 6 % push-in on the swaying bridge; whip-pan interrupts at 7.8 s, 15.1 s, 23.4 s.
- G4: 9 stills, ink widths within tolerance, hero ≥ 19 % → PASS; render 960 frames → `work/video_muted.mp4`.

# 2D Animation (Stickman, Bean-Head Cartoon, Hand-Drawn, Pixel, Stop-Motion)

- **Domain ID**: `2d-animation`
- **Consolidated Guides**: `4` focused markdown guides (distilled from `966` raw docs across `81` repos)
- **Curated Production Templates**: `12` best-of-all templates in `templates/2d-animation/`

## Quick Query
```bash
python scripts/query_skill.py "<keyword>" --domain 2d-animation --snippet
```

## Consolidated Domain Guides
- [`stickman-and-rigs.md`](stickman-and-rigs.md) — 13 top-scored deduplicated sections (45 KB)
- [`cartoon-and-handdrawn.md`](cartoon-and-handdrawn.md) — 20 top-scored deduplicated sections (44 KB)
- [`pixel-and-stopmotion.md`](pixel-and-stopmotion.md) — 35 top-scored deduplicated sections (46 KB)
- [`styles-and-palettes.md`](styles-and-palettes.md) — 12 top-scored deduplicated sections (42 KB)

## Top Curated Templates & Code Recipes
- [`templates/2d-animation/01_engine.js`](../../templates/2d-animation/01_engine.js) — 05-cel-boil — hand-inked cel drawing engine (Canvas2D). (`326 lines`, from `VisualxIntelligence`)
- [`templates/2d-animation/02_cinema.ts`](../../templates/2d-animation/02_cinema.ts) — Camera, transition and atmosphere helpers for film-style scenes. (`275 lines`, from `mografy`)
- [`templates/2d-animation/03_kit.js`](../../templates/2d-animation/03_kit.js) — a heat colormap, soft sprites, camera keyframes, GPU particles, water molecules, server racks and a data hall. (`297 lines`, from `logitsolutionsai`)
- [`templates/2d-animation/04_film.js`](../../templates/2d-animation/04_film.js) — Original Journey to the West animation. Paper and loaded-brush helpers adapted (`285 lines`, from `GODGOD126`)
- [`templates/2d-animation/05_film.js`](../../templates/2d-animation/05_film.js) — let perfStart=0,perfPaints=0,perfCounts=Array(6).fill(0),perfRenderMs=Array(6).fill(0); (`282 lines`, from `GODGOD126`)
- [`templates/2d-animation/06_kresby_kancelar.ts`](../../templates/2d-animation/06_kresby_kancelar.ts) — Knihovna kreseb (viz KNIHOVNA.md): BRAIN, ESTROGEN, the door's face, props and info cards. (`215 lines`, from `panctverec`)
- [`templates/2d-animation/07_editorial.ts`](../../templates/2d-animation/07_editorial.ts) — word, and a window that opens out of a line onto a picture or a product screen. Calm, printed, confident. (`260 lines`, from `mografy`)
- [`templates/2d-animation/08_util.js`](../../templates/2d-animation/08_util.js) — Shared helpers: math, easing, seeded random, canvas textures, materials. (`92 lines`, from `Fryingcasie`)
- [`templates/2d-animation/09_giris.js`](../../templates/2d-animation/09_giris.js) — tohumlu rastgele (`132 lines`, from `leodavincs`)
- [`templates/2d-animation/10_core.js`](../../templates/2d-animation/10_core.js) — Football Cartoon Studio — core helpers (math, easing, keyframes, drawing primitives). (`109 lines`, from `nikolajtodorovic1-lab`)
- [`templates/2d-animation/11_pen.ts`](../../templates/2d-animation/11_pen.ts) — READ-ONLY CORE MODULE — do not read or edit during normal short production. (`208 lines`, from `pastoral`)
- [`templates/2d-animation/12_draw.js`](../../templates/2d-animation/12_draw.js) — Drawing primitives: flat-fill shapes + constant-pixel-width ink outlines. (`287 lines`, from `rendergoblin-112`)


## Production Recipe (agent 03)
1. Scaffold: `python scripts/scaffold_project.py projects/<slug> --engine 2d-canvas --platform shorts --duration 30 --title "<title>"`.
2. Fill `bible.md` Cast Table (40-60 words per character with exact hex colours) and copy the timing from `work/words.json` into `shots.json` (one beat ≤ 4 s).
3. Build characters with the Anti-Cheap-Art floor: 2-tone cel shading, rim light, bent limbs, eye catchlights, 6-shape phoneme mouth, `idle(f, seed)` breathing, blinks every 2.5-4.5 s.
4. Make every value a pure function of frame `f`; random = `mulberry32(seed)`; one static paper tile.
5. Stills gate: `node render.mjs --preview-stills && python scripts/sheet.py work/preview_stills --out work/stills_sheet.jpg` → review with agent 10 (G4).
6. Full render: `node render.mjs` → `work/video_muted.mp4`; hand to 08 for the master.

## Quality Gates (measurable)
| # | Check | PASS |
|---|---|---|
| 1 | Non-deterministic APIs (`grep -nE "Math.random\|Date.now\|requestAnimationFrame"`) | 0 hits |
| 2 | Same frame rendered twice | md5 identical |
| 3 | Frozen spans (`qa_check.py`) | 0 ≥ 0.4 s |
| 4 | First visual change | ≤ 0.5 s |
| 5 | Longest static composition | ≤ 4 s (vertical) |
| 6 | Hero size in every still | ≥ 15 % of frame |
| 7 | Lip-sync offset vs `words.json` | ≤ ± 2 frames |
| 8 | Squash / stretch / anticipation | 12-18 % / 8-15 % / 2-4 frames |

## Viral Rules (from [`modules/viral/VIRAL.md`](../viral/VIRAL.md))
- Frame 0 shows the character mid-action or the visual anomaly (VIRAL.md §2 C0 thumb-stop, §9 failure pattern "slow start").
- Plant the re-watch detail in shot 1 and echo the composition in the last shot (§5 Recipe 1/2).
- The share-trigger moment gets the biggest expression change + hold of 0.6-1.0 s on the face (§4).
- Each narrative interrupt gets a pose change or punch-in plus an SFX cue (§3 catalog).

## Anti-Patterns — NEVER
1. Straight-line stick limbs, flat unshaded circles, or MS-Paint faces.
2. Re-randomizing textures per frame (boil/flicker).
3. A character standing perfectly still ≥ 0.4 s.
4. Text or faces in the caption band (y 1320-1420) or the bottom 420 px.
5. Rendering the full video before G4 stills are approved.

## Worked Example
*"Why cats always land on their feet" — Shorts, 28 s, 3.8 wps (≈ 106 words).*
- `shots.json`: s01 0-2.6 s cat mid-fall upside-down, punch-in at 0.3 s (`interrupt: punch-in`, `sfx: whoosh`); s02 2.6-6.0 s slow-mo twist with motion arcs; … s08 24.5-28 s cat lands, same framing as s01 (`loop: true`).
- G4: 8 stills, hero 22-41 % of frame, 0 clipped text → `SHEET: PASS`.
- Render → `work/video_muted.mp4` 28.0 s, 840 frames, 0 audio streams.

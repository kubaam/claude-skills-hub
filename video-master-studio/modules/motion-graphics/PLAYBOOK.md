# Motion Graphics (HyperFrames HTML/GSAP, Remotion TSX, Kinetic Type, Lottie)

- **Domain ID**: `motion-graphics`
- **Consolidated Guides**: `3` focused markdown guides (distilled from `2158` raw docs across `107` repos)
- **Curated Production Templates**: `12` best-of-all templates in `templates/motion-graphics/`

## Quick Query
```bash
python scripts/query_skill.py "<keyword>" --domain motion-graphics --snippet
```

## Consolidated Domain Guides
- [`remotion-patterns.md`](remotion-patterns.md) — 10 top-scored deduplicated sections (44 KB)
- [`hyperframes-gsap.md`](hyperframes-gsap.md) — 9 top-scored deduplicated sections (45 KB)
- [`kinetic-type-and-ui.md`](kinetic-type-and-ui.md) — 10 top-scored deduplicated sections (42 KB)

## Top Curated Templates & Code Recipes
- [`templates/motion-graphics/01_UiStripAwayOutro.tsx`](../../templates/motion-graphics/01_UiStripAwayOutro.tsx) — ui-strip-away-outro —— framer-ai 33–36.5s (`357 lines`, from `howznguyen`)
- [`templates/motion-graphics/02_fx.tsx`](../../templates/motion-graphics/02_fx.tsx) — loadBangers("normal", { weights: ["400"], subsets: ["latin"] }); (`303 lines`, from `nispa`)
- [`templates/motion-graphics/03_kit.tsx`](../../templates/motion-graphics/03_kit.tsx) — Papercut kit: every prop is paper (grain + rough cut edge + drop shadow), shading is stacked (`220 lines`, from `0xS4N4TG`)
- [`templates/motion-graphics/04_Problem.tsx`](../../templates/motion-graphics/04_Problem.tsx) — frame ("Or..."). Hard cuts on purpose; every cut keeps pushing in, and the avatar reacts on each one. (`189 lines`, from `howznguyen`)
- [`templates/motion-graphics/05_HeartAI.tsx`](../../templates/motion-graphics/05_HeartAI.tsx) — OffthreadVideo, (`717 lines`, from `liangdabiao`)
- [`templates/motion-graphics/06_kit.tsx`](../../templates/motion-graphics/06_kit.tsx) — Danger series (D1-D5) shared kit: the new camera language and the overlays. (`110 lines`, from `Nova0x2`)
- [`templates/motion-graphics/07_Templates.tsx`](../../templates/motion-graphics/07_Templates.tsx) — generated-by: gemini-ultra (`574 lines`, from `oddlyprovenai`)
- [`templates/motion-graphics/08_Main.tsx`](../../templates/motion-graphics/08_Main.tsx) — Main.tsx (`79 lines`, from `dxawdc`)
- [`templates/motion-graphics/09_lottieValidation.ts`](../../templates/motion-graphics/09_lottieValidation.ts) — Read animation JSON without extracting remote archive paths onto the filesystem. (`107 lines`, from `heygen-com`)
- [`templates/motion-graphics/10_Overlays.tsx`](../../templates/motion-graphics/10_Overlays.tsx) — Top HUD: day/time/location left, countdown right. Countdown is in seconds (ticks down live). (`245 lines`, from `boboiday`)
- [`templates/motion-graphics/11_camera.tsx`](../../templates/motion-graphics/11_camera.tsx) — motion blur: a smooth zoom smear (`563 lines`, from `0xS4N4TG`)
- [`templates/motion-graphics/12_theme.tsx`](../../templates/motion-graphics/12_theme.tsx) — ===== Design tokens (optimistic / scientific / premium) ===== (`142 lines`, from `Vibetool`)


## Production Recipe (agent 06)
1. Define tokens (`tokens.json`: palette hex, 1-2 font families, radii, easing curves).
2. Build compositions: HyperFrames (paused GSAP timeline on `window.__timelines`, seek via `window.seek(t)`) or Remotion (`useCurrentFrame()` + clamped `interpolate()`).
3. Sync kinetic words to `work/words.json` onsets (± 2 frames).
4. Audit layout per shot → `work/bbox_audit.json` (0 overlaps, all boxes inside x 60-1020 / y 220-1500 on 9:16).
5. Stills → `python scripts/sheet.py work/preview_stills --out work/stills_sheet.jpg` (G4); then render muted `work/video_muted.mp4`.

## Quality Gates (measurable)
| # | Check | PASS |
|---|---|---|
| 1 | rAF / CSS transitions / setTimeout in render path | 0 |
| 2 | Overlapping text boxes | 0 |
| 3 | Hero / body / floor type size (1080 w) | 80-140 / ≥ 44 / ≥ 30 px |
| 4 | Words on screen at once (vertical) | ≤ 7 |
| 5 | Text contrast ratio | ≥ 4.5:1 |
| 6 | Ease in/out duration @ 30 fps | 6-15 frames, no linear position tweens |
| 7 | First change / longest static group | ≤ 0.5 s / ≤ 4 s |

## Viral Rules (from [`modules/viral/VIRAL.md`](../viral/VIRAL.md))
- The hook number/claim slams in by 0.3 s at hero size (VIRAL.md §2 C0-C1).
- Caption interrupt: one oversized word on every narrative interrupt (§3 "caption interrupt").
- Punchline gets its own full-screen card — the screenshot-able share moment (§4 Template 1).
- Final card visually rhymes with the first for the loop (§5).

## Anti-Patterns — NEVER
1. Slideshow: static card → identical fade → static card.
2. More than 2 font families or system-default fonts.
3. Unclamped `interpolate()` that lets elements leak outside their span.
4. Text in the caption band (y 1320-1420) when 09 burns captions.
5. White text on bright footage without a shadow/plate.

## Worked Example
*Kinetic-type Short "You spend 4 years on your phone", 22 s.*
- s01 0-1.8 s "4 YEARS" slams at 128 px with scale overshoot 1.12 → 1.0 in 8 frames + impact SFX cue.
- 6 mask-wipe transitions, max 6 words on screen, `bbox_audit.json` 0 overlaps → G4 PASS.

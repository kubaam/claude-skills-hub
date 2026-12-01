# Look: basic toon + the premium post layer

animated-shorts-kit shipped only the BASIC look (flat toon ramp, one light rig, plain sky) and said the premium layer
(ink outlines, grading, AO, bloom, DOF) was a separate paid kit. ULTRA-HYBRID fills that gap with the MIT post chain
from inkbeat-shorts, adapted to this engine's flat 2D character cards.

## What renders a frame
1. Basic toon world: `engine/look/look.ts` (3-step toon ramp, warm key sun ~40 degrees up from the front-side, cool
   sky fill, a little ambient; faces stay white). Keep the key direction the same in every shot.
2. Post chain (`engine/post/`, wired in `engine/render/Video.tsx`), every frame:
   colour pass (HDR, MSAA 4) -> normal+depth pass -> edge pass (depth 2nd derivative + normal creases) -> ink ->
   DOF (golden-angle gather) -> bloom (prefilter + 7-level chain) -> grade (exposure, contrast, lift/gamma/gain,
   saturation, split tone) -> vignette -> dither.
3. Character cards (alpha-tested planes on the NOINK layer) are drawn into the depth pass as camera-facing masks:
   DOF keeps them sharp at their own distance and the ink pass adds only their silhouette (their drawn plum outline
   stays the main line). Anything with `userData.outline = false` is skipped by the ink.

## Choosing the look (story `look.ts`)
```ts
export const POST = [[0, 'day'], [21.4, 'golden'], [38.0, 'night']] as const;  // [start s, look]
export const POST_TWEAK = null;        // or e.g. {grade: {saturation: 1.2}, outline: {widthPx: 3.6}}
export const CAPTIONS = 'rc';          // 'rc' | 'pop' | 'clean' | 'off'
```
| Look | Use it for | Character |
|---|---|---|
| day | normal story time | clean blacks, white faces, gentle plum shadows |
| golden | decline, drama, the turn | warm highlights, magenta shadows, bigger sun bloom |
| night | explanation, "You see," beats | luminous ultramarine, warm practical halos |
| storm | disaster beats | darker, colder, harder |
| interior | lamp-lit rooms, close explanations | warm, shallow focus |
| dawn | the payoff / ending | pink-gold, soft bloom |
Rules: change looks on cuts or time jumps (with a FLASH), never mid-take. Light follows the acts (inkbeat): give every
act its own light. The basic `TOD` in look.ts still drives the world lights and sky; keep it consistent with POST.
Compare against the basic look any time with the `Basic` composition (render.bat option 3).

## Targets (merged; numbers from inkbeat, claude-3d-animated-shorts, this kit)
- Crisp, not milky: no grain, no haze on the subject, bloom only on practical light cores, mild DOF. Lifted, tinted
  blacks are fine; true black ink on top.
- Bright day frames: mean L* ~50-54 (inkbeat) / frame luma ~100-130 of 255 (3D kit). Faces are the brightest thing.
- Ink >= 2.5 % of the frame, coloured per mood (never neutral grey); characters heavier than the set.
- Warm against cool in every frame; shadows coloured, never grey.
- Saturated, one dominant hue per scene plus a complementary accent (Stick3D-Pack). The hero object gets the most light
  and the most detail.
- Every scene: 12-20 purposeful props, textured floor and walls, depth layering (foreground, subject, background).

## Tuning knobs (engine/look/premium.ts)
- `KIT.outline`: widthPx 3.2 (world ink at 1080 wide), depthThreshold 0.045, normalThreshold 0.3, jumpEdges 0.6
  (lower = fewer dotted lines on grazing floors), minPx 1.5 (no ink on sub-pixel sticks: kills twinkling).
- `DOF_PX_PER_CINF` 0.12 and `MAX_DOF_PX` 4: overall lens blur strength.
- Per look: `POST_LOOKS.<name>.grade` / `vignette` / `bloom`.
After any change: render 3 stills (day, golden, night) and look at them at full size before a full render.
More: `references/inkbeat/look-and-ink.md` (the full ink and grade notes, MIT).

## Engine upgrade note
The core is pinned to three 0.170 / R3F 8 / React 18 (tested). Before upgrading to three r186 / R3F 9 / React 19
(inkbeat's stack), read `threejs-skills-main` in FIND MORE (r160 → r186 changes: colour management, shadow and
toon-material changes) and re-run gates, stills and the flicker check on `01_example`.

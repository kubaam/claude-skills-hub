# direction-qa — Storyboards And Camera

> Consolidated best-of-all rules, numeric specs & code recipes (mined from `1711` domain files across `132` repos).

## 5.1 `story.ts`: camera
*Source: `fahniazz` | signal=38.4*

**a) Key blend: ease-in-out glides and real cuts.** This replaces the quartic `easeOut` inside `run()`. Keep `easeOut`
itself, because `snapEnd` uses it for the cable physics. Also replace the header comment (line 3) with: "continuous slow
push-ins; symmetric ease-in-out moves ~23 f (10 in / 10 out), peak ~15 px/f at 720p; big reframes are cuts".

```ts
/** reference camera ease: symmetric smootherstep. Peak speed = 1.875 x distance / dur, so keep dur >= 0.075 x distance (720p px) */
export const glide = (u: number) => { const x = clamp01(u); return x * x * x * (x * (6 * x - 15) + 10); };
type Key = { f: number; dur?: number; cut?: boolean; s: (f: number) => Partial<Cam> & { pos: V3; look: V3 } };
const run = (keys: Key[], f: number) => {
  let cur = full(keys[0].s(f));
  for (let i = 1; i < keys.length; i++) {
    const k = keys[i];
    if (f < k.f) break;
    cur = k.cut ? full(k.s(f)) : mix(cur, full(k.s(f)), glide((f - k.f) / (k.dur ?? 24)));
  }
  return cur;
};
```

Then apply the table in 2.2 to the keys:
- Moves of at most half a frame width (≤ 360 px) and at most 40 % zoom become `glide` with `dur` 18-40.
- Anything bigger becomes `cut: true`. For the boundary keys, simply delete the key that copies the previous shot's framing.

So that the move's fastest frame lands where the snap used to land, start each glide about `dur/2` earlier. This is a
judgment call: camera-to-word timing was not measured.

**b) Holds: push in instead of sliding sideways.** Use this in place of the lateral `drift(...)` on hold keys:

```ts
/** slow dolly toward the look point; the subject grows ~rate per frame.
 *  Reference quiet frames: 0.14 %/f median, 0.34 p75. Emphasis pushes: ~0.6 %/f for ~35 f (+22 %). */
const push = (pos: V3, look: V3, f: number, f0: number, rate = 0.0025): V3 => {
  const k = (1 - rate) ** Math.max(0, f - f0);
  return [look[0] + (pos[0] - look[0]) * k, look[1] + (pos[1] - look[1]) * k, look[2] + (pos[2] - look[2]) * k];
};
// e.g. shot 2: { f: 190, dur: 18, s: (f) => { const look: V3 = [0, 8, 8]; return { pos: push([10, 10.5, -42], look, f, 190, 0.002), look, fov: 42 }; } },
```

Rates:
- 0.0015-0.0035 on every hold.
- 0.006 for about 35 f on the punch words: "pride of the whole town", "starts bouncing", the bolt line, "the best drilled soldiers".

The push stops on an impact: cut, or end the key at the hit frame. On emphasis keys, set `roll` to ±0.06-0.14 rad
(3.6-8°) with `dur` ≥ 18. The current ±0.02-0.06 is fine on calm keys.

**c) Impacts: frame-alternating kicks, no float.** This replaces `SHAKES`, the `k` / `n()` float and the sine shake in
`camAt`:

```ts
// impact kicks (reference v14): image offset flips sign every frame, ~3 px at 720p per unit, gone in 7 f, roll +-0.23 deg per unit
const KICKS: [number, number][] = [[SNAP, 1], [DROP1, 1.6], [59.79, 0.5], [60.33, 0.5], [61.69, 0.7]];
const kickAt = (t: number) => {
  let a = 0;
  for (const [t0, g] of KICKS) {
    const n = Math.round((t - t0) * FPS);
    if (n >= 0 && n < 7) a += g * (n % 2 ? -1 : 1) * (1 - n / 7) ** 1.5;
  }
  return a;
};
export const camAt = (id: number, f: number): Cam => {
  const c = run(CAMS[id], f), a = kickAt(T(f));
  if (!a) return c;
  const d: V3 = [c.look[0] - c.pos[0], c.look[1] - c.pos[1], c.look[2] - c.pos[2]];
  const L = Math.hypot(...d), h = Math.hypot(d[0], d[2]) || 1;
  const m = (3 / 640) * Math.tan((c.fov * Math.PI) / 360) * L * a; // metres at the look distance for 3 px x a
  return { ...c, look: [c.look[0] - (d[2] / h) * m, c.look[1] + 0.6 * m, c.look[2] + (d[0] / h) * m], roll: c.roll + a * 0.004 };
};
```

**d) March cadence (optional, needs the sound agent).**
- **Option A**, closest to the reference (2.6 steps/s = 11.5 f per step):
  `export const MARCH_HZ = 1.3; export const marchPhase = (tau: number) => (((tau * MARCH_HZ) % 1) + 1) % 1;`
  - The deck bounce follows automatically, at 2.6 Hz.
  - Any footstep or stomp sound timed to 2 steps/s must be re-timed to `marchPhase` 0 and 0.5.
  - Together with the stride in 5.2, skating drops to within about ±5 %.
- **Option B**: keep 2 steps/s, the historical quick march. Use stride ×1.25 at stomp ≥ 1.35 (slide ≤ 7 %), and reframe
  shot 4 to a 3/4 front view, where the 28 % slide at stomp 1.0 does not read.

**e) Stable views for billboards (optional).** Pick front or side per key, not per frame, so a soldier never pops in the
middle of a glide:

```ts
/** frame at which the current key's move has finished; world.ts builds the CamInfo for viewOf() from c

*(truncated for brevity)*

---


## 7. Corrections to the graph
*Source: `VisualxIntelligence` | signal=36.0*

1. **launch-video-seams, "no cuts and no crossfades; one object always carries the eye across".** Contradicted a second time. 14 of 18 acclaimed films cut openly, at a corrected median of 14.2/min, 3.5× Skale's 4.0. What holds the cuts together is a constant world or layout (8 of 18: linear, raycast, notion3, figglass, opus, cursor, figmotion, mail), scale cuts on the element being read (8), chapter cards (cursor, mail, notion3), and cuts hidden in fills (gemini). 5 of 18 have no shared-element seam at all. Morph-only continuity is one register, built by the studios (comet, gemini, aimode) and by granola with wipes.
2. **"Nothing is linear" (the one easing law) applied to cameras.** linear's camera runs at constant velocity (1.2-5 % of frame per second, identical displacement every 0.25 s) and is cut mid-drift; apple's shots open mid-drift and accelerate. cursor mixes ease-out arrivals with accelerate-then-snap stops. Scope the exponential law to UI objects.
3. **"Motion after a cut: exponential-out".** Only 5 of 14 decay to ≤0.4 by 800 ms; 5 of 14 rise above 1.0 at 400 ms (cut to a still, readable frame and act within a beat: arc, figmotion, raycast, spline; or open mid-drift: apple). Median 0.58 at 800 ms.
4. **"No idle motion".** 10 of 18 put slow drift, creep or ambient light under holds (linear's camera is never at rest in a product shot; comet is 16.5 % still; gemini 9.7 %), and all read as premium. 0 of 18 float or pulse a UI object for decoration; cowork's pulses are real loading states, shown only while the agent works. Rewrite as: no decorative motion on UI objects; slow linear camera drift, real status motion and ambient brand light are allowed.
5. **"Blur is derived, never authored".** Velocity blur appears in 6; fast moves are rendered razor-sharp in 5 (mail ×2.4 in 5 frames; notion3 ×2.2 in 2 frames); optical focus is the reveal channel in 6 (linear depth of field and rows resolving from blur, granola cross-blur, gemini depth-of-field word cloud, framer rack focus, figmotion defocus through white, arc frosted dissolve).
6. **The Gotcha "stillness is the sign of quality" and the table's "frames nearly still 32 % / 64 %".** The corpus median is 32 %, but registers range from 17 % (continuous camera) to 49 % (product camera). Stillness is a register choice. What all 18 share is no aimless motion on UI objects.
7. **Zoom-through parameters "scale 1 → 1.18 / 0.92 → 1".** Acclaimed zoom-throughs fly to a full-frame fill (gemini ~0.4 s with most of the scale in the last 0.15 s; comet ~3 % → >100 % in 0.35 s; apple 0.8 s lens; figmotion 0.33 s white) and land the cut on the fill frame, whose colour becomes the next ground.
8. **"A damped spring, zeta = 1/3 … is the entire bouncy quality".** Visible overshoot appears in 3 of 18 (apple's toggle swell, cowork's ~2× mark overshoot, notion3's face). Keep it as HeyGen's system, not an industry norm.
9. **Seam catalogue is missing:** directional wipes that reverse for the ending (granola); a gradient-band wipe with a survivor (aimode); a luminance flip mid-motion (gemini); glyph-counter zoom-through (gemini); macro-to-context pull-back (apple); plane flattens into a control (apple); made-in-the-tool match cut (spline); scale cut on the same element (cowork); cursor-anchored punch cut (mail, notion3); cutaway card returning to the same framing (cursor); carousel rotated edge-on (comet); push through the product window (comet); wordmark into UI label (gemini); title ornament becomes the cursor (aimode); tile-to-pill dock (raycast); voice becomes text across a cut (raycast); cut on the result (linear); one colour ground per act (figmotion); a one-frame black blink (figglass); a 2-frame white flash before a cut (spline).
10. **"What the numbers look like" table.** Add this corpus: 14.2 cuts/min corrected, still 0.321, move 0.416 s, motion 0.58 at 800 ms after a cut.
11. **launch-video-sound, register B "the hits are clicks, 3-5 kHz, 10-20 dB under the bed, on every stepped reveal".** Only 2 of 18 have a UI foley layer (linear, raycast), and it sits at 1.45-2.5 kHz. raycast's clicks are level with the sub (median -1.4 dB) and stand 18-24 dB clear when the sub is pulled; linear's typing is ~4 dB over the sub, with Enter and Send at +9 to +14.5 dB. 14 of 18 have no separable click layer.
12. **"It is not a beat: nothing sits on a grid".** 13 of 18 run a beat or pulse track. Picture sync to it is optional: 7 lock stamps, cuts or act seams; 6 cut at chance. Rescope to "the pic

*(truncated for brevity)*

---


## 2026-11-16: EP4 bully_begged part B (shots 50-76, Blender agent B)
*Source: `Harishisonline` | signal=35.2*

- 2026-11-16 | CRT screen inserts showed only the top strip of the screen, the rest a dark slab (SERVER ERROR / code line unreadable) | shotlib.night_desk's EMPTY chair back (top z 4.1 at y 13.25) sits exactly on the sight line from a straight-on camera to the screen centre (z 4.05); the ep_lo BLOCKED guard only rays 1.5 from the lens, so no flag | hide 'ch_' in every desk insert without a sitter and back the camera off to ~7.8 at lens 40 so the 2.25-wide image fits the 9:16 width | ray from the camera to points down the screen face (probe) must hit crt_img, not ch_back
- 2026-11-16 | 'I opened the door wider': fist 0.5-0.9 off the knob (fixed mark) or 1.9 off (mo.walk with the door) | the outer knob travels 1.3 between 70 and 90 deg - out of R6 reach (~1.45) from any fixed mark; mo.walk keys the arms every frame and beat follow() | key the ROOT along porch harry_at(70) -> harry_at(90) with the door keys (eased ch.pose(loc=...)), follow(knob_out), and frame waist-up (MED) so the feet slide is out of frame | NOTOUCH clean, door swing visible
- 2026-11-16 | 'Grandpa stood behind me' (porch camera through an inward-opening door): Grandpa hidden by the door slab (hinge side) or the wall right of the opening, then by Harry's head | the open slab covers the hinge half of the doorway from outside; the deeper character lines up behind the near one at eye-level pitch | put the back character on the slab-free side of the sight line (check the line vs the slab segment) and raise the camera (pitch ~20, lens 50): depth turns into height, his face reads ABOVE the near character's shoulder | both faces in frame on the sheet
- 2026-11-16 | 'from the screen' MCUs at the bedroom desk: BLOCKED by bd_back, or maxd forced a 16-21 mm lens | the fitted MCU distance puts the lens behind the bedroom back wall (y 20) | hide the back wall + its dressing (bd_back, bd_bb, bd_wsb, bd_win, bd_wsky, bd_ps1, bd_brand) - they are behind/around the lens - and keep lens 35-40 | BLOCKED clean, no wide-angle distortion
- 2026-11-16 | 'CRT big in the foreground' 3/4 MCUs buried Ryan's face behind the case | the CRT body is 2.8 wide x 2.4 DEEP: any camera more than ~25 deg off the screen axis on the near side looks through the case | search yaw in the shot (first yaw whose rays to face + chest clear the case, then +6) with a long lens (60); or show the old computer in its own empty-chair insert | face visible beside the case
- 2026-11-16 | Ryan's face clipped white at the desk (MGR B11) | close frontal auto character rig + crt_glow area light 300 W 2 studs from the face | desk shots: night_rig(0.22) at night / 0.5 day (soft key), crt_glow 60 / 40 W | face mid-tones on the sheet, eyes + mouth crisp
- 2026-11-16 | OTS handover (books from Ryan to Harry): the books disappeared behind Harry's own arms from every OTS angle; a high OTS put the lens in the ceiling | in an OTS the receiver's two arms flank the prop | two-shot cheated open to the lens (Ryan rot -55, Harry rot 35, NO look_at), Ryan hold()s the stack, Harry's near hand follow()s an empty on the stack face that points away from the holder (local -Y) | NOTOUCH clean, both faces + books visible
- 2026-11-17 | (supersedes the 'film the knock from inside' line) Manager: a knock with no fist is an invisible key action | the knocker stood square in front of the door, so any lens that saw the fist on the door was beside/behind his arm | stand the knocker BESIDE the door (x +2.9 from its centre) and knock with the NEAR (left) hand; straight-on door camera, the cuff + fist enter from the frame edge, the body and head stay outside | 0 flags, 3 taps visible on the 2 fps strip
- 2026-11-16 | the visitor's face on a night porch rendered dark brown (lit only from straight above by the porch light), and the host's face in the doorway seen from the porch too (backlit by the hall) | a top-down porch light + a warm hall behind the doorway leaves both faces in shadow; the low 'night_rig' auto rig is too weak at MCU distance | porch(): 'pc_spill' warm AREA from inside the open door aimed at the visitor's face (320 W) + 'pc_inkey' from the porch-light side aimed at the doorway (900 W; 220 W was still 2 stops dark) | probe: face-region mean RGB 132/81/32 -> 184/131/89 (out/mgr/p41_cmp.jpg)
- 2026-11-16 | the look-dev still for 'porch at night' came out as an all-warm interior (S 0.57, B-R -46): no night, no visitor | the shot was framed from the porch straight INTO the warm hall | for a night-door still frame it from the v

*(truncated for brevity)*

---


## Round 2
*Source: `echris6` | signal=34.8*

The critic (v0 6, v1 7) said the slider never sold a comparison: each half hard-cut on its own (about 9 cuts in 6 s in v0), the seam only wandered between 30% and 70%, and v1's GTA 6 chip vanished during the main sweep. Changes:

**Defect fixed (v1 GTA 6 chip hidden for 1.2 s).** The opacity "yield" is gone. Each glass chip now uses an edge-anchored scale fit: `scale = clamp((room - 14 - 12) / w, 0.74, 1)`. The chip stays centred in its half while there is room. When its half narrows, it scales down and docks against the outer safe-zone edge (x 72 for GTA V, x 936 for GTA 6), always at least 14 px clear of the seam. Opacity only drops if even 74% can't fit, which never happens in the sample motion. Both chips are fully visible in every frame between their landing and the exit. The minimum is 0.74 rather than the critic's 0.8 so the GTA V chip also stays solid at the payoff.

**One held shot per side (biggest gap).** The plates are fast-cut montages. p10's side-on police car lasts only about 0.7 s, so no `start`/`loopAt` choice could hold one shot. I baked four single-shot clips into `assets/clips/`, cut from the shared plates and slowed with ffmpeg motion interpolation (`minterpolate`, mci/aobmc). They play smoothly at 30 fps with no doubled frames, and each lasts exactly 5.0 s, so neither side cuts at all:
- v0 GTA V: g01 0.00–2.50 s, the Los Santos street with the white SUV at the kerb, slowed 2.04×.
- v0 GTA 6: p09 0.10–4.07 s, a Vice City street with a police pickup charging the camera and flipping, slowed 1.29×. It rhymes with the GTA V side as a city street with an SUV and replaces p10, which has no shot long enough.
- v1 GTA V: g02 0.07–2.70 s, the sunset lifeguard tower, slowed 1.96×.
- v1 GTA 6: p01 0.50–2.23 s, the "The Keys" sign push-in, slowed 2.97×. It starts after the jet-ski trailer has cleared the frame.

Each bake also crops 4 px off the sides and 7 px off the top (a 0.7% zoom) to remove a 1–3 px light line at the top edge of the source plates. The `<video>` elements themselves stay at `object-fit: cover`, except for the deliberate v0 shift below. The loop-tail mechanism (`loopAt`) is gone because it is no longer needed.

**One payoff in the motion.** This replaces the more → less → home wander and drops the "more GTA V" sweep, since GTA V already fills the frame at t = 0. Timeline (5.0 s; it was 6.0):
1. 0.08–0.64 s: GTA 6 wipes in to the middle.
2. Hold until 1.5 s. The knob presses in at 1.34 s.
3. 1.5–2.1 s: a `power3.inOut` sweep to the payoff.
   - v0 seam y = 450, so GTA 6 fills 77% of the frame. The critic suggested 420; 450 keeps the 96 px knob 40 px clear of the GTA V card.
   - v1 seam x = 310, so GTA 6 fills 71%. The critic suggested 240; that would squeeze the GTA V chip below a legible size inside the x ≥ 72 safe zone.
4. Hold the reveal for 0.9 s, then settle home by 3.6 s. The knob releases with `back.out`.
5. Labels leave at 4.36 s and the seam retracts from 4.46 to 4.88 s. The first and last frames are both full-frame GTA V.

Hero time is 2.5 s, the middle of the reveal hold.

**v0 framing.** The GTA 6 footage is slid down 360 px (`afterShift`, applied as `translateY`, with `data-layout-allow-overflow` on that video), so its subject centres in the lower half instead of showing smeared road. The seam never rises above y 450, so the shifted video's top edge (y 360) never shows.

**v1 material.** The glass is now `rgba(14,14,20,.80)` with `blur(22px) saturate(1.0)`, so both chips read as the same neutral smoke on the sunset and on the sky. The chip name is 92 px (was 104) and the year 28 px, so the GTA V chip fits the payoff band.

**Knob (both variants).** The stock white disc is replaced with a 96 px ink-navy (#1F202B) puck:
- white chevrons;
- `inset 0 0 0 1px rgba(255,255,255,.14)` hairline, plus a 3 px white outer ring that ties it to the white seam;
- the same contact shadow plus soft shadow as the cards.

**v0 cards.** Both cards now get the wider card's width (about 525 px) and centre their content. The right padding is 22 px, which is 30 px minus the place line's trailing 0.3em tracking. Each card is optically balanced (left and right insets equal), and the pair matches in width. The critic's literal `margin-right: -0.3em` is not used because that negative margin caused a check overflow warning in round 1; the padding offset gives the same optical result.

**Kept from round 1 (deliberate):** stacked layout for the vertical slider, paper and ink-navy cards pinned to the safe-z

*(truncated for brevity)*

---


## 4. Film-level SYSTEM decisions (made once, before any beat)
*Source: `VisualxIntelligence` | signal=33.6*

Write these into the top of the storyboard. Each is one decision held for the whole film; mixing them is the strongest AI-made tell. Decisions 4 and 8 are about what each frame is *made of* (world.md), and decision 6 is optional.

**1. One clock.** *Pick a frame rhythm and keep every layer on it.*

| Clock | Use when | Evidence |
|---|---|---|
| Smooth (24-30 fps interpolation), stepped only for counters and glitches | product explainer, UI-heavy, premium feel | M913, M939-M940, M964-M966 |
| On twos (every pose held 2 frames, 15 fps look) | indie/technical, hand-posed or typographic sets | M947-M949, M967-M969, M945 |
| Split: drawn/posed items on 12 fps, camera and type on 24 fps | one film wants both mechanical and hand-drawn | M933-M934 |
| 60 fps smooth | brand morphs and extreme zooms where smear would show | M921-M924, M973-M974 |

Mixed step rates inside one moment read as a bug, not a style (M962-M974).

**2. One motion grammar.** *Smear/blur on fast moves, crisp hard steps, or camera shutter blur: one of the three per film, never mixed.* Smear film: directional smear along the travel vector for 1-6 f (3 to 65 px) on every fast move (M916-M920, M926, M929, M931, M937). Crisp film: flat vector, no motion blur, camera snaps in one frame then a 0.3-0.6 s tail (M913, M914, M921, M934, M939, M962-M969). Smear film IDs and the implementation are in motion.md R4.1, R4.2. Condition that decides: a hand-made, fast, energetic film wants smear; a dense UI film that must stay legible wants crisp steps. The third option is **shutter blur**: render with `scripts/render.mjs --shutter 180 --subframes 8` so every moving thing gets real motion blur from the camera model (smooth, continuous films only; it replaces per-element smear, motion.md R4.8, and is wrong for a stepped on-twos film).

**3. One type family and a role scale.** Follow the brand's own type (the face its site loads, in `brand/fonts/`); when the brand has none, a neo-grotesk at weights 400-550 (600 on the wordmark, 650 on one word) is the measured default (the corpus is all Inter-class). Sentence case, tracking -1.5 to -5% em at display sizes. Bold only on a wordmark or one numeral. Scale is the hierarchy, not weight (M921-M974; the full table with weights and tracking is layout.md section 4):

| Role | em % of H |
|---|---|
| Annotation / unreadable UI texture | 1.3-1.9 |
| Menu, UI card text, UI prompt | 2.2-5 |
| Supporting phrase | 5-7 |
| Headline / statement line | 7-11 (9 typical) |
| Act-two / emphasis word | 16 (after 11 in act one) |
| Hero figure | 22-29 (opening thesis word 33) |
| Wordmark | 9-14 (ink 0.22-0.38 W) |

If the brand's own heading face is a serif, it is the film's voice in that role everywhere (a serif used only as one accent word in a sans line is a 2023 reel habit, slop.md N12). A serif against a sans UI as a deliberate second voice is acceptable for one emotional line per film (M933-M935).

**4. Ground strategy: a surface per act, not a swatch per scene.** A ground is made of something (a plate from the capture, a product screen, a material, a light with a source, a gradient that is the brand's own) and is lit and textured unless the brand is genuinely flat. A flat single-colour ground per scene is a slop pattern (a deck of swatches: slop.md N4); a flat colour is allowed for a flood or a dive under about 1 s. Between acts the measured grammar still holds: light to dark to light (M921-M924, hard cut or growing object between), dark bookends around a light middle (M930-M932), light world / claim colour / near-black sign-off (M925-M929). The ground only changes at a hard cut or by a growing object; never by a flash or crossfade (M922 bead to disc, M924 sweeping band). Where a ground must change inside a scene, ramp one straight colour track over 0.5-0.7 s (15-21 f) timed to what leaves (M926). Light is as premium as dark: pick the ground the brand's own surface is, not the one that feels expensive.

**5. One accent, one meaning.** Greys plus one hue spent only where that meaning is true. Meanings seen:

| Accent meaning | Evidence |
|---|---|
| "the AI is acting" (typing, scan, sweep, shimmer, halo) | M913, M914, M916-M920 |
| "this is arriving" (new word tints, decays to ink in 6 f to 0.3 s) | M966, M967, M973, M974 |
| "ON" (switches) with a second hue for "result/authorised" | M933-M935 |
| "the argument noun" | M936-M938 |
| "event marker" (drag, drop, one word) | M930-M932 |
| "done" in green, separate from the acting hue | M916-

*(truncated for brevity)*

---


## pan-stations
*Source: `heygen-com` | signal=33.3*

import { CatalogDetail, CatalogSlot } from "/snippets/catalog-detail.jsx";
import { InstallCommand } from "/snippets/install-command.jsx";

<div className="hf-ve-static-head not-prose">
  <h1>Pan Stations</h1>
  <p>A lateral camera move across a continuous row of labeled feature stations, with a steady dwell at each stop before the next pan.</p>
</div>

<CatalogDetail
  previewSrc="/public/catalog/components/pan-stations.json"
  compositionId="pan-stations"
  compositionSrc="compositions/components/pan-stations.html"
  title="Pan Stations"
  variables={[{"id":"stationCount","type":"number","role":"layout","label":"Station count","description":"Number of feature stations in the row.","default":4,"min":3,"max":6,"step":1},{"id":"labels","type":"string","role":"content","label":"Station labels","description":"Comma-separated labels shown on the station cards.","default":"Capture,Edit,Render,Share"},{"id":"dwell","type":"number","role":"timing","label":"Dwell","description":"Seconds the camera holds at each station before panning.","default":0.6,"min":0.2,"max":2,"step":0.1,"unit":"s"}]}
  meta={{"category":"Camera","badge":"Stable","codeLines":364}}
  attribution={{"path":"registry/components/pan-stations","tags":["camera","pan","stations","features","exhibit","agitate","cross-shelved"]}}
  hasCode
  rawUrl="https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry/components/pan-stations/pan-stations.html"
>

<CatalogSlot slot="code">

```html pan-stations.html
<!doctype html>
<!--
  pan-stations -- HyperFrames video primitive (camera / holdable / exhibit)

  Concept: the camera pans laterally across a wide row of labeled feature
  stations, settling on each card before moving to the next. The exhibit
  reading is primary here. The agitate reading is cross-shelved because the
  same camera move can scan broken tools instead of polished features.

  Compiled-from evidence: candidates card "pan-stations" plus the ship doc:
  "one mechanic, two readings: panning across broken tools agitates, panning
  across features exhibits. Re-filed by the adversary pass precisely because
  it serves both shelves; the pause cadence is the frozen law." Evidence tags:
  SIM fixture, CORPUS blueprint (re-filed per adversary; cross-shelved).

  Use when: a sequence of tools, steps, screens, or features should read as
  one continuous environment that the camera inspects in order.

  Variables (declared in data-composition-variables below):
    - stationCount (number, default 4, range 3-6): number of cards in the row.
    - labels (CSV string, default "Capture,Edit,Render,Share"): visible station
      labels, padded with "Station N" when entries are missing.
    - dwell (seconds, default 0.6, range 0.2-2): steady hold at each station.

  Envelope (fixed IN/OUT, elastic HOLD only, never gsap.timeScale()):
    IN_BASE  = 0.45s  the first station settles into view
    HOLD     = max(0, D - (IN + OUT)); complete dwell and pan segments are
               scheduled while they fit, then the last reached station holds
    OUT_BASE = 0.40s  the current station fades out
    If D < IN_BASE + OUT_BASE, IN and OUT scale down together so HOLD is zero.

  Sync points: none. Station arrivals live in elastic HOLD and are deliberately
  not declared as sync points. Dwell gaps contain no eased tween.

  Sound cue: none. A host can layer its own station arrival foley if needed.

  Mount contract: this is a mountable sub-composition. The runtime clones only
  <template> contents, so every real style, node, and script lives inside the
  template. #root has no data-width or data-height and fills the host box. It
  is styled by ID because composited CSS scoping can stop a root class selector
  from matching. Variables come only from getVariables() after mount, because
  document.documentElement belongs to the host document at that point.
-->
<html
  lang="en"
  data-composition-variables='[
    { "id": "stationCount", "type": "number", "role": "layout", "label": "Station count", "description": "Number of feature stations in the row.", "default": 4, "min": 3, "max": 6, "step": 1 },
    { "id": "labels", "type": "string", "role": "content", "label": "Station labels", "description": "Comma-separated labels shown on the station cards.", "default": "Capture,Edit,Render,Share" },
    { "id": "dwell", "type": "number", "role": "timing", "label": "Dwell", "description": "Seconds the camera holds at each station before panning.", "default": 0.6, "min": 0.2,

*(truncated for brevity)*

---


## camera-dolly-zoom
*Source: `heygen-com` | signal=33.3*

import { CatalogDetail, CatalogSlot } from "/snippets/catalog-detail.jsx";
import { InstallCommand } from "/snippets/install-command.jsx";

<div className="hf-ve-static-head not-prose">
  <h1>Dolly Zoom (Vertigo Shot)</h1>
  <p>Camera tracks toward or away from the subject while the field of view changes the opposite way, so the subject holds its frame size while the background collapses behind it or rushes in. Focal length is solved from dolly distance every frame against d &#42; tan(FOV/2) = const, not keyframed beside it. Requires depth: the subject sits on the z = 0 plane and the content behind it must be layered or genuinely 3D (translateZ at two or more distinct depths) -- a flat element gains nothing from this move.</p>
</div>

<CatalogDetail
  previewSrc="/public/catalog/blocks/camera-dolly-zoom.json"
  compositionId="camera-dolly-zoom"
  compositionSrc="compositions/camera-dolly-zoom.html"
  title="Dolly Zoom (Vertigo Shot)"
  variables={[{"id":"direction","type":"enum","label":"Dolly direction","default":"out","options":[{"value":"out","label":"Dolly out + zoom in (background rushes in)"},{"value":"in","label":"Dolly in + zoom out (background falls away)"}]},{"id":"strength","type":"number","label":"Move strength (end / start distance ratio)","default":2,"min":1.1,"max":4,"step":0.1},{"id":"subjectDistance","type":"number","label":"Camera-to-subject distance at the start of the move","default":1400,"min":600,"max":3000,"step":50,"unit":"px"},{"id":"easing","type":"enum","label":"Dolly easing","default":"power2.inOut","options":[{"value":"none","label":"Linear"},{"value":"sine.inOut","label":"Sine in-out"},{"value":"power1.inOut","label":"Power1 in-out"},{"value":"power2.inOut","label":"Power2 in-out"},{"value":"power3.inOut","label":"Power3 in-out"}]}]}
  meta={{"duration":4,"width":1920,"height":1080,"category":"Showcases","badge":"Stable","codeLines":354}}
  attribution={{"path":"registry/blocks/camera-dolly-zoom","tags":["camera","depth","3d","cinematic"]}}
  hasCode
  rawUrl="https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry/blocks/camera-dolly-zoom/camera-dolly-zoom.html"
>

<CatalogSlot slot="code">

```html camera-dolly-zoom.html
<!doctype html>
<html
  lang="en"
  data-composition-variables='[
    {
      "id": "direction",
      "type": "enum",
      "label": "Dolly direction",
      "default": "out",
      "options": [
        { "value": "out", "label": "Dolly out + zoom in (background rushes in)" },
        { "value": "in", "label": "Dolly in + zoom out (background falls away)" }
      ]
    },
    {
      "id": "strength",
      "type": "number",
      "label": "Move strength (end / start distance ratio)",
      "default": 2,
      "min": 1.1,
      "max": 4,
      "step": 0.1
    },
    {
      "id": "subjectDistance",
      "type": "number",
      "label": "Camera-to-subject distance at the start of the move",
      "default": 1400,
      "min": 600,
      "max": 3000,
      "step": 50,
      "unit": "px"
    },
    {
      "id": "easing",
      "type": "enum",
      "label": "Dolly easing",
      "default": "power2.inOut",
      "options": [
        { "value": "none", "label": "Linear" },
        { "value": "sine.inOut", "label": "Sine in-out" },
        { "value": "power1.inOut", "label": "Power1 in-out" },
        { "value": "power2.inOut", "label": "Power2 in-out" },
        { "value": "power3.inOut", "label": "Power3 in-out" }
      ]
    }
  ]'
>
  <head>
    <meta charset="UTF-8" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
    <style>
      * {
        margin: 0;
        padding: 0;
        box-sizing: border-box;
      }
      html,
      body {
        width: 1920px;
        height: 1080px;
        overflow: hidden;
      }
    </style>
  </head>
  <body>
    <!--
      ===================================================================
      DOLLY ZOOM (Vertigo / Hitchcock shot)
      ===================================================================

      The camera tracks toward or away from the subject while the field of
      view changes the opposite way, so the SUBJECT HOLDS ITS FRAME SIZE
      while the background collapses behind it or rushes in.

      THE CONSTRAINT (this is the whole effect, and it is exact, not taste):

          d * tan(FOV / 2) = constant

      where d is the camera-to-subject distance. Get it wrong and the shot
      reads as a clumsy zoom. So focal length is SOLVED from distance eve

*(truncated for brevity)*

---


## 0 · The rule: SIMPLE MOVES (a standing rule; it overrides the spline rig in §2)
*Source: `VisualxIntelligence` | signal=33.3*

The user rejected moves threaded through several stills: "moving in too many dimensions. Camera is turning floating
changing direction ... I want the move to be simple!"
- **At most two motion sources, the aim and the body. At most two animated dimensions: one primary plus one subtle
  secondary** (secondary/primary ratio ≤ 0.25, default 0.10–0.20).
- **Construction, anchored on the approved KEY:** camera(t) = G(r·(t − t_KEY)) · KEY, where G is one constant-rate
  move:
  - scaling about the aim (a push or pull, linear in ln distance);
  - an arc about the vertical through the aim;
  - a crane (an elevation arc about the aim);
  - a translation (a truck, pedestal or slide, with the aim parallel);
  - a pan or tilt about the lens (≤ ±10°, with the body static).

  A pair is the product of two generators. The frame-to-frame change is identical on every frame, so the motion
  vector never changes and nothing can wobble.
- **Legal pairs, with the aim locked:** push/pull + boom (a log spiral) and arc + track (an azimuth spiral). Anything
  else is one move or a cut.
- **The shot's idea names the generator; the composition picks its direction.** A detail → push in. A reveal of the
  whole or of its context → pull out or crane up. A form → arc. A row or a line → truck along it. An edge or a layer →
  pedestal over it. A top plane → crane over it or slide across it. Why: a move whose direction contradicts the idea
  reads as motion for its own sake.
- **Group moves:** when several shots share a move (a match-cut pair, a family of views), give them the same generator
  and rate, each anchored on its own KEY, so the motion continues across the cut.
- **The aim never follows a moving part.** It is locked on its KEY pixel, parallel with the body, or panning at a
  constant rate. Lock the camera while a mechanism acts; move it while the object rests. **The one named exception:**
  when the user asks for it, a camera may ride a moving part rigidly (its translation only, no rotation) so the part
  holds still in frame while the world moves past; the operator layer (§6) then turns the rigid ride into a lagged
  follow.
- **No look-at, no up vector.** Orientation is the move's rotation composed with the KEY's, so a top-down shot cannot
  flip. Lens, roll, shift and f-stop are constant. Focus follows the aim; a rack uses up the secondary slot.
- **No roll**, ever, unless the brief names it.
- **Constant speed wherever the shot is cut mid-move** (the usual case: the edit enters moving and leaves before
  arrival). Why: the viewer never sees such a move start or stop, so an ease there is only a speed change, and it reads
  as a wobble.
- **The ease budget: feather a move only where its start or its stop is on screen.** Three cases:
  1. an opener that starts from a hold;
  2. the film's final shot settling under the name or the end card (a settle of ≥ 2 s);
  3. a stand-alone or inset move seen whole (a picture-in-picture, a loop).

  Then use one progress curve on the whole move: an ease in and an ease out of ≥ 0.5 s each, constant between, with
  the peak speed ≤ 1.33× the mean (the `moco` profile, `animation.md` §4). Never ease per axis. Name each eased shot
  in the shot data; every other ease belongs to the product's mechanisms (`greybox-animation.md`).
- **Speeds (rules of thumb at 24 fps, 180° shutter):** push 2–9 %/s of the field; arc/crane 1.6–2.5°/s, under the
  lens cap (85 mm 3.8°/s, 100 mm 3.2°/s, 135 mm 2.4°/s with a sharp background; aim for half); truck/slide about
  4 % W/s. A top-down *rotation* reads as roll: use a slide.
- **Speed is the parameter; duration follows.** A longer or shorter shot keeps the approved rate and changes the
  travel. Then check that the change the viewer sees inside the edit window (rate × edit duration) still reads
  (judgement: scale ×1.25, an arc or pedestal of ~12°, a truck of ~20 % of the field). If it doesn't, lengthen the shot
  or make it static. **Never time-stretch a rendered move**: stretched frames step. Re-render it over more frames.
- **FIRST and LAST are outcomes of the move.** The move was chosen so they are strong (see the top of this file), and
  stage 9 must keep them so. Measure each outcome frame against its approved still: the subject's shift in % of the
  frame width and the view direction's turn in degrees. Report every shift. Re-show any shift ≥ 10 % W to the user,
  old and new frames side by side (measured: converting free moves to simple moves shifted about a fifth

*(truncated for brevity)*

---


## Mistakes from the first two films, and the rule each one created
*Source: `hellodawood` | signal=32.8*

Caught by: **D** the director, **C** a critic agent, **B** the builder's own measurement. Most are D: each one reached the director when a gate in `EVAL.md` would have caught it first.

| # | By | What happened | Why | Rule now |
|---|---|---|---|---|
| K1 | D | Asked about paid image credits | Assumed a paid image tool | Ask once which image source the director uses; default is code-drawn |
| K2 | D | First preview: small character in an empty frame, rainbow layers, confetti-sized cells | Built from an impression; no stills check | Stills sheet against `STYLE.md` before any full render; big subjects, full frames |
| K3 | D | "Choppy, basic mistakes" on the first preview | Camera rules not read; no scan or critic before showing | Read the camera rules first; scan and critic before showing anything |
| K4 | D | The camera slid sideways, then zoomed | Camera centre and zoom on two separate curves, off-centre target | `aim()`: one straight move per zoom |
| K5 | C | The zoom reversed across cuts (dive in, then pull back) | Each shot designed on its own | Direction continues or is zero across every cut; measure with `camlog.mjs` |
| K6 | C | Grey mud and blank cream frames at transitions | White opacity fade over dark frames | Match cut or motion-matched cut; no white-outs |
| K7 | C | 8x speed drop across a cut | Exit and entry curves tuned separately | Within 1.5x on both sides, measured |
| K8 | C | Labels popped off in one frame and overlapped | An on/off threshold | Fade with alpha; space labels |
| K9 | C | A shockwave ring strobed at 200 px per frame | Ease too steep for 60 fps | Under ~60 px per frame for thin shapes |
| K10 | D | Motion blur not wanted | A general rule said to add blur | The director's call wins: no motion blur |
| K11 | D | "The narrator voice is bad" | A voice picked without auditions | Audition 4–5 voices on the same line; the director picks by ear |
| K12 | D | The story implied an origin claim the director did not accept | The picture (zoom from blood iron into a star) said more than the words | Check what the visuals imply, not only the words; respect the director's beliefs; contrast framing works |
| K13 | D | Invented end-card copy | Copy written without asking | End-card text comes from the director |
| K14 | D | Voice sped up 10 % to hit a length | "Stop at 24 s" read as a hard limit when it meant "cut the outro" | Never change voice speed; ask whether a length is a hard limit |
| K15 | D | An obvious scope question annoyed the director | Asked what to delete when the answer was clear | Keep all code, studies and eval data; only old output media is deletable, still confirm before deleting |
| K16 | B | A render worker crashed on a negative arc radius | `(x % 1)` is negative before a beat | Guard every modulo and radius |
| K17 | B | The scan showed jumps and freezes that were not real | The crash left gaps in the frames | Count frames before trusting a scan (`scan.py` checks gaps) |
| K18 | B | A one-frame full-frame jump when a mid-shot move started | The move started from a zoom that differed from the current one | Every move starts from the camera's current state |
| K19 | B | Frozen holds after a camera move landed | The zoom target replaced the creep | Multiply the creep into every target |
| K20 | B | The explosion was not the loudest moment | A short hit has less RMS than speech | Superseded by K23 |
| K21 | D | "It's been 4 hours" | A broken first version, then many fix rounds | Running the gates before the first showing is faster than fixing after |
| K22 | D | "Zoom in, then it backs out" at a cut | The close-up started with the ship smaller than the last frame of the zoom-in | Across a match cut the subject keeps its on-screen size and place |
| K23 | D | "I can't hear the narrator" over the explosion | The bang was pushed up to win a loudness metric | The voice is never masked: effects duck ~9 dB under speech; `voicecheck.py` ≥ +6 dB on every line |
| K24 | D | "What is that green line?" | An abstract graphic with no label | Every abstract graphic gets a label or a moving cue |
| K25 | D | A zoom into the ship, then a cut to the lander, "makes no sense" | A camera move stood in for the story action | Show the action the words describe (the crew moving into the lander), then cut |
| K26 | D | 12–13 s felt rough | Smoke, damage and label vanished at the cut and the ship shrank | Carry every visible state across a cut (or fade it out first) |
| K27 | C | Two more cuts with a s

*(truncated for brevity)*

---


## v2 round 5 (superseded in part by round 6: band size, ground strip, Busted grade / word position / slow bake / lead, sheen, kicker position)
*Source: `echris6` | signal=32.4*

The round-4 critique scored both variants 7 with two defects: slow-motion ghosting (blobbed hands in Busted, a doubled car body in Wasted) and the POV car roof wedge showing at the top of Busted's band during the bar slam. Its biggest gap: a nearly square 1080×900 band (1.2:1) with 490 px of dead black above and below read like a square clip pasted into a vertical frame, and the feathered strip never read as the brief's dark band. This round fixes both defects, then the band geometry, the ground and the Busted grade. The concept, the shots, the hit and the second beats are kept.

**Defect: slow-motion ghosting. Fixed with a new optical-flow bake.** The critic thought the bake was a blend. It was already ffmpeg `minterpolate` mci (motion-compensated), but its block matching tears and doubles fast motion at a 3.3x stretch, and that read as ghosting. The critic's suggested mci settings were the ones already in use, so I replaced the engine. `slowflow.py` (OpenCV, run by `bake-slow.sh`) works like this:
- It computes dense DIS optical flow, forward and backward, between each pair of source frames, at half size so large game-camera moves resolve.
- It warps both neighbouring frames to the in-between time.
- Where the two warps agree, it blends them by time. Where they disagree (occlusions, the car turning over), the warp from the nearer frame with the more consistent flow wins outright. Nothing is ever drawn twice.

Every output frame is either an untouched source frame or a new in-between. In side-by-side crops at the frames the critic named, the flipping SUV keeps one coherent body (old: a smeared, doubled body) and the officers' hands stay hands. Measured: no repeated frames (minimum frame-to-frame difference 6.6 for Wasted, 1.2 for Busted). The rates stay 0.30x. Busted can't go slower than about 0.33x without reaching the A-pillar at 2.45 s source, and the cleaner bake removes the reason to speed up. `bake-slow.sh` falls back to the old minterpolate path if OpenCV isn't installed.

**Defect: the roof wedge in Busted's bar slam. Fixed.**
- The bars no longer grow from zero over the shot. On the hit frame they cut in at a 760 px band, then clamp to 680 over 0.3 s, expo.out. The clamp keeps the "bars clamp shut" character, and no frame shows the top of the full-height frame.
- The slow file is framed exactly like the lead (y 0, was 180 / 180). The ramp is now seamless, and the POV car's roof (source y ≤ 330) and dashboard (≥ 1350) stay behind the bars at every band height, including the 760 clamp with the impact zoom and shake.
- Checked frames 35–40: the top of the band shows only the mural.

**Biggest gap: the band is now cinematic.**
- `bandOpen` 960 → 680 and `bandHold` 900 → 620: 1080×620 is about 1.75:1, at y 650–1270.
- Wasted's slow plate is re-boxed. The critic suggested `{x:-200, y:560, w:1480, h:833}`, but at that size the game minimap (it ends at source x 332, not 166 as estimated in r04) showed as a grey rounded corner at the band's bottom-left. It is now `{x:-305, y:538, w:1560, h:878}`, which puts the minimap and the weapon/stars HUD just outside the visible columns, even before the push. The flip and the shooter both stay in the band.
- **The bars hold type.** Wasted: a 26 px `.t-label-wide` kicker, "VICE CITY · LEONIDA" (a real place from FACTS.md), tracked .34em at 70% white, centred at y 582 in the top bar. It rises in char by char through a mask (22 ms stagger) at 1.5 s and blurs out with the word. Busted: the five wanted stars take the same slot (40 px, 20 px gap), so its band holds the word alone and the arrest gets the room. This was a design choice. With a 620 px band there is no room for a word + stars lockup and the arrest; in a 220 px dark band the stars would cover the officers.

**The dark band now reads as the GTA band.**
- `#strip` is 220 px tall, with a flat `rgba(0,0,0,.68)` core and an 8% feather (was a 58% core with a 22% feather), plus 1 px `rgba(255,255,255,.10)` hairlines at the top and bottom.
- The 128 × 3 px red rule is dropped (it read as a text cursor). `rule` still exists in CONFIG, set to `null`.

**Busted grade: a tone curve, not the critic's numbers.** The critic suggested gamma .85 / contrast 1.45 / brightness 1.0. I measured the plate first: its median luma is about 0.10, and the people sit at 0.07–0.11. Contrast 1.45 sends everything under 0.155 to black, so the first r05 render lost the whole arrest. The officers, the suspect and the left half of the band went solid blac

*(truncated for brevity)*

---

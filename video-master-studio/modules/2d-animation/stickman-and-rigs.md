# 2d-animation — Stickman And Rigs

> Consolidated best-of-all rules, numeric specs & code recipes (mined from `966` domain files across `81` repos).

## 4. Where the worker stands and what his hands do
*Source: `codepawl` | signal=39.8*

- **Never teleport:** he walks every move through a real opening (a door, tunnel or ramp), stooping where it is low. A camera
  framing that hides him does not excuse a jump. Time a walk by its length at a steady pace, never by pinning its last key
  to a word: after the voice was trimmed a word-anchored key jumped him 0.9 m. A clip change is a jump too: blend over 0.25 s.
- **He works where the piece goes and stays where the work put him:** a block going in high is reached standing at it, facing
  and looking up at it; never stand below pointing at a lower part while the piece lands elsewhere. After a step that ends
  with him inside, later steps happen from inside. A quiet moment gets a small playful action, never a jump to a new spot.
  He never stands in front of the thing being built, and he keeps his size everywhere (a stair climb puts a foot on each step).
- **Sit on something real:** a stool, stone or log, never air; in a boat or vehicle the hips sit low in the hollow with legs
  inside. Hold tools with elbows down by the body and both hands on a paddle or oar; a handle held seated sits beside or
  ahead of the hip, never behind the seat.
- **A prop moves only in his hand:** grip first, carry in hand mode, ease the last few cm into the fingers. No arc that flies a
  prop on its own. Thrown particles leave from the hand at each grain's release time. A kneeling worker reaches down to about
  0.2 m, so small things he takes from a kneel sit on a low stump or crate. Both palms stay within about 3 cm of a rolled,
  pushed or lifted thing on every frame; a heavy item such as a pot is held with both flat palms on its widest band.
- **The free hand hangs loose at his side** (a body-frame grip about 0.25 m out and 0.86 m up) instead of curling into the belly.
  Take a thing off a shoulder or out of a pocket with the hand on that side; the opposite hand puts the forearm into the chest.
- **Carts and loads:** he holds the handle or tongue at hand height and the cart goes the way it is built to go. Time his
  walk from the distance moved (never slide a `Push` clip that steps in place) and keep a loaded cart near 1.4 m/s.
- **Bent over low work, his head bows with him** and `looks` aim at his hands; a head turned up out of the bend to face the
  camera reads as creepy. A gesture at the face is filmed from the front, or his head hides the hand.
- **Cloth and loose gear never parks on his body as a stain:** a carried cloth goes in a pocket or over a bucket rim, never on
  his back or sunk in the bucket. A cloth wrapped over fruit covers each piece with a margin and is flat again once lifted.
- **Foot planting rules for a baked walk:** a foot on the ground holds position and direction (heel, then ball when the
  heel lifts); if a clip drags a foot over 12 cm or turns it over 20 degrees, that foot steps to the new spot in 0.3 s, one
  foot at a time. A step lifts before it moves and lands straight down. A turn over about 148 degrees needs about 0.5 s
  before the walk or the first strides go backwards. Walk legs under 12 cm are path corners: stop and turn instead. Do not end
  a walk on a leg under about 1.8 m, and spots stand outside rings and crates by the clip's own step (about 0.4 m for Interact).
- **Smooth the bend:** pick a stoop per frame only with a smoothing window (about 6 frames), or a turn or target switch drops
  the head 22 cm in one frame. Two grips on one hand never overlap in time; bridge into the next grip over at least 0.25 s.
- **Fast pace by blocking, not by cheating:** every second shows something new, and once the build is done the film keeps
  showing new things, or it is cut shorter.

---


## 4. Motion: animate the glass on hover / enter / scroll
*Source: `playlikeboy` | signal=38.4*

Animate the *qualities* of the glass, not its geometry. Frost deepening and the highlight brightening on hover reads as the panel "leaning into the light."

```css
.glass {
  transition:
    backdrop-filter 0.4s ease,
    background 0.4s ease,
    box-shadow 0.4s ease,
    transform 0.4s cubic-bezier(0.16, 1, 0.3, 1);
}
.glass:hover {
  backdrop-filter: blur(24px) saturate(180%);
  background: rgba(255, 255, 255, 0.18);
  transform: translateY(-4px);
  box-shadow:
    0 16px 48px rgba(0, 0, 0, 0.3),
    inset 0 1px 0 rgba(255, 255, 255, 0.5);
}
```

Caveat: animating `backdrop-filter` itself is the most expensive thing here — the backdrop is re-sampled and re-blurred every frame. If hover feels janky, animate only `transform` + `box-shadow` + `background` (cheaper) and snap the blur, or keep the blur change small.

**Entrance** (frost resolving in) reads beautifully with `@starting-style`:

```css
.glass[data-enter] {
  transition: opacity 0.5s ease, backdrop-filter 0.6s ease, transform 0.5s ease;
}
@starting-style {
  .glass[data-enter] {
    opacity: 0;
    backdrop-filter: blur(0px) saturate(100%);
    transform: translateY(16px) scale(0.98);
  }
}
```

**Specular sweep** — a moving glint across the surface on hover or as an ambient loop:

```css
.glass .sweep {
  position: absolute; inset: 0; border-radius: inherit; overflow: hidden; pointer-events: none;
}
.glass .sweep::before {
  content: ""; position: absolute; top: 0; left: -60%; width: 50%; height: 100%;
  background: linear-gradient(105deg, transparent, rgba(255,255,255,0.35), transparent);
  transform: skewX(-15deg);
  animation: sweep 4s ease-in-out infinite;
}
@keyframes sweep { 0%,100% { left: -60%; } 50% { left: 110%; } }
```

---


## Polish round 4
*Source: `echris6` | signal=36.0*

The round-3 critic scored v0 8 and v1 7. Both variants won their blind picks. The biggest gap was choreography. This round fixes all four listed defects and two cheap fixes from the list. It is a polish pass, not a redesign: same plate, same two beats per variant, same copy, type and arrow.

**Defect 1 fixed: the v0 caption landed before its arrow.**
- The arrow now starts the beat. It draws at `in` in 0.30 s (power3.out), replacing the old in+0.16 start over 0.46 s with power3.inOut.
- The chevron grows from in+0.17, when the line is about 92% drawn, and settles by in+0.32.
- The caption words rise from in+0.15 (0.28 s, expo.out, 0.055 s stagger).
- On exit the caption lifts out first, over 0.24 s from `out − exit`. The arc then retracts into the tip, ending at `out`.
- Pointer first in, last out: the label is never on screen without its arrow. Checked frame by frame in r04 (0.30–0.75 s and 2.68–3.10 s): the arc is drawing two frames before the first word appears.

**Defect 2 fixed: the v1 leader entered the card at an arbitrary x.**
- Top/bottom cards now ride the dot sideways, so the vertical stem always lands on the type's column. The CONFIG is `card: {y, edge, column}`.
  - Beat 1, `column: "left"`: the stem sits on the PROTAGONIST/Lucia left edge. That is card padding 40 plus a 4 px optical bearing, measured on the P and the L.
  - Beat 2, `column: "right"`: the card sits left of the dot with right-aligned text, and the stem rises into the DETAIL/Rusted/arch right edge (padding 40 + 3).
  - The tag's trailing 0.26em tracking is cancelled with a negative margin, so the last letter of "DETAIL" sits on the column too.
- Beat 2's name is now two lines, "Rusted / arch", still at 92 px. The one-line card was about 590 px wide. Riding a car that drifts 280 px, it could not keep any column over the dot without leaving the safe zone or covering Jason. As two lines it is about 380 px wide and rides from about x 105 to x 290. The copy is unchanged; this layout change is forced by the defect.
- This amends round 2's "fixed card" decision only for top/bottom cards. The card's y stays fixed, so the type never bobs vertically. It only slides sideways with the subject, like a pinned tag. Side cards (`edge: "left"/"right"`) stay fixed and keep their 35° diagonal into `anchor`.
- If the safe zone ever stops the card, the stem leans onto the column as the card opens, never while it is hidden. In the demo it is never stopped.
- I checked 1:1 crops at 0.75 s and 3.8 s: the stem lands on the P/L and on the L/d/h.

**Defect 3 fixed: the v1 exit left ghosted type.**
- New exit order:
  1. The card fades as one layer over 0.20 s (power2.in from `out − exit`) and lifts 8 px, replacing the old 0.03 scale.
  2. Its type fades over 0.15 s inside that, so the text is never more opaque than its glass.
  3. The stem retracts into the dot over 0.10 s.
  4. The dot shrinks to nothing over the last 0.08 s.
- The stem's end follows the card's settle and exit offset, so it never pokes into a moving card edge.
- I checked r04 at 2.20–2.56 s and 4.66–4.90 s: the type goes before the glass, with no bare text over the fence or the sky.

**Defect 4 fixed: the v0 rust caption hit the bollard and downpipe.**
- `label.follow: 0.35`: the caption and the arrow's tail drift with 35% of the arch track's x motion, about 97 px over the beat.
- Measured on the plate, the bollard's right edge reaches x 176 at the old 5.2 s (new 4.7 s). The "L" is now at about 235, so it keeps 60–80 px of clearance through the whole pan.
- The arrow keeps its shape, because tail and caption move together.
- With `bg: "none"` the track is static, so there is no drift.

**Cheap fixes also taken.**
- *Plate dissolve under the first entrance.* `data-media-start` moved from 2.4 to 2.9, and all track keys and beat times shifted by −0.5 s exactly, so no re-measuring was needed.
  - Measured frame by frame, the plate's own dissolve ends at source 3.3 s (comp 0.4). Beat 1 starts at 0.35, when the incoming shot is about 90% in, and its first visible stroke is the arc near the caption, not over her face.
  - The hair track now starts at the first clean key (467, 420). The two keys tracked through the dissolve were dropped.
  - Duration is 5.0 s, because the plate ends at source 8.0. Beat 1 runs 0.35–2.55, the hard cut is at 2.567, and beat 2 runs 2.7–4.95.
  - This keeps round 3's "open on motion, not empty frames" intent instead of starting beat 1 at 0.80, and it still opens on Lucia, the r

*(truncated for brevity)*

---


## Motion habits
*Source: `frapay` | signal=35.4*

- On 1s (`ones: true`), crisp. Three kinds of motion only:
  - **springs with a small overshoot** for things that arrive or switch: banners (`k 230, d 19`), rows opening, thumbs and toggles (`SPRING.snappy`), chips, the lens and caption words (`SPRING.smooth`), chart bars (`k 210, d 17`, each 0.03 s after its neighbour);
  - **ease in-out** for travel: the pointer's arcs, a page scroll, the camera;
  - **steady steps** for typing (12 characters a second, the caret solid while keys land and blinking at 2.2 Hz when idle) and counters (`uiCount`, ease-out).
- **The pointer leads.** It travels a curved leg (0.26–0.6 s by distance), arrives 0.12 s before the click (the hover), presses for 0.085 s (the cursor shrinks 12%, the touch dot 24%) and leaves a ripple. It never teleports and never clicks while moving.
- **The UI answers on the click frame.** `uiPress` is fully down on the cue's frame; `uiSpring` has already moved on it; a focus ring is already 60% on. Sounds land on the same frames.
- **One answer per click, then its consequence:** tap → focus; keys → characters; tap → the button sinks, a row opens and pushes the others down, the count chip flashes; a beat later the banner drops and the hero icon jumps. Click → the thumb slides, the bars re-grow, the number runs up. Click → the toggle flips, its label changes, the banner drops.
- **The device drifts in** (`o.in`): it rises about 110–130 px on a spring, scales from 0.93 and its tilt settles later than its rise (a softer spring), then floats 3 px.
- **The camera** pushes slowly (1.05–1.07) toward the part being used, anchored on the device's top edge so the device never slides under the caption, and pulls back before a bridge.
- **Idle life:** the caret, the skeleton shimmer, the icon's bob, the glow's drift, faint wireframe tiles rising behind the device (`uiDrift`).
- **Captions:** a small tag pill pops, then the words rise in 0.06 s apart; both fade in the first 0.2 s of a bridge and wait for the new window to open.
- **Bridges:** the old era is seen through a rounded tile with a shadow and closes onto the hero icon; on the bare ground the accent tile changes proportions while its check glyph fades; the new era opens out of an accent card of similar shape.

---


## Clockwork Hand Adornments kit
*Source: `VUXXE` | signal=33.2*

<img src="../covers/clockwork-hand-adornments-kit-3aeccc.jpg" width="480" alt="Clockwork Hand Adornments kit low-poly 3D kit">

50 free low-poly parts on one palette and one scale, so everything you combine belongs to the same world.

[Open the kit on Polyfork](https://polyfork.dev/kit/clockwork-hand-adornments-kit-3aeccc) · [All kits](../README.md#kits)

<table>
<tr>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/articulated-claw-finger-16f729"><img src="https://polyfork.dev/files/articulated-claw-finger-16f729/renders/hero.png?v=1792438249" width="150" alt="Articulated Claw Finger"></a><br><a href="https://polyfork.dev/asset/articulated-claw-finger-16f729">Articulated Claw Finger</a><br><sub><a href="https://polyfork.dev/cdn/articulated-claw-finger-16f729.glb">GLB</a> · <a href="https://polyfork.dev/cdn/articulated-claw-finger-16f729.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/articulated-joint-piece-09da6c"><img src="https://polyfork.dev/files/articulated-joint-piece-09da6c/renders/hero.png?v=1792437815" width="150" alt="Articulated Joint Piece"></a><br><a href="https://polyfork.dev/asset/articulated-joint-piece-09da6c">Articulated Joint Piece</a><br><sub><a href="https://polyfork.dev/cdn/articulated-joint-piece-09da6c.glb">GLB</a> · <a href="https://polyfork.dev/cdn/articulated-joint-piece-09da6c.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/base-hand-e3398a"><img src="https://polyfork.dev/files/base-hand-e3398a/renders/hero.png?v=1792482635" width="150" alt="Base Hand"></a><br><a href="https://polyfork.dev/asset/base-hand-e3398a">Base Hand</a><br><sub><a href="https://polyfork.dev/cdn/base-hand-e3398a.glb">GLB</a> · <a href="https://polyfork.dev/cdn/base-hand-e3398a.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/buckle-tendon-58b71c"><img src="https://polyfork.dev/files/buckle-tendon-58b71c/renders/hero.png?v=1792438230" width="150" alt="Buckle Tendon"></a><br><a href="https://polyfork.dev/asset/buckle-tendon-58b71c">Buckle Tendon</a><br><sub><a href="https://polyfork.dev/cdn/buckle-tendon-58b71c.glb">GLB</a> · <a href="https://polyfork.dev/cdn/buckle-tendon-58b71c.mjs">module</a></sub></td>
</tr>
<tr>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/chain-tendon-c538a3"><img src="https://polyfork.dev/files/chain-tendon-c538a3/renders/hero.png?v=1792438056" width="150" alt="Chain Tendon"></a><br><a href="https://polyfork.dev/asset/chain-tendon-c538a3">Chain Tendon</a><br><sub><a href="https://polyfork.dev/cdn/chain-tendon-c538a3.glb">GLB</a> · <a href="https://polyfork.dev/cdn/chain-tendon-c538a3.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/chain-link-bracelet-d3db3e"><img src="https://polyfork.dev/files/chain-link-bracelet-d3db3e/renders/hero.png?v=1792438350" width="150" alt="Clamp Thumb"></a><br><a href="https://polyfork.dev/asset/chain-link-bracelet-d3db3e">Clamp Thumb</a><br><sub><a href="https://polyfork.dev/cdn/chain-link-bracelet-d3db3e.glb">GLB</a> · <a href="https://polyfork.dev/cdn/chain-link-bracelet-d3db3e.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/clockwork-back-plate-92537f"><img src="https://polyfork.dev/files/clockwork-back-plate-92537f/renders/hero.png?v=1792437601" width="150" alt="Clockwork Back Plate"></a><br><a href="https://polyfork.dev/asset/clockwork-back-plate-92537f">Clockwork Back Plate</a><br><sub><a href="https://polyfork.dev/cdn/clockwork-back-plate-92537f.glb">GLB</a> · <a href="https://polyfork.dev/cdn/clockwork-back-plate-92537f.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/clockwork-cuff-bracelet-e6123f"><img src="https://polyfork.dev/files/clockwork-cuff-bracelet-e6123f/renders/hero.png?v=1792438448" width="150" alt="Clockwork Cuff Bracelet"></a><br><a href="https://polyfork.dev/asset/clockwork-cuff-bracelet-e6123f">Clockwork Cuff Bracelet</a><br><sub><a href="https://polyfork.dev/cdn/clockwork-cuff-bracelet-e6123f.glb">GLB</a> · <a href="https://polyfork.dev/cdn/clockwork-cuff-bracelet-e6123f.mjs">module</a></sub></td>
</tr>
<tr>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/small-pipe-joint-e037a0"><img src="https:

*(truncated for brevity)*

---


## What real footage taught (each one is handled and tested)
*Source: `edenfunf` | signal=33.0*

| Problem | Seen on | Handling |
|---|---|---|
| A static overlay (phone UI over a screen recording, watermark, letterbox) votes "the camera did not move" | `20261002-xqmlk`: TikTok UI down the right side | pre-pass at 4 fps: pixels that never change over the clip are masked out of corner detection (`video.static_mask`) |
| A character moving over a plain background is read as the camera moving | a real film: a head tilt over a flat gradient measured as a 2.5° camera roll | two-layer motion: the tracks that agree mark the subject; the background's own motion is measured from corners searched for outside it (faint detail like sparkles counts); with no trackable background, the camera stands still unless moving it explains the background better than not (`camera.background_motion`, `background_says_still`) |
| A burned-in caption is a strip of strong corners that never moves | a real film: a 26 % push on a bowl read as "still" because the caption held still | background tracks only count when they spread over ≥ 15 % of the frame |
| A camera that rests a few frames before a move looked like limited animation | found by rendering through the real engine | a held drawing needs a real change on both sides; the first frame and cuts do not count |
| A move the edit cuts into or out of is fitted as a longer move than the shot | a real reference: a 1.83 s shot showing part of a 3.57 s push | the move's on-screen share is measured (`visible`, `seen`, `cut_off`, `lead_in`); the transfer writes the whole curve and lets our cut interrupt it the same way (`"past_cut": true`) |
| A slow drift down and back up over twelve seconds was called a shake | a real reference shot | a shake must change direction ≥ 1.5 times a second; slower back-and-forth is segmented into moves |
| A shot list a frame off the real cut turns the cut into a huge fake camera move | plan cut at 7.92 s, picture cut one frame later: "14 % pan in one frame" | cuts are always detected; given cuts snap to a detected one within ±3 frames; every fit is **photometrically verified** — warping the previous frame must explain the current one (`camera.photometric_ok`) |
| Limited animation (drawings held for two frames) makes speed a comb: 0, 2v, 0, 2v | the reference: 31 % of moving frames are holds | held runs (≤ 3 frames inside motion) share the step that ends them; the hold ratio itself is reported as **cadence** (on ones / mixed / on twos / on threes) |
| A speed-threshold window clips an ease's slow tail and stretches the shape | power3.out measured as 0.72 s instead of 1.0 s | start, duration, amount, offset and ease are fitted **jointly** on the whole shot: `x(t) = B + A·E(clip((t − t0)/D))` |
| An ease fitted on log-scale is not the ease a builder types | power3.out zoom read as power4.out | zoom eases are fitted on scale (`exp z`), the quantity engines tween |
| One long shot holds several moves | ref shot 3: settle, then a 1.2 s back.in pan | moves are segmented by still stretches; the biggest is the shot's move, the rest are `other_moves` |
| Comparing moves on different axes (a pull-out against a pan) gives nonsense timings | "0.04 s vs 2.10 s" | timing/ease compared only on the same main axis; 1–2-frame moves are `snap` (jump cuts, impact jolts), not eases |

---


## University
*Source: `VUXXE` | signal=32.8*

<img src="../covers/university-959b66.jpg" width="480" alt="University low-poly 3D kit">

In production, 61 parts so far. Every part below is already free to use.

[Open the kit on Polyfork](https://polyfork.dev/kit/university-959b66) · [All kits](../README.md#kits)

<table>
<tr>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/bleacher-stand-run-1627c2"><img src="https://polyfork.dev/files/bleacher-stand-run-1627c2/renders/hero.png?v=1792429837" width="150" alt="Bleacher Stand Run"></a><br><a href="https://polyfork.dev/asset/bleacher-stand-run-1627c2">Bleacher Stand Run</a><br><sub><a href="https://polyfork.dev/cdn/bleacher-stand-run-1627c2.glb">GLB</a> · <a href="https://polyfork.dev/cdn/bleacher-stand-run-1627c2.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/book-trolley-18b1e1"><img src="https://polyfork.dev/files/book-trolley-18b1e1/renders/hero.png?v=1792429848" width="150" alt="Book Trolley"></a><br><a href="https://polyfork.dev/asset/book-trolley-18b1e1">Book Trolley</a><br><sub><a href="https://polyfork.dev/cdn/book-trolley-18b1e1.glb">GLB</a> · <a href="https://polyfork.dev/cdn/book-trolley-18b1e1.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/cafe-counter-d8b226"><img src="https://polyfork.dev/files/cafe-counter-d8b226/renders/hero.png?v=1792429953" width="150" alt="Cafe Counter"></a><br><a href="https://polyfork.dev/asset/cafe-counter-d8b226">Cafe Counter</a><br><sub><a href="https://polyfork.dev/cdn/cafe-counter-d8b226.glb">GLB</a> · <a href="https://polyfork.dev/cdn/cafe-counter-d8b226.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/cafe-table-set-1868d1"><img src="https://polyfork.dev/files/cafe-table-set-1868d1/renders/hero.png?v=1792429964" width="150" alt="Cafe Table Set"></a><br><a href="https://polyfork.dev/asset/cafe-table-set-1868d1">Cafe Table Set</a><br><sub><a href="https://polyfork.dev/cdn/cafe-table-set-1868d1.glb">GLB</a> · <a href="https://polyfork.dev/cdn/cafe-table-set-1868d1.mjs">module</a></sub></td>
</tr>
<tr>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/campus-banner-pole-5fdf90"><img src="https://polyfork.dev/files/campus-banner-pole-5fdf90/renders/hero.png?v=1792430057" width="150" alt="Campus Banner Pole"></a><br><a href="https://polyfork.dev/asset/campus-banner-pole-5fdf90">Campus Banner Pole</a><br><sub><a href="https://polyfork.dev/cdn/campus-banner-pole-5fdf90.glb">GLB</a> · <a href="https://polyfork.dev/cdn/campus-banner-pole-5fdf90.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/campus-bench-0d6036"><img src="https://polyfork.dev/files/campus-bench-0d6036/renders/hero.png?v=1793326075" width="150" alt="Campus Bench"></a><br><a href="https://polyfork.dev/asset/campus-bench-0d6036">Campus Bench</a><br><sub><a href="https://polyfork.dev/cdn/campus-bench-0d6036.glb">GLB</a> · <a href="https://polyfork.dev/cdn/campus-bench-0d6036.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/campus-bike-rack-386d4d"><img src="https://polyfork.dev/files/campus-bike-rack-386d4d/renders/hero.png?v=1792430281" width="150" alt="Campus Bike Rack"></a><br><a href="https://polyfork.dev/asset/campus-bike-rack-386d4d">Campus Bike Rack</a><br><sub><a href="https://polyfork.dev/cdn/campus-bike-rack-386d4d.glb">GLB</a> · <a href="https://polyfork.dev/cdn/campus-bike-rack-386d4d.mjs">module</a></sub></td>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/campus-coffee-kiosk-ec2395"><img src="https://polyfork.dev/files/campus-coffee-kiosk-ec2395/renders/hero.png?v=1792430141" width="150" alt="Campus Coffee Kiosk"></a><br><a href="https://polyfork.dev/asset/campus-coffee-kiosk-ec2395">Campus Coffee Kiosk</a><br><sub><a href="https://polyfork.dev/cdn/campus-coffee-kiosk-ec2395.glb">GLB</a> · <a href="https://polyfork.dev/cdn/campus-coffee-kiosk-ec2395.mjs">module</a></sub></td>
</tr>
<tr>
<td align="center" valign="top" width="25%"><a href="https://polyfork.dev/asset/campus-lamp-post-579291"><img src="https://polyfork.dev/files/campus-lamp-post-579291/renders/hero.png?v=1792430388" width="150" alt="Campus Lamp Post"></a><br><a href="https://polyfork.dev/asset/campus-lamp-post-579291">Campus Lamp Post</a><br><sub><a href="htt

*(truncated for brevity)*

---


## Parameters
*Source: `howznguyen` | signal=32.1*

| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| A anticipation | 12–34f tilt -12°/+14°/-18°→0°, inOut(sin), transformOrigin pinned at the bottom 78%; the ground soft shadow shifts with the tilt and narrows during the flatten | Increasing amplitude reads as "charging up"; a single wobble doesn't read as a preparation move |
| A flatten | 34–46f Easing.in(cubic), scaleX 1→0.04; two afterimage layers opacity 0.22/0.14 + blur 6px lagging 0.12/0.24 | The accelerating entry is the key to the "whip"; a constant-speed flip reads as a flipping card. 0.04 is the thinnest point, and the entity swap is done on this frame |
| A burst open | From 46f spring(damping 11, stiffness 130) drives the mark scaleX 0.04→1 (with overshoot); from 53f the bevel cut slashes in along 45° with spring(damping 16, stiffness 170) (cutProgress 0→1) | The mark bursting open from a closed vertical line is what catches "flipping past the thinnest point"; scaling the whole mark directly breaks the causality. The bevel cut 7f later is the second beat; appearing at the same time as the viewfinder, the "carving" isn't read |
| A wordmark | mark 64–82f shifts left -471px to make room (wordmark starts at mark+187, the whole group centered); letters staggered 2.6f, each 12f: scale 1.9→1 + blur 14→0 (snappy), origin pinned to the baseline; wordmark 112px brand font 700, +0.03em (mark height ≈ 2.1× the font size) | Compared with the source: each letter settles from large to small, blurred when large and sharp when landed (scale+blur linked, settling letter by letter), not swept out horizontally; a stagger <2.4f and each letter's "large to small" can't be read |
| B send feedback | cursor enters over 20f and presses scale 0.84 + button flashes white 6f; text accelerates out to the upper right (+760,-420) in 11f ease-in + rotate -9° + trail | The flying away must accelerate: constant-speed flight reads as a translation, not "sent" |
| B ink flood | 28–40f the mark's ink floods from the send key position with a circular clip-path to fill the input box (solid color throughout) | Filling color with an opacity gradient passes through a grayish semi-transparent state; the text must fly off before the ink floods, otherwise dark text sits on the ink |
| B morph | From 30f spring(damping 15, stiffness 95), 1040×132 r34 → 89×330 right angles (the viewfinder's vertical stroke, the horizontal bar squeezed directly into a vertical bar), five quantities in sync, with ≤3px trail added by spring velocity; the input box's drop shadow is taken in during the morph | The five quantities must be driven by the same spring; interpolating them separately falls apart midway |
| B three pieces drop | top bar / bottom bar / amber bevel cut at 58/72/86f staggered by 14f, each with spring(damping 13) dropping from off-frame -760px into its slot; 10f before landing the slot first draws a dashed construction frame along its outline (expanded 10px), fading out 14f after settling; stretch by speed / rebound squash (origin pinned at the bottom), a drop shadow in the air, flat as soon as settled | The stagger is the rhythm of "assembling"; dropping together reads as rain; without a slot preview the landing points read as random |
| B settle | From 108f the mark shifts left over 20f to make room and shrinks to 0.7 (to free space for the 15-character wordmark), the construction grid exits, the wordmark 110px rises from the baseline letter by letter (1.5f stagger), the slogan word by word; from 124f the whole group pushes in very slowly by 2% | After settling, a fully motionless segment is a dead frame; beat-by-beat scale breathing is easily read as jitter |

---


## Motion habits
*Source: `frapay` | signal=31.8*

- On 1s (`ones: true`); smooth easing and springs, never a boil.
- **Things assemble facet by facet.** `t0` + `dur` (or `grow` 0..1) on any mesh: facets flip in by rank (bottom-up by default; `from: 'top' | 'left' | 'center'`), each one unfolding across its own centre with a small overshoot and a flash of light. The mountain takes ~1.25s, a caption plate 0.4s.
- **The shimmer:** one band of light sweeps the frame along the light's diagonal every `LP_SWEEP.every` (3s), starting `at` 1.5s and lasting `len` 1.2s; every mesh brightens where the band crosses it (`shim`, 0.3 by default; 0.45 on the subject, ~0.12 on far layers and plates). It is in screen space, so it crosses all layers as one beam.
- **Parallax:** draw each layer inside `lpPar(depth, …)` (0 = pinned to the screen, 1 = the camera). Demo depths: sky 0, sun / moon 0.12, far ridge 0.3, clouds and birds 0.4, mid ridge 0.5, the mountain 0.75, the lake 0.9, foreground 1. A slow camera push with a small pan (7%, 40px) is enough to make the layers slide.
- **Idle life never stops:** sky facets breathe (±5% tone on slow sines), water facets ripple and now and then one flashes, clouds drift and bob, pines sway at the tip, gems rock their inner ring (`lpGemWob`), stars and fireflies pulse, crystals glow, the fox breathes, blinks, flicks an ear and sways its tail.
- Entrances of small things are springs: pine tiers pop one after another, crystals shoot up from their base, stars pop in a 35ms stagger, caption words rise 0.4 × size.
- Cues sit on the 16th grid (0.125s at 120 BPM); the big ones on beats.
- Camera: a slow ease push inside an era, anchored on the ground line so the foreground never slides under the caption; after a morph the new era opens ~10% close and settles on a slow spring. Never shake.
- **The morph is a gem re-triangulating:** bridge shapes are 12-point gems (`lpGemPts`); `STYLE.blob` draws the blended outline as a cut gem whose inner ring turns one full step during the morph, so every facet shears, re-forms and re-shades while the girdle changes shape. Keep both bridge shapes roundish and of similar size (a spiked 12-gon sun → a 12-gon moon).

---


## Parameters
*Source: `howznguyen` | signal=31.2*

| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| A occluder | A dark-brown defocused foreground drawn purely with gradients: solid core 2600px + 340px soft edges on both sides (total width 3280), with one terracotta rim light on the leading edge. Right → left in 14f (32–46f), bezier(0.3,0,0.7,1). The cut point = the frame where the solid core covers 0..1920 (f39 in the demo, with the frames before and after covered by the soft edges) | The soft-edge gradient is itself defocus + motion blur, so CameraMotionBlur isn't needed (12× sampling is too expensive). The light/dark overlay on the occluder must be limited to the solid area with a mask, otherwise a hard edge is drawn on the transparent soft edge |
| A near-object shading | A 640px soft drop shadow in front of the occluder (0→0.38→0.5) sweeps across the page with it | Sells the distance of "skimming past the lens" |
| A one take | The whole content drifts slowly sideways +40→−40px (smooth) through the cut point. Before the cut, A is dragged left 28px (ease-in), and after the cut B settles back from 28px on the right over 14f (ease-out). B's layout as a whole is shifted right 40px to offset the end of the sideways drift | Sells the illusion that "the same shot was carried by a gust of wind", and accounts for half of the seamless feel. The sideways drift eats safe margins, so reserve room at the end point |
| A cause and effect | At 24f, Render is pressed (0.96 scale + darken + Rendering… spinner) → sweep → B "That's a wrap." render-complete ticket stub + stamp springs into place, check mark drawn | Give an action before the occlusion and a result after the cut, and the viewer reads it as "done in a blink" |
| B slanted-seam geometry | clip-path polygon slanted edge about 78° (seam top x=1075 → seam bottom x=845). The two half-screens collide into place from ±1240px with ease-in(cubic) in 10f (18–28f), with horizontal motion blur by speed (capped at 36px) | Ease-in acceleration is what gives the "slam" feel; a vertical seam reads as a PPT split screen |
| B impact trio | On the impact frame (28f) fire together: paper-white flash 0.85→0 over 3f + whole-rig shake 16px·e^(−t/1.7) settling in about 5f + VS round stamp pressed out by a spring (damping 12 / stiffness 260, scale 1.9→1, one visible overshoot). Also an impact ring over 16f + 12 radial speed lines over 7f | All three must start on the same frame, and one frame apart they fall apart. The shake amplitude must clear the threshold of the naked eye (perceptibility ruling) |
| B layout | The two sides are made as color-block posters: ink black "The old way" vs vermilion "With shorts-kit", each with one 340px large number (14 days / 1 prompt) + 44px description + 32px list. After the collision the numbers bounce back 1.05→1 (2f late), and the description staggers left first and right after. From 54f a bottom conclusion bar (camera-engraved logo + brand slogan) presses across the slanted seam | The numbers themselves are the comparison conclusion. The set-up segment holds one rhetorical question, and an ink line foreshadows the slanted seam (leave the type band empty, don't draw type there) |
| C light layers | 3 radial gradient ellipses stretched along the diagonal (1.35:1, rotated −34°) (#c2311a / #ff5a1f / #ffb347, major axes 3000/2300/1700px, screen, no blur filter) + a film-gate overflow light line as a linear light band at the upper right edge, sweeping from upper right → lower left over 71f | Offset the light blobs in a trailing arrangement along the sweep direction, avoiding a perfectly concentric "flashlight feel". The gradient is soft by itself, saving a 90px large blur |
| C light intensity envelope | ease-in (t²) rise over 28f (24–52, charge-up) → the cut is hidden on the peak frame → ease-out convergence over 43f (afterglow). At the peak, overlay a 40% full-screen warm veil + a near-white-hot core (opacity=intensity³) + a light 2f lift at the cut point | Slow rise and fast convergence read as a glitch flash; the hot core burns up only near the peak |
| C washing out | At the peak, page filter: brightness raised 85%, contrast lowered 50%, saturate lowered 25%. The old picture's title fades to ~25% with the light intensity | This is where the "burned through" feel comes from. If the light is only overlaid and nothing is washed out, it reads as a sticker pasted on. If the title doesn't burn out with it, the viewer sees the text suddenly swap at the cut point |

---


## Faster project opening and switching (2026-10-31)
*Source: `mografy` | signal=30.2*

- Cause of the slow switch: every open compiled the scene and ran the full Chromium trial (setup plus five frames) before publishing. In the headless browser 3D scenes run on SwiftShader (software WebGL), so a Three.js film's setup and trial took 30–45 s, and the player only started after that. The thumbnail capture ran another headless setup 300 ms later, competing with the player.
- Opening an unverified build now calls `SceneHost.describe`: the headless page imports the module and returns `meta` and `params`, validated with the core schemas and `resolveParams`, without setup or a frame. The project publishes at once; `verifyLater` runs the full trial 4 s later, saves `{ key, meta, params }` to `.mografy/verified.json` on success, and publishes a scene error on failure. A build whose runtime key matches `verified.json` reopens without Chromium. Edits keep the blocking trial, so a broken edit never replaces a working version. Thumbnail capture waits 1.5 s.
- Player: `KEEP_LOADED = 2` projects stay set up in hidden iframes after switching away (one WebGL context each for 3D scenes); switching back to an unchanged one adopts the kept runtime instead of running setup. Stale versions of the same project are disposed. While a project loads, its saved thumbnail (`/__mografy/projects/thumb`) covers the stage and fades out when the film appears; an error removes it.
- Audio: every project serves files from `/__mografy/files/`, and the player cached decoded audio by URL, so two projects with the same audio path shared the first one's track. The audio URL now carries a project tag.
- `extras/cjk/subset-film-fonts.py` subsets each registered font to the characters in `scenes/`, `mografy.json` and the data files (`.json .md .txt .csv`) in `assets/` and `storyboards/`, plus ASCII and the vertical forms `cjk.ts` substitutes; it keeps woff/woff2 compression and the originals, and reports characters the source font lacks. Library code in `assets/` (for example `three.module.js`) is not scanned.
- Skill: `performance.md` gains an "Opening and switching speed" section, `three-d.md` the shader-compilation rules (constant light count, `compileAsync`, shared textures, no mipmaps on redrawn canvas textures), `cjk-typography.md` the subset step.
- Measurements (cloud workspace, aesthetic-usability, 74 s Three.js film): first open 45.8 s → 0.5 s; reopen with `verified.json` 0.0 s server time. Player switch between two kept projects 0.8–1.1 s, against 37.5 s for a first load in the same headless browser; the poster showed during the first load and the restored film drew its own frame and audio. Font subset 9.5 MB → 290 KB (346 characters) with identical frames. In that film, baking procedural textures into Cache Storage (project code, not the runtime) cut setup from 13.1 s to 9.6 s with identical frame hashes.
- New server tests: opening publishes before the trial and the background trial reports a broken setup; a build that passed its background trial reopens from `verified.json`. Validation: server 30/30 and web 14/14 tests passed.

---


## H.265 MP4 export (2026-10-31)
*Source: `mografy` | signal=29.6*

- `render.codec` (`h265` default, `h264`) selects the MP4 encoder; WebM is unchanged. H.265 uses libx265 with the `hvc1` tag (required by QuickTime, Safari and iOS). The Export dialog has a Codec row (changing it keeps the Quality preset), and `npx mografy export --codec h265|h264` overrides it for one export.
- `crf` and `bitrate` stay on the H.264 scale, so existing projects and the Quality presets keep their meaning; `hevcQuality` in core applies `HEVC_EQUIVALENT` (CRF unchanged, two-pass bitrate × 0.6). The `slow` encoder speed uses x265 `medium`.
- libx265 in FFmpeg 6 ignores `-pass` / `-passlogfile` (the stats file stays empty and pass 2 falls back to one-pass ABR). Two-pass H.265 passes `pass=1|2:stats=x265.log` through `-x265-params`, with FFmpeg running in the job's work folder: the parameter list is colon-separated, so an absolute Windows path cannot appear in it. `startFfmpeg` / `runFfmpeg` take an optional `cwd`.
- Measurements (cloud workspace, 2 cores, FFmpeg 6.1; 10-second excerpts decoded to lossless masters from the user's own exports, SSIM against the master):

| Excerpt (1280 × 720) | Encoder | Size | SSIM | PSNR dB | Encode |
| --- | --- | --- | --- | --- | --- |
| aesthetic-usability, 3D paper textures, 8 s at 30 fps, lossless master | x264 CRF 16 slow (the project's setting) | 23.1 MB | 0.9431 | 35.43 | 43 s |
| | **x265 CRF 16 medium** | **11.5 MB (50 %)** | 0.9408 | 35.46 | 41 s |
| | x265 CRF 16 slow | 11.8 MB | 0.9430 | 35.49 | 77 s |
| | x265 CRF 18 medium | 6.0 MB | 0.9361 | 35.37 | 31 s |
| mografy-montage, 2D, 8 s at 60 fps, lossless master | x264 CRF 14 slow | 1.20 MB | 0.9957 | 41.27 | 15 s |
| | **x265 CRF 14 medium** | **0.70 MB (58 %)** | 0.9954 | 41.25 | 15 s |
| | x265 CRF 16 medium | 0.54 MB | 0.9950 | 41.22 | 15 s |
| | x265 CRF 16 slow | 0.65 MB | 0.9951 | 41.24 | 35 s |
| shadow-psychology, the user's H.264 export as source, 10 s at 30 fps | x264 CRF 16 slow | 30.3 MB | 0.9494 | – | 54 s |
| | x265 CRF 16 medium | 15.6 MB (51 %) | 0.9416 | – | 55 s |
| | x265 CRF 14 medium | 25.9 MB | 0.9482 | – | 68 s |

- At the same CRF, x265 medium matched x264 slow on both lossless masters (PSNR within 0.03 dB, SSIM within 0.003; 2× crops of subtitles, small screen text, stars, gradients and paper grain showed no visible difference) at 50–58 % of the size and the same encode time, so `HEVC_EQUIVALENT` is `{ crfOffset: 0, bitrateScale: 0.6 }` (0.6 is a little above the measured ratio, so a two-pass H.265 target is never worse than the H.264 one). x265 `slow` took 1.9–2.4× as long for no smaller file, so the `slow` encoder speed uses x265 `medium`. SSIM falls fastest with CRF on paper grain (CRF 18 halves the size again but visibly softens the grain), so judge CRF increases on grainy films. Re-encoding an H.264 export favours x264, which re-finds its own block structure; the equivalence comes from lossless masters captured through the export path.
- `scripts/compress-video.py` takes `--codec h265|h264` (default `h265`) with the same CRF scale, checks that FFmpeg has libx265 and reports the codec in its JSON. `scripts/templates.ts` keeps H.264 for the website's preview loops.
- The Export dialog plays a finished MP4 in a `<video>` element. A browser without HEVC either reports an error or plays only the sound with a zero-size picture (Chromium on Linux); both now replace the player with a note that the file is fine and how to get H.264. The export end-to-end tests check that note where the test browser lacks HEVC and play the file where it has it; the progress/cancel/retry test exports H.264 through the new Codec choice.
- Validation (Linux cloud workspace, system FFmpeg 6.1 through `MOGRAFY_FFMPEG`, since the cloud has no bundled binary): `pnpm build`, `pnpm typecheck`; core 28, render 47 (including H.265 two-pass, H.265 CRF and H.264 two-pass exports with AAC, `hvc1` tag, full frame count and duration), server 30, web 15, CLI 52 (including `--codec` and the three export-dialog end-to-end tests) and compression 9 tests passed. `test:browser` covers the unchanged runtime package and was not rerun. Run `pnpm check` and `pnpm test:browser` on macOS to confirm, where the bundled FFmpeg (with libx265) and Playwright's Chromium are used.

---


## DO / DON'T (follow with no other context)
*Source: `Harishisonline` | signal=29.4*

1. DO daylight exteriors as bright, mildly warm-neutral noon: median luma 90-110, p2 30-45 (lifted, milky), p98 190-215; mean S 0.20-0.35. DON'T crush blacks (p2 < 15) in day shots.
2. DO a single hard-ish sun, ~45-55 deg elevation, from camera side/back-side, crisp-but-soft shadow edge (sun angle ~1.5-3 deg) on pavement; shadow side lit by a bright sky fill (shadow luma ~45-60 % of lit side, never black).
3. DO a saturated-but-light blue sky with big white cumulus; sky may push frame B-R to +30, but SKIN/ground must stay neutral-warm (B-R <= +5 on non-sky pixels).
4. DO interiors in daytime warm (B-R -15 to -45, R>B): yellow/green walls, window daylight + warm ceiling lamp.
5. DO cut every ~1.9 s (52 hard cuts detected + several whip/blur transitions in 105 s = ~33/min).
6. DO use whip-pan / motion-blur smears (11 s, 39 s, 53 s) and a white sparkle-puff flash (5, 13, 14, 17, 24.4, 87 s) as the "magic happens" transition.
7. DO swap faces as HARD decal swaps on beats (0-frame transition), not morphs. Hold each expression 0.2-1.0 s in reaction moments, 2-4 s in calm moments.
8. DO a reaction ladder on a surprise: base face -> wide round "shock" eyes (6-8 f) -> big laugh/scream -> shock again -> cut. (seen 23.0-24.4: smirk-laugh, shock, toothy grin, shock, puff)
9. DO eye darts in fear holds: pupils jump left/right every 4-5 frames inside wide white eyes (seen 46.2-47.2).
10. DO blinks as a 2-4 frame swap to a closed-eye cell (seen 7.75-7.88, closed "content" lines). ~1 blink per 2.5-4 s on held talking/idle shots.
11. DO single-tear face for sorrow: half-lidded droopy eyes + one tear drop from inner eye corner + small flat mouth, held 1-2 s on a push-in (53.9-54.1, 92.5-93.1).
12. DO angry/scream: squeezed angled brows, mouth wide open with red/pink tongue, hold 6-10 frames, then snap to "worried" (45.6 -> 46.2).
13. DON'T lip-sync the narrator to on-screen mouths: narration is first-person VO; characters' mouths hold one shape per beat (seen throughout). Only the speaking character in a quoted line gets 1-2 mouth swaps.
14. DO comedic "face erased" gag: plain dot eyes + tiny mouth face (8.38+) as a punchline.
15. DO captions: 1-3 words, white, heavy rounded sans, mixed/sentence case, thick black outline, centred ~y 70-75 % (lower than ours). No yellow emphasis seen.
16. DO set dressing dense and toy-like: flower beds, lamp posts, picket fences, bunting, chalked hopscotch/height marks, mailbox, pool, ice-cream truck; props sized big and readable.
17. DO lens mostly 24-35 mm eye-level MS/MCU with low/handheld-feel push-ins; ECUs of faces for emotional peaks (face fills 60-80 % width).
18. DO a night/dusk shot (57-58 s) only for the sad turn: dark (median 20-30), B-R +10.
19. DON'T leave hands near a prop the narration names without contact (seen: fridge magnets, cake, wheelchair wheels, height chart marker - all touched).
20. DON'T copy this creator's characters, sets or face decals; draw our own atlas cells in the same vocabulary.

---

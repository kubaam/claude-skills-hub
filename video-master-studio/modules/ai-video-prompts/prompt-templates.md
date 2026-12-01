# ai-video-prompts — Prompt Templates

> Consolidated best-of-all rules, numeric specs & code recipes (mined from `77` domain files across `18` repos).

## X1 · MIRROR GLITCH WARP — X ●●● (signature transition)
*Source: `pihu26112005` | signal=33.0*

**What it is:** the cut between two shots (or inside one shot) melts through a mirror-folded, zoom-blurred, chroma-split glitch and lands in a soft-focus pull to sharp.
**Use when:** person → B-roll, B-roll → person, any cut where the picture content changes completely. Self-warp (same shot, swap in place) allowed at a sentence boundary on a long static shot, max 2 per video. **Avoid when:** a cut falls within 0.9 s of the previous X1/X2 (use M1 instead).
**Text (✎):** none.
**Geometry / Graphics:** none drawn; the effect is a transform of the live frame (see build notes). Swap time Ts ✎ = the footage's own cut time (the swap frame never moves a cut).
**Motion (measured on the reference, 24 fps; two instances measured, short and long, see below the table):**

| t relative to Ts (s) [f] | Property | From → To | Ease |
|---|---|---|---|
| −0.17 → 0 [−4 → 0] (outgoing shot; up to −0.33 s [−8 f] for a longer build) | zoom blur strength | 0 → 1.0 | ease-in (t²) |
| same | scale about frame centre | 1.00 → 1.35 | ease-in |
| same | mirror fold (bottom half replaced by the flipped top half, blended) | 0 → 100 % | ease-in |
| same | chroma split (red +dx, blue −dx), dx | 0 → 0.02W [22 px] | ease-in |
| same | brightness lift | 0 → +25 % | ease-in |
| 0 [swap] | shot | outgoing → incoming (cut on the footage's own cut), incoming starts in the full-warp state | hard switch |
| 0 → +0.375 [0 → +9] (up to +0.46 s for the longer instance) | zoom blur, scale, mirror fold, chroma split, brightness | full → none (scale 1.35 → 1.00) | strong ease-out (quartic) |

Demo assignment (tuned): short X1 at the person → B-roll cut and at B-roll → person at a place change; long X1 (8 f in, 11 f out) on the B-roll → speaker return; X2 on B-roll → B-roll cuts, including man → plant. Hits of M1 on the final shot: 9.15 s and 9.65 s (scale 1.07 each, blur 4 px at 720 W).

Short instance (measured): warp-in 4 f + warp-out 9 f = 13 f (0.54 s) at 24 fps. Long instance (measured): warp-in 8 f + warp-out 11 f = 19 f (0.79 s). Choose short by default and long when the shot change is a big scene jump.
**Footage / plate behaviour:** both shots play live; only the pixels are warped; no frame is held or repeated.
**Captions during it:** per C1: lane empty from Ts − 0.17 s; new chunk's first word starts at Ts + 0.04 s to Ts + 0.08 s.
**Exit:** the effect ends by itself (warp-out reaches 0).
**Build notes:** per frame, in float: (1) zoom blur = mean of 12 copies scaled 1.0 → 1+z about the centre (z = 0.35 × strength); (2) mirror: `out[y] = lerp(frame[y], frame[H-1-y], a)` for the bottom half (fold line at 0.5H), `a` = fold amount; (3) chroma split: roll the R plane by +dx and the B plane by −dx; (4) multiply by 1 + lift. Clamp crop boxes to the frame. Keep the audio stream copied, untouched.
**Flow prompt text:** "At the cut from {{SHOT_A}} to {{SHOT_B}}, the picture quickly zooms in and blurs, folds into a mirrored reflection with a colourful red and blue edge split and a brief brightening, switches to the next shot in that same distorted state, and then smoothly un-warps and sharpens into focus in about a third of a second. Everything shown is the original footage; nothing new is added."
**Still-image state:** none (omit in stills).

---


## T1 · STACK TITLE SNAP — T ●●● (signature opener)
*Source: `pihu26112005` | signal=29.4*

**What it is:** a two-line stacked title appears small near the top, waits briefly, then snaps up to double size with a white lightning crack, glows, holds, and cuts out.
**Use when:** the opening line states the topic; the video starts on a speaker or calm shot; the first sentence has 2–3 topic words. **Avoid when:** the first 0.4 s already contains a hard cut or a face in the title block that cannot be moved (use Alt).
**Text (✎):** 2–3 words from the user's own words (or a title the user supplied), UPPERCASE, split into two lines (1–2 words per line), widest line ≤ 12 characters at final size (shrink the size so the widest line is ≤ 0.66W).
**Geometry / Graphics:** Title lavender fill with Glow violet outer glow (18 px radius, 55 % alpha). Final state in the Title block; small state in the small-state block (scale 0.50 of final, same centre x = 0.50W, top edge 0.085H).
**Motion (measured on the reference, 24 fps):**

| t (s) [f] | Element | Property | From → To | Ease |
|---|---|---|---|---|
| 0.33–0.42 [8–10] ✎ | title | alpha | 0 → 1 (small state) | linear, 2 f |
| 0.42–0.67 [10–16] | title | scale | 0.50 → 0.52 (slow creep) | linear |
| 0.67–0.96 [16–23] (tuned when the first cut is < 2 s away: 0.45–0.74 [11–18]) | title | scale | 0.52 → 1.00 (width 0.344W → 0.658W); top edge 0.085H → 0.053H | strong ease-out (quartic) |
| 0.67–1.08 [16–26] | title | glow alpha | 55 % → 100 % at 1.0 s → 55 % | triangle |
| 0.96–2.50 [23–60] ✎ | title | hold | final state, no motion | — |
| 2.50–2.58 [60–62] ✎ | title | alpha | 1 → 0 | linear, 2 f |

Tuned for a first cut at 1.83 s: fade-in 0.30 s, snap 0.45–0.74 s, hold to 1.28 s, fade-out 1.28–1.36 s (X1 window starts 1.67 s); bolts 0.45–0.87 s. The 1.2 s minimum after the snap yields when a cut is closer than 2.6 s.

Start time ✎: 0.33 s after the first word (≈ 0.3–0.5 s into the video). Hold ✎: until 0.3–0.4 s before the first big transition, never longer than 2.6 s total on screen; minimum 1.2 s on screen after the snap.
**Footage / plate behaviour:** footage untouched.
**Captions during it:** captions run normally in the caption lane; the title never shares a region with them.
**Exit:** 2 f linear fade, at least 0.3 s before any X1/X2 window starts.
**Build notes:** render the title once at final size with Pillow at 2× (supersampled) with glow baked into an RGBA layer; scale that layer per frame with `Image.resize` (LANCZOS) around the top-centre anchor.
**Flow prompt text:** "Early in the video, a short two-line title in all capital letters, reading {{TITLE_LINE_1}} over {{TITLE_LINE_2}}, fades in small near the top of the frame in soft lavender with a gentle violet glow. After a moment it smoothly grows to about double size while a white lightning crack flashes across the edges of the picture, then it holds for about a second and a half and disappears. It never covers the speaker's face."
**Still-image state:** final state (size 1.00, glow 55 %).

---


## 1.5 Motion language
*Source: `pihu26112005` | signal=29.4*

| Family | Easing | Typical duration |
|---|---|---|
| Card rise | exponential ease-out (1 − 2^(−10u)) from below the page | 0.45 s (opener), most of the move in the first 0.2 s |
| Card expand to full frame | smoother-step in-out (slow start, fast middle) | 0.8 s |
| Card settle (full frame to card) | cubic ease-out | 0.7–1.6 s (reference 1.6 s; the demo used 0.7 s) |
| Slide aside | cubic ease-in, footage moves right off frame | 0.5 s |
| Slide return | exponential ease-out, footage enters from the right | 0.5 s |
| Caption word | ease-out alpha ramp, no movement | 0.08–0.1 s |
| Caption chunk change | hard cut, bar resizes in the same frame | 1 f |
| Title / chip | alpha + 0.012H rise (title); letter-by-letter type-on at 0.065 s per letter (chip) | 0.3 s / 0.5 s |
| Cuts | hard cut inside the card or full frame, no effect | 0 f |

Never: bounce, overshoot, spring, rotation, tilt, glitch, shake, blur, flashes, colour accents, wipes other than the slide, scale pops on captions, effects on cuts.

---


## 1.5 Motion language
*Source: `pihu26112005` | signal=28.8*

- Keyword enter (measured shape, timing tuned): blurred and slightly large, resolving to sharp while fading in; 0.26 s (6 frames), ease-out cubic; scale 1.12 → 1, blur radius 12 px → 0, alpha 0 → 1. Reference shows a motion-blur streak on arrival.
- Keyword exit: 0.14 s, alpha 1 → 0 with blur 0 → 6 px. Always finishes before the next keyword starts (the reference crossfades two keywords; this skill keeps them apart so captions never overlap).
- Stack word enter: 0.20 s, ease-out cubic, scale 1.1 → 1, blur 8 px → 0, alpha 0 → 1. Words appear one by one at their spoken time and stay.
- Stack exit: the whole group fades together 0.12 s, alpha 1 → 0, 0.5 s after its last word starts, and never later than 0.15 s before the next group or solo word starts.
- Holds: keyword stays 0.65–1.45 s (long enough to read, then clears; a keyword never outlives the shot it was placed for if the next shot has a face in the arch zone).
- Never: bounce, overshoot, letter-by-letter typing, slides, shake, flashes, colour changes, boxes.

---


## 1.5 Motion language
*Source: `pihu26112005` | signal=28.8*

| Family | Easing | Typical duration |
|---|---|---|
| Caption word | hard pop on the word's spoken start; bar is already there | 1 f |
| Caption chunk change | hard cut (bar replaced) | 1 f |
| Brush on / off | linear reveal along the stroke direction, hard edge; off wipes in the same direction | on 0.21 s, off 0.35 s |
| Echo stack | ease-out cubic 1−(1−t)³ | 0.78 s |
| Torn wipe in | ease-in cubic t³ | 0.22 s |
| Torn wipe out | ease-out cubic | 0.28 s |
| Bubble pop | ease-out cubic from 5 % size about the tail tip | 0.34 s |
| Bubble exit | ease-in cubic, polygon morphs to the frame | 0.30 s |
| Card slide in / out | ease-out in 0.35 s / ease-in out 0.30 s, with 8° extra tilt while off-screen | — |

Never: bounce, overshoot, spring, letter-by-letter typing, fades on captions, blur, glitch, camera shake, flashes, colour grading of footage, rounded caption bars, drop shadows on caption text.

---


## K1 · GIANT GRADIENT KEYWORD — K ●●● (signature)
*Source: `pihu26112005` | signal=27.3*

**What it is:** one meaning-carrying word, huge and extra bold, directly under the small line. It comes in out of a blur, sliding a few pixels from the left, and its colour runs from bright on the left edge to dark on the right.
**Use when:** every chunk has one. **Avoid when:** never; at most one per chunk.
**Text (✎):** one user word, as written (with its trailing punctuation). Choose a noun, verb or number that carries the meaning; never an article, preposition or conjunction. Make it the last word of its chunk.
**Geometry / Graphics:** Keyword type per 1.4, centred on x = 0.50W. Baseline = lane small-line centre y + 0.94 × keyword size. Colour from the cycle (K2) with the gradient per 1.2. Font size 0.16W, shrunk until the width ≤ 0.84W (K3). No shadow.
**Contrast (generic rule):** before building, measure the mean luma of the footage under the keyword's box at keyword start + 0.35 s. Luma ≥ 0.50: dark gradient (as 1.1) with a soft white halo (glyph mask blurred 9 px at 2×, 60 %). Luma < 0.50: light gradient (left = colour + 62 % toward white, right = colour + 28 % toward white) with a soft dark halo (45–55 %). Keywords must stay clearly readable on mid-tone shots such as beige clothing.
**Motion (measured on the reference, 30 fps; keyword at 1.10 s):**

| t (s) [f] | Element | Property | From → To | Ease |
|---|---|---|---|---|
| keyword start ✎ | keyword | alpha | 0 → 1 | ease-out cubic, 9 f |
| keyword start ✎ | keyword | blur radius | 14 px → 0 | ease-out cubic, 9 f |
| keyword start ✎ | keyword | x offset | −0.04W → 0 | ease-out cubic, 9 f |

Keyword start = the keyword's spoken start time.
**Footage / plate behaviour:** untouched; the keyword may overlap hair, shoulders or objects but never a speaking face (1.7).
**Captions during it:** sits under the small line of its own chunk.
**Exit:** C3.
**Build notes:** draw the glyph mask at 2× with per-letter tracking, fill with a numpy horizontal gradient, downscale; per frame apply `GaussianBlur(14·(1−e))` and alpha on the pre-rendered patch.
**Flow prompt text:** "Directly under the small line, one very large, heavy, rounded word, {{KEYWORD}}, comes into focus out of a blur while sliding in a little from the left. Its colour is {{COLOUR}}, bright at the left edge and darkening to the right."
**Still-image state:** the keyword, settled.

---


## L1 · LIGHTNING CRACK — L ●●● (signature, always with T1)
*Source: `pihu26112005` | signal=27.0*

**What it is:** two or three jagged white cracks flicker across the picture while the title snaps up.
**Use when:** with T1; optionally once more at a payoff word (max 2 per video). **Avoid when:** the face box fills > 60 % of W and no side margin is free (shorten to the top and bottom edges only).
**Text (✎):** none.
**Geometry / Graphics:** 2–3 polylines, each 8–14 random-walk points, running from one frame edge to another. Width tapers 17 px → 5 px [at 1080 W; tuned up from 10 → 3, which read too thin at 720 W]. White core with a 14 px #DCCBFF glow (blur sigma 0.8 x radius, gain 3.0). Bolts run edge to edge below or beside the face box (e.g. left edge y 0.56H to right edge y 0.47H; left edge y 0.30H to bottom x 0.22W; right edge y 0.12H to bottom x 0.82W). All points stay ≥ 0.04W away from the face box.
**Motion (measured on the reference, 24 fps):**

| t (s) [f] | Element | Property | From → To | Ease |
|---|---|---|---|---|
| 0.67–0.75 [16–18] ✎ | bolts | alpha | thin cracks 40 % → full | step |
| 0.75–1.04 [18–25] | bolts | per-frame | redraw with new jitter (≤ 0.02W) every frame; peak at 0.75 s [18] and 1.0 s [24] | flicker |
| 1.04–1.08 [25–26] | bolts | alpha | 100 % → 0 | 1–2 f |

Total 0.42 s (10–11 f). The bolt seed is fixed per video so a re-render is identical.
**Footage / plate behaviour:** footage untouched under the bolts; add +6 % brightness during the two peaks (optional).
**Captions during it:** unchanged.
**Exit:** hard cut after the last flicker frame.
**Build notes:** draw at 2× on an RGBA layer, blur a copy for the glow, composite with screen blending; avoid the face box by rejecting points inside it (inflate by 0.04W).
**Flow prompt text:** "As the title grows, a few thin jagged white lightning cracks flicker quickly across the edges of the picture for under half a second, never crossing the speaker's face, then vanish."
**Still-image state:** none (omit in stills).

---


## C1 · ARC CROWN KEYWORD — C high (signature, measured)
*Source: `pihu26112005` | signal=27.0*

**What it is:** the key word of each phrase as a bold accent arch above the head, extruded, resolving from a blur.
**Use when:** every phrase has one stand-out word: topic noun, verb of an instruction, number, time phrase, payoff word.
**Avoid when:** the word is an article or preposition; the same word would repeat within 1.5 s.
**Text (✎):** one user word (with its own punctuation) per keyword, max 12 characters before shrinking; max 1 per phrase, 0.9–1.4 keywords per second at most (demo: 8 in 10 s).
**Geometry / Graphics:** circle radius 0.95W; letters centred on the arc, each rotated to the tangent (right letters clockwise); extrusion 8 px at 2x supersample (4 px final) downward in accent depth; shadow blur 7 px offset +5 px at 50 %. Apex baseline y 0.115H.
**Motion:**
| t | Element | Property | From → To | Ease |
|---|---|---|---|---|
| start (word's spoken time) → +0.26 s (6 f) | keyword | scale / blur / alpha | 1.12 / 12 px / 0 → 1 / 0 / 1 | ease-out cubic |
| hold | keyword | all | static | — |
| end − 0.14 s | keyword | alpha / blur | 1 → 0 / 0 → 6 px | linear |
**Footage:** untouched. **Captions during it:** stack words below (C2).
**Exit:** fade as above, ends at least 0.02 s before the next keyword starts.
**Build notes:** build the arch once per word at 2x: render each glyph on its own RGBA, rotate by the tangent angle about its baseline centre, paste at the circle point; derive extrusion from the alpha silhouette stacked 1–8 px; downscale with Lanczos; animate by resizing/blurring the sprite per frame about the apex.
**Flow prompt text:** "As the speaker says {{WORD}}, that word appears in big bold {{ACCENT COLOUR}} capital letters curved in an arch just above the head, with a small solid 3D edge and a soft shadow; it sharpens in from a blur and fades out smoothly after about a second."
**Still-image state:** arch word settled above the head, sharp.

---


## Parameters
*Source: `VisualxIntelligence` | signal=26.4*

| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| orbit | Camera keyframes unfolded frame by frame along a monotone cubic Hermite spline (velocity continuous at keyframes, no hitches). Frames 0→30, rotX 48/rotY −30/rotZ 9/zoom 1.9 orbiting to rotX 42/rotY 24/rotZ −6/zoom 1.8, persp 1100 | The close-up's four-piece set is indispensable: side tilt angle + perceptible height + orbit + high-contrast dark material (Q7, called out item by item by the user) |
| Stack height | STACK_STEP=3px physical layer height × 26 cards → top card z≈78px; pose jitter px/py by the deterministic formula `(((k*7)%9)−4)*2` ±8px, rotZ ±3° | Jitter must be deterministic pseudo-random (hard rule: renders must be reproducible); true randomness would jitter between renders |
| Graphite desktop | 4 layers stacked: a top-light radial that expands as the camera pulls back + a 104deg wide specular highlight band + a deterministic feTurbulence anisotropic brushed-grain tile (baseFrequency 0.0018×0.62, alpha 0.4) + a 115deg cool-grey gradient; the plane extends outward 4000px, soft-edged into the dark scene in the distance. The page board (screenshot content area x 352-1568 + paper extension) is covered at the start by a 0.88 darkening layer and revealed from 34→64f by a soft-edged aperture centred on the pile; cards landing in unlit areas are darkened by the same formula | Do not go back to fading the metal out of the whole layer and swapping in full-screen white paper - the dark/light contrast is the source of this shot's texture; the brushed grain's contrast must be lowered in the 0.5x overhead, otherwise moiré appears |
| Anticipation beat | 10f before the first dealing cue (26→36): the whole pile presses down 48px (about sixty percent of the pile height) + the top card pulls back 30px opposite to the dealing direction, easing easeOut, released the instant the first card goes | **The amplitude must exceed the naked-eye threshold**: the initial 4px/2px was tested by the user as completely imperceptible, and only after enlarging 12 times (48/30px) was it ruled as passing (precedent 2026-07-09 evolution round #2) - after rendering, self-check "can you see the wind-up without going frame by frame"; if you cannot see it, it is as good as not done; the frame budget is taken from the tail of the orbit and does not squeeze the deal segment |
| Deal beat | Cue of card k = 36 + 4k − 0.0792·k(k−1), interval shrinking from 4f to 0.2f | A uniform interval immediately looks mechanical; a uniform acceleration that is not fierce enough was also rejected - it must be "hard-accelerating" level (R2/B3) |
| Card quantity | 10 real cards + 16 extras = 26 cards; the grid extends 5 rows downward, paper extended 2036px | Without enough cards the sense of inflow does not hold - better too many than too few; extras land in real extended grid positions and do not float (Q9) |
| Single-card flight | deal 8f (bezier(0.3,0,0.2,1), z arc apex +110px sin, scale peak 1.06) + settle 4f (bezier(0.3,0,0.25,1.15) slight overshoot) + press 0.996→1 rebound 2f | For the landing to bounce it needs a bezier with y1>1; settle+press total 6f ≈ 30% of the 8f flight - a fast stop with enough cushion (Principle 5 proportion); after settling, force an identity transform to prevent sub-pixel drift on the tilted board |
| Closing drag hierarchy | Settling in layers within the rest segment: the card body locks as soon as the press rebound ends, the landing shadow `0 32px→0 2px` converges 2-4f behind the card body, and the flight afterimage's opacity tail drags on another 3-5f before dissipating | Borrowing the drag hierarchy of Principle 5 (root → primary → secondary offset by 2-4f); the 0.5s rest stillness precedent is unchanged - the layer offset happens at the head of the rest segment and everything is locked dead by the end of rest (the pattern has been distilled into assets/lib/helpers/motion.ts lagged) |
| Motion blur (single card) | In flight, a 5% path-lagging blur(6px) afterimage, opacity 0.25·(1−t) | A ghost afterimage is cheaper than true motion blur and sufficient - keep this approach at single-card level |
| Motion blur (camera) | For fast camera-move segments of ≥30px/f such as the chasing scroll, wrap the shot with `@remotion/motion-blur`'s `<CameraMotionBlur shutterAngle={180} samples={10}>`; use `<Sequence>` to cut the wrapped range to the start of the fast segment, and do not wrap the slow close-up segment (<10px/f) | At 30fps a camera jumping 50-70px per

*(truncated for brevity)*

---


## 1.4 Typography
*Source: `pihu26112005` | signal=25.8*

| Use | Look | Preferred free font | Fallbacks | Size |
|---|---|---|---|---|
| Giant word | High-contrast Didone capitals, heavy stems, hairline serifs, letters nearly touching, uppercase always | Bodoni Moda, weight 900, optical size 14 (low), plus a 1.5 px same-colour stroke | Playfair Display Black, Libre Bodoni Bold | Fit the word to 0.93W wide; cap height capped by the band (1.3). Letter-spacing −0.02em |
| Caption word | Same family, bold, lowercase as written; first letter capital only if the user wrote it so | Bodoni Moda, weight 800, optical size 14 (low), plus a 0.6 px same-colour stroke | Playfair Display Bold, Libre Bodoni Bold | ≈ 0.143W [154] so that two words "xxxxx xxxxxx" of 12 characters span ≈ 0.79W; letter-spacing −0.005em; word space 0.22em |
| Caps keyword | Caption face, converted to UPPERCASE, same size and colour | Bodoni Moda 800 / opsz 14 + 0.6 px stroke | as above | same as caption words |

**Hairline rule:** every stroke must stay visible on bright and mid-tone footage. Never use a high optical size (it thins the hairlines of H, W, M, A until words read broken, e.g. "H APPENS"). Use the LOW optical-size axis (≈14, the sturdy text cut), weight ≥ 800, a same-colour stroke (giant 1.5 px, caption 0.6 px at W = 720, drawn at 2×) and the soft shadow below. Check a full-size crop of one giant word before delivering. Punctuation on caption words is exactly the user's ("first," stays "FIRST,").

Rules: one family, one colour. Giant words are always uppercase and drop trailing punctuation. Caption words keep the user's case and punctuation; only the keyword is uppercased. Draw letter by letter with the font's own advances (tracking via an offset). Font note: identified by letterform only (ball-terminal Didone with extreme stroke contrast); check against a reference crop, then fall back in the order above. Download from the Google Fonts GitHub repo if missing.

Shadow: caption (0, +3 px, blur 6 px, #000000 at 60 %) plus a tight edge shadow (0, +1 px, blur 1.5 px, 55 %); giant (0, +5 px, blur 12 px, 55 %) plus the same tight edge shadow. Values at W = 720. Without them the yellow disappears on cream walls and wood.

---


## How the shape was decided
*Source: `VisualxIntelligence` | signal=25.8*

Four steps, each answering a fault in the last version:

1. Instead of a human subject, a big proportional box as a placeholder for the subject's placement, with no hands.
2. Absurd colours (red, yellow, green) so it stands out.
3. A pattern, so it cannot be mistaken for the set's own boxes.
4. A more unique shape than a box, so it does not contradict other boxes.

Between 3 and 4 the render also had a black facing bar, which was an unexplained mark. It was replaced by a white dot.

Why each part exists:

- **Pill shape.** No set object is a pill, so nothing in the set can be confused with it (crates and blocks are boxes).
- **Loud colour and diagonal stripes.** Nothing in a set looks like it, and the colour names the person in the prompt. The stripes are a 64 px texture of diagonal bands, 16 px colour and 16 px near-black `#141414` (`engine/cinematic/src/standins.ts`).
- **White dot at eye height.** It shows which way the subject faces and where the eyes are. In a result the dot was never copied: no stripes, capsule shapes or white dots appeared in the CAM06 and SC07 results (`release-media/CAM06-Orbit/looks/boxes-VB-out.mp4`, `release-media/SC07-AlleyFight/looks/boxes-VB-out.mp4`).
- **One fixed colour pair per tint**, so a prompt can name a person from the tint alone: red-and-black (`#e3261f`), yellow-and-black (`#ffe600`), green (`#1fa84a`), blue (`#1f5fe3`), magenta (`#d81fb5`), orange (`#ff7a00`), cyan (`#00c8d7`). Alex, Kit and Vic are red; Sam, Rook and Brick are yellow.
- **Products use the same pill**, 24 cm tall and 12 cm across, with the dot at 62 percent of its height, magenta by default (`engine/cinematic/src/kit/pill.ts`). A person-sized pill is 1.75 m tall with the dot at 0.925 of its height, about 1.62 m (`engine/cinematic/src/kit/actors.ts`, `PROP_EYE`).

---


## Parameters
*Source: `howznguyen` | signal=25.2*

| Parameter | Typical value | Feel when tuning |
|------|--------|----------|
| orbit | the camera keyframes unfold frame by frame along a monotonic cubic Hermite spline (velocity is continuous at keyframes, no hitch). Frames 0→30, rotX 48/rotY −30/rotZ 9/zoom 1.9 orbiting to rotX 42/rotY 24/rotZ −6/zoom 1.8, persp 1100 | The close-up set of four cannot lose any one: a side tilt angle + perceivable height + orbit + high-contrast dark material (Q7, each named by the user) |
| Stack height | STACK_STEP=3px physical layer height × 26 cards → top card z≈78px; pose jitter px/py by the deterministic formula `(((k*7)%9)−4)*2` ±8px, rotZ ±3° | Jitter must be deterministic pseudo-random (hard rule: renders must be reproducible); true random jitters between renders |
| Graphite tabletop | 4 layers: a top-light radial that widens as the camera pulls back + a 104deg wide mirror highlight band + a small tiled image of deterministic feTurbulence anisotropic brushed texture (baseFrequency 0.0018×0.62, alpha 0.4) + a 115deg cool-gray gradient. The plane extends 4000px outward and fades softly into the dark field in the distance. The page board (screenshot content area x 352–1568 + paper extension) is covered by a 0.88 dark layer at the opening and revealed from 34→64f by a soft-edged aperture centered on the deck; cards that land in the unlit area are darkened by the same formula | Do not go back to fading the whole metal layer out for a full-screen white sheet: the dark/light contrast is where this shot's texture comes from. The brushed grain needs lower contrast in the 0.5x overhead or it moirés |
| Anticipation | 10f before the first cue (26→36): the whole deck presses down 48px (about sixty percent of the deck height) + the top card pulls back 30px opposite to the deal direction, easeOut, released at the instant of the first deal | **The amplitude must pass the naked-eye threshold**: the first version at 4px/2px was tested by the user as completely imperceptible, and it was only approved after magnifying 12 times (48/30px) (precedent 2026-07-09 evolution round #2). After rendering, self-check "can the wind-up be seen without stepping frame by frame"; if not, it is as if it was not done. The frame budget is taken from the end of the orbit and does not squeeze the deal section |
| Deal beat | card k cue = 36 + 4k − 0.0792·k(k−1), gap shrinks from 4f to 0.2f | Even spacing looks mechanical at once; constant acceleration that is not harsh enough was also rejected: it must be "hard-accelerating" level (R2/B3) |
| Card quantity | 10 real cards + 16 extras = 26 cards; the grid extends 5 rows down, paper extended 2036px | Without enough cards the sense of pouring in does not hold: better too many than too few. Extras land in real extended grid slots and do not float (Q9) |
| Single card flight | deal 8f (bezier(0.3,0,0.2,1), z arc apex +110px sin, scale peak 1.06) + settle 4f (bezier(0.3,0,0.25,1.15) light overshoot) + press 0.996→1 rebound 2f | A landing bounce needs a bezier with y1>1. Settle+press total 6f, about 30% of the 8f flight: a fast stop gets enough cushion (principle 5 ratio). After settling, force an identity transform to prevent sub-pixel drift on the tilted board |
| Closing drag hierarchy | settle in layers within the rest section: card body locks as soon as the press rebound ends, the landing shadow `0 32px→0 2px` converges 2–4f after the card body, the flight ghost opacity tail fades another 3–5f later | Borrowed from the drag hierarchy of principle 5 (root → main → secondary offset by 2–4f). The 0.5s rest stillness precedent is unchanged: the layer offset happens at the head of the rest section and everything is locked by the end of rest (the pattern has been extracted to assets/lib/helpers/motion.ts lagged) |
| Motion blur (single card) | during flight a 5% path-lag blur(6px) ghost, opacity 0.25·(1−t) | A ghost trail is cheaper than true motion blur and good enough; keep this approach at the single-card level |
| Motion blur (camera) | for fast camera moves such as the chase scroll at ≥30px/f, wrap the shot with `<CameraMotionBlur shutterAngle={180} samples={10}>` from `@remotion/motion-blur`; use `<Sequence>` to cut the wrapped range to the start of the fast section, and do not wrap slow close-up sections (<10px/f) | At 30fps a camera jump of 50–70px per frame strobes, and the trail of a fast pan is the physical instinct of a film camera. A larger shutterAngle means a longer trail (>270 looks smeared), and samples

*(truncated for brevity)*

---


## TUNING NOTES (from the demo2 render, 720x1280, 24 fps)
*Source: `pihu26112005` | signal=25.0*

- Card rise 0.0–0.45 s (exponential ease-out) so the speaker's face is visible by 0.2 s; bar started with the first word at 0.10 s.
- Card 1 hold 0.45–2.35 s; K1 expand 2.35–3.15 s (cut at 1.83 s is 0.5 s earlier; the next cut at 3.25 s lands after the expand).
- Bar font 0.085W (61 px at W 720); "automate your" and "investments," split because the 3-word chunk would exceed 0.92W; "about earning more." (19 characters) fits.
- C3 serif line used on "what's left." (5.70–6.85 s) at y 0.60H, clear of the grocery face (y 0.10–0.37H).
- D1: staircase "Do it / for one / year" at 0.085W starting 6.90 s over the plant shot, slide-out 7.05–7.55 s, chip "ONE YEAR" typed 7.58–8.10 s, inset still of the plant shot with the label "year" 7.66–8.02 s, page hidden the footage for 0.87 s (7.55–8.42 s) and covered the cut at 8.375 s; D2 slide-in 8.42–8.92 s; K2 settle 8.95–9.65 s with Card 2; last bar "happens." held to 9.92 s.
- The title (Saving) is covered by the card during K1; no tick lines or title return after the page changes to cocoa.
- Anchor table used (face y, fraction of card height): S1 0.275/0.30, S2 0.5/0.5, S3 0.5/0.5, S4 0.24/0.25, S5 0.5/0.5, S6 0.275/0.30.

---


## The rates
*Source: `VisualxIntelligence` | signal=24.6*

Rates of the earlier hosted API, in credits, read from its bills.

| Resolution | No video input: per output second | With video input: per (input + output) second |
|---|---|---|
| 480p draft | 122.2 | 72.9 |
| 720p | 269.3 | 165.5 |
| 1080p | 675.4 | 406.1 |
| 4K | 1085.3 | 673 |

- A draft bills the 480p rate. Its final bills the 1080p rate. The saving of a draft is the lower resolution, not a lower rate ([definition](tein-endpoint.md#what-a-draft-is)).
- With a video reference the billed seconds are input plus output, and never fewer than the output plus two thirds of the output, rounded up (a 30 s output bills at least 50 s).
- Images and audio add nothing.
- The minimum explains the extend bills: a 30 s extension from a 12 s tail (STORY03) billed 50 s x 72.9 = 3,645 credits (observed), and 50 s x 406.1 = 20,305 at 1080p (observed).
- Failed jobs are refunded.
- The provider's own rate table of 11 Oct listed 487.3 and 292.8 for 1080p. The bills matched 675.4 and 406.1, so that table was out of date.

Why the rates fit: a 7 s pill clip as a draft is 14 s x 72.9 = 1,020.6 credits (observed for CAM06, CAM01, CAM02 and others). A 29 s sheet draft is 29 s x 122.2 = 3,543.8 (observed). A 29 s sheet final is 29 x 675.4 = 19,586.6 (observed). A 30 s text-only 4K clip is 30 x 1,085.3 = 32,559 (observed).

---


## C1 · LEAD-IN + GIANT KEYWORD — C ●●● (signature, the caption system)
*Source: `pihu26112005` | signal=23.7*

**What it is:** a phrase builds in two layers. Small white heavy words pop in one by one under the face, then the last meaning word lands below them as a giant water-filled word. The whole chunk is replaced at once by the next.
**Use when:** always, on any shot with speech or phrases. **Avoid when:** the keyword is longer than 14 characters and would shrink under 0.12W (use C2).
**Text (✎):** the user's exact words, case as written. Chunk = 1–4 lead-in words + 1 keyword (a keyword may carry trailing punctuation). Split at punctuation and natural phrases; never end the lead-in on an article, preposition or conjunction when the keyword could not follow it; the keyword is the strongest noun, verb or number of the chunk and is usually the last word. Chunk length 0.8–2.0 s.
**Geometry / Graphics:** lead-in lane and keyword lane (1.3). Lead-in wraps balanced into at most 2 lines if the single line exceeds 0.84W; lines are centred on x = 0.50W and stack upward from the last baseline. Keyword fits 0.92W, cap 0.34W.
**Motion (measured on the reference, 30 fps; chunk "at the payoff / can": words at 1.9, 2.2, 2.3 s, keyword at 2.6 s, chunk gone at 2.83 s):**

| t (s) | Element | Property | From → To | Ease |
|---|---|---|---|---|
| word start ✎ | lead-in word | alpha | 0 → 1 | ease-out, 0.10 s |
| keyword start ✎ | keyword | alpha | 0 → 1 | ease-out, 0.10 s |
| chunk end ✎ | all words | alpha | 1 → 0 | hard cut, same frame as the next chunk's first word |

Word start = the word's spoken start time. Chunk end = the next chunk's start, or min(last word end + 0.4 s, next cut), or end − 0.25 s for the last chunk.
**Footage / plate behaviour:** untouched.
**Captions during it:** this is the caption system.
**Exit:** hard cut.
**Build notes:** render each state (chunk, words visible) once at 2×, quantise alpha to 1/8 steps for caching; lead-in in white with shadow, keyword as a glyph mask filled from the pre-rendered water texture (same screen position every time); measure with `font.getlength`; Archivo variable axes order in Pillow is [weight, width].
**Flow prompt text:** "In the lower middle of the frame, captions build up in two layers. Small, very bold white words appear one by one under the speaker's chin, and then the key word, {{KEYWORD}}, appears below them very large in chunky lettering filled with a blue water texture of pale and deep blue, almost as wide as the frame. When the phrase is done it is replaced at once by the next one. The only words are {{CAPTION_WORDS}}."
**Still-image state:** one full chunk.

---


## Limits to design for
*Source: `VisualxIntelligence` | signal=23.4*

All per Tein's docs. The provider's own limits, as read from its documentation, are in one table in [seedance-notes.md](seedance-notes.md#2-limits).

- Reference videos: up to 10, each 2 to 30 s (an edit source at least 4 s), together at most 30 s. **Keep references under 29 s.** Tein's check adds the clip lengths and refuses a total over 30.05 s (30.00 s and 30.05 s pass; [tein/limits.md](tein/limits.md)). The earlier hosted API used in the original tests refused some clips at 30.00 s, and the 29 s film here was sent with a 28.92 s reference, so this repo keeps the margin.
- Images: up to 30, each side 300 to 6000 px, at most 30 MB, aspect 0.40 to 2.50. Outside that the request is refused, unless `auto_fit_images: true`.
- Audio: up to 10 clips, each 2 to 30 s, together at most 30 s. Anything not mp3 or wav is converted.
- Output: 4 to 30 s.
- Filters refuse the job and charge nothing: `content_blocked`, `face_detected` (set `pass_faces: true`), `copyright_blocked`. Creative mode needs an approved application.
- Tein has a `reference_roles` field (Omni Reference only, see [tein/api-reference.md](tein/api-reference.md)). This repo sets roles in the prompt text, so nothing here depends on it.

---


## C3 · CHUNK LIFETIME AND FADE — C ●● (signature timing)
*Source: `pihu26112005` | signal=23.4*

**What it is:** a chunk stays after its keyword lands, then fades out as one block.
**Use when:** every chunk. **Avoid when:** it is the last chunk (E1).
**Text (✎):** none. **Geometry / Graphics:** none.
**Motion (measured on the reference, 30 fps: keyword landed 1.10 s, gone at 3.2 s; the next keyword in its lane landed at 3.5 s):**

| t (s) [f] | Element | Property | From → To | Ease |
|---|---|---|---|---|
| end − 0.30 s ✎ | whole chunk | alpha | 1 → 0 | linear, 9 f |

Chunk end ✎ = the next chunk's first word + 0.12 s, with a linear 0.12 s cross-fade starting at that first word (≤ 0.15 s); if the gap to the next chunk is longer than 2.6 s after the keyword, fade out over 0.25 s at keyword start + 2.6 s. Only one chunk is ever on screen apart from that cross-fade.
**Footage / plate behaviour:** untouched.
**Captions during it:** per above.
**Exit:** this is the exit.
**Build notes:** multiply the chunk layer's alpha by `(end − t) / 0.30` in the last 0.30 s.
**Flow prompt text:** "After about two seconds a caption phrase fades away smoothly as one block, just before the next phrase in the same position arrives."
**Still-image state:** none.

---


## Voice
*Source: `VisualxIntelligence` | signal=22.8*

- The voice clip is a recording of the person, 14.5 s, mono. It goes in as `@audio1`. The prompt takes timbre, pitch, accent and pace and no words.
- 5 to 10 s of clean speech works best (third-party guide).
- Words come from the dialogue block. Other voices are generated.
- Seedance does not obey seconds in the text. The first word landed about 2 s early, and when the first word was asked at 9.5 s and 10 s it landed near 8 s. A supplied recording padded with silence put the first word on target (a 20.9 s recording padded to 29.4 s).
- Seedance drops words from long lines and speaks faster than expected. Measured speech was about 11 s where 17 s was planned.
- Lip sync with a supplied recording is unverified. The mouth check shows movement, not sync (see [qa-prompt-and-video.md](qa-prompt-and-video.md)). Judging sync needs a person who listens.

---


## TUNING NOTES (from the demo2 render, 720x1280, 24 fps)
*Source: `pihu26112005` | signal=22.7*

- Speech starts at 0.10 s, so T1 ran 0.17–0.98 s under the first captions; strokes avoided x 0.20–0.80 above y 0.78 and the face stayed visible.
- Lanes used: 0.62H on speaker shots, 0.66H on the plant shot, 0.68H on the grocery shot.
- P1 on the phone shot 3.25–4.85 s: labels "automate your" (0.47W, 0.115H, +9°) and "investments," (0.60W, 0.25H, +6°, from 3.78 s); bubble morph 4.55–4.85 s; these two labels carry those words, C1 skipped.
- W1 at the 4.917 s cut ran 4.70–5.20 s (no speaking face on either side).
- W2 first used peak top 0.05H and covered the speaker's face for about 3 f; moving the peak to 0.46H fixed it.
- K1: card 1 at 1.95–3.15 s (right, +3°, speaker still), card 2 at 6.75–8.20 s (left, −3°, still of the earlier shot).
- Keyword yellow words: money, earning, yourself, spend, left., year, watch, happens.; 3 of 12 chunks had no keyword (isn't about; Do it for; the poster labels).
- M1 and D1 were skipped: every shot was shorter than 2 s.

---


## C1 · PAIR BLOCK — C medium (signature)
*Source: `pihu26112005` | signal=22.5*

**What it is:** the core caption: 1–4 small caps words sit above a giant italic keyword, and 0–2 caps words trail under it. Words appear on their own spoken times.
**Use when:** every phrase with one meaning-carrying noun or verb. **Avoid when:** the phrase has no strong word (use C2), or the keyword would exceed the width limit at 0.083W.
**Text (✎):** pre words (caps), keyword (as written), post words (caps), side L or R. Chunk 3–6 words in total, 0.9–2.0 s.
**Geometry / Graphics:** 1.3 and 1.4. Keyword width ≤ 0.84W; pre row left-aligned to the keyword's left edge; post row right-aligned (R) or left-aligned (L) to the keyword; clamp to 0.07–0.93W.
**Motion:**

| t | Element | Property | From → To | Ease |
|---|---|---|---|---|
| word time − 0 | each caps word | alpha | 0 → 1 over 0.10 s | ease-out |
| keyword time | keyword | alpha, y, scale | 0 → 1, +14 px → 0, 0.94 → 1 over 0.22 s | ease-out cubic |
| chunk end | whole block | alpha | 1 → 0 | hard cut |

**Footage / plate behaviour:** untouched.
**Captions during it:** this is the caption. Pre caps may wait alone (up to 1.0 s) before the keyword arrives; the keyword slot stays empty.
**Exit:** hard cut on the next chunk's first frame.
**Build notes:** draw caps and keyword at 2x, downscale, add the shadow (blur 5 px at 1x, 42 %). Lay the full row out before showing its first word so nothing moves. Measured on the demo: caps size 34 px, keyword 130 px (shrunk to fit), baseline y 1094, caps rows at y 954 and 1158 of 1280.
**Flow prompt text:** "A small row of white capital letters reading {{PRE WORDS}} appears word by word just above the lower chest, then the word {{KEYWORD}} fades in large in elegant white italic serif lettering right beneath it, and {{POST WORDS}} appears in small capitals tucked under the end of that word. The person and the scene are unchanged."
**Still-image state:** full block visible, keyword at full opacity.

---


## C1 · RELAY CAPTION — C ●● (signature, the caption system)
*Source: `pihu26112005` | signal=22.2*

**What it is:** one line of one or two words at a time. The newest word fades in as a dim ghost and settles into lavender while the word before it turns white. When the chunk ends it disappears in one frame and the next chunk starts a moment later.
**Use when:** always, for every spoken or written line. **Avoid when:** never.
**Text (✎):** the user's exact words, UPPERCASE, punctuation kept. Chunk rules: 1–2 words; ≤ 16 characters per chunk, spaces included (a single longer word stands alone and is scaled to fit 0.82W); split at punctuation; never end a chunk on an article, preposition or conjunction ("a", "the", "of", "and", "to"); prefer chunk changes at footage cuts.
**Geometry / Graphics:** Caption lane, centred on x = 0.50W, one line, cap height 0.046H. The chunk's total width ≤ 0.82W (scale down the whole chunk if wider). Two-word chunks use a word gap of 0.30 em.
**Motion (measured on the reference, 24 fps):**

| t (s) [f] | Element | Property | From → To | Ease |
|---|---|---|---|---|
| word start ✎ | new word | alpha | 0 → 1 | ease-out, 3 f (0.125 s) |
| word start ✎ | new word | colour | Caption dim → Caption lavender | same 3 f |
| word start ✎ | previous word | colour | lavender → white | instant (1 f) |
| chunk end ✎ | all words | alpha | 1 → 0 | hard cut (1 f) |
| chunk end → next start | gap | empty lane | 2–4 f (0.08–0.17 s) | — |

Position stays fixed during a chunk: the first word is already placed where the full chunk will be centred (no sliding). Chunk length 0.4–1.0 s typical; a chunk start = its first word's start time; chunk end = min(last word end + 0.1 s, next chunk start − 0.08 s); minimum 0.4 s.
**Footage / plate behaviour:** untouched.
**Captions during it:** this is the caption system. During an X1 window the lane is empty from the swap − 0.17 s until the next chunk starts (at or just after the swap).
**Exit:** hard cut per the table.
**Build notes:** render each word separately at final size so colours can change; compose the chunk with Pillow at 2×, measure width with `font.getlength`, build the glow with a Gaussian blur of the alpha mask; cache every (chunk, state) layer; fade only by multiplying alpha.
**Flow prompt text:** "Large all-capital captions in the lower third of the frame show one or two words at a time. Each new word fades in softly in pale lavender with a gentle glow while the previous word turns white. When the line ends the words vanish at once and the next words appear a moment later. The only words are {{CAPTION_WORDS}}."
**Still-image state:** one chunk, last word lavender, the other white.

---


## 1.1 Palette
*Source: `pihu26112005` | signal=22.2*

| Role | Hex | Used for |
|---|---|---|
| Base word | #FFFFFF | Sans words (measured 248,251,246) |
| Accent top | #FFCDF8 (default, ✎ accent hue) | Top of the accent gradient (design) |
| Accent bottom | #E846DE (default, ✎ accent hue) | Bottom of the accent gradient (design) |
| Halo inner | #F434E2 at 0.9 × 0.9 | 11 px gaussian halo behind the accent (design) |
| Halo outer | #D618D6 at 0.85 × 0.9 | 26 px gaussian halo (design) |
| Shadow | #000000 | Base words: 6 px blur at 75 %; accent: 5 px blur at 50 % (design: the reference sat on black and needed none) |

The measured reference accent was a bright green gradient (about 39,240,61 at the core, darker toward the baseline) with a green halo. Accent hue is a parameter: keep the formula (very light tint at the top, saturated mid-tone at the bottom, halo two steps more saturated than the fill). The public demo uses orchid pink. Brand-swap rule: replace the three accent colours with the user's colour; never change white. No other colours exist.

---


## 1.1 Palette
*Source: `pihu26112005` | signal=22.2*

| Role | Hex | Used for |
|---|---|---|
| Paper | #E9E2D0 | Page background (fibre noise, faint diamond lattice at 7 %, vignette to #B9A883 at the edges) |
| Gold ramp | #5E3F10 · #B9882E · #F6DE8C · #D2A445 · #7A5517 | All metal: rules, beads, scroll vines, medallion rings; banded diagonal gradient, period 240 px |
| Gold text ramp | #FFF4C0 → #E6BD58 → #A87822 | Title and emphasis words (vertical gradient) |
| Oxblood | #4A0810 · #9C1E2A · #C23A44 | Rosettes, jewels, numeral discs, ribbon |
| Leaf green | #223A2E · #4A6C56 · #6F8F72 | Vine leaves only |
| Lacquer plate | #332417 → #1B110B (top to bottom) | Title and caption plates |
| Ivory ink | #F3EAD2 | Caption text, numerals, ribbon text |
| Engraving dark | 40–60 % black multiply | Edge line, hatch lines, drop shadow #1E1206 at 45 % |

Brand-swap rule: replace Oxblood with the user's brand colour only if it is dark and saturated. Never change gold, ivory or the paper.

---

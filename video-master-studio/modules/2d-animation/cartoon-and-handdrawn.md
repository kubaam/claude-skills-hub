# 2d-animation — Cartoon And Handdrawn

> Consolidated best-of-all rules, numeric specs & code recipes (mined from `966` domain files across `81` repos).

## Round 1
*Source: `echris6` | signal=30.6*

**Reference read.**
- `arrow-callout/_sO4z_omuu0-1`: chunky red 3D arrow (2.4M views).
- `arrow-callout/W9oFRFaMo9U-70`: hand-drawn white block arrow.
- `stat-callout-arrow/xjJpat61z9o-20`: red 3D arrow plus heavy italic stat.

The format these prove is "one arrow, at the reveal, pointing at the thing, with 2–5 words". analysis-3 notes that the best-designed video uses exactly one arrow, only at the reveal. I kept that format and replaced the cheap parts (red 3D fills, outline strokes, clip-art arrows) with a drawn stroke and Leonida type and colour.

**Plate and timing.**
- p06 (Lucia at the gate) with `data-media-start="2.4"`, so the composition opens on Lucia. The plate cuts at 3.1 s to Jason and the rusty teal car.
- p07 was rejected: it cuts five times in 8 s, so nothing stays still long enough to point at.
- Composition is 5.5 s with two beats, one per shot. Each beat clears before the cut, and the last clears by 5.45 s so the clip loops.

**Tracking.** Every shot in the plates drifts: Lucia raises her head, and the camera pans with the car. A fixed arrow would end up pointing at nothing. Each beat therefore has a `track` of [t, x, y] keyframes, measured from frames, and the arrow tip or dot follows it with power2.inOut interpolation. A creator can use a single keyframe for a fixed spot.

**Variant 0, Curved arrow.**
- Arc: a 10 px white cubic, built from tail to tracked tip. The bow is perpendicular to the chord (`bend`), so the arc keeps its shape as the tip moves.
- Draw and land: the arc draws on in 0.46 s (power3.inOut). An open chevron head pops on landing (back.out). One thin ring pings at the tip.
- Exit: the arc retracts from the tail into the target.
- Caption: Inter 800, 92 px, -0.035em, with the DESIGN layered soft shadow. The one accent is the key word in the pink→amber sunset gradient (drop-shadow filter, because text-shadow breaks clipped gradient text).
- Content: "Look at her hair", then "Look at the rust". These are fan-voice observations of things that are visibly true in the plate.

**Variant 1, Pointer + dot.**
- Dot and leader: a sunset-gradient dot (the one accent) inside a 4 px white ring with a soft repeating pulse. A 4 px leader runs diagonally to a knee and then horizontally to the card, ending in a small nib.
- Card: smoke `rgba(14,14,20,.62)` with blur(20) and saturate(1.4), 28 px radius, inner 1 px highlight, and contact plus soft shadow. It holds tracked caps "PROTAGONIST" (Inter 600, 26 px, 0.32em) and a two-line name (Inter 800, 72 px).
- Content: Lucia Caminos and Jason Duval, real protagonists from FACTS.md.
- Between beats the dot glides (power3.inOut, 0.42 s) from Lucia's last spot to Jason. That shows the re-target motion, which is the point of this variant.

**Seek safety.** All drawing is a pure function of time, `draw(t)`. One paused GSAP timeline tweens a getter/setter proxy, the same pattern as the kit's `drive()`, so it renders on suppressed seeks too. No onUpdate, no randomness.

**Fixes made this round after looking at my own frames.**
1. The first hair target landed on Lucia's eye, so it read as "look at her eye". I moved the track about 160 px up onto the hair at her temple.
2. The v1 card was too small (60 px name, about 300 px wide) and read as a thumbnail. I raised the name to 72 px, the tag to 26 px and the radius to 28.
3. The v1 card briefly showed as an empty glass box during its reveal. The text now rises with the clip reveal instead of after it.
4. The "rust" caption's first letter sat on a yellow bollard. I moved the caption from x 96 to x 150 and bowed the arrow more, so it hooks down onto the fender.

**Known limits.** The tracks are hand-measured from frames, so the tip can sit ±20–30 px off the exact spot during fast pans. There is a 0.15 s empty gap at the 3.1 s cut between beats in v0, which is deliberate so the arrow never straddles a cut.

---


## Round 2
*Source: `echris6` | signal=27.6*

The round-1 critic scored v0 7 and v1 6. Both variants won their blind picks. Every listed defect is fixed, and so is the biggest gap for each variant.

**Defects fixed.**
1. *Tips and dots under the platform's top tabs.* Both Lucia tracks were re-measured with a template tracker (OpenCV on the plate, every 0.1 s, locked to her eye at a fixed offset). The v0 tip now sits on the loose strands beside her temple, at y 282–334. The v1 dot sits at her temple, at y 283–340. `trackAt()` also clamps every tip and dot into `CONFIG.safe`, whose top is now 236, so a badly keyed track can't go out of bounds again.
2. *v1's lone dot gliding across the cut.* The glide is gone. Each beat now owns its own dot, leader and card. Beat 1's dot shrinks to nothing over the last 0.18 s (2.87–3.05), the hard cut lands at 3.07, and beat 2's dot pops fresh on its target at 3.2 (back.out(1.5)).
3. *v1 pointing at a sleeve sliver at the frame edge.* Beat 2 now points at the car, which stays in frame for the whole shot. The card reads "LOOK AT / The rust", so the variant now does the detail-pointer job the manifest describes. Beat 1 stays a "PROTAGONIST / Lucia Caminos" tag; that is deliberate, to show the same pointer can answer "who" as well as "what". The dot is tracked on the rusted lip of the front wheel arch (wheel hub + (12, −108)). The tracker followed the hub at a match score of 0.99–1.0 the whole way, so the dot moves with the car's 280 px drift.

**Biggest gap, v1 (drift from the job).** Cards are now fixed in place, and the leader auto-routes to them. Every beat's card has a CONFIG spot `card: {x, y, edge}`. The leader is a 35° diagonal from the dot, then a straight run into the named card edge:
- `left`/`right`: the card sits beside the dot.
- `bottom`: the card sits above the dot, and the leader becomes a vertical stem.

Why fixed: a card that rides a moving subject either slides text around the frame or, as in round 1, hits the safe-zone clamp and ends up pointing at an edge. A fixed card stays readable while the dot tracks and the leader flexes. The beat-2 card sits above the car over the dark tree line (x 230–640, bottom at about y 915), and its stem drops onto the arch.

**Card scale (critic's numbers).** The name went from 72 to 84 px. The tag went from 26 to 30 px, with tracking reduced from 0.32em to 0.26em. Padding went from 26/34/30/34 to 30/40/34/40. The Lucia card is now about 430 px wide (40% of the frame), and the tag renders at about 10 px on a 360-wide phone, up from 9.

**Biggest gap, v0 (safe zone and arrowhead polish).**
- The head went from 40 to 54 px with a 36° half-angle, and the stroke stays at 10.
- The landing ping ring is removed. The head now grows to 1.15 as the line lands, then settles to 1 in 2 frames.
- The rust arrow uses the critic's tail [250,1262] and bend −0.28. It is now one confident 280–380 px arc rising off the caption and landing on the arch lip, replacing the 250 px hook. Its target is tracked on the car the same way as v1's.
- Exits now take 0.37 s: both beats clear over [out − 0.37, out], so the final exit runs 5.08 to 5.45.

**Other fixes found while checking my own frames.**
- v0 left a round-cap dot at the arrow's tail during the retract. The cause was a zero-length leading dash in `stroke-dasharray`. The arc now uses one dash plus a negative `stroke-dashoffset`, and it hides below 0.5 px.
- On the first pass, the v0 hair tip landed on the end of her eyebrow, so it read as "look at her eye". The v0 track is shifted 26 px out and 6 px up, onto the hair. v1 keeps the temple point, because its card needs the horizontal room for the leader.
- Track interpolation changed from per-segment power2.inOut, which stopped and started at every key, to a time-aware cubic Hermite spline. Dense tracker keys now give smooth motion.

**Kept from round 1 (deliberate):**
- p06 from 2.4 s;
- two beats, one per shot, each cleared before the hard cut (now measured at 3.067–3.1 s);
- the v0 caption type and sunset accent;
- the smoked-glass card material;
- the seek-safe `draw(t)` proxy pattern.

**Known limits.**
- The v0 rust caption's first letters cross the yellow bollard from about 4.8 s. It stays legible thanks to the layered shadow.
- At about 3.0 s the frame is empty for roughly 0.1 s, because beat 1 has cleared before the cut.

---


## Final look values (bridge after 4 verifier rounds; all in `src/videos/bridge/`)
*Source: `panctverec` | signal=27.4*

Start every new short from `src/videos/bridge/` : the look lives in these values, the
story lives in story.ts / build.ts layout / cast.ts roles. Opus max scores at the end: colour day 7, golden 5-6,
lighting 5-6, ink 6, textures 5-6, characters 7, depth 6-7, composition 6-7 (from 5/3/4/5/4/7/4/6 at the start).
- **Light presets** (`lights.ts`, sun camera-relative and frozen per shot):
  - day: az 75 / el 48, lit [1.58,1.5,1.33], shade [.30,.29,.36], lift [.05,.06,.11] (cool tint ONLY in shade), sky
    top #3e7fd2 → horizon #b8d0ec, fog = horizon, 25→300 m, uSat 1.08, ~15 % blue haze past 60 m.
  - golden: az 6 / el 7 (backlit low sun), key toward #FFB36B ×1.5, violet-blue shade (facade ≈ #444380), sky
    #ffc47c → #8a6f8a, peach fog only past 50 m, sun disc #ffcf9e + bloom, contact blobs + real card shadows.
- **Albedos** (`paint.ts`/`build.ts`): muted brick / cream / ochre / terracotta houses with plinth, cornice, sills,
  hoods, door step, chimney + pot, heights 7 / 8.4 / 9.8 m; warm grey/beige stone (saturation −35 % from "storybook");
  ochre wood deck C* ~51-58 with near-black seams; iron dark and desaturated. Never lemon, never lavender lit faces.
- **Ink** (`ink.ts`): #030303, 5.1 px near (6 m) → 3.3 px far (90 m) at 1080x1920, creases ×0.8 from 35°, depth
  jumps from 1 %, fog tint 0.3 only far; character cards on layer `NOINK` (they carry their own plum ink).
- **Lens** (`lensblur.ts` + `dofAt` in story.ts): cInf px at 1080: hook/river CU 15-16, close-ups 12-14, MS 10-12,
  park 7, golden sway 5, wides/aerials 0. Focus on the eyes of the front row.
- **Post** (`Bridge.tsx`): ink → lens pre → lens main → bloom (thr 1.0, int .5, 6 levels, radius .6) → NEUTRAL tone
  map → grade; MSAA 4. Film grain exists but is OFF (reference measures no grain; it quadruples the file size).
- **Characters** (`toon.ts`/`cast.ts`/`cardshade.ts`): bean heads h/w .94, plum ink #241726, eyes .26 W apart, no blush,
  14 expressions; adults 3.5 head-heights; walk bob 5 %, lean 1-7°, planted 0.8 m stride; blinks 0.5-2.3 s; tight
  contact shadow ~.5 under the feet + sun-direction tail by day; golden rim inner only (never an offset outer copy).
- **Camera** (`story.ts`): cuts on big jumps, smootherstep glides 18-40 f, every hold creeps (no static hold ≥4 f),
  flip kicks decaying over 7 f on impacts, 4-4.6° rolls, foreground props (`FOREGROUND`) in ~1/3 of shots.

---


## 管线
*Source: `Azure12355` | signal=24.2*

1. **岩壁（全部缓存，`cave_relief`/`cave_bg`）**
   - 半分辨率 960×540 算高度场：`fbm(x·0.0022,4oct)·1.0 + fbm(x·0.011,3oct)·0.16 + noise(x·0.05)·0.03`（坐标用全分辨率像素）。
   - 有限差分×52 得法线，光源 L=(-0.55,-0.62,0.56)（左上），`shade = clamp(0.5+(dot-0.56)·0.9)`；底色在 `#ce925a`(亮赭)/`#6e4426`(暗)/`#b6643a`(红斑) 之间用两层低频 fbm 混，再 ×(0.72+shade·0.55)。放大到全屏用平滑插值 → 起伏柔和。
   - 叠两层 `P.grain`（暗 0.22 密度 α0.32、亮 0.10 α0.28）出颗粒；10 条随机游走裂缝（每步转角 ±0.45rad、步长 14–40px、12% 概率分叉），深线下面垫一条 +1.6px 偏移的亮线 → 刻痕感。
   - 暗角：径向渐变 r 260→1180，外圈 α0.8；中心静态暖光用 lighter（α0.36）只照亮岩壁。
   - **踩坑：relief 的中频项系数一大（0.35、×60 法线）整面墙就成了迷彩/沙丘，人物叠上贴图后像迷彩服**。中频降到 0.16、法线 ×52 后才像岩面。
2. **「颜料吃进岩石」**
   - 所有图形统一画法 `shape()`：先用 **fuzz 图案**（稀疏炭点，宽 2lw+7）描一遍 → 再用 **ink 图案**（炭黑、7% 随机孔洞 + 噪声 >0.58 处大孔，宽 2lw）描 → 最后平涂填色盖住内半圈。效果 = 实心炭线 + 喷点毛边，且 painter 顺序天然处理遮挡（手臂盖住外衣的线）。
   - 炭笔「沸腾」：两张 256 图案每 1/9 s 用 `pattern.setTransform` 随机平移一次，几何不动、颗粒在跳，比抖动路径省且不变形。
   - 整个颜料层画完后 `source-atop` 叠一张 `cave_figtex`：岩面阴影→黑 α(0.5-v)·150、亮处→暖白 α(v-0.5)·50、暗/亮颗粒、低频干湿斑 α≤70。**颜料层只有一次全屏合成**，所以 19ms。
   - 填色都是不透明平涂，颜色靠贴图「脏」掉；不要用 multiply 叠颜料——白垩（猫的白）会消失。
3. **负形手印/爪印**：320² 临时画布高斯喷点（σ46·s 3200 点 α0.15–0.6 + σ28 1400 点），再 `destination-out` 一张实心手形蒙版，最后蒙版 α0.3 填 `#f6e2bc`。**手形必须逐块 fill 到蒙版**：把手掌椭圆和手指胶囊 addPath 进一个 Path2D 一次 fill，子路径绕向相反处 nonzero 抵消，出现缺口（r4 踩到）。
4. **火光**：每帧一层径向渐变，中心 (1000+40·noise(t·3.1), 540+26·noise(t·2.3))，强度 `0.13+0.09·noise(t·8.5)+0.04·sin(21t)`，**用 overlay 合成**（α=强度×2.6）。外圈再叠一层随火光反向呼吸的暗角。踩坑：一开始用 lighter，少女的金发和兽皮被洗成粉白、失去赭石饱和度，改 overlay 后颜色回来了。
5. **余烬**：`P.particles` 三组（左 0–360 ×11、右 1540–1920 ×12、中间 ×5），y 从 1110 漂到 120，life 5.5s；亮核 r 2.2–4.6 + 3.2 倍光晕，`|sin(6t+1.9i)|` 闪烁，`sin(q·π)` 首尾淡入淡出，lighter 合成。

---


## Motion core
*Source: `howznguyen` | signal=23.8*

- Viewport 300×170px (5 rows × rowH 34), the focus pill fixed at the 3rd row position
  (`top: rowH*2`), white fill + 1px `#E3E3E6` stroke + `0 2px 8px rgba(0,0,0,.06)`
- Over the whole piece `t 0.05→0.95` is cut evenly into STEPS=5 steps; displacement within a step is
  `outQuint(min(1, local/(1−HOLD)))`, and the tail segment of HOLD=5/14 does not move at all
  (each step ≈0.65s = travel ≈0.42s + stillness ≈0.23s)
- The list as a whole uses `translateY(rowH*2 − pos*rowH)`: the content moves, the pill has zero displacement
- Distance decay (`d = |i − pos|`) in three segments: opacity 1→0.55 for `d≤1`,
  0.55→0.18 for `1<d≤2`; fontSize 17→14px (by `d/2`);
  color uses INK for `d<0.5`, MID for `d<1.5`, and `#B9B9BE` farther out
- In-row icon opacity `max(0, 1 − d*1.6)`: only the focus row shows its icon
- After settling, the pill breathes once with `scaleY 1 + sin(min(1, land/0.6)·π)*0.06`
  (`land` is >0 only within the HOLD segment, i.e. it breathes only once the snap is complete)
- The top and bottom 26% of the viewport get an alpha fade mask (`mask-image` transparent→opaque), so entering and leaving items vanish naturally

---


## Motion core
*Source: `howznguyen` | signal=23.6*

- Four independent quadrant scenes (content is an example: the four live scenes that happen at once when shorts-kit produces a promo film): TL browser tabs pop in one after another with overshoot + the address bar types letter by letter + at 44f the page loads and the big headline slides in from below + the whole time a slow inQuad push 1→1.1; TR terminal command typing + two lines of output + at the moment the last line appears a whip push 1→1.85 (sin-envelope blur 5px, old lines fade to 8%); BL three 132px big words drop in one by one with overshoot; BR an approval card slides in → the cursor flies along a bezier to Approve and clicks → the button becomes Approved → second leg flies to Publish and clicks → a go-live notification pops up and counts
- **The stagger is the soul**: TL tabs 6/11/16/21, page 44; TR output 27/33, whip push 37; BL words 14/30/49; BR click 25, color change 27, click 52, notification 56. Any two adjacent heavy events are at least 3 frames apart, so something is always moving but never everything at once
- The two typing cursors blink on offset cycles (16 frames vs 14 frames +5 phase), to avoid blinking together
- The four cells alternate in a lightness checkerboard (ember: cream #f7eee4 / warm black #160d09 / orange solid / latte #e9d7c4), with 8px warm-black gutters + 20px rounded corners; in-cell text re-laid out for 1080p (secondary ≥32px, main word 132px)
- After 62f all four cells rest in their final states (Launch film. / promo.mp4 ready / Prompt. Render. Ship. / Live · 3,214 views), forming one complete poster held for 28f

---


## Motion core
*Source: `howznguyen` | signal=23.0*

- Three `blur(60px)` blob layers rise from the bottom of the frame: main purple `rgba(107,79,224,.85)`
  at 90%×85%, orange core `rgba(217,122,74,.9)`, white blending edge `rgba(255,255,255,.8)`
- Rise `seg(0.04→0.56, outCubic)`: `translateY 32%→−6%` + `scale 1→1.25`
- Reversal `flip = seg(0.57→0.64, inOutQuad)` (normalized 0.07 ≈ 0.36s):
  base color `mix([236,236,236] → [10,10,18])`, blob opacity 1→0.4 to shrink it to an afterglow,
  and the white blending edge layer is removed directly with `1−flip`
- The orange core drifts on its own with `translateX ±8%` (2.2 cycles over the whole film), a slow sideways move, so the inside of the blob
  has relative motion instead of the whole mass just rising and falling
- Line A goes word by word `blur 0→8px` + fade out (from t 0.40, stagger 0.04, 0.10 each, inQuad);
  line B goes word by word with `outQuint` blur-in (from t 0.70, stagger 0.05, 0.11 each), and within 0.09 after landing
  the color settles from DEEPP purple to white. At t≈0.90 it is final and holds still for ≈0.5s.

---


## Tarot Card
*Source: `kevinbadi` | signal=22.6*

**Family:** Illustration · **id:** `tarot-card`

**Look.** An art-nouveau tarot reading laid out on crushed burgundy velvet. Each trump is foxed cream cardstock
with browned, worn edges, a stamped gold-foil double border with navy corner roundels, a Roman-numeral cartouche,
an arched window of flat, muted lithograph colour (teal, rust, mustard, navy, lavender cloud bank, sunburst rays)
inside bold even outlines, and a cream name plaque in Roman capitals. Card backs are navy with a gold star field
and a central sun. Minor items are small foil-edged plaques with drawn celestial marks.

**Motion.** Cards are dealt in from off the table face down with a spin, then flip face up (scale-X through zero
with a lift and a growing shadow). A sheen slides across every piece of gold foil as a function of t, planets
drift on the orbit rings inside the art, and a pool of candle light wanders over the velvet pile.

**How it explains.** As a spread. A card for each thing, gold filigree strands (double strand with a root curl and
a star head) for flow, foil-stamped capitals for headlines (each letter presses in with a flash of sheen), an
engraved brass plaque for numbers, and a burst of gold rays and four-point sparkles on the key moment. The scene
change gathers the spread: a giant card back sweeps across and lifts away.

**Palette.** velvet `#3b0f22` / `#7a2444`, cardstock `#eadcb6`, outline `#2b2224`, gold `#c9a24a` / `#fff0b8`,
navy `#1f2a4f`, teal `#2f6b62`, rust `#b0563c`, mustard `#c99a3a`, lavender `#9a8fb3`, cream `#f3e6c4`.

**Fonts.** Cinzel 700 (titles, numerals, plaques), Cormorant Garamond italic 600 (captions).

**Signature techniques.**
- Foil = a linear gradient whose bright stop is placed at `frac(t * 0.18)`, reused for every gold stroke and fill.
- Velvet = warped-noise ridges (`|sin|^3` of an fbm-warped diagonal) computed once at quarter resolution, upscaled.
- Cardstock = a cached full-frame paper with foxing spots, sampled into each card so the texture rides with it.
- The flip is `scale(|cos(pi * p)|, 1)` with a lift scale and shadow offset at the midpoint.

**SFX.** draw none, land `paper` (card snaps) + rising `pluck`s, emphasis `chime` + `swell`, transition `whoosh`
+ `paper`, bed `room`.

**When to use it.** Predictions, "what the cards say about your strategy", trend forecasts, personality or
archetype breakdowns, anything mystical, premium or ritualistic.

---


## Motion core
*Source: `howznguyen` | signal=22.3*

- Stutter segment: q = Math.floor(f/3)*3 as the driving frame, position linear X 140→1180,
  16 key drawings, each step ≈69px; the pose freezes with q: sin(q) rotate ±5° + alternating squash/stretch
  (0.97/1.035) + a small alternating high-low hop (−18/−2px), every step looking different
- At f48 the switch: two "impact frames" (the frame inverts to an ink background + speed lines focused on the card) as the climax marker,
  then it is driven continuously by the raw f, Easing.out(poly(4)) high-initial-speed sprint doubling back to center + 40px overshoot
  + 6f rebound, landing with scaleX 0.92 / scaleY 1.07 squash
- Motion stretch in the sprint segment is driven by the position-difference velocity (scaleX peak ≈1.3 / scaleY 0.9),
  with 9 horizontal tapered ink speed lines behind it, length ∝ speed, **conditionally mounted**: removed once the speed is low
- The beat-change annotation is synchronized in three places: the corner badge "ON 3s / ON THREES"→"ON 1s / ON ONES" (pop 1.25×,
  the hand-drawn underline is redrawn every 4 frames to boil, frozen after f=108); the "exposure sheet" at the bottom writes a drawing number only every 3 cells for on-3s,
  with a vertical line in the middle cells (= reuse the previous drawing), and for on-1s every cell has a number, so the viewer sees directly how many drawings per second
- Frame: a paper-look animation paper (registration holes, light blue pencil safe frame / crosshair), the subject is a shorts-kit product card with a 5px ink line + hard-edged
  cel-style drop shadow (30fps · every frame, crafted); after f74 a hold segment with a 2% very slow push-in

---


## Tried And Not Kept: Character N-grams
*Source: `logitsolutionsai` | signal=22.2*

In both examples the word distance W did not separate the clone from the bare model; the features did all the
work. A character n-gram component was tested as a fix: the profile of your 100 most frequent character 3- and
4-grams, the cosine distance of a reply set's profile from yours, z-scored against the 200 bootstrap samples of
your own replies (capped at 5), averaged in as a third part, `D' = (W + F + C) / 3`. Reproduce with
`node tools/ngram-experiment.mjs`. Each cell is today's score / with C at `H = 1.0` / with C at `H = 1.5`:

| Synthetic authors, n | Same author | Near miss | Different author |
| --- | --- | --- | --- |
| 10 | 100.0% / 94.6% / 97.5% (C 1.83) | 75.5% / 97.6% / 98.9% (C 0.06) | 22.0% / 1.9% / 17.1% (C 5.00) |
| 20 | 96.1% / 97.9% / 99.1% (C 0.81) | 64.9% / 48.1% / 72.2% (C 2.27) | 11.5% / 1.0% / 12.6% (C 5.00) |
| 30 | 100.0% / 100.0% / 100.0% (C 0.10) | 65.4% / 57.1% / 78.0% (C 1.88) | 8.4% / 0.7% / 11.0% (C 5.00) |
| 60 | 98.3% / 98.5% / 99.3% (C 0.90) | 74.8% / 9.6% / 35.2% (C 5.00) | 2.2% / 0.2% / 6.6% (C 5.00) |

| Maya example (20 sealed prompts) | Own held-out replies | Clone | Bare model |
| --- | --- | --- | --- |
| Style match | 98.6% / 92.0% / 96.4% | 88.5% / 46.4% / 71.1% | 41.4% / 3.8% / 23.3% |
| Word distance W | 1.33 | 1.37 | 1.28 |
| Feature distance F | 0.77 | 1.29 | 2.79 |
| Character n-gram C | 1.49 | 3.05 | 5.00 |

On its own, C orders the Maya sets correctly where W does not (1.49, 3.05, 5.00 against 1.33, 1.37, 1.28), and
it pins the different synthetic author at the cap. Averaged into the score it did not earn its place:

- At `H = 1.0` it lowers the same-author ceiling (Maya's own held-out replies 98.6% to 92.0%, the synthetic
  author at n = 10 100% to 94.6%) and makes the near miss at n = 10 look like the same author (97.6%).
- Recalibrated to `H = 1.5`, the ceiling mostly recovers (96.4%), but the different author scores about what it
  scores today (11% to 17% against 8% to 22%), and the near miss at n = 10 still sits at 98.9%.
- The clone against the bare model on Maya: 47 points apart today, 43 points at `H = 1.0`, 48 at `H = 1.5`. No
  real gain. The clone drops 17 to 42 points, partly because character n-grams also carry topic: Maya's own
  held-out replies, on other subjects than her training sample, sit at C = 1.49.

So Style match stays `D = (W + F) / 2`. Two synthetic authors and one fictional persona are too little evidence
to tune a third component on, and a score that docks a person's own replies is worse than one that cannot
tell a clone from a bare model by words alone.

---


## What wins on the reference channel (157K subs; story shorts get 3-32M views)
*Source: `yahiafarid1` | signal=22.2*

| Kind of topic | Reference examples (views) |
|---|---|
| **The hidden reason behind an old object or practice** | The Ancient Jar That Warned an Empire 32M; Why Perfect Railroads Don't Work 27M; Why Sailors Carried Storm Oil 15M; What the Grave Bell Really Meant 12M; This Shape Saved Roller Coasters 4.9M |
| **A strange system or loophole in another country** | The Job Nobody Wants in Japan 17M; The Window That Breaks Japan's Gambling Law 14M |
| **Your-brain psychology** | Your Brain's Secret Idea Zone 14M; Why Humans Can't Pick Random Numbers 8.8M; Why the Second Draw Always Wins 8.7M; The Pink Prison Cell Experiment 7.4M |
| **Money tricks, scams and cheats** | Why Cashiers Keep Winning the Lottery 8M; He Could Spot Winning Tickets Just by Looking 6.2M; How a Mirror Rigged a Horse Race 5.3M; The Burglar Who Only Moved Furniture 8.6M |
| **Fables, paradoxes, thought experiments** | The Sword of Lies 9.6M; An Unstoppable Spear vs an Unbreakable Shield 9.2M; What If Humans Invented Teleportation? 7.1M; Would You Upload Your Brain? 3.8M |

The top two kinds (hidden reason, foreign system) hold 5 of the 7 biggest hits. Lean on them.

---


## 管线
*Source: `Azure12355` | signal=22.2*

1. **本戴点 = `createPattern`，零成本**：一个 pitch×pitch 的小 tile 画 4 角 + 中心 5 个圆 = 45° 网格（对角间距 pitch/√2）。墙：pitch 24、r5.6、蓝 `#2f5cc8` 底白（对角 17px，与原片 FFT 量的 17px 周期一致）；皮肤：pitch 13、r3.3、红 `#e2483c` 底肤色 `#fae0cc`；黄地：pitch 14 r2.2 α0.18 隐约印刷点。皮肤用 `fillStyle = pattern; fill(path)`，比 `PAINT.halftone`（逐点 getImageData）快两个数量级，而且图案对齐屏幕坐标、不会随角色移动「游泳」。
2. **底版全缓存 `pop_bg`**：漫画格外框 6px 黑；白踢脚线 754–792（上下 6px 黑线）；黄地 796→990/1003（地平线略斜）；红带；MEANWHILE...（`Bangers-400` 46px，黄底黑框 5px）；沃霍尔白画框＋窗台蓝线；蓝椅；纸面颗粒。
3. **所有角色都是「粗黑描边 5px + 平涂」**，`ink(c, path, fill, lw)` 一个函数到底；高光用白色粗短线；阴影用 `hatch()`：椭圆 clip 内画 10px 间距、3.5px 宽的黑斜线。

---


## Motion core
*Source: `howznguyen` | signal=22.1*

(Demo: porcelain-white look, native 1920 coordinates; the 1520×840 detail card takes 79% of the frame width, and the product is shorts-kit itself: the mark is placed in a studio shot, and the title shorts-kit, the selling points and the swatches are all its own)
- The field schedule uses 30fps frame numbers directly: cursor arrives at image 8 / title 20 / pill 30 / price 42 / body 76 / swatches 96 / button 114,
  and a field starts settling 2f after the cursor arrives. Inside a group the interval is 3f (pill, body lines, swatches), between groups 10–20f; the density of the intervals is the information grouping
- Fill cursor: a cobalt 2.5px outlined box + a 6px soft outer glow + a small AUTOFILL tag, jumping between two adjacent field boxes with an asymmetric in-out
  (`cubic-bezier(.4,0,.2,1)`, 6f) interpolating position and width/height together. It finally tucks into the button (ease-in 8f fade-out). It is the only light effect in the shot
- Skeleton slots: before a field settles the slot holds a light-gray skeleton bar that fades with progress as the field settles: "the form is being filled", not "elements are appearing"
- Two kinds of settling: `rise` (up 10–26px + 6px→0 defocus fade-in, expo-out 14f) for the image / title / price / body; `pop`
  (physical spring damping 13, scale 0.4→1 with one visible overshoot) for the pill and the swatches. Small pieces pop, large pieces rise
- Price demotion at f62 ($449 fully settled then hold 18f): in a 6f window together "scale 1→0.46 + turns gray + a 9px strike-through draws across from the left",
  and from f63 the cobalt new price Free (Apache-2.0 open source) springs (damping 14) from 1.18 down to 1, and the OPEN SOURCE chip slides in at f69
- Marker highlight: a cobalt 16% underlay block `scaleX 0→1` (origin left), starting at f86 / f90 for 6f each, faster than the field settling and reading as "the pen swept across"
- Button: ink-black base fills from left to right in 12f from f116, and the label fades in at f122
- Whole-card breathing: `scale 1→1.035` (asymmetric in-out) spread over 0–132f; entrance 0–14f scale .96→1 + up 30px; the last 40f hold still

---


## 2.9 Fitting the cast into the rules
*Source: `paullabs` | signal=22.0*

**Riflemen (1831):**
- Adult build. Coatee bean #357650 with white cross belts:
  - two 5.5u bands from the shoulder top (±0.75·Ta at chin − 0.05 HH) to the opposite hip (±0.8·Ta at torsoBot − 0.1 HH),
  - clipped to the torso, so they wrap the bean;
  - a small 7u pewter plate where they cross is optional.
- 4 pewter buttons r 2.2u, spaced 0.2 HH, shifted 2u toward the facing side.
- Legs are dark trouser strokes; feet are ink strokes.
- **Shako:**
  - base sits **0.25 HH below the crown**, half-width 46u, base edge sags 3u (follows the skull);
  - bell top half-width 52u, height 0.56 HH (≈124);
  - black-felt fill #3a3d47 with a crescent shadow; peak is a half-ellipse 34u × 0.045 HH, #16171b;
  - badge is a 6u bugle ring #c9ccd2; green tuft r 7u on top;
  - tilts with the head ±2° extra.
  - Under any brimmed hat the brows drop to −17u, matching the reference (police cap 10_018: brows at −0.15 W). The face is drawn after the hat.
- **Rifle:** wood band 5u (#7a4b2a, rim 1.5u) from (300+30u, torsoBot − 0.05 HH) up past the crown by 0.35 HH. Steel band 2.4u (#8d949c) over the top 40%. The front dot-hand sits on the stock at 45% of its height.
- Moustache variants (skins 1 and 3): two tapered commas 9u long each, 4u→1.5u, #4a3426 / #2a201a, total width ≈0.36 W. The current ones are 0.53 W.

**Officer:**
- Stout build, same face rules.
- `shako_tall`: height 0.66 HH, gold band 0.06 HH at 0.07 HH below the top, brass badge.
- Crimson sash: a 0.13 HH band at torsoBot − 0.32 HH, clipped to the bean, with the knot hanging on the facing side.
- Sword: a 3u silver band (rim 1.2u) from the back hip, angled 25°.
- Handlebar moustache: two tapers of 10u each, 5u→1.5u, #4a3020.
- Stern default: lidded eyes with a V brow.

**Kid:**
- Kid build (2.85 HH). Orange bean torso 0.72 W, blue trouser strokes, white shoe strokes (with a 1.5u ink rim).
- **Cap:**
  - dome = the head's own crown above 0.30 HH, pushed out by 3%, in #e2453c;
  - front peak is a half-ellipse 32u × 0.06 HH, ×0.8 shade, shifted 4u toward the facing side;
  - a side wedge brim covered one eye in the preview, so it was dropped.
- `swingKid` currently translates by design (360, 715). With the new build the hip is at y ≈ 975 − 1.0·216 − 0.12·216 ≈ 733, so update the seat offset to `rope + 20 − 733·0.92`.

**Parent:**
- Adult build, purple coat bean, brown shoes.
- Hair: the head's crown above 0.42 HH pushed out by 3%, #5a3b2a, with 3 scallops on the lower edge and 1–2 ink strands at 1.2u. The part sits on the facing side.

**Townsfolk:**
- Adult build. Coats as now; skins from the new SKINS list.
- **Top hat:** base 0.31 W half-width, seated 0.22 HH below the crown; 0.8 HH tall with a slight flare; brim ellipse 0.45 W × 0.05 HH; band = coat ×0.9.
- **Bonnet:** a blob 1.15× the head drawn behind it, a 7u brim band arc over the forehead, and a 2u ribbon under the chin.
- **Dress:** a bell bean (`egg +0.35`, nBot 3) from chin − 0.2 HH down to 0.35 HH above the soles, with two short ink ankle strokes below.

---

---


## Tempo / meter
*Source: `EGSECDA` | signal=21.6*

- **BPM ≈ 130.5** (song average). The track **accelerates smoothly** from **128.3 BPM** (intro) to **132.4 BPM** (outro), +3.2% — a live-feel push, not a click-track grid. Never animate on a fixed 130 BPM grid: read `beats[]` / `downbeats[]` from audio.json, or `beat_phase` / `bar_phase` per frame from the envelope file (per-bar tempo: `bars[].bpm`).
- Estimators: librosa_default_prior 130.44, librosa_uniform_prior 260.87, acf_multilag_global 128.97, fourier_tempogram 129.75, local_curve_median 130.96, beat_regression_mean 130.47. Octave check: ~130 BPM chosen: the 2x candidate (~261) has similar ACF strength (busy 8th-note parts) but kick/snare alternate at the ~130 level (backbeat on 2 & 4); ~65 would put the snare on every beat. Tempo confidence **0.93**.
- **Meter 4/4**. Downbeat = `beats[k]` with `k % 4 == 1` (confidence **0.82**): bass-chroma changes and the big bass re-entries (count per phase [6, 9, 1, 0]) land on it; kick on beats 1 & 3, snare on 2 & 4. All section repeats are whole bars apart - no odd bars, no meter changes.
- **486 beats, 121 full bars** (+ one pickup beat at 0.49 s = bar 0). Bar 1 starts at 0.95 s. Beat 468 ms → 453 ms (14.0 → 13.6 frames); bar 1.87 s → 1.81 s (56.1 → 54.4 frames).
- First sound **0.43 s**. Music **cuts dead at 223.54 s** (frame 6706, the downbeat of bar 122); only a reverb tail follows until 224.32 s (frame 6729). **There is no fade-out.**
- Phrase structure: sections are built from 4-bar phrases; each chorus is one 4-bar phrase played twice (bar-chroma self-match 0.93-0.98 at a 4-bar lag) followed by a 1-bar stop.

---


## Motion core
*Source: `howznguyen` | signal=21.3*

- **Two scale segments added into one scale**:
  `scale = interpolate(f, [0,12], [2.3, 2.3·1.06], PUSH_EASE)
         + interpolate(f, [12,24], [0, 1-2.3·1.06], ZOOM_EASE)`.
  The first segment is the push-in during the hold (`cubic-bezier(.25,1,.5,1)`, decelerating and then parked at the peak), the second is the shrink back
  (decelerating all the way from the peak to the final font size 1). It is written as addition rather than a piecewise condition, so there is no velocity discontinuity between the two segments
- **The shrink and the left slide share ZOOM_EASE** (`cubic-bezier(.5,0,.05,1)`, heavy ease-in-out, zero rebound):
  `translate = interpolate(f, [12,36], [slideDistance, 0], ZOOM_EASE)`. The two actions must read as **one**
  movement; each on its own curve reads as two beats, "shrink first, then slide away"
- **Where the eccentric offset comes from**: `slideDistance = lineWidth · (0.5 - leadRatio)`, with `leadRatio` =
  the first word's center as a fraction of the whole line. For the first word to stop at the center of the frame, the whole line must first be shifted right by this amount
- **Measure the pivot**: at mount, `delayRender` suspends rendering and three values are measured: the whole line's `offsetWidth`,
  the first word's `offsetLeft + offsetWidth/2`, and the baseline. The baseline is read with a **zero-size inline-block ruler**
  (the `offsetTop` of `<span style={{display:'inline-block',width:0,height:0}}>` is the baseline),
  far more accurate than an estimate like `lineHeight × 0.8`. After measuring, `continueRender`, and `transform-origin`
  is written as `${leadRatio*100}% ${baseline}px`
- **Later words are pushed in, not faded in**: word i (i≥1) starts at
  `pushStart = 12 + 6 + (i-1)·4`, with `translate` going from `0.5em → 0`
  (`cubic-bezier(.22,.8,.36,1)`, fast start, long landing), and the opacity finishes fading in only 2f. The fade-in must be extremely short,
  or the word "emerges" instead of being "pushed into the slot"
- **The space between words must sit outside the inline-block**. A trailing space inside the word span gets cropped by the line box,
  and after settling all the words stick together (a bug in the upstream original component, fixed here)
- **Three-beat close of the scene layer**: f32–46 the whole line `translateY 0→−56px` (outCubic), and the sub line fades in in the **same window**
  + moves up 16px; the space vacated by moving up is filled by the sub line in the same frame, with no gap. f46–72 fully still for 26f;
  f72–83 the whole scene `scale 1→1.2` + `blur 0→9px` + `opacity 1→0.45` (ease-in-quad), pushing in and defocusing
  to hand off to the next shot
- **Texture (demo)**: the first word enters with an 8px→0 defocus within 6f; the shrink segment gets momentary defocus by scale speed (≤3.5px, back to zero when settled);
  the base is an indigo key light + a touch of warm afterglow in a low-contrast mesh + grain + vignette
- **Accent word**: exactly match one word and give it the accent color (in the demo it is the brand name `shorts-kit`). The moment the brand word is pushed in and lands carries its
  own highlight, so no second action is needed

---


## Chalkboard Lesson
*Source: `kevinbadi` | signal=21.1*

**Family:** Hand-Drawn · **id:** `chalkboard`

**Look.** Dry chalk on a dark green slate. Old eraser swirls and faint ghosts of past lessons ("x = 2", "homework", "p. 41") cloud the board, and a worn oak frame with grain lines surrounds it, with a chalk tray at the bottom holding coloured sticks, loose dust and a felt eraser.

**Motion.** Strokes draw on with a chalk stick held at the drawing point, leaving dust specks falling below the line. Letters appear one at a time, each slightly rotated and nudged. Slow chalk dust drifts through the air in the finish pass, which then lays the frame on top with a vignette and grain.

**How it explains.** Titles are Cabin Sketch and labels Patrick Hand, both chalked letter by letter. Arrows are wobbly arcs with a two-stroke open chevron head. Boxes are four separate strokes that overshoot their corners, with a faint side-of-the-chalk fill once drawn. Counters are yellow chalk numerals re-chalked with a jitter seed that follows the value. Emphasis is a pink chalk oval looped around the number. The scene change is a felt eraser zig-zagging across the board wiping it clean, followed by a settling cloud of chalk dust.

**Palette.** slate `#2f4a3b`, chalk white `#f1f0e6`, yellow `#f2d65c`, pink `#f08fb0`, blue `#8fc6ee`, green `#a7dc8a`, oak `#6e4424` (with `#8a5a32` and `#4a2c16` in the gradient), eraser felt `#c9b48d`, vignette `#050a07`.

**Fonts.** Cabin Sketch 400/700 (titles), Patrick Hand (labels, counters, ghost writing).

**Signature techniques.**
- A cached grain tile per chalk colour, with pixels dropped by anisotropic "board tooth" noise, used as a pattern fill for strokes and text so lines skip and break.
- Each stroke is a faint wide dust halo, a grainy body and a denser offset core.
- The eraser transition strokes the board layer itself as a pattern along a zig-zag path, so it truly erases what is above it.
- A cached board layer and a cached frame layer, both built once per size.

**SFX.** bed `room`, `scribble` with the chalk medium for strokes, `tick` as items land, `paper` swipes plus `whoosh` for the eraser, `count` for the numeral, `thud` on the emphasis, `chime` to resolve.

**When to use it.** Teaching and lesson-style explainers, step-by-step concepts, back-to-basics breakdowns with a classroom feel.

---


## Habits
*Source: `logitsolutionsai` | signal=21.0*

| Measure | Value |
| --- | --- |
| Periods per 1k chars | 1.7 |
| Commas per 1k chars | 7.72 |
| Exclamation marks per 1k chars | 4.58 |
| Question marks per 1k chars | 1.18 |
| Ellipses per 1k chars | 0 |
| Dashes per 1k chars | 0 |
| Semicolons per 1k chars | 0 |
| Colons per 1k chars | 0.13 |
| Emoji per 1k chars | 2.49 |
| Messages with emoji | 10.5% |
| Messages starting lowercase | 98.9% |
| ALL-CAPS words | 0.4% |
| Contractions per word | 1.9% |
| Contractions without apostrophe | 100% |
| Messages with a question mark | 4.4% |
| Messages with an exclamation mark | 12.2% |
| Messages with a link | 0% |
| Multi-line messages | 0% |
| Messages ending in punctuation | 6.6% |
| Messages with laughter (lol, haha) | 13.3% |
| Uppercase share of letters | 0.4% |
| Digits per 1k chars | 6.93 |

---


## Gotchas
*Source: `panctverec` | signal=20.9*

- Kenney nature-kit materials are teal: recolour them by material name in build.ts.
- Cameras end up inside houses: the sight-line culler in build.ts/world.ts removes anything blocking any camera ray.
- Ink in the same merged effect pass as DOF gets overwritten. Ink must be its own pass before the blur.
- Pixel-sized post parameters must scale with resolution: stills are at 0.5, the final at 1.333. R3F clamps dpr to ≥ 1, so `--scale 0.5` stills still render a 1080x1920 buffer.
- **Disk:** every Remotion bundle copies `public/` (~1.3 GB) into `the temp folder\remotion-webpack-bundle-*` and never deletes it. 60+ GB filled the system drive during the bridge passes and a render died with ENOSPC. Always render with `export TEMP='<big drive>/remotion-tmp' TMP='<big drive>/remotion-tmp'` (bridge-stills.mjs sets it itself) and ask the user before deleting old bundle folders in the shared the temp folder (auto mode blocks the sweep). <big drive>/remotion-tmp fills too (~500 folders / 110 GB after the 4 bridge rounds): when a project is finished and nothing is rendering, delete its `remotion-webpack-bundle-*` and `puppeteer_dev_chrome_profile-*` folders there.
- In JS strings write `"<big drive>/remotion-tmp"`, never `"<big drive>\remotion-tmp"` (`\r` becomes a carriage return).
- Remotion writes a silent audio track: mux with `-map 0:v:0 -map 1:a:0`.
- Sub-agents can't write report files in this harness: ask them for a ≤150-word final message and save it yourself to `out/<name>/<n>/REPORT.md`.
- Scratch `.ts` files inside `out/` break `tsc`: name them `.txt`.
- 2K renders run ~4 fps (≈10 min for 67 s). Stills at 0.5 take 3-8 s each after a ~40 s bundle.
- Film grain at 2.5 % made the 2K file 910 MB instead of ~250 MB and will turn to mush on YouTube; the reference has none. Keep it off.

---


## Topics the reference channel has already covered
*Source: `yahiafarid1` | signal=20.4*

Check a new topic against this list before writing. If it overlaps, pick another story (the original skill's author
threw out "time slows down in danger" for exactly this reason). The channel keeps posting: when in doubt, look at its
newest uploads too.

From the 19 studied shorts (Nov 2026):
- An Unstoppable Spear vs an Unbreakable Shield (paradox fable)
- He Could Spot Winning Tickets Just by Looking (scratch-card pattern)
- How a Mirror Rigged a Horse Race (telegraph delay, mirror signal)
- Levels of Pirate Cannonballs (round shot, langrage, hot shot, carcass, Rodman gun)
- The Ancient Jar That Warned an Empire (seismoscope)
- The Burglar Who Only Moved Furniture (gaslighting to buy back a house)
- The Job Nobody Wants in Japan (oidashi-beya "nothing room")
- The Pink Prison Cell Experiment (Baker-Miller pink)
- The Scientist's Insane Time Test (time perception free-fall experiment)
- The Sword of Lies (comic repost, not the house format)
- The Town Built Around a Button (fable / loop story)
- The Window That Breaks Japan's Gambling Law (pachinko three-shop system)
- What If Humans Invented Teleportation (copy-and-delete thought experiment)
- Why Cashiers Keep Winning the Lottery (lottery sting)
- Why Humans Can't Pick Random Numbers (Benford's law, check fraud)
- Why Perfect Railroads Don't Work (rail expansion gaps)
- Why Sailors Carried Storm Oil (oil calming waves)
- Why the Second Draw Always Wins (reaction vs decision)
- Your Brain's Secret Idea Zone (hypnagogia, Edison's steel balls)

Also covered by the original skill's study: a man buried alive with a bell on his finger; a knight paying for
forgiveness of a crime in advance. Our own shorts so far: "The Fake Shoppers" (1937 shopping cart, Sylvan Goldman).
The original skill's author made "The Bridge That Fell for a Song" (1831 Broughton bridge): avoid it too.

More reference-channel story shorts found by the 2026-11-08 popularity pull (not in the 19 studied):
- What the Grave Bell Really Meant (safety coffins / "saved by the bell")
- This Shape Saved Roller Coasters (clothoid loop)
- Would You Upload Your Brain? (mind uploading thought experiment)
- The Wishing Well, Wish Granting Genie, The Guards Puzzle, The Three Medals, The Final Mission, The Sword of "Up"
  (fables / puzzles)

Taken by breakout competitors in the same niche (2026, 1M+ views):
- How an Accident Made Boats Faster (7.3M)
- The Jar That Hid Two Nobel Prizes (de Hevesy dissolving the medals, 4.9M)
- The Chess Machine That Caught Napoleon Cheating (the Mechanical Turk, 1.6M)
- The Chessboard That Bankrupted a King (wheat and chessboard, 1.3M)
- The Pickpocket Who Gave Everything Back (1.2M)

---

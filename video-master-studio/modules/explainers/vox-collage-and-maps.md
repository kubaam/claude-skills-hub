# explainers — Vox Collage And Maps

> Consolidated best-of-all rules, numeric specs & code recipes (mined from `1225` domain files across `135` repos).

## 6. Per-view brief (logic must be self-consistent)
*Source: `ythx-101` | signal=36.4*

- **nebula**: `nodes:[{id,label,group,weight?}]`, `edges:[{a,b,w}]` (w 0..1 strength),
  `groups:[{id,label}]`. Fixed force layout clustered by group (seeded, computed in build, then
  scaled to fit rect with margins), soft glowing halos per cluster, node radius by weight, edge
  width/opacity by w, slow drift, packets travelling along strong edges, one cluster "in focus"
  at a time (slow), group legend. Labels must not overlap (resolve in build: nudge or hide minor
  labels with a rule, not randomly).
- **timeline**: `lanes:[{id,label}]`, `events:[{lane,start,end,label}]` in abstract time units,
  `span:[t0,t1]`. A playhead sweeps left→right over `period` seconds; events before the playhead
  are done, the one under it is active (progress fill), later ones pending; lane labels left;
  axis ticks; dependency arrows optional `deps:[[from,to]]` routed between bars without crossing
  bars. Counters "done n/N" must match bars.
- **funnel**: `stages:[{label,value,sub?}]` values non-increasing (check() must report a violation),
  bar/trapezoid widths proportional to value, conversion % between stages = round(next/prev*100)
  from 1 % up and two significant digits below 1 % (0.025 %, never 0 %), particles flowing down
  whose density matches values, highlight sweeping stage by stage. Values ≥ 1 M print as `20M` /
  `1.5B`. Optional keys (as implemented): `period` (18), `scale` (`"linear"` default, `"log"` for
  data spanning orders of magnitude, say so in `credit`), `palette` (one accent per stage by
  default; `"mono"` = one quiet accent plus a hot accent on stage `focus`, default the last stage),
  `labelScale` / `valueScale` (1; multiply the label / value font size). Real-data example with
  `scale:"log"` + `palette:"mono"`: `examples/funnel-karpathy/`.
- **tree**: `root:{label,kind?,children:[...]}` (kind: agent|subagent|tool). Tidy tree layout
  (top-down, or left-right when the tree is deep and the rect is tall). Orthogonal rounded
  connectors. Animated expand/collapse **without layout jumps**: reserve space for all nodes; a
  subtree "collapses" by fading/greying its children & connectors and "expands" by lighting them
  in sequence; packets travel root→leaf along the active path.
- **ring**: `steps:[{label,desc?}]` (3–8) evenly on a circle, curved arrows between consecutive
  steps, a comet travelling the ring, current step highlighted (slow), centre shows the loop name
  and an iteration counter that increments exactly once per full lap; optional `spokes` / inner
  sub-loop. As implemented: `period` (28) = one lap, `name` (centre text, defaults to `title`),
  `innerLoop:["think","tool",...]` (inner sub-loop items, lit one per 1.2 s while step
  `innerLoopStep` (default 1) is current).
- **loop**: a grid of icon cards and decision diamonds inside coloured group frames, solid
  forward edges, dashed loop-backs, and a token that walks a script. Keys (all as implemented):
  `title`, `subtitle`, `period` (26; seconds for **all** rounds of `walks` together, so one hop
  lasts `period / total hops`; keep a hop ≥ 1.25 s), `cols` (default `max(col+span)`),
  `font` (`"sans"` default: the light-pastel font stack for cards, diamonds, labels and group
  titles; `"theme"` keeps the theme font; title and titlebar are never touched),
  `groups:[{id,label,sub?,hue}]`,
  `nodes:[{id,group?,row,col,span?,type,icon?,label,en?,desc?:[line,...],hue?}]`,
  `edges:[{from,to,kind?,label?,dashed?,fromSide?,toSide?,lane?}]`,
  `walks:[[nodeId,...],...]` (one array per round; `walk:[...]` is the same as `walks:[walk]`),
  `entry:nodeId`, `status:{node,round,step}`, `log:{who,c}` (hop events). `seed` and the old
  `rounds` key are ignored: the layout is deterministic and the round count is `walks.length`.
  - `hue` is `green|blue|purple|amber|cyan|pink`; the view maps it to the right accent per theme,
    so configs never name `acc1..6`. Group colour is used for strokes, icons and glow only; all
    text is `fg` / `muted`.
  - node `type`: `card` (default), `trigger` and `output` (cards; `output` has a solid icon tile),
    `diamond` (text `label` + `en`, fitted into the inscribed rectangle, no icon; about 0.75 of a
    cell wide and 1.15x the typical card high), `note` (borderless annotation in muted text, with
    an optional bare `icon`), `legend` (`items:[{style:"solid|dashed|dot",text}]` spread over the
    node's cells, no frame). `icon` is a Lucide name from the table embedded in `loop.js`
    (`message-square eye ticket bug git-pull

*(truncated for brevity)*

---


## Motion habits
*Source: `frapay` | signal=35.9*

- On 1s (`ones: true`). Motion blur works: `export.mjs --blur 4`.
- **Every entrance is a spring pop** (`fvPopIn(t0, anchorX, anchorY, draw, SPRING.playful)`) anchored where the object rests (its feet, its base, the floor). UI cards use `SPRING.smooth`, characters and badges `SPRING.playful`, highlight pills `SPRING.snappy`.
- **Stagger** everything that comes in groups: 0.045–0.07s between rays, words, floaters; 0.12s between icons.
- Values that change keep moving on springs: `springTrack` for chart bars (a new reading every beat), counters ease out then tick.
- **A hop is a full chain** (built into `fvMascot`'s `hop`): a 0.16s crouch, stretch on the way up and down, a springy landing squash with a blink, then follow-through: the arms and the antenna trail the body by ~2 frames and settle after it. Give other objects the same care: `1 + fvKick(t0)` on a scale makes a thing swell and settle when it changes state (the bulb switching on).
- Cues sit on the 16th grid (0.125s at 120 BPM = 3 frames); the big ones on beats.
- Idle life never stops: the mascot breathes (±2.5% squash), blinks (every ~3s), its antenna sways, floaters drift on slow sines, rays pulse, globes turn, cursors blink at 2 Hz.
- Camera: slow ease push (≤ 5%) inside an era; after a morph the new era opens ~10% close and settles out on a slow spring (`springMove(tc, 1.1, 1.0, { k: 22, d: 9.5 })`). Never shake.
- Morph: the bridge shapes should have similar proportions (bulb glass → globe). Pick bridge colours whose straight RGB mix stays clean (yellow → teal goes through green; yellow → blue goes grey).

---


## A. Master style prompt (for any coding or motion agent)
*Source: `0xS4N4TG` | signal=33.6*

```
Make this in the "Papercut Explainer" style: digital cut-paper collage with cut-out animation.

LOOK
- Every object is flat construction paper: one solid fill, fine paper-fibre grain multiplied at ~10%,
  a slightly irregular scissor-cut edge with a 1–2px lighter rim on the top-left, and a soft drop shadow
  (0 x, 3–6px y, 6–10px blur, 30% black). No gradients or outlines on objects.
- Shading = stacked cut pieces (a darker underside strip, a lighter highlight strip), never blends.
- Build everything from simple primitives (rects, rounded rects, circles, trapezoids), orthographic
  front/side views only, chunky and legible at phone size, light from the top-left.
- Backgrounds: muted dark or dusty colour with a mottled watercolour-paper texture and a strong vignette.
  Saturated colour only on characters, captions and state signals (green GO / red NO-GO / amber).
- Characters: one simple geometric mascot (boxy orange body, eyes only, stubby rectangular limbs) reused
  for the whole cast, told apart only by accessories (caps, headset, helmet) and a small name pill.
- Light 2–4% animated film grain over the whole frame.

LAYOUT (9:16, 1080×1920, 30fps)
- Taped paper header banner at 14–21% height: cream torn strip, two translucent tan tape pieces at the
  corners, heavy ALL-CAPS geometric sans, 3–7 words stating the takeaway of the current beat.
- Stage 22–72%. Word captions 68–80%. Keep the bottom 20% empty for platform UI.
- Props may bleed off the side edges.

CAPTIONS
- Voiceover shown word by word: each word on its own torn paper tag in the caption accent colour (coral by default),
  cream soft bold serif text, random ±5° tilt, ±6px y offset, drop shadow. Each word pops in on its
  spoken onset (scale 0.6→1.05→1 over 4 frames). Pages of 1–3 words, cleared at phrase breaks.

MOTION
- Rigid cut-out animation: only position/scale/rotation/opacity on paper parts. Everything on ones.
- Springy pop-ins (6–9 frames, overshoot ~8%, rotation settles from ±4°); slide-ins with ease-out;
  limbs stretch to point or press; idle bob ±2–3px; blinking LEDs; twinkling stars.
- Camera: a slow smooth push-in/drift toward the focal prop in every scene (~1% scale per second),
  with no random shake. One continuous tilt/pan between two locations in the opening scene.
  Hard cuts on sentence boundaries otherwise; scenes 1.5–5s.
- Paper boil: the banner and its labels re-offset randomly every 2 frames by ±1–2px (stop-motion
  hand-placed jitter). Subtle enough to feel, not to read.
- One visual event per stressed word (a prop enters, a light flips dim→lit with a sparkle burst,
  a character acts, a gauge moves, a red ellipse draws around the key item).
- Signature effects: four-point-star sparkle bursts, amber signal arcs between characters/devices,
  blinking alarm with a rotating light wedge, typewriter text with key sparks, scrolling data tape.

STORY
- Explain the topic through ONE physical metaphor world (e.g. mission control, a kitchen, a rail yard).
  Real product UI appears inside that world as a paper prop.
- Beats: hook → the unlock → mechanism ×2–3 → objection (cost/risk mini-story) → benefit → free
  resource → "comment KEYWORD" CTA typed into a comment box.
```

---

---


## stop-motion-cadence
*Source: `heygen-com` | signal=33.3*

import { CatalogDetail, CatalogSlot } from "/snippets/catalog-detail.jsx";
import { InstallCommand } from "/snippets/install-command.jsx";

<div className="hf-ve-static-head not-prose">
  <h1>Stop Motion Cadence</h1>
  <p>The stepped-time law as a demo primitive: one driver quantizes timeline time to floor(t &#42; fps) / fps and feeds ALL motion; four token paper-cut shapes throw-and-land with squash on hits, 2-frame boil jitter seeded per step, and sparkle accents living exactly 2 to 3 frames.</p>
</div>

<CatalogDetail
  previewSrc="/public/catalog/components/stop-motion-cadence.json"
  compositionId="stop-motion-cadence"
  compositionSrc="compositions/components/stop-motion-cadence.html"
  title="Stop Motion Cadence"
  variables={[{"id":"fps","type":"enum","role":"timing","label":"Cadence","description":"Stepped-time cadence in frames per second.","default":"10","options":[{"value":"8","label":"8 fps"},{"value":"10","label":"10 fps"},{"value":"12","label":"12 fps"}]},{"id":"boil","type":"enum","role":"style","label":"Boil","description":"2-frame edge jitter, seeded per step. Off holds dead still.","default":"on","options":[{"value":"on","label":"On"},{"value":"off","label":"Off"}]},{"id":"accent","type":"enum","role":"style","label":"Accent","description":"Lead shape color: green rides --brand, blue rides --accent, violet rides --accent-2.","default":"green","options":[{"value":"green","label":"Green"},{"value":"blue","label":"Blue"},{"value":"violet","label":"Violet"}]},{"id":"exit","type":"enum","role":"timing","label":"Exit","description":"Optional departure. Default none: the settled collage holds until the frame cuts.","default":"none","options":[{"value":"none","label":"None"},{"value":"fade","label":"Fade"},{"value":"up","label":"Up"}]}]}
  meta={{"category":"Motion Scenes","badge":"Stable","codeLines":467}}
  attribution={{"path":"registry/components/stop-motion-cadence","tags":["motion-primitive","time-law","stop-motion","stepped","boil","deterministic","experiment"]}}
  hasCode
  rawUrl="https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry/components/stop-motion-cadence/stop-motion-cadence.html"
>

<CatalogSlot slot="code">

```html stop-motion-cadence.html
<!doctype html>
<!--
  stop-motion-cadence: HyperFrames video primitive (time law, Wave M10 experiment)

  The stepped-time law as a demo primitive. ONE driver: every frame the
  timeline time is quantized FIRST,

      ts = floor(t * fps) / fps

  and ts feeds ALL motion. Four token paper-cut shapes throw-and-land in
  sequence at the quantized cadence, each squashing on its landing hit
  (transform-origin at the ground contact) and recovering over the next
  steps. A 2-frame boil rides every shape's edges: jitter offsets are
  hashed from the boil frame index floor(step / 2), so they are stable
  within a 2-frame window and pure functions of time. Sparkle accents
  live EXACTLY 2 or 3 steps on each landing hit, frame-alternating big /
  small-rotated like a drawn twinkle (per the MotionMarkus sheets).

  Because every hit is defined by an integer step index derived from the
  quantized driver, seeks land identical frames in any order: forward,
  reverse, or shuffled evaluation of the same t produces the same step,
  the same boil seed, the same sparkle state.

  Variables (declared in data-composition-variables below):
    - fps ("8" | "10" | "12", default "10"): the step cadence.
    - boil ("on" | "off", default "on"): the 2-frame edge jitter. Off
      gives a dead-still settle.
    - accent ("green" | "blue" | "violet", default "green"): the lead
      shape's color; green rides --brand, blue rides --accent, violet
      rides --accent-2 (the other shapes step down in value, not hue).
    - exit ("none" | "fade" | "up", default "none").

  Envelope, fixed IN and OUT with elastic HOLD only (never timeScale):
    IN_BASE  = 3.0s (all four shapes landed and recovered)
    HOLD     = max(0, D - IN - OUT); the boil keeps breathing through the
               hold (that is the register), boil off holds dead still
    OUT_BASE = 0.45s only when exit != none
    If D < IN_BASE + OUT_BASE the choreography compresses together; the
    fps grid itself never scales (the law quantizes absolute time).

  Determinism: no Math.random, no wall clock, no incremental state; the
  jitter hash is sin-fold on integer indices. Stage size is measured once
  at mount; per-update writes are transforms and opacity only, all
  recomputed from tl.time().

*(truncated for brevity)*

---


## paper-collage-reveal
*Source: `heygen-com` | signal=33.3*

import { CatalogDetail, CatalogSlot } from "/snippets/catalog-detail.jsx";
import { InstallCommand } from "/snippets/install-command.jsx";

<div className="hf-ve-static-head not-prose">
  <h1>Paper Collage Reveal</h1>
  <p>A scrapbook patchwork of torn paper scraps, each with its own texture and tilt, flutters away in a staggered scatter to reveal the content underneath.</p>
</div>

<CatalogDetail
  previewSrc="/public/catalog/components/paper-collage-reveal.json"
  compositionId="paper-collage-reveal"
  compositionSrc="compositions/components/paper-collage-reveal.html"
  title="Paper Collage Reveal"
  variables={[{"id":"panels","type":"number","role":"content","label":"Panels","description":"How many torn paper scraps cover the frame.","default":6,"min":4,"max":8,"step":1},{"id":"tone","type":"enum","role":"style","label":"Paper tone","description":"Color per scrap. Mixed seeds a different tone per scrap for a real scrapbook mix.","default":"mixed","options":[{"value":"cream","label":"Cream"},{"value":"kraft","label":"Kraft"},{"value":"mixed","label":"Mixed"}]},{"id":"spread","type":"enum","role":"motion","label":"Spread","description":"Outward sends each scrap away from the frame center. Scatter sends every scrap the same general direction with seeded variance.","default":"outward","options":[{"value":"outward","label":"Outward"},{"value":"scatter","label":"Scatter"}]}]}
  meta={{"category":"Effects","badge":"Stable","codeLines":441}}
  attribution={{"path":"registry/components/paper-collage-reveal","tags":["collage","scrapbook","torn paper","reveal","transition","motion-primitive"]}}
  hasCode
  rawUrl="https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry/components/paper-collage-reveal/paper-collage-reveal.html"
>

<CatalogSlot slot="code">

```html paper-collage-reveal.html
<!doctype html>
<!--
  paper-collage-reveal: HyperFrames video primitive (transitions / texture).

  A patchwork of torn paper scraps covers the frame. Each scrap has its own
  torn silhouette with a deckled edge, visible grain and a crisp cast shadow.
  On cue they lift away one by one, each on a seeded arc, its shadow growing
  as it rises, uncovering one piece of content underneath. Paper stays opaque.

  The content is a SLOT. Callers supply it by placing an inert template
  anywhere in the HOST page (templates never render, and the runtime wipes
  the host clip's own children on mount, so the slot lives at document level):

    <template data-slot="paper-collage-reveal-content"> ... </template>

  Slot content may be an <img>, a muted <video>, or arbitrary HTML; direct
  img/video children are stretched to cover the stage (packages/producer
  drives a slotted <video>'s own data-start/data-duration exactly like any
  other clip -- this primitive never reads or sets currentTime itself). With
  no slot, the stage renders a flat token card so the reveal reads on its
  own.

  Variables (declared in data-composition-variables below):
    - panels (number 4-8, default 6): how many torn scraps cover the frame.
    - tone ("cream" | "kraft" | "mixed", default "mixed"): paper color per
      scrap. mixed seeds a different tone per scrap for a real scrapbook mix.
    - spread ("outward" | "scatter", default "outward"): outward sends each
      scrap away from the frame center, radially; scatter sends every scrap
      the same general direction with seeded variance, like a gust.

  Envelope, fixed IN with elastic HOLD only (never timeScale):
    IN_BASE = 1.35s  first scrap lifts at 0.1s, each leaves in 0.45s, staggered
    HOLD    = max(0, D - IN); the revealed content stands alone, still
    If D < IN_BASE, every IN time compresses by D / IN_BASE (no hold).

  Determinism (closed-form field law): there is NO physics state. One
  per-panel table (layout rect, torn silhouette points, tone, rotation,
  exit and arc vectors, stagger start) is computed exactly once during
  synchronous timeline construction from a fixed LCG seed 0x2c6b8f19. Every
  scrap is two GSAP tweens with explicit fromTo endpoints, so any seek order
  lands identical frames. The deckle and grain SVG filters use fixed seeds.
  No Math.random, no wall clock, no requestAnimationFrame.

  Mount contract: the runtime clones only this template. #root fills the
  host box (no data-width/data-height, container-type: size, cqmin units),
  is styled via #root only, and registers one paused timeline under the
  LITERAL "paper-collage-reveal" key.
-->
<html
  lang="en"

*(truncated for brevity)*

---


## 1. Measured part (`scripts/check_render.py`)
*Source: `codepawl` | signal=28.2*

```
uv run --no-project --with numpy python scripts/check_render.py <preview.mp4> [--max-hold 1.5] [--min-seconds 25 --max-seconds 65]
```

| Gate | Threshold | What it catches |
| --- | --- | --- |
| Sterile frame | No frame over 60% near-pure white (luma 250+) or black (5 or under) | An unbroken blank canvas (flat paper cards are fine; a real web page may be pure white full frame) |
| Dead air | No stretch over 1.5 s with no change in the picture | A held still while the voice talks, a stalled render. `vox-now` holds are meant to be still: use `--max-hold 3` there, and every hold must end in a hard cut |
| Loudness | Integrated -14 ±1.5 LUFS, true peak at or under -1 dB | A mix too quiet on a phone, clipping after AAC encode |
| Silence | No silence over 0.4 s | A voice stall, a gap between cues |
| Duration | Inside the brief's range | A cut that ran long |

It also prints the share of stepped frames (identical to the one before). Near 100% means nothing moves. Only when `LOOK.md` picked posterize or
animation on twos (8 to 12 fps) should it sit near 50% or more; near 0% then means the stepped look never happened.
The report and a 1 fps contact sheet go to `<video>_gate/`. Exit code 1 means a gate failed: fix it and rerun.

---


## QA（skill `scripts/qa.py`，2026-10-04，修订后终版）
*Source: `VisualxIntelligence` | signal=27.0*

| 镜 | 量的窗口（镜内秒） | 运动面积% 均/峰 | 静止帧对% | 跳变帧 | 每帧耗时 均/峰 ms | 确定性 |
|---|---|---|---|---|---|---|
| y1_s1 | 0.0–2.58 | 1.57 / 2.58 | 0.0 | 0 | 32.9 / 34.6 | ✓ 逐像素一致 |
| y1_s2 | 1–2.68 | 3.36 / 4.42 | 0.0 | 0 | 6.1 / 7.2 | ✓ 逐像素一致 |
| y1_s3 | 0.9–2.68 | 17.94 / 91.88 | 0.0 | 8（1.04–1.28s 连续） | 11.2 / 16.0 | ✓ 逐像素一致 |

转场冒烟（每个转场渲一遍，最慢一帧）：y1_s2（k_lens）48.3ms；y1_s3（k_fill）36ms

读法：
- **镜 3 的 8 个跳变帧**落在 1.04–1.28s，是连续一段，正好是「从机器人眼睛里拉出」42 倍→1 倍的中段，整屏都在缩放，所以运动面积峰值 92%。这是设计内的尺度转场，不是单帧穿帮。
  - 第一版用 expoOut，起步斜率太大，第一帧就从 42 倍跳到 15 倍，审片和 qa 都报了。
  - 改成 cubicInOut，峰值落在中段，和实测 Kurzgesagt「穿越式推进」的形状一致。
- **镜 1 每帧 33ms**：前景叶片加了 `filter: blur(7px)` 做景深，比没虚化前的 9ms 慢，仍远低于 150ms 的上限。
- 运动面积 1.6–3.4% 看起来低，因为 Kurzgesagt 的微动是「很多小东西各自动」：星、粒子、尾巴、浮动、脉冲。实测 2025 片里完全不动的时段只占 0.3%，这里三镜的静止帧对都是 0%，对上了；但静止帧对 0% 只说明环境层在动，不说明讲得好，还要看抽帧是不是一页一页在翻。

复跑：`uv run scripts/qa.py --project scripts/engine --film demos/y1_kurzgesagt --out <目录>`（上表是实验时的数字；收进 skill 后的复跑见 09 号的回归表）。

---


## Core Vox Visual Laws (Non-Negotiable)
*Source: `codepawl` | signal=26.9*

- **Real Pictures, Never Redrawn:** every real-world thing on screen (vehicle, person, place, product, document, logo) is a real photo or scan found online with `scripts/fetch_images.py`, never redrawn from SVG shapes. Measured Vox (2018-2026) shows archival photos as plain black-and-white scans; `scripts/rework_image.py` duotone, halftone and torn edges are a stylised option, not the Vox look. Draw only arrows, rulers, charts and ideas with no picture, and name the search when nothing was found ([`references/real-images.md`](references/real-images.md)).
- **Flat Paper, Real Documents:** graphic cards are flat near-white with no grain (measured `#F9F9F6`, `#F9F8EB`, `#F1ECE6`; grey bed `#D1D1D1`); pure white only for real web pages and documents. Dark maps use deep desaturated slate or navy.
- **Print Borders, Not Torn:** a cut-out photo gets a thin straight white print border of a few pixels, a 2-8 degree tilt and a faint shadow. No torn edge was seen in six measured Vox videos; the two-pass torn border in `vox-psychology-and-design.md` §3 is a stylised option only.
- **No Added Halftone:** halftone appears only inside scanned newspaper photos, as part of the source. Do not lay a halftone or duotone over photos for a Vox look (§4 of `vox-psychology-and-design.md` is a stylised option).
- **Pre-Drawn Ruler Timeline Law:** Never space unequal time intervals evenly. Draw an evenly spaced ruler/tick scale first, then place events at their true proportional coordinates so clusters and gaps tell the story.
- **Dual Highlighter Law:**
  - *Digital/Screen Text:* Clean `#FFE600` stroke (no wobble), `Multiply` blend mode, stroke band **135-150% of cap height**, other text not dimmed (measured, see `references/vox-modern-measured.md`).
  - *Archival/Book Page:* 3-pass roughened edges (horizontal marker streaks + border + rough edge) + `Bulge` turbulent displacement, placed in 3D space with a `35mm` camera and shallow Depth of Field tracking the line.
- **No Stiff Repeats:** no two neighbouring elements with the same size, angle and timing: stagger entrances by 2 to 6
  frames and vary scale ±10%. Holds have no boil or wobble (measured Vox); 2 to 4 fps boil, Roughen Edges and slight
  rotation apply only when `LOOK.md` picks a stylised option, with repeating patterns hidden by large-scale noise.
- **Camera Speed Graph:** In looks that move the camera (not `vox-now`, which uses hard cuts and still holds), all 2D/3D camera pans and zooms must use a `35mm` focal length equivalent, Null controller parenting, and a **Continuous Bezier** bell-curve speed graph (slow ease-in -> fast snap -> slow settle), never linear keyframes. An infinite zoom is the one exception: exponential scale, so the zoom speed looks constant.

---


## QA（skill `scripts/qa.py`，修订后终版）
*Source: `VisualxIntelligence` | signal=26.6*

| 镜 | 量的窗口（镜内秒） | 运动面积% 均/峰 | 静止帧对% | 跳变帧 | 每帧耗时 均/峰 ms | 确定性 |
|---|---|---|---|---|---|---|
| y2_s1 | 0.35–2.58 | 11.02 / 16.71 | 3.1 | 0 | 17.4 / 20.3 | ✓ 逐像素一致 |
| y2_s2 | 1.1–3.28 | 16.09 / 76.76 | 3.1 | 16（2.77–3.28s 连续） | 23.4 / 52.2 | ✓ 逐像素一致 |
| y2_s3 | 0.35–2.08 | 7.77 / 37.41 | 0.0 | 14（0.39–0.83s 连续） | 73.3 / 88.5 | ✓ 逐像素一致 |

转场冒烟（每个转场渲一遍，最慢一帧）：y2_s2（same）55.2ms；y2_s3（hardcut）43.8ms

读法：
- **镜 2 的跳变**在 2.77–3.28s 连续，是「推进墙上小照片」的 0.6s 推镜，推到 9.6 倍。
- **镜 3 的跳变**在 0.39–0.83s 连续，是硬切后「拉出揭示」的 0.85s 拉镜。
- 两段都是整屏缩放，属于设计内的相机运动。硬切本身落在镜 3 第 0 帧，不在量的窗口里。
- **静止帧对 3.1%**：来自元素层的一拍二（12fps 停帧）。第一版开场相机不动，这个数是 16.9%；审片指出「0–0.9s 完全静止」后加了开场慢推，降到 3.1%。这个数降下来不说明变好：匀速慢推能把静止帧对压得很低，读起来照样像翻 PPT；开场静止的正解是让第一个事件提早发生。
- **镜 3 每帧 73/89ms** 是三片里最重的：花叔贴纸每帧做 16 次偏移垫白边，还要画黑卡纸纹。要提速，可以只在 12fps 换姿势时重算贴纸、其余帧复用。

复跑：`uv run scripts/qa.py --project scripts/engine --film demos/y2_vox --out <目录>`（上表是实验时的数字；收进 skill 后的复跑见 09 号的回归表）。

---


## QA（skill `scripts/qa.py`，修订后终版）
*Source: `Azure12355` | signal=26.6*

| 镜 | 量的窗口（镜内秒） | 运动面积% 均/峰 | 静止帧对% | 跳变帧 | 每帧耗时 均/峰 ms | 确定性 |
|---|---|---|---|---|---|---|
| y2_s1 | 0.35–2.58 | 11.02 / 16.71 | 3.1 | 0 | 17.4 / 20.3 | ✓ 逐像素一致 |
| y2_s2 | 1.1–3.28 | 16.09 / 76.76 | 3.1 | 16（2.77–3.28s 连续） | 23.4 / 52.2 | ✓ 逐像素一致 |
| y2_s3 | 0.35–2.08 | 7.77 / 37.41 | 0.0 | 14（0.39–0.83s 连续） | 73.3 / 88.5 | ✓ 逐像素一致 |

转场冒烟（每个转场渲一遍，最慢一帧）：y2_s2（same）55.2ms；y2_s3（hardcut）43.8ms

读法：
- **镜 2 的跳变**在 2.77–3.28s 连续，是「推进墙上小照片」的 0.6s 推镜，推到 9.6 倍。
- **镜 3 的跳变**在 0.39–0.83s 连续，是硬切后「拉出揭示」的 0.85s 拉镜。
- 两段都是整屏缩放，属于设计内的相机运动。硬切本身落在镜 3 第 0 帧，不在量的窗口里。
- **静止帧对 3.1%**：来自元素层的一拍二（12fps 停帧）。第一版开场相机不动，这个数是 16.9%；审片指出「0–0.9s 完全静止」后加了开场慢推，降到 3.1%。
- **镜 3 每帧 73/89ms** 是三片里最重的：花叔贴纸每帧做 16 次偏移垫白边，还要画黑卡纸纹。要提速，可以只在 12fps 换姿势时重算贴纸、其余帧复用。

复跑：`uv run scripts/qa.py --project scripts/engine --film demos/y2_vox --out <目录>`（上表是实验时的数字；收进 skill 后的复跑见 09 号的回归表）。

---


## 一、总览
*Source: `VisualxIntelligence` | signal=26.4*

| 语法 | 适用场景 | 一句话核心语法 | 典型镜头时长 | 主缓动 | 主转场 | 卡片 | 示范 |
|---|---|---|---|---|---|---|---|
| **y1 Kurzgesagt 扁平科普** | 讲尺度、讲「里面是什么」、讲机制系统；娓娓道来的科普腔 | 把抽象概念画成一个具体的物，放进能无限缩放的发光世界，相机在尺度之间穿行；环境轻轻动，主体在口播节点上变化 | 硬切镜头 7–9s，视觉单元每 4.6–6.7s 换一次 | `MO.k75`＝bezier(.75,0,.25,1)；循环 `MO.easyEase` | 钻进镜头 `lensReveal`、填满再拉出 `matchCut`（相机对数推拉） | `动画语法/y1_kurzgesagt.md` | `--film demos/y1_kurzgesagt` |
| **y2 Vox 拼贴** | 有真实档案、新闻、截图、人物的论证；「看这一句」「注意这个数字」 | 论证摆在一张有真实材料的桌面上，相机像调查记者的眼睛在桌上移动，线和笔一顿一顿画上去 | 慢档中位 3.3s（一张卡 3–7s）；快档 1.4–1.8s | 相机 `MO.sineInOut` / 长尾 `MO.longTail`；元素 12fps 步进 | 硬切、沿红线平移 `same`、推满照片→硬切 `cut` | `动画语法/y2_vox.md` | `--film demos/y2_vox` |
| **y3 白板手绘（RSA）** | 推理链、步骤、「为什么」；边讲边推导 | 说一句写一句，相机跟着论证在一张大白板上移动，最后拉远看全图 | 每块停留中位 6.6s | 板上平移 `MO.sineInOut` 1.2–2.4s；远跳 0.8s 甩镜＋运动模糊 | 同一块板 `same`（相机运动就是转场），收尾拉远 | `动画语法/y3_whiteboard.md` | `--film demos/y3_whiteboard` |
| **y4 故事型简笔角色** | 第一人称讲经历、翻车、笑点；观众要的是「这个人」 | 口播是主角，画面是给口播配的表情包：姿势 0.1s 快切后定住，笑点靠切到反应特写并在那一下闭嘴 | ASL 2.43s（中位 1.87s） | 换姿势 `MO.expoOut` 0.1s＋`MO.settle` 挤压回弹；角色 24fps | 硬切 `cut`、砸镜 `smash`、甩镜 `whip`、跳近 | `动画语法/y4_storytime.md` | `--film demos/y4_storytime` |
| **y5 动态文字** | 清单、「X 个阶段」、金句、数字开场、章节卡 | 字就是演员：关键词踩重音砸进来，主词大到一眼读完，画面永远只有一个焦点 | 一小节一个镜头（120BPM 约 2s） | `MO.expoOut` 入场、`MO.springHz` 砸入、退场 `MO.expoIn` 更快 | 冲进色块 `fillZoom`、色带 `bands`、推页 `push` | `动画语法/y5_kinetic_type.md` | `--film demos/y5_kinetic_type` |
| **t1 3Blue1Brown** | 讲一个机制怎么一步步变成另一个东西：网络、矩阵、梯度、概率 | 黑底上只放正在讲的那一个东西，用 Transform 把上一个概念直接变成下一个，颜色＝概念名，几乎不切 | 单个动画 1–3s＋停 1s；一个概念 8–20s | `MO.smooth`（6t⁵−15t⁴+10t³），几乎全用它 | Transform 接续（不切）、镜头穿越 `zoomThrough`、`fadeShift` | `动画语法/t1_3b1b.md` | `--film demos/t1_3b1b` |
| **t2 发布会界面** | 产品/功能发布、版本更新、教程步骤、参数公布 | 一屏一件事，产品截图或实物当主角并推近，名词和数字在口播说到时落定；光斑底、玻璃卡是可选包装，慎用 | 演讲一屏 5–8s；产品快剪 1.5–3s | `MO.spring` bounce 0–0.15、`MO.appleOut` | 模糊推进 `blurPush`、卡片展开 `expandRect` | `动画语法/t2_keynote_ui.md` | `--film demos/t2_keynote_ui` |
| **t3 财经图表** | 营收、股价、份额、拐点；观众会截图较真的数字 | 先搭坐标系，再让数据长出来，最后只标一件事；数值永远诚实，动画只决定怎么出现 | 一张图 2.5–6s | `MO.quintOut`、折线 `MO.smooth` | 面板横推 `slidePush`、推进局部 `zoomThrough`（live＋bScale0）、硬切版式不动 | `动画语法/t3_finance_chart.md` | `--film demos/t3_finance_chart` |

总览图：`assets/动画语法/<语法>_总览.jpg`（每镜一帧）。

示范命令（在 `scripts/` 下）：

```sh
uv run --with playwright python engine/render.py --film demos/y1_kurzgesagt --out y1.mp4            # 渲示范片
uv run scripts/qa.py --project scripts/engine --film demos/y1_kurzgesagt --out <目录>               # 验收（在 skill 根目录跑）
# 预览：起一个本地服务打开 scripts/engine/index.html?film=demos/y1_kurzgesagt 拖时间轴
```

示范片的时长都压到 8 秒左右，是真片节奏的 2.5–3 倍密度，只为在演示里看全语法。真用时按上表的镜头时长放慢。

---

---


## ③ 运动轨迹
*Source: `VisualxIntelligence` | signal=25.8*

- **两层帧率（核心）**【实测】：
  - 相机层是 24fps 平滑运动。
  - 元素层（地图色块生长、红线描路、打字、手绘圈、弹入）按 12fps「一拍二」步进。迷幻海报片里 52% 的运动帧有「动-停-动」交替的指纹。
  - 【本片】相机按 60fps 连续算；所有元素都用 `MO.step(t, 12)` 量化后再算进度。qa 量到镜 1 有 16.9% 的静止帧对，就是一拍二的停帧，不是卡顿。
- **相机缓动**【实测 13 段】：
  - 时长中位 1.29s，范围 0.71–1.96s，**没有一段是线性**。
  - 7 段是对称的 easeInOutSine，相当于 AE 默认 Easy Ease，用于长距离「找下一张卡」。
  - 6 段是起步快、长尾落定，贴近 `cubic-bezier(.33,0,.2,1)`，用于「拉出揭示」和「沿线索追过去」。
- **【本片】相机**：
  - 镜 1：荧光笔扫完后，用 1.5s sineInOut 推向那一行（1.14→1.28）。BD 实测扫完常接一次推进。
  - 转场 A：1.1s 长尾 bezier。
  - 转场 B：推进 0.6s sineInOut。
  - 镜 3：拉出 0.85s 长尾 bezier。
  - 上面这些实测时长（推进 0.6–1.5s、拉出约 1s、追线 1.3–1.8s）就是新片的默认。示范片镜 1 开场的 0.9s 慢推（1.14→1.165，只推 2%、什么都没带出来）和镜 3 拉出后的 1%/s 匀速慢漂是旧做法，新片不照抄。
- **入场**【实测】：
  - 档案照片和剪报**随切点直接出现**，不弹、不落。
  - 只有沿时间线追踪时，下一张卡会从画外滑入，带 5–15° 倾斜，到位放平，约 0.8s。
  - 【本片】小照片和花叔贴纸用 `slideIn`：0.55s quartOut，从 12° 倾斜放平，12fps 步进。
- **线与笔**【实测】：
  - 红色下划线 0.5–1s 画完。
  - 红色椭圆圈约 1s，一笔，首尾不闭合、略交叉。
  - 荧光条一行 1.5–3s，跟着旁白念词扫。
  - 打字约 13 字/秒，一拍二。
  - 【本片】红圈 0.65s，荧光 0.9s（演示压缩），打字 13 字/秒，红线每根 0.5s、错开 0.15s，计数器 1.4s cubicOut 滚到 10,000,000。
- **停留时相机停住**：实测停留段帧差 0.0–0.1，Vox 的桌面停下来就是停下来。卡片内部有动画（描线、荧光、打字）时相机不动；纯静态图停得久，就在口播讲到要读的那一处时推近（找卡 0.5–0.9 秒、推进 1.0–1.5 秒，缓入缓出；揭晓那一下才快推 0.28 秒），或横移到下一张，不加匀速慢漂。

---


## Transit Map
*Source: `kevinbadi` | signal=25.0*

**Family:** Data & Information · **id:** `transit-map`

**Look.** A Beck-style metro diagram on warm off-white paper. Fat coloured lines run only at 0, 45 and 90 degrees with rounded bends, bundled so they never cross. Stations are small line-colour ticks, interchanges are white capsules with a heavy navy ring, routes end in terminus bars, and a pale blue river with an italic serif name runs behind the network. Lettering is clean bold sans.

**Motion.** Routes draw on from their start, one after another. Interchanges pop in with a back-ease. Once a route is finished, a small white train glides along it on a loop. The scene change is a full train rushing across the frame.

**How it explains.** Arrows are metro lines, a 45 degree route between two points with rounded corners and a terminus bar at the end. Labels are plain sans station names that fade up a few pixels. Boxes are white interchange capsules. Counters are amber dot-matrix digits in a departure board (a dark board with a dot mask over the lit characters), which in the demo flips to the takeaway text. Emphasis is rings in line colours (red, orange, blue) radiating out from an interchange. The scene change is a grey, red and navy train passing, with window panels and speed streaks.

**Palette.** paper `#f7f5ef`, ink `#1b1f3b`, river `#bfddeb`, river ink `#4b8db0`, navy `#2e3a87`, amber `#ffb000`, board `#121212`, line colours red `#dc2a26`, teal `#00a0a8`, orange `#f39419`, black `#1f1f1f`, blue `#0a6cb8`, purple `#8b4a9c`, green `#00894a`.

**Fonts.** Inter (titles and station labels), Libre Baskerville italic (river name), VT323 (dot-matrix departure board).

**Signature techniques.**
- `route45()` builds a horizontal, 45 degree diagonal, horizontal path (or its vertical twin) and `rounded()` converts the corners into sampled quadratic arcs so `K.trim` can draw them on.
- `tick()` and `terminusBar()` place perpendicular marks using the local direction of the trimmed path.
- The dot-matrix effect tiles a cached circle-cut mask over the lit board text.
- The paper is a cached tinted texture with a faint vignette and soft-light grain.

**SFX.** bed `crowd`, `click` for stations and labels, quiet `whoosh` as each line draws, `pop` + `ding` for the interchange, `pluck` notes on the line terminals, a low-pass noise rumble with `thud` and rail-joint `click`s for the passing train, `count` for the board, `ding` on the pulse, `chime` at the end.

**When to use it.** Pipelines, funnels, workflows, roadmaps and anything with a hub and multiple destinations, where "lines" and "stops" explain the structure cleanly.

---


## 锁定的值
*Source: `hyt315` | signal=24.6*

- 纸面：`paper` `#fbf3e3`、`paperWarm` `#f4e7cf`、`paperBase` `#efe2c8`（米色宣纸家族，底**永远**不是红的）。
- 主材：中国红 `orange` `#d2201f`（字用 `orangeInk` `#a3151a`）；配角纸：靛青 `#2f4e7a`、玉绿 `#3e7d68`；金箔 `gold` `#c9a13b` **全片只用一次**。
- 墨：`ink` `#2a1a14`、`muted` `#654b3b`。
- 卡片：一张米色厚纸，不倒圆角，内侧一圈红色"阴刻"双线（剪纸的双轮廓），紧贴软影 + 右下 1 px 切口暗边，微倾 ±0.5°。
- 字幕：**没有底条**。64 设计 px（= 85.3 px@1440）Noto Serif SC Bold `#6e0c10` 朱红字配米纸柔光晕（≥7:1），不放实心横条以免抢朱砂印章重量。
- 章节标识：左上一枚红色方印（序号）+ 宋体章名；无技术页眉。
- 背景：`bg-papercut-{main,chapter,quiet}.webp`；chapter 变体上沿一条红色锯齿条（装饰区 y<72）。
- 背景库：再加 8 张——`papercut/hongzhi` 红纸衬边、`xuan` 宣纸、`kraft` 牛皮纸·红绳、`origami` 折纸纹、`lattice` 窗花角、`sajin` 洒金笺、`cloud` 祥云、`menjian` 挂笺；手作皮肤默认 `bgMode: "chapter"`：只在章节首镜换纸、章内沿用（装饰重的 `busy` 背景只给章节卡 / 安静镜）；想全片一张纸写 `"bgMode": "film"`，想改回逐镜轮换写 `"bgMode": "shot"`，见 [../media.md#background-library](../media.md#background-library)。
- 转场缺省：`peel`（从右下角把上一张剪纸揭起来，见 [../camera.md#fx-effects](../camera.md#fx-effects)）；探针不通过时自动退回 `drop`（新纸盖上来）。运动用 `CutPaper` 的 12 fps 跳帧（剪纸动画手感），落定不弹。

---


## Palette (hex)
*Source: `BuzyOwl` | signal=24.2*

Sourced from `src/gf/fish.js` (GF) and `src/core.js` (PAL):
- ink #263F45 (outlines; type shadow rgba(25,45,56,.55)), black #192D38
- deep teal #334F56, teal #799D99 (cold alley/basement walls)
- paper #EFE2C8, cream #F6EACF (caption fill, BASEMENT title)
- **ACCENT orange #ED793F** (current-word underline, GOLDFISH, emphasis words); fish body #F66222 is the same family
- shadow #C95836, red #DC603D, peach #F4B780 (backing-vocal lane), mustard #D6AD59 (crown, collage blobs)
- skin #B9774E, glass #CFE0DA, water #9CC3C0
- lamp/home light #FFD68A, #F2A65A (window beams, warm-basement grade)
- chorus collage ground #F3EBDC with peach/mustard blobs (sampled)

---


## 审片与修订（独立 agent 只看成片，8/10）
*Source: `VisualxIntelligence` | signal=24.2*

审片意见和这一轮的处理：
- 「镜 3 变纯黑，一张大桌面断了」：改成一张大黑卡纸铺在同一张桌上，四边露出桌面纸纹。仍是 Missing Chapter 的黑底卡片语法，但桌面不断。
- 「0–0.9s 完全静止」：示范片当时加了开场慢推（1.14→1.165）。现在的做法：第一个事件放在 0.3 秒内（照片随切点就在、荧光笔或红线立刻开始），或者开场一次 0.17 秒砸入。
- 「半调糊图铺满全屏太久」：推镜从 0.7s 缩到 0.6s，拉出从 1.0s 缩到 0.85s。拉出起点 z=3.68，让照片在硬切两侧的屏幕宽度一致，并给大图补上同位置的胶带，硬切读作「换成高清扫描」。
- 「空白纸条先出现」：纸条改成倾斜滑入，打字提前到 0.4s。
- 「主角从右边一帧切进来半身」：起点移到屏外 1100px，12fps 的第一步仍在画外。
- 「荧光笔没划完片子就结束」：打字、红圈、荧光整体前移，荧光在 1.8s 划完，之后停 0.3s。
- 「它脑中的『猫』字太小」：提到 40px。
- 「相机全程平滑，一拍二不够」：没改。调研实测 Vox 就是「相机 24fps 平滑、元素 12fps 步进」；把相机也改成步进，会背离实测。

---


## 审片与修订（独立 agent 只看成片，8/10）
*Source: `Azure12355` | signal=24.2*

审片意见和这一轮的处理：
- 「镜 3 变纯黑，一张大桌面断了」：改成一张大黑卡纸铺在同一张桌上，四边露出桌面纸纹。仍是 Missing Chapter 的黑底卡片语法，但桌面不断。
- 「0–0.9s 完全静止」：加开场慢推（1.14→1.165）。
- 「半调糊图铺满全屏太久」：推镜从 0.7s 缩到 0.6s，拉出从 1.0s 缩到 0.85s。拉出起点 z=3.68，让照片在硬切两侧的屏幕宽度一致，并给大图补上同位置的胶带，硬切读作「换成高清扫描」。
- 「空白纸条先出现」：纸条改成倾斜滑入，打字提前到 0.4s。
- 「主角从右边一帧切进来半身」：起点移到屏外 1100px，12fps 的第一步仍在画外。
- 「荧光笔没划完片子就结束」：打字、红圈、荧光整体前移，荧光在 1.8s 划完，之后停 0.3s。
- 「它脑中的『猫』字太小」：提到 40px。
- 「相机全程平滑，一拍二不够」：没改。调研实测 Vox 就是「相机 24fps 平滑、元素 12fps 步进」；把相机也改成步进，会背离实测。

---


## 2. Blueprint Aesthetic and the 3 Pillars of Credibility (#62)
*Source: `codepawl` | signal=23.4*

Why does Vox graphics look like **"scientific evidence / historical record"** (visual evidence) while amateur graphics look like **"a personal opinion on a computer"**?

Over centuries, the human brain learned to trust physical documents (printed maps, technical blueprints, archive files, printed newspapers). Before the digital age, printing needed vetting, editing and material cost. Sharp vector graphics on a pure white background (`#FFFFFF`) trigger the brain's doubt because they look "cheap and just typed".

To trigger the "trust the record" reflex, every Vox 2D/3D frame stands on **3 Pillars**:

| Pillar | Nature | Standard technical settings (2D and 3D) |
| --- | --- | --- |
| **1. Surface** | A warm material with fibre grain (tactile paper/slate). Never use digital pure white or pure black. | - Light background: warm cream `#F4F1EA`, old newsprint `#EFECE6`, or warm grey `#E5E0D8`.<br>- Dark background (Blueprint/Atlas): charcoal blue-black `#1B222C`, blueprint blue `#162B40`, muted dark red `#2A1818`.<br>- Add a **Paper Texture** layer (`Multiply` 15%–30% on a light background, `Screen`/`Overlay` 10%–20% on a dark one) + **Static Grain** (`animation speed = 0` or `0.5`, light intensity). |
| **2. Ink** | The ink soaks into the paper fibres. It does not float like a plastic sticker on the screen. | - Blend mode: `Multiply`, `Color Burn` or `Linear Light` (avoid sharp `Normal` 100%).<br>- **Paper Luma Matte:** Duplicate the paper background layer, raise the contrast very high (Curves S-curve) and use it as a **Luma Matte** for the graphics/text layer. The paper grain then shows through the ink strokes.<br>- **Roughen Edges + Displace:** Roughen the edge very finely (`Border: 1.5–3`, `Scale: 15–40`) + a light `Gaussian/Box Blur` (`0.5–1.5px`) to remove the digital sharpness. |
| **3. Life (16mm rhythm)** | A low frame rate that recalls a 16mm projector and a real rostrum camera stand. | - **Graphics / collage / background motion:** Apply `Posterize Time` at **`8–12 fps`** (`12 fps` is the standard for objects, or `2–4 fps` for a stop-motion jumping background texture with `wiggle(2, 1500)`).<br>- **2D/3D camera motion:** Keep a smooth **`24 fps` or `30 fps`** with a Continuous Bezier speed graph, so large pans and zooms do not tire the eye. |

---

---

# explainers — Whiteboard And Blueprints

> Consolidated best-of-all rules, numeric specs & code recipes (mined from `1225` domain files across `135` repos).

## whiteboard-ink
*Source: `heygen-com` | signal=33.3*

import { CatalogDetail, CatalogSlot } from "/snippets/catalog-detail.jsx";
import { InstallCommand } from "/snippets/install-command.jsx";

<div className="hf-ve-static-head not-prose">
  <h1>Whiteboard Ink</h1>
  <p>A whiteboard sketch draws one measured stroke at a time while a pen nib follows the active tip. Preset sketches (bulb, flow, rocket) or your own multi-stroke SVG paths via the strokes slot; a path marked data-ink=accent rides the accent token.</p>
</div>

<CatalogDetail
  previewSrc="/public/catalog/components/whiteboard-ink.json"
  compositionId="whiteboard-ink"
  compositionSrc="compositions/components/whiteboard-ink.html"
  title="Whiteboard Ink"
  variables={[{"id":"sketch","type":"enum","role":"content","label":"Sketch","description":"Authored preset sketch to draw. Ignored when the strokes slot holds custom paths.","default":"bulb","options":[{"value":"bulb","label":"Bulb"},{"value":"flow","label":"Flow"},{"value":"rocket","label":"Rocket"}]},{"id":"caption","type":"string","role":"content","label":"Caption","description":"Short line shown after the sketch completes.","default":"Draw the idea"},{"id":"pen","type":"enum","role":"style","label":"Pen","description":"Show or hide the pen nib actor.","default":"show","options":[{"value":"show","label":"Show"},{"value":"hide","label":"Hide"}]},{"id":"accent","type":"enum","role":"style","label":"Accent","description":"Color used by strokes marked data-ink=accent (one highlight stroke in each preset).","default":"green","options":[{"value":"green","label":"Green"},{"value":"blue","label":"Blue"},{"value":"violet","label":"Violet"}]},{"id":"exit","type":"enum","role":"style","label":"Exit","description":"How the completed lockup leaves. none holds the final frame.","default":"none","options":[{"value":"none","label":"None"},{"value":"fade","label":"Fade"},{"value":"up","label":"Up"}]}]}
  meta={{"category":"Motion Scenes","badge":"Stable","codeLines":540}}
  attribution={{"path":"registry/components/whiteboard-ink","tags":["motion-primitive","intro","reveal","svg","whiteboard","line-draw","slot"]}}
  hasCode
  rawUrl="https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry/components/whiteboard-ink/whiteboard-ink.html"
>

<CatalogSlot slot="code">

```html whiteboard-ink.html
<!doctype html>
<!--
  whiteboard-ink: HyperFrames video primitive (intros and reveals / ink draw)

  A hand-authored SVG sketch draws one stroke at a time while a pen nib
  samples the active path tip. The nib follows getPointAtLength during each
  draw and takes a short lifted hop between strokes.

  Strokes slot: the SVG ships an empty <g data-slot="strokes"> group. Fill it
  with your own <path> elements (in your installed copy) and those paths
  become the drawing; the sketch enum is ignored while the slot has paths.
  Mark one path data-ink="accent" to route it through the accent token map.
  Nib riding, per-stroke cadence, and the ink law are identical for slot
  strokes and presets.

  Variables:
    - sketch (bulb / flow / rocket): authored preset sketch; ignored when the
      strokes slot holds paths.
    - caption (string): short line shown after the drawing completes.
    - pen (show / hide): visibility of the traveling nib actor.
    - accent (green / blue / violet): one highlight stroke routed through a
      distinct contract token.
    - exit (none / fade / up): how the completed lockup leaves. none holds
      the final frame (frame roots own transitions); fade releases opacity
      only; up adds the small upward drift.

  Envelope, fixed IN and OUT with elastic HOLD only:
    IN_BASE  = 3.55s, 3.25s sequential draw phase, then pen exit and caption
    HOLD     = max(0, D - IN - OUT), dead-calm completed lockup
    OUT_BASE = 0.45s when exit is fade or up, otherwise 0 (hold to the end)
    If D is shorter than IN_BASE + OUT_BASE, IN and OUT compress together.
    The timeline is never time-scaled.

  Ink law: every selected path is measured once with getTotalLength. That
  measurement owns its dash array, dash offset, cadence weight, and nib
  sampling. Dashed geometry stays in native SVG user units.

  Mount contract: the runtime clones only this template. #root fills the host
  box, establishes the container query basis, has no data-width or data-height,
  and registers one paused timeline under the literal whiteboard-ink key.
-->
<html
  lang="en"
  data-composition-id="whiteboard-ink"
  data-composition-duration="5"
  data-composition-variables='[

*(truncated for brevity)*

---


## exploded-stack
*Source: `heygen-com` | signal=33.3*

import { CatalogDetail, CatalogSlot } from "/snippets/catalog-detail.jsx";
import { InstallCommand } from "/snippets/install-command.jsx";

<div className="hf-ve-static-head not-prose">
  <h1>Exploded Stack</h1>
  <p>Isometric layer plates explode apart with a label beside each layer, hold, then collapse back into one stack. Built for architecture and system diagrams.</p>
</div>

<CatalogDetail
  previewSrc="/public/catalog/blocks/exploded-stack.json"
  compositionId="exploded-stack"
  compositionSrc="compositions/exploded-stack.html"
  title="Exploded Stack"
  variables={[{"id":"title","type":"string","role":"content","label":"Title","default":"How a request moves","maxLength":32},{"id":"layer_1","type":"string","role":"content","label":"Top layer","default":"Interface","maxLength":22},{"id":"layer_2","type":"string","role":"content","label":"Layer 2","default":"API gateway","maxLength":22},{"id":"layer_3","type":"string","role":"content","label":"Layer 3","default":"Services","maxLength":22},{"id":"layer_4","type":"string","role":"content","label":"Bottom layer","default":"Data","maxLength":22},{"id":"accent","type":"color","role":"style","label":"Accent","default":"#0a84ff"},{"id":"background","type":"color","role":"style","label":"Backdrop","default":"#f4f4f5"}]}
  meta={{"duration":5,"width":1920,"height":1080,"category":"3D objects","badge":"Stable","codeLines":409}}
  attribution={{"path":"registry/blocks/exploded-stack","tags":["3d-object","three-js","webgl","isometric","exploded-view","layers","diagram","architecture"]}}
  hasCode
  rawUrl="https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry/blocks/exploded-stack/exploded-stack.html"
>

<CatalogSlot slot="code">

```html exploded-stack.html
<!doctype html>
<!--
  Exploded Stack: isometric layer plates sit as one stack, explode apart along the vertical
  axis with labels drawing in beside each layer, hold, then collapse back, so the clip loops.
  Seek-safe: every frame is render(t), driven by one linear GSAP clock.
-->
<html
  lang="en"
  data-composition-variables='[
    { "id": "title", "type": "string", "role": "content", "label": "Title", "default": "How a request moves", "maxLength": 32 },
    { "id": "layer_1", "type": "string", "role": "content", "label": "Top layer", "default": "Interface", "maxLength": 22 },
    { "id": "layer_2", "type": "string", "role": "content", "label": "Layer 2", "default": "API gateway", "maxLength": 22 },
    { "id": "layer_3", "type": "string", "role": "content", "label": "Layer 3", "default": "Services", "maxLength": 22 },
    { "id": "layer_4", "type": "string", "role": "content", "label": "Bottom layer", "default": "Data", "maxLength": 22 },
    { "id": "accent", "type": "color", "role": "style", "label": "Accent", "default": "#0a84ff" },
    { "id": "background", "type": "color", "role": "style", "label": "Backdrop", "default": "#f4f4f5" }
  ]'
>
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <title>Exploded Stack</title>
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
    <style>
      @font-face {
        font-family: "ES Inter";
        font-weight: 500;
        src: url(https://cdn.jsdelivr.net/fontsource/fonts/inter@latest/latin-500-normal.woff2)
          format("woff2");
      }
      @font-face {
        font-family: "ES Inter";
        font-weight: 700;
        src: url(https://cdn.jsdelivr.net/fontsource/fonts/inter@latest/latin-700-normal.woff2)
          format("woff2");
      }
      html,
      body {
        margin: 0;
        width: 1920px;
        height: 1080px;
        overflow: hidden;
        background: #f4f4f5;
      }
      #es-root {
        position: relative;
        width: 1920px;
        height: 1080px;
        overflow: hidden;
        background: var(--es-bg, #f4f4f5);
        font-family: "ES Inter", system-ui, sans-serif;
      }
      #es-canvas,
      #es-leaders {
        position: absolute;
        inset: 0;
        width: 1920px;
        height: 1080px;
        display: block;
      }
      #es-title {
        position: absolute;
        left: 120px;
        top: 110px;
        font-size: 60px;
        font-weight: 700;
        letter-spacing: -0.02em;
        color: #14161c;
      }
      .es-label {
        position: absolute;
        left: 0;
        top: 0;
        display: flex;
        align-items: center;
        gap: 18px;
        font-size: 34px;
        font-w

*(truncated for brevity)*

---


## The rules worth carrying over
*Source: `VisualxIntelligence` | signal=29.4*

- **Rhythm: Slow-Fast-Boom-Stop** in five parts: trigger ~15 % (slow, let the viewer settle), generation ~15 %, process ~40 % (fast, dense), boom ~20 % (pull-back, 3D pop-out, panels flooding in), landing ~10 % (logo, and **stop dead**, do not fade out). For 15 s: 2 / 2 / 6 / 3 / 2 s. Even pacing and constant high density are both failures. Check: sketch the peak frame of each part; if the five look alike, there is no rhythm.
- **Eases:** never linear. Default `expoOut` = `cubic-bezier(0.16, 1, 0.3, 1)`; overshoot `cubic-bezier(0.34, 1.56, 0.64, 1)` for toggles and buttons only. Show **the process, not a magic result** (the product as a collaborator, not a one-click trick). Hand-drawn cursor paths: arcs plus Perlin jitter. A logo that **morphs or converges** in the last 1–2 s collapses the story onto the brand. Serif + sans pairing. No pure black or white grounds.
- **Camera as a budget.** What the viewer must see stays in frame (8 % margin). At least **2.6–3.0 s between camera changes** (5 s in restrained mode); **at most 4–5 changes in any 15 s** (3 restrained); ≤ 4–6 shots a minute; zoom between **1.25× and 2.3×** (1.8× restrained; 1.06× only for an opening establishing creep). **Zoom duration = 0.55 × |ln(z₂/z₁)| / ln 2, clamped to 0.30–0.94 s** (1→2× is 0.55 s), so every zoom has the same visual speed. Frame a target with `scale = 0.8 / max(normalised width, height)`. When unsure: slower, and don't move the camera.
- **Storyboard laws:** every shot passes a cover test (it works as a still); a zoom ends on a concrete anchor; eyelines and arrows script the camera; words and pictures on two separate tracks; positions in percentages; foreground, middle and background are the three parallax layers; set up the payoff in the opening frame; pick images that make an idea physical and show a process; style and composition are independent; a "3-metre test" (readable from across the room).
- **Sound:** BGM at 0.40–0.50 and SFX at 1.0, with BGM peaks 6–8 dB under SFX; mix with `amix … normalize=0`; **split the spectrum**: BGM `lowpass=4000`, SFX `highpass=800`, so effects are not masked. BGM fades in 0.3 s and out 1.5 s. SFX density by personality: calm or focused products 0–3 per 10 s, busy ones 6–9; then **delete 30–50 % of the cues**. Always: typing, clicks and choices, focus changes, the logo reveal.
- **HTML render traps** (from `animation-pitfalls.md`): layered layouts need `position: relative`; avoid rare Unicode glyphs; animation state must be **seekable** (pure render); measure text only after fonts load; reserve recording hooks (`window.__ready`, `window.__recording` to disable loops); give each batch export its own temp folder (PID); keep Chrome's own controls and fake player chrome out of the frame; watch for warm-up frames repeating at the start and an offset first frame.

---


## Tokens (KIT whiteboard family - `assets/kit.css` :root; never invent colors)
*Source: `brewed-ops` | signal=29.4*

| Role | Value |
|---|---|
| canvas / paper (ground) | `#F6F2EA` (`.kit-ground` = radial paper-hi -> paper -> paper-lo) |
| paper-hi / paper-lo | `#FCFAF6` / `#ECE5D8` |
| card / surface, well | `#FFFFFF`, `#F3EEE5` |
| ink / ink-soft / ink-faint | `#0B1E3F` / `#33435F` / `#5B6478` (ink-faint is 5.4:1 on paper - AA) |
| API (fill / text) | `#FF7A1A` / `#B8500A` - always "you ask", arrow OUT from the presenter |
| Webhook (fill / text) | `#0F9F8F` / `#0A7468` - always "they tell you", arrow IN to the presenter |
| reply gray | `#8B93A7` (text `#6B7387`) - the "not yet" answer |
| bad red | `#E5484D` - ONLY the struck "or" in frame 8 |
| floor grid | mint `#94C2AD` plus marks (kit-floor) |
| spring ease (CSS) | `cubic-bezier(0.34, 1.56, 0.64, 1)` |

Colour = meaning. Never use orange or teal decoratively; never put orange on a webhook thing or teal on an API thing.
Bans: emoji, neon glow, purple-to-blue gradient, colored left-border cards, circular spinners (use a shimmer
sweep), stock people, "John Doe", hard cuts, empty frames. Data is fictional (Sample Coffee Co., Maria Santos,
maria@samplecoffee.co, +1 555 0142, Order #ORD-0912).

---


## Component motion (C238–C254)
*Source: `sirioberati` | signal=28.8*

**Effect vocabulary (C238)**, the words to use in a brief. Reveals: rise, mask up, blur in, pop, wipe, flip, stagger, count. Focus: lift, glow, focus, dim others. Combine one reveal + one focus per component.
```js
tl.from(card, {y: 60, opacity: 0}, t)            // rise
  .from(card, {clipPath: "inset(100% 0 0 0)"})   // mask up
  .to(others, {opacity: .25})                    // dim others
```
| Board | Moves | Recipe values |
|---|---|---|
| C239 Price card | mask up, stagger, pop | card `inset(100% 0 0 0 round 24px), y 40, .8 s power4.inOut`; children `y 24, stagger .12` at +.5; sticker `scale 0, rotation -20, back.out(2)`. Content never before its container |
| C240 Table | wipe down, stagger, lift, dim others | rows `x -40, stagger .1`; others .3; row `#DBEAFE, scale 1.03, boxShadow 0 10px 0 #1F2937, back.out(2)`. Grows 3 %, not more |
| C241 Bar chart | draw, grow, dim others, lift, pop | see `charts.md` |
| C242 App window | draw, wipe down, dim outside, snap frame | outline drawSVG .9 s; app `inset(0 0 100% 0)` power4.inOut; veil with a hole; frame `scale 1.08, back.out(2)`; label rises under it. Same steps on a real screenshot |
| C243 Code panel | slide in, type on, line band | panel `x -120`; lines `inset(0 100% 0 0)` linear .6 s stagger .7; accent band `scaleX` from the left with a thick left marker; never more than one band |
| C244 Receipt | feed (stepped), slam stamp | paper `y -560, 4.6 s, steps(18)`; stamp `scale 2.4, rotation -14, .25 s power4.in`; line items first, total last; torn zig-zag bottom |
| C245 Node graph | pop, draw, pulse, halo, dim others | nodes `scale 0, back.out(2), stagger .3`; edges drawSVG stagger .4; accent dots on motionPath stagger .3; blue halo on the named node, others .35 |
| C246 Phone | spring in, scroll, drop + bounce | phone `y 700, rotation 8, 1.1 s back.out(1.4)`; feed `y -420, 2.4 s power2.inOut`; notification `y -140, back.out(2)`. Phone still while the screen moves |
| C247 Chips | pop, fade out, FLIP regroup | chosen accent chips travel into one row: `Flip.from(state, .9 s power3.inOut)`; others `scale .6, opacity 0` |
| C248 KPI tiles | flip, count, draw, lift, dim others | tiles `rotationX -90, origin 50% 0, stagger .3`; numbers count 1.6 s at +.4; others .35 |
| C249 Versus cards | slide in, spin, lift, grey out, pop | left `x -300`, right `x 300` at +.2; "vs" disc spins; winner `y -22, rotation -1.5, back.out(2)` + accent glow + sticker; loser `scale .94, opacity .4, grayscale` |
| C250 Comment card | blur in, read-along, beat, count | card `blur(16px), y 30`; words `opacity .12, blur(4px), stagger .28, .3 s`; heart beats; likes count up |
| C251 Folder tree | pop, grow, draw, ring, dim others, wipe open | trunk `scaleY` from top; branches `scaleX`, stagger .3; folders `x -20, stagger .3` at +.1; blue ring on one; preview wipes open beside it |
| C252 Magnifier lens | lens magnify, glide, pop | lens glides `2.6 s power3.inOut`; inner copy of the table at scale 1.9 clipped to `circle(120px)`; answer red; label pops; no camera zoom |
| C253 Card morph | morph (FLIP), crossfade, rise, fill | `Flip.from(s, 1.2 s power4.inOut)`; small label fades as it leaves; detail children `y 20, stagger .15` after landing; progress bar fills. One continuous element, never a cut |
| C254 Deal + pull one out | deal, pull out, darken pile | cards dealt `x 700, y -300, rotation 30, stagger .45, power3.out`; pick `x 560, y -40, rotation 4, zIndex 9, back.out(1.6)`; pile darkens a little |

---


## 3D & diagrams · 7 styles
*Source: `BubbleBrainBB` | signal=27.2*

<table>
<tr>
<td width="25%" valign="top">
<a href="https://github.com/BubbleBrainBB/BB-Video/releases/download/samples/toy3d.mp4"><img src="examples/toy3d/preview.gif" width="100%" alt="toy3d"></a><br>
<b><code>toy3d</code></b><br>
<sub>Product UI as a toy 3D set</sub>
</td>
<td width="25%" valign="top">
<a href="https://github.com/BubbleBrainBB/BB-Video/releases/download/samples/isometric.mp4"><img src="examples/isometric/preview.gif" width="100%" alt="isometric"></a><br>
<b><code>isometric</code></b><br>
<sub>An isometric miniature world</sub>
</td>
<td width="25%" valign="top">
<a href="https://github.com/BubbleBrainBB/BB-Video/releases/download/samples/parable.mp4"><img src="examples/parable/preview.gif" width="100%" alt="parable"></a><br>
<b><code>parable</code></b><br>
<sub>Wordless stick-figure parable</sub>
</td>
<td width="25%" valign="top">
<a href="https://github.com/BubbleBrainBB/BB-Video/releases/download/samples/monolith.mp4"><img src="examples/monolith/preview.gif" width="100%" alt="monolith"></a><br>
<b><code>monolith</code></b><br>
<sub>Something colossal in the fog</sub>
</td>
</tr>
<tr>
<td width="25%" valign="top">
<a href="https://github.com/BubbleBrainBB/BB-Video/releases/download/samples/cutaway.mp4"><img src="examples/cutaway/poster.jpg" width="100%" alt="cutaway"></a><br>
<b><code>cutaway</code></b><br>
<sub>Slice it open, tour inside</sub>
</td>
<td width="25%" valign="top">
<a href="https://github.com/BubbleBrainBB/BB-Video/releases/download/samples/blueprint.mp4"><img src="examples/blueprint/poster.jpg" width="100%" alt="blueprint"></a><br>
<b><code>blueprint</code></b><br>
<sub>Blueprints with moving gears</sub>
</td>
<td width="25%" valign="top">
<a href="https://github.com/BubbleBrainBB/BB-Video/releases/download/samples/map.mp4"><img src="examples/map/poster.jpg" width="100%" alt="map"></a><br>
<b><code>map</code></b><br>
<sub>Print-style maps from real data</sub>
</td>
<td width="25%"></td>
</tr>
</table>

<details>
<summary>Full descriptions, samples and sources for these 7 styles</summary>

- **`toy3d`**: toy 3D: the product's real UI as physical slabs on a desk, a matte vinyl toy hopping across it (three.js)<br>Sample: Linear website promo · [GIF](examples/toy3d/preview.gif) · [full video](https://github.com/BubbleBrainBB/BB-Video/releases/download/samples/toy3d.mp4)<br><sub>Footage from its public website</sub>
- **`isometric`**: an isometric miniature world: tiles on plinths, low-poly buildings, belts, vans and little people that move on their own; one thing followed through a whole system, its route painted on the ground, a clock on each stage, the part being talked about lifts while the rest fades (three.js)<br>Sample: How a parcel gets to you: one parcel followed from the warehouse to your door · [GIF](examples/isometric/preview.gif) · [full video](https://github.com/BubbleBrainBB/BB-Video/releases/download/samples/isometric.mp4)<br><sub>Figures: China's State Post Bureau, 2025 · the little world and its courier brand are drawn in code</sub>
- **`parable`**: a wordless 3D stick-figure parable: a black void with a glossy floor that mirrors everything, glowing white stick figures with round heads, one fixed wide camera; two figures do the same thing in opposite ways — bricks laid one by one, piles, steps — and the contrast is the whole story; one red object carries the meaning; small monospace labels and counters, a single title at the end; vertical first, 15–45 s, music only by default<br>Sample: Compound interest: one figure builds 30 bricks on day one and sleeps for a year; the other adds 1% a day — slow for months, then it passes him (1.01³⁶⁵ ≈ 37.8) · [GIF](examples/parable/preview.gif) · [full video](https://github.com/BubbleBrainBB/BB-Video/releases/download/samples/parable.mp4)<br><sub>Wordless · the numbers are computed, 1% a day is an illustration</sub>
- **`cutaway`**: a cutaway tour: one complete 3D model of a thing with insides, drawn like a textbook illustration in a single take — flat toon colour in two or three steps with one highlight, outlines in a darker tone of each fill, white paper outside and a cream interior. The closed thing appears with a scale bar tied to the camera, a hole grows in its shell into a cutaway, and the camera flies from part to part: the rest fades back, the part does one small action that shows its job, and a three-row card says its name, what it does and, small and grey, how the drawing differs from the real thing (thicker, larger, few

*(truncated for brevity)*

---


## Diagrams
*Source: `sirioberati` | signal=27.0*

- `D43Bars.html` · **Bar chart** · Bars: 110 px wide, 4 px ink border (no bottom), r10 top, blue; the one the voice is about is mint + 8 px accent ring. · say it when: comparing amounts, 'this one is way bigger'
- `D44Line.html` · **Line chart** · Line: 10 px blue, round joins, draws on with stroke-dashoffset over ~3 s (power2.inOut) while the voice tells the story left to right; a accent 30 px dot rides the head of the line (offset-path). · say it when: 'it went up', 'over time', growth
- `D45Numbers.html` · **Share and big numbers** · Donut: 64 px ring, track #EFF6FF, value blue, 4 px ink outlines; it fills clockwise from 12 o'clock (1.6 s power3.out) while the centre number counts up with it. · say it when: 'X percent', one big number, a share
- `D46Pyramid.html` · **Pyramid** · For anything that builds up (foundations → result, needs → goals). · say it when: 'it all builds on', foundations
- `D47Cycle.html` · **Cycle / loop** · For any repeating process (iterate, feedback loop, flywheel). · say it when: 'loop', 'repeat', 'over and over', feedback
- `D48Funnel.html` · **Funnel** · For anything that narrows: attempts → results, visitors → buyers. · say it when: 'out of all of these, only', narrowing down
- `D49Timeline.html` · **Timeline** · For history and sequence. · say it when: 'first… then… in 2024', history
- `D50Venn.html` · **Venn** · For overlap: two (or three) circles slide in from the sides (x ∓160 → 0, .6 s power3.out), 8 px strokes, 14–18 % fills of their colour. · say it when: 'where these overlap', 'both'
- `D51Matrix.html` · **2×2 matrix** · For trade-offs. · say it when: 'trade-off', 'fast but expensive'
- `D52Tree.html` · **Tree** · For breakdowns (what something is made of, a decision tree). · say it when: 'it's made of', 'breaks down into'
- `D53Steps.html` · **Numbered steps** · For how-to sequences. · say it when: 'step one, step two', how-to
- `D54Terminal.html` · **Terminal** · For commands and code. · say it when: 'run this command', 'type this'
- `D56Chapter.html` · **Chapter divider + lower third** · Chapter divider (a 2–3 s beat between big parts): chapter number in Mono 220 blue rising in, the chapter name at 104 px with the marker sweep, "chapter n of m · timestamp" in Mono, progress pips (done = blue). · say it when: 'part two', 'now let's move on to'
- `D57Quote.html` · **Kinetic quote** · For the one line people should remember. · say it when: the one line people should remember
- `Y165Devices.html` · **Device connections** · For "what is connected to what". · say it when: 'connected to', 'talks to'

---


## Self-review checklist
*Source: `BubbleBrainBB` | signal=26.8*

First run `render.mjs --check` (once for landscape, once for portrait): **no errors, and every warning dealt with**; then do the manual checks below.
Look at images: `--strip 0.5,end,24` for an overview of the whole film; around each transition, `--strip start,end,8` to see it play out.

**Facts**
- [ ] Every piece of text is in brief.md (no warnings from `--check`'s fact check)
- [ ] Live data is dated; no explaining metrics the site itself doesn't explain
- [ ] The "result" of a UI demo really matches (prompt, model, options, price / credits all line up)

**Information**
- [ ] No warnings from `--check`'s "information" check: scene by scene (with narration, line by line) it looks for something on screen that carries information — a flow, comparison, chart, annotated screenshot, diagram, boxes / arrows / circles, real UI, drawings on the board; scenes with only big type, one sentence, one number or a list count as "words only"; 4 or more separately registered pieces of text visible at the same moment (a hand-built UI, a table, labels on a figure) count as an information layout. The opening hook, the drop and the end card are skipped. An occasional words-only scene is only listed in the summary line (`信息量：6 场里 5 场有讲信息的画面（只有字：第 4 场）` / `Information: 5 of 6 scenes have an information visual (words only: scene 4)`); from 30% words-only scenes each one gets a warning, and from 60% one more for the whole film; promos also count concrete points (information visuals, one per cue, + text with numbers) and warn below 4 in 30 s. Register information components you draw yourself with `F.info(kind, appear, disappear)`, or they count as "words only"
- [ ] Every item of the information checklist at the top of the storyboard (3–5 concrete points) is told on screen, with evidence (quoted text, numbers, annotated real UI)
- [ ] For every scene you can say "what the viewer learns here"; slogan / big-type scenes with no new information become annotated screenshots / flows / comparisons / charts
- [ ] Where there is a real UI, use the real UI (with the key part annotated), not just the logo
- [ ] **Actions the text mentions are acted out on screen**: if it says "drag to reorder", really drag once (`PROMO.reorder`); "switch in one click", click and switch; "filled in automatically", watch it fill — a line of text over a still picture won't convince anyone

**Picture**
- [ ] No two pieces of text overlap (when titles hand over, the previous one is fully out before the next comes in)
- [ ] Only one title on screen at a time (even if they don't overlap)
- [ ] Elements don't show before they should (e.g. a number showing early as 000), nor linger after they should be gone
- [ ] No blank frames around transitions, no two pictures smeared together
- [ ] Screenshots have no blank areas, no wrong element captured, nothing hidden by a fixed nav bar
- [ ] The cursor clicks on real buttons / options (and scales with the picture when the camera pushes in)
- [ ] No colour blocks around logos (use `mix-blend-mode: darken` for screenshots on light grounds)
- [ ] When the camera pushes in, cards, tables and small text aren't cut in half by the frame edge (`--check`'s "cut edge" warning; most common in portrait)
- [ ] The portrait version isn't a shrunken landscape: phone frame, vertical layout, text big enough

**Problems reviews often catch** (summary of 6 review rounds on the aestara film; avoid them while making)
- [ ] Something moves on screen from frame 0, with sound audible on a phone (above 150 Hz); a clear subject (a face / the product) within 1–2 s, not just text on black
- [ ] No camera position held longer than about 3 s: each step of an operation (click, switch, typing) gets a new framing (pushed in on where the action is)
- [ ] No loading states: empty cells, empty columns, grey placeholders, "no content yet" pages may only flash by
- [ ] The climax (the product's core result) is full-screen, held 1.5 s or more, and **the frame where the picture completes lands on the accent** (0.3 s off and viewers feel the hit "missed"); portrait gets its own full-screen vertical crop, not a landscape image letterboxed
- [ ] The loudest hit of the film goes with the biggest picture move (cut to the logo, the result appearing), not with a thin line
- [ ] When two layers cross-dissolve, position and size must line up exactly or you get ghosting — if they can't, hard-cut on the beat
- [ ] In portrait openings / push-ins the subject (a face) is never cropped

*(truncated for brevity)*

---


## 8. Checks before handover
*Source: `sepi2p` | signal=26.6*

1. The length equals the video to ±1 sample. There are no clicks at crossfades.
2. Voice minus music (short-term, speech frames, after the mixer): median ≥ 18 dB, p5 ≥ 14 dB. Per band at 1–4 kHz: voice band level minus music band level ≥ 12 dB.
3. The aside is below −60 dBFS. Dry lines are below −40 dBFS.
4. The music's LRA, measured on the unducked score without the dropouts and the aside, is ≤ 6 LU. The final loudness comes from `assemble.py`: −14 LUFS, true peak ≤ −1 dBTP after encoding.
5. **Event lint:**
   - No sustain inside the no-sustain zone over a spoken beat.
   - ≤ 2 onsets/s summed above 120 Hz during speech.
   - Shaker on quarters only.
   - Locked SFX hit within ±10 ms.
   - No onset within ±80 ms of an avoid-class SFX.
   - Every pitched SFX is diatonic in its section, or the music is bass-only for 1 s around it.
6. Every instrument is CC0 in `S.info`. The credits are written.
7. Chroma correlation with the section key is > 0.6 per chapter. No 8-bar block repeats more than twice. A thin bed rotates its instrument within 45 s.
8. Listen to the hook, the middle and the recap on laptop speakers and in mono.

---


## Footage tile (C08: "Footage keeps its true aspect ratio")
*Source: `sirioberati` | signal=26.3*

- `.film`: border 4 ink, r8, overflow hidden, background `#1F2937`, shadow `--sh-film`; video/img `object-fit: contain`.
- **Footage is never cropped.** Every footage card shows the source's whole frame at its native aspect. Size the tile to the clip: box = clip width/height + the 4 px border.
- Don't crop footage to fill a box, stretch it, or cut off heads, hands or panel labels. No `object-fit: cover` on footage.
- Composite files (split screens, comparison renders): cut each panel out whole, panel = footage. The only crop allowed is a labelled close-up inset shown next to the full shot.
- **Caption above**: Inter 28, no box, 44 px above (`.label`). **Boxed caption** for named artefacts (mask, draft 1): `.label.box`, white, 3 px ink, height 38.
- **Tag inside** (`.film .tag`): Mono 36/1.08 (caps 28, .06em, 2 px ink border with `.caps`), top-left 14 px in, white, r3, on its word. Token tiles (`.film.token`) use a 17 px tag.
- **Focus ring**: 5 px `#DBEAFE`, inset 10 px, on a word.
- **Push-in**: video scale 1 → 1.045 over its life.
- Variants: `.film.burnfull` (no border, black, full frame), `.film.burntile` (r14, `--sh-hard-l`, tag 34).
- `.image`: border 4 `#1F2937`, white, `object-fit: contain`.
- Every board with film footage carries its credit line, for example "Footage: <title> © <owner> · used for commentary and education".

---


## Prices and receipts (P62–P68, Y176)
*Source: `sirioberati` | signal=26.1*

- **Receipt (P62)**: paper white, soft drop shadow (`0 18px 28px rgba(0,0,0,.14)` on the AR boards), torn zigzag bottom (14 px teeth), "RECEIPT" header in spaced grey Mono over a dashed rule. Lines are Mono 26 with dotted leaders to a right-aligned amount coloured by meaning; the total is bold 34 over a dashed rule. Lines print one by one (steps, ≥ 70 chars/s) on their words. Unknown amounts are **$_.__** until the real figure is known; never guess one.
- **Price card (P63)**: white, 1.5 px light border (blue for the official list), r14, soft shadow; Mono label on top, Inter 92 number, small cents.
- **Die-cut sticker (P63)**: coloured rounded pill, rotated ±2–6°, 5 px white keyline + soft shadow like a die-cut label; condensed heavy numerals, cents small and raised. Slaps on (scale 1.5 → 1, rotate −10° → its angle, .35 s) on the word. Legend on the board: accent = cut · orange = adds · teal = under the list. [NEEDS] the condensed numeral font is not named.
- A crossed-out price gets a hand-drawn red strike that draws on before the new sticker lands.
- **Price bars + truth line (P64)**: bars sit on a 5 px ink baseline. The official price is a dashed blue line right across the chart. A seller's markup stacks on top in that seller's pastel + ink; a cut sits under the line in teal. A price nobody has published is a hatched dashed box with a "$_.__" sticker. Seller chips: pastel pill, white keyline, mascot badge, "**A** role". Companies are A / B / C unless it's their own public price.
- **Price grid + circled (P65)**: a grid of price cards (≤ 12), each slightly rotated, popping in .12 s apart. On the word, a hand-drawn red ellipse (1.2 turns, overshoots like a pen loop) circles the suspicious one and a Instrument Serif note asks the question, with a rough arrow back.
- **Recurring anchor ladder (P66)**: see `layout.md`.
- **Physical metaphors (P67)**: a gate is a brick wall, leverage is a balance that tips (back.out), banned is a big red ✕ stamp, unknown is a hatched box, a fact is a printed label (1.5 px light border, r10, Mono 24 bold, ±2°), a mechanism with no name is a stamp, a voice is a speech bubble. Humour stays flat: a crossed-out word with a label stuck over it, no zooms, no sound effects.
- **Characters + bubbles (P68)**: stick figures with a 26 px head, 6 px ink strokes, one accent prop, a Instrument Serif name in the accent colour and a Mono one-line role. Same drawing every time a character returns (seeded wobble). Speech bubble: white, 1.5 px light border, r22, tail to the speaker. Chat bubble: grey avatar, square top-left corner, never a name. Characters are fictional; questions are real ones. Cast seen: Kevin "runs an agency", Kyle "building a small product", Sam "bought the yearly plan".
- **Cost bars on one scale (Y176)**: see `charts.md`.

---


## Card streams on conveyors with U-shaped speed
*Source: `VisualxIntelligence` | signal=25.4*

`dv-conveyor-streams` · signature · energy high · launch, feature · primitive: Conveyor

Streams of image cards travel on diagonals (one up-right, one down-left) or in rows with fade masks at the edges, fast on entry, slow in the middle, fast on exit; a photo strip accelerates to a whip and slows while the tiles grow so the hero ends large; two rivers of cards accelerate six-fold into a full blur and cut. **When:** Showing volume (thousands of images, many creators, a feed of examples). **Avoid:** Constant-speed marquees.

- **Anatomy:** Rounded cards about 140 px; diagonal angle about 44 deg; edge fade masks; speed U-curve; growth toward the hero.
- **Timing:** In 56 f, cruise, out 28 f; a rush into blur 60 f (64 % of the change in the last 20 %).
- **Sound:** Enters on a swap; exits with the word; a cut +120 ms after the beat.
- **Build:** `<Conveyor start n pitch angle x y render={(i) => card}>` (fx/Conveyor): a looped stream whose speed enters at 65 px/f, settles to 18 (56 f), and with `outAt` grows 6x into the cut (28 f, 64 % of the change in the last fifth); two conveyors at opposite angles with a `phase` offset make the rivers; edges fade by mask; declares() marks the fast frames as camera blur.
- **Materials and numbers:** Rivers get depth per card, not one flat speed blur: neighbours at the same 8-9 px/f are blurred by different seeded amounts (0 or 6-10 px), lean 3-8 deg in perspective and scale down slightly with depth; card radius about 24 px, shadow 0 10px 20px at 10 %. A collage conveyor can magnify while it pans (1 -> 3.2x over 150 f, ease-in) while its content turns from one mood to its opposite, slowing almost to rest for 60 f at the peak so the faces can be read.

---


## Brief 05: 2D explainer, "How a cache works"
*Source: `qualixar` | signal=24.6*

Make a 20-second 2D explainer in the style of a YouTube or course video. Flat shapes, no 3D, no photos.

- Delivery: final.mp4, 1920x1080, 30 fps, exactly 20.0 s, H.264 + AAC.
- Look: background #F4F1EA, ink #1B1A17, one accent #2F6BFF for the thing that matters, a soft grey #B9B4A8 for secondary elements. Font: Inter, bold for headlines, regular for labels.
- 0.0 to 3.0 s (hook): the question "Why is the second visit faster?" types on, word by word, 110 px, centred.
- 3.0 to 8.0 s (setup): a diagram builds left to right: a "Browser" box, a long arrow drawn on to a "Server" box far right. A small clock label "800 ms" appears above the arrow.
- 8.0 to 14.0 s (idea): a "Cache" box appears between them in the accent colour. The arrow is redrawn so it stops at the cache. The clock label counts down from 800 to 12 and ends on "12 ms".
- 14.0 to 18.0 s (example): three labels appear one by one under the diagram, each 44 px: "First visit: fetch and store", "Second visit: read the copy", "Stale? Fetch again".
- 18.0 to 20.0 s (takeaway): everything except the cache box fades to the soft grey and the line "Keep a copy close." lands below it, 96 px, held still to the end.
- Sound: a quiet bed with soft clicks at 3.0, 8.0 and 14.0 s.
- Done when: every word above is spelled exactly; the final number reads "12 ms"; at 13.9 s and at 19.5 s no text overlaps any box or arrow other than a box's own label inside it; headlines are set at a font-size of at least 90 px and labels at least 40 px (font-size, as set in the CSS, not the measured glyph height); every line of text stays inside 96 px side and 54 px top and bottom margins.

---


## Evaluate and hand off
*Source: `runesleo` | signal=24.3*

Requirements: Python 3.10+, Node 20+ for distribution packs, and both `ffmpeg`
and `ffprobe` on PATH for evaluation. No Python packages, API keys, or accounts.

From the repository root:

```bash
python3 scripts/video_release_gate.py evaluate \
  --project-dir examples/my-first \
  --video examples/my-first/out/final.mp4 \
  --cover examples/my-first/cover-bilibili.png \
  --platform bilibili \
  --fact-qa examples/my-first/FACT-CHECK.md \
  --audio-qa examples/my-first/AUDIO-QA.md \
  --render-qa examples/my-first/RENDER-QA.md \
  --review-receipt examples/my-first/FINAL-REVIEW-bilibili.json \
  --output examples/my-first/VIDEO-RELEASE-GATE-bilibili.json

node scripts/build-distribute-pack.mjs examples/my-first \
  --platform bilibili \
  --video examples/my-first/out/final.mp4 \
  --cover examples/my-first/cover-bilibili.png \
  --release-receipt examples/my-first/VIDEO-RELEASE-GATE-bilibili.json \
  --intro-offset 3
```

`evaluate` measures integrated loudness (-14 ±1.5 LUFS), LRA (≤8 LU), true peak
(≤-1.5 dBTP), representative-window mean-level spread (≤8 dB), and near-silence
ratio (≤45%). It requires exactly one video stream and one stereo 48 kHz audio
stream, with audio covering the video timeline (at most 0.25 seconds of codec
timing skew). Missing tails and ambiguous multiple tracks fail closed. Sample
windows pad absent audio as silence and use the actual duration for short clips.
Missing/failed/non-finite measurements fail closed. All inputs are hashed again after evaluation to catch
changes made during inspection. `issue` remains an alias of `evaluate`.

Cover sizes are **this kit's release presets**, not a claim about every upload
size accepted by a platform: Bilibili/YouTube 1920×1080;
Xiaohongshu/WeChat Channels/Douyin 2160×2880. X has an optional cover; once
supplied, its hash remains mandatory at verification.

`build-distribute-pack` verifies **before writing** and emits one explicitly
selected platform (Bilibili, Xiaohongshu, or Douyin). Repeat with that platform's
own review, cover, and release receipt for each additional destination. The old
command without release arguments now fails closed. The four existing text files
retain their format; `05-release-handoff.json` identifies the verified assets and
receipt. YouTube/X/WeChat integrations use the same standalone `verify` command.

---


## Social proof (C15, S148–S152, Y177)
*Source: `sirioberati` | signal=24.1*

- **Comment card** (`.cmt`, C15): r26, 10 px soft shadow, padding 40 44, Inter 36/1.38, avatar 96 px blue circle with initials (Inter 38). Name Inter 40, meta `#9CA3AF` 28. The sentence the voice quotes gets a marker fill (`rgba(255,225,77,.55)`) on its word; quoted words in blue.
- **Feed** (`.feedview`): scrolls once, power1.inOut, under a fade-out mask (`linear-gradient(#111827 88%, transparent)`), images r22 with soft shadow, gap 22. Feed tag `.feedtag`: blue, white Inter 30, r12, `0 10px 30px rgba(17,24,39,.10)`.
- Tools get their real logo at 1.05 em before the name (`.logo`).
- **Comment card from the comments (S148)**: a real comment rebuilt big (Inter 44), avatar as a grey circle, handle shown only with permission (otherwise "a viewer"). Pops in, then the board answers it.
- **Comment card motion (C250)**: avatar is initials, never a real face. Marked EXAMPLE unless it is a real comment.
- **Post card (S149)**: for quoting a public post (X, Threads, YouTube, LinkedIn). Rebuilt in the board style, not the platform's: name, handle, date, the text verbatim, its media at true aspect. Always link it in the description.
- **Community showcase (S150)**: their result whole, credit in Inter 40 under it, where it was made; a violet community sticker. Only with their OK.
- **Phone frame (S151)**: for 9:16 footage inside a 16:9 video. Black phone body, r56, blue soft shadow, the clip whole inside. Never crop vertical footage to fit a landscape tile.
- **Mind map (S152)**: centre topic as an ink card; branches curve out to tinted cards, one per subtopic, popping in clockwise; light the branch being discussed. ≤ 6 branches.
- **Cited stat (Y177)**: a big figure counts up, one plain line of what it means, and the source cited under it (name + link the study in the description).

---

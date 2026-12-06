# editing-ffmpeg — Captions And Subtitles

Moved: canonical content is in C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/captions/modules/overlay-and-readability.md (caption rules; pihu26112005 edit-mode workflows were already merged into C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/captions/modules/styles.md).

Non-project fragments kept below (launch-film kit, HyperFrames catalog components, voice-over casting).

## Design review checklist (every shape, before anything ships)
*Source: `alexgreensh` | signal=39.3*

The gate proves a film is deterministic; it cannot see whether it is well designed. Review the
contact sheet of EVERY shape against this list, and fix, never waive:

- **No clipped type.** Every word a viewer reads is whole on every frame: the typed prompt, the
  bubbles, the labels, the words, the install lines. `framecheck.mjs` (run by `ship`) fails any
  line of text the frame's edge cuts through.
- **Time to read.** Each text up at least `max(0.7 s, 0.3 s per word)`, and never over a busy picture
  without a plate (`craft-bar.md`). `framecheck.mjs` fails a declared cue held too briefly.
- **Phone safe zones on 9:16.** No text in the top 14 %, the bottom 25 % or the right 14 % of the
  frame, where the platforms put their own interface (`formats.md`). `ship` fails the shape for it;
  `--zones warn` only flags it. The template's 9:16 layout already keeps every line inside.
- **Every claim sourced.** The words, the tagline and any extra `claims` in the spec are listed in
  `facts.json` with their source sentence and URL or file (`workflows/facts.md`); `ship` checks it.
- **No edge-cropped content.** A card, a product window, a film's card sits whole in the frame
  with a margin, unless it is a deliberate full-bleed (the whole frame is that one thing). What
  the camera is about to cut fades before it does. `framecheck.mjs` checks the cards and windows.
- **Balanced composition per shape.** The subject owns the frame (a product UI about 70-80 % of a
  16x9 frame's width), a split beat is a real two-column grid with the words sized as the design,
  the end card is one centred group with presence; no big dead areas, nothing huddled in a corner.
- **Coherent example content.** Every ask shows THIS product: its UI, its plates, its words. No
  stock plate or another product's screen inside a film about something else.
- **Judge design, not only collisions**: hierarchy, spacing, whether each frame would pass as a
  poster.

```ts
import { C } from "./launchKit";
import { makeLaunchFilm } from "./launchTemplate";
import { dashboardSketch, onboardingSketch } from "./myProductPlates"; // drawn for YOUR subject
import { myProductScore } from "./myProductScore";                      // composed for YOUR brief
import { myInbox } from "./myProductUI";                                // YOUR product's UI, as data (productUI.ts)

export const myLaunch = makeLaunchFilm({
  title: "Your Product", subtitle: "the one line it lives by",
  asks: [
    { prompt: "sketch my dashboard, as a print", plate: dashboardSketch, label: "print · drawn in code" },
    { kind: "ui", ui: myInbox, prompt: "match every receipt" },            // the product's own UI, before -> after
  ],
  words: [[{ text: "IDEA IN.", style: "ink", color: C.ink }, { text: "ART OUT.", style: "ink", color: C.accent }]],
  tagline: "One sentence that says what it is",
  install: ["npm install your-product", "your-product init"],
  bpm: 96, // the tempo of the score you composed; the brief sets it, there is no default
  askBeats: 6, typeBeats: 4, endBeats: 8, claimBar: 4,
  score: myProductScore, // or null for a silent film
});
```

What you get, from data:

- **Chat asks** (`kind` omitted): the hook: the first prompt is the hero, already being typed at
  frame 0 in a big composer across most of the frame (at least 64 px type on 1x1/4x5/9x16, 56 px on
  16x9, wrapping to 2-3 lines, never clipped; a prompt too long for that is an error), which shrinks
  and docks at the bottom of the chat as Generate is pressed (over a second, or longer when the
  distance would take its fastest point past what the brand's motion temperament allows: a calm
  brand's hook on a phone frame docks over nearly two). Later prompts are typed with the whole
  composer in frame, the camera easing out for the press, an ink drop arcing from Generate
  into the thread and blooming open into a card where the plate draws itself live (the card opens
  on a spring), the thread keeping earlier answers and scrolling, a gentle lean onto each new card that keeps it whole with a margin (what the camera is about
  to cut fades first). The drawn dock keeps the hook's line breaks until it lands (no word jumps a
  line on the move) and re-wraps once, at rest. In the clean look the hook's composer glides down
  whole and IS the dock: it never shrinks, on the move or after it lands, and rests a moment before
  Ask is pressed (on 9x16 it is laid out a little narrower, to dock clear of the phone's right-hand
  zone). The

*(truncated for brevity)*

---


## 17. Voice-over: cast, processed, placed on the on-screen words · `voice-over`
*Source: `VisualxIntelligence` | signal=33.6*

Family: mix. See `music.md` and `content-pacing.md` `vo-explainer`.

**Job.** The voice carries the argument; the picture shows its words; the music steps aside without pumping.

**Numbers.** A voice-over, female or male (F0 about 190-250 Hz female, 110-150 Hz male); a pace of 2.4-2.6 words
per second (4.6-5 syllables per second); the voice -16 to -18 LUFS short-term alone, 6-8 dB over the bed; peaks -3 to -7 dBFS; the bed ducked 3-4
dB with a 30 ms attack and a 200-250 ms release (8 dB or 14 dB for a deeper duck, none when the bed is kept low and constant); processing: high-pass
90 Hz, +3 dB at 4 kHz, 4:1 compression, de-ess, a plate at 0-5 % wet; mono centre; a phone voice band-passed 300-3400 Hz.

**Presets.**
- *Warm narrator.* A warm mid-register voice, clear neutral diction, confident and friendly, a medium pace (about 2.4 words per second).
- *Bright narrator.* A bright mid-high register (F0 about 247 Hz), close-miked and dry.
- *Processing chain.* High-pass 90 Hz, presence +3 dB at 4 kHz, 4:1 compression, de-ess, a short plate (5 % wet); the voice about 6-8 dB over
  the bed.
- *Constant bed.* A close, dry voice at about 2.6 words per second over a constant low bed with no ducking.

**Rich.** A real cast read (or a good synthetic voice) of the actual copy, close and dry; words placed on their on-screen frames; the bed ducked
3-4 dB smoothly; effects never covering a word.

**Cheap.** A guessed script with a placeholder voice; pumping ducks; reverb on the voice; effects louder than words.

**Placement.** Each word's spoken onset at its on-screen frame +1 to +4 f (or +/-2 f); phrases from the timeline drive the duck.

**Level.** Voice -16 LUFS short-term, bed -22 LUFS short-term; master the sum to the film's target.

```ts
// VO processing (CPU ffmpeg), the chain; the caller gets the phone band
export const VO_CHAIN = 'highpass=f=90,equalizer=f=4000:t=q:w=1:g=3,acompressor=threshold=-20dB:ratio=4:attack=5:release=80,deesser=i=0.4,aecho=0.8:0.9:20:0.05';
export const PHONE_CHAIN = 'highpass=f=300,lowpass=f=3400,volume=-3dB';
export const voCmd = (inp: string, out: string, phone = false) => `ffmpeg -y -i ${inp} -af "${phone ? PHONE_CHAIN : VO_CHAIN}" -ar 48000 -ac 1 ${out}`;
// phrases come from the same timeline as the on-screen words (frame each phrase starts / ends)
import { duck } from './Soundtrack';
export const PHRASES: [number, number][] = [[13, 79], [85, 175], [182, 224], [234, 294], [299, 441]];   // 24 fps
export const musicGainVO = (f: number) => duck(f, PHRASES, 24, -3.5);
// place the VO so each word lands 1-4 f after its on-screen frame: <Sequence from={wordF + 2}><Audio src={staticFile('vo/l01.wav')} /></Sequence>
```

---


## `starter.html`: the starter film (copy it to film.html)
*Source: `Neelshah1810` | signal=33.3*

<!-- file: starter.html -->
````html
<!doctype html>
<!--
  Social ad starter (Bold style, 1080×1920): a word-slam hook in frame 1, a phone mockup clearing tasks on eighth notes, karaoke captions, colour-flip benefit slams, a CTA and a loopable end
  Watch     open in Chrome or Edge, click play. Space play/pause · ←/→ seek · M mute · F fullscreen · H hide controls
  Record    film.html?record → await window.videoReady → window.seek(t) per frame (silent, UI hidden)
  Score     window.renderWav({ rate, mono }) → WAV Blob of the whole score (run it in its own ?record page load)
  Params    ?t=12 opens at 12 s · ?autoplay · ?mute · ?loop
  Rules     every visual is a pure function of time t (render(t)); no CSS transitions/animations inside #stage
  Creative  --creativity:medium --typography:medium --animation:medium --motion:medium  (section 0: record the levels you resolve here)
-->
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Acme — 12s Reel</title>
<style>
/* ===================== style tokens: swap for a preset (section 5) or the brand ===================== */
:root{--bg:#0a0a0a;--fg:#ffffff;--muted:#a1a1aa;--line:#27272a;--panel:#18181b;--dark:#0a0a0a;--dark-ink:#ffffff;--accent:#ff3b30;--accent-ink:#ffffff;--accent-soft:#3f1210;--warn:#ffcc00;--ok:#22c55e;
  --display:'Archivo','Arial Black','Segoe UI Black',sans-serif;--ui:'Inter','Segoe UI',system-ui,sans-serif;--mono:ui-monospace,Menlo,Consolas,monospace;
  --w-display:800;--w-strong:800;--fs-display:170px;--track:-0.03em;--track-caps:0.04em;--margin:90px;--radius:14px;--btn-radius:999px}
*{box-sizing:border-box;margin:0;padding:0}
html,body{height:100%;background:#000;overflow:hidden}
body{font-family:var(--ui);color:var(--fg);-webkit-font-smoothing:antialiased;text-rendering:geometricPrecision}
#stage{position:absolute;left:0;top:0;transform-origin:0 0;overflow:hidden;background:var(--bg);visibility:hidden}
.ready #stage{visibility:visible}
.scene{position:absolute;inset:0;overflow:hidden}
.light{background:var(--bg);color:var(--fg)} .dark{background:var(--dark);color:var(--dark-ink)} .brand{background:var(--accent);color:var(--accent-ink)}
/* masked words and letters: generous padding so descenders survive at rest */
.wm{display:inline-block;overflow:hidden;vertical-align:top;padding:.08em .06em .24em;margin:-.08em -.06em -.24em;text-indent:0}   /* text-indent:0 so a hung quote (text-indent on the block) never shifts words inside their masks */
.w,.ch{display:inline-block}
.h1{position:absolute;left:var(--margin);font-family:var(--display);font-weight:var(--w-display);font-size:var(--fs-display);line-height:1.08;letter-spacing:var(--track);white-space:nowrap;transform-origin:0 50%}
.h1.c{left:0;right:0;text-align:center;transform-origin:50% 50%}
.ln{display:block;white-space:nowrap}
.eb{font-family:var(--display);font-weight:var(--w-strong);font-size:22px;letter-spacing:var(--track-caps);text-transform:uppercase;display:inline-flex;align-items:center;white-space:nowrap}
.sep{display:inline-block;width:2px;height:20px;background:currentColor;opacity:.25;margin:0 16px}
.num{font-variant-numeric:tabular-nums}
.sub{font-family:var(--display);font-weight:var(--w-display);font-size:40px;line-height:1.3;letter-spacing:var(--track)}
.xa{opacity:0}
.caret{display:inline-block;width:2px;height:1.05em;background:var(--accent);margin-left:1px;vertical-align:-.15em}
/* end-card lockup: REPLACE the placeholder mark with the official logo */
.lock{position:absolute;left:0;right:0;display:flex;align-items:center;justify-content:center;gap:40px}
.mk{display:block;width:140px;height:140px;overflow:hidden;flex:none}
.mk svg{display:block;width:100%;height:100%}
.wd{display:inline-block;overflow:hidden;padding:.06em .05em .16em;font-family:var(--display);font-weight:var(--w-strong);font-size:132px;line-height:1;letter-spacing:var(--track)}
.wd > span{display:inline-block}
.cta{display:inline-flex;align-items:center;gap:14px;height:84px;padding:0 38px;border-radius:var(--btn-radius);background:var(--accent);color:var(--accent-ink);font-family:var(--display);font-weight:var(--w-strong);font-size:32px}
/* ---------- player UI (outside the stage) ---------- */
#ui{position:fixed;inset:0;pointer-events:none;font:15px system-ui,sans-serif;color:#fff;z-index:10}
.rec #ui{display:none}
#start{position:absolute;inset:0;display:flex;flex-direction:column;gap:16px;align-items:center;justify-content:center;text-ali

*(truncated for brevity)*

---


## screen-flow-carousel
*Source: `heygen-com` | signal=33.3*

import { CatalogDetail, CatalogSlot } from "/snippets/catalog-detail.jsx";
import { InstallCommand } from "/snippets/install-command.jsx";

<div className="hf-ve-static-head not-prose">
  <h1>Screen Flow Carousel</h1>
  <p>Two to five app screens ride a horizontal rail: one primary at center, neighbors receded, advancing on cues with a velocity-matched throw and a smooth long-tail catch while a mono caption swaps with each advance. Screens are slots with token skeleton defaults.</p>
</div>

<CatalogDetail
  previewSrc="/public/catalog/components/screen-flow-carousel.json"
  compositionId="screen-flow-carousel"
  compositionSrc="compositions/components/screen-flow-carousel.html"
  title="Screen Flow Carousel"
  variables={[{"id":"screens","type":"number","role":"content","label":"Screens","description":"How many screens ride the rail.","default":3,"min":2,"max":5,"step":1},{"id":"captions","type":"string","role":"content","label":"Captions","description":"Comma-separated caption per screen. Blank entries use the authored defaults.","default":""},{"id":"cues","type":"string","role":"timing","label":"Cues","description":"Comma-separated advance times in seconds from mount start. Blank entries use the authored even rhythm.","default":""},{"id":"accent","type":"enum","role":"style","label":"Accent","description":"Token the active ring, caption dot, and skeleton accents ride.","default":"green","options":[{"value":"green","label":"Green"},{"value":"blue","label":"Blue"},{"value":"violet","label":"Violet"}]},{"id":"exit","type":"enum","role":"timing","label":"Exit","description":"Optional departure. Default none: the final screen holds until the cut.","default":"none","options":[{"value":"none","label":"None"},{"value":"fade","label":"Fade"},{"value":"up","label":"Up"}]}]}
  meta={{"category":"Product Demo","badge":"Stable","codeLines":576}}
  attribution={{"path":"registry/components/screen-flow-carousel","tags":["product-demo","feature-tour","carousel","rail","slot","screens"]}}
  hasCode
  rawUrl="https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry/components/screen-flow-carousel/screen-flow-carousel.html"
>

<CatalogSlot slot="code">

```html screen-flow-carousel.html
<!doctype html>
<!--
  screen-flow-carousel -- HyperFrames video primitive (product demo / feature tour)

  Two to five app screens ride a horizontal rail. One screen is primary at
  center while its neighbors recede (smaller and dimmer). On each cue the
  whole rail advances one screen with a velocity-matched throw: a fast
  lateral translate that loses speed quickly, then a smooth long-tail catch
  onto the next center. This is the velocity-throw-snap motion law with the
  snap softened to the smooth register: no overshoot, no back ease, both
  sides of the rail always moving the same direction. A mono caption under
  the rail swaps with each advance.

  Screens are SLOTS. Callers supply content by placing inert templates
  anywhere in the HOST page (templates never render, and the runtime wipes
  the host clip's own children on mount, so slots live at document level):

    <template data-slot="screen-flow-carousel-screen-1"> ... </template>
    <template data-slot="screen-flow-carousel-screen-2"> ... </template>
    ... up to screen-5.

  Slot content may be an <img>, a muted <video>, or arbitrary HTML; direct
  img/video children are stretched to cover the screen. Any screen without a
  slot renders a token-styled skeleton; the four skeleton variants (list,
  cards, chart, detail) cycle by index so adjacent defaults never repeat.

  Variables (declared in data-composition-variables below):
    - screens (number 2 to 5, default 3): how many screens ride the rail.
    - captions (string, default ""): comma-separated caption per screen.
      Blank entries fall back to the authored defaults.
    - cues (string, default ""): comma-separated advance times in seconds
      relative to mount start (screens - 1 advances). Blank or invalid
      entries use the authored even rhythm. Values are clamped inside the
      hold and kept far enough apart that throws never overlap.
    - accent (green | blue | violet, default green): green rides --brand,
      blue rides --accent, violet rides --accent-2.
    - exit (none | fade | up, default none): frame roots own transitions;
      the default holds the final screen to the last pixel.

  Envelope, fixed IN and OUT with elastic HOLD only (never timeScale):
    IN_BASE  = 0.90s  one stage settle (ri

*(truncated for brevity)*

---


## caption-camera-follow
*Source: `heygen-com` | signal=33.3*

import { CatalogDetail, CatalogSlot } from "/snippets/catalog-detail.jsx";
import { InstallCommand } from "/snippets/install-command.jsx";

<div className="hf-ve-static-head not-prose">
  <h1>Camera Follow Captions</h1>
  <p>One sentence written across a world far larger than the frame. Each word is sized against everything already written, so the block grows geometrically and the camera pulls back at a steady rate to keep landing the new word at the same size. Old words stay lit and simply become small.</p>
</div>

<CatalogDetail
  previewSrc="/public/catalog/components/caption-camera-follow.json"
  compositionId="caption-camera-follow"
  compositionSrc="compositions/components/caption-camera-follow.html"
  title="Camera Follow Captions"
  variables={[{"id":"accent","type":"enum","role":"style","label":"Accent","description":"Colour of the highlighted words. gold is the original.","default":"gold","options":[{"value":"gold","label":"Gold"},{"value":"green","label":"Green"},{"value":"blue","label":"Blue"},{"value":"violet","label":"Violet"}]},{"id":"framing","type":"enum","role":"style","label":"Framing","description":"Air the camera leaves around the written block, so the words land larger or smaller in frame.","default":"standard","options":[{"value":"tight","label":"Tight"},{"value":"standard","label":"Standard"},{"value":"wide","label":"Wide"}]},{"id":"smear","type":"enum","role":"style","label":"Smear","description":"Scales the radial motion blur each camera move carries, from none to a heavy streak.","default":"standard","options":[{"value":"off","label":"Off"},{"value":"subtle","label":"Subtle"},{"value":"standard","label":"Standard"},{"value":"heavy","label":"Heavy"}]}]}
  meta={{"category":"Captions","badge":"Stable","codeLines":431}}
  attribution={{"path":"registry/components/caption-camera-follow","tags":["captions","caption-style","camera","typography","motion-primitive","portrait"]}}
  hasCode
  rawUrl="https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry/components/caption-camera-follow/caption-camera-follow.html"
>

<CatalogSlot slot="code">

```html caption-camera-follow.html
<!doctype html>
<!--
  caption-camera-follow: the words do not move, the camera does.

  One sentence. Layout is self similar: every new word is sized as a fraction of the
  bounding box of everything written so far, and is dropped either to the right of that
  box or onto a new line below it, alternating. Because each word is measured against a
  box that keeps growing, the box grows geometrically, so the camera pulls back at a
  steady exponential rate and every word arrives at roughly the same size on screen. Old
  words stay lit and simply become small, piling up toward the top left the way
  handwriting fills a page. The last beat carries the same pull back all the way out
  until the whole sentence is readable at once.

  Variables. The script reads each one, falls back to the declared default on
  anything missing or unrecognised, and applies it before the timeline is built.
  Duration, word order and cadence are untouched by them.

    - accent (gold | green | blue | violet, default gold): the colour of the
      highlighted words.
    - framing (tight | standard | wide, default standard): the air the camera
      leaves around the written block. tight lands each word larger in frame,
      wide sits further back. Every move and the closing pull back scale
      together, so the shot stays one continuous camera.
    - smear (off | subtle | standard | heavy, default standard): scales the
      radial motion blur each move carries. off renders every frame sharp.

  On every default the result is identical to the original: gold highlights, a
  1.36 margin around the block and a peak smear of 2.6 percent of frame width.

  Every ease is a cubic bezier written out by hand and solved in this file. No preset is
  used anywhere. Motion blur is radial, the way it reads in real camera footage: each word
  carries its own blur share, scaled by how far that word sits from the centre of the move,
  so the frame smears outward from the point the camera is pushing toward. One shared
  amount variable is tweened per move and every word multiplies it by its own distance
  share, so the whole radial pulse costs one tween instead of fourteen.

  Mount contract: everything lives inside <template>, styles and scripts included, and the
  scripts sit INSIDE the composition root. A host clones template content into its own
  m

*(truncated for brevity)*

---


## sticky-mock-swap
*Source: `heygen-com` | signal=33.3*

import { CatalogDetail, CatalogSlot } from "/snippets/catalog-detail.jsx";
import { InstallCommand } from "/snippets/install-command.jsx";

<div className="hf-ve-static-head not-prose">
  <h1>Sticky Mock Swap</h1>
  <p>A pinned product mock cross-fades through accent-tinted feature states while matching captions rise, hold, and exit beside it.</p>
</div>

<CatalogDetail
  previewSrc="/public/catalog/components/sticky-mock-swap.json"
  compositionId="sticky-mock-swap"
  compositionSrc="compositions/components/sticky-mock-swap.html"
  title="Sticky Mock Swap"
  variables={[{"id":"captions","type":"string","role":"content","label":"Captions","description":"Comma-separated feature captions shown beside the pinned mock.","default":"Instant previews,Zero config,Ship on Friday"},{"id":"accent","type":"enum","role":"style","label":"Accent","description":"Accent tint used across the mock states.","default":"violet","options":[{"value":"green","label":"Green"},{"value":"blue","label":"Blue"},{"value":"violet","label":"Violet"}]}]}
  meta={{"category":"Product Demo","badge":"Stable","codeLines":465}}
  attribution={{"path":"registry/components/sticky-mock-swap","tags":["motion-primitive","product-demo","sticky","mock","crossfade","feature-tour"]}}
  hasCode
  rawUrl="https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry/components/sticky-mock-swap/sticky-mock-swap.html"
>

<CatalogSlot slot="code">

```html sticky-mock-swap.html
<!doctype html>
<!--
  sticky-mock-swap: HyperFrames video primitive (product-demo / demonstrate)

  Concept: a product mock stays pinned while captions advance beside it. Each
  caption rises along a shallow arc, holds, pauses before dismissal, then exits
  upward along a second arc. At every caption threshold, only the mock content
  cross-fades to the corresponding accent-tinted skeleton state.

  Variables:
    - captions (comma-separated string): feature captions. Whitespace and empty
      entries are removed, with the declared default used when none remain.
    - accent (green | blue | violet): tint shared by all mock states.

  Envelope (caption-count driven, never timeScale):
    PHASE = D / parsed caption count.
    IN_BASE = 0.38s per phase for the caption rise and mock cross-fade.
    HOLD = elastic per phase. Longer mounts stretch only this still-readable
           interval, with a subtle seek-driven pulse inside the pinned mock.
    OUT_BASE = 0.28s exit-delay plus 0.32s caption exit per phase.
    If a phase is shorter than the fixed motion envelope, IN and OUT compress
    proportionally and HOLD becomes zero. At the default D=6 and three captions,
    the 0.28s stillness before each exit stays inside the 0.2s to 0.4s house rule.

  Mount contract: this is a template-wrapped sub-composition. The runtime clones
  only template contents. #root fills the host-owned box, has no data-width or
  data-height, and establishes the cqw/cqh basis for every internal measurement.
  One paused timeline is registered under the hardcoded sticky-mock-swap id.
-->
<html
  lang="en"
  data-composition-id="sticky-mock-swap"
  data-composition-duration="6"
  data-composition-variables='[
    { "id": "captions", "type": "string", "role": "content", "label": "Captions", "description": "Comma-separated feature captions shown beside the pinned mock.", "default": "Instant previews,Zero config,Ship on Friday" },
    { "id": "accent", "type": "enum", "role": "style", "label": "Accent", "description": "Accent tint used across the mock states.", "default": "violet", "options": [{ "value": "green", "label": "Green" }, { "value": "blue", "label": "Blue" }, { "value": "violet", "label": "Violet" }] }
  ]'
>
  <head>
    <meta charset="UTF-8" />
    <title>Sticky Mock Swap</title>
  </head>
  <body>
    <template>
      <div id="root" data-composition-id="sticky-mock-swap" data-duration="6" data-fps="30">
        <style>
          *,
          *::before,
          *::after {
            box-sizing: border-box;
          }

          #root {
            position: absolute;
            inset: 0;
            overflow: hidden;
            container-type: size;
            isolation: isolate;
            background: var(--bg, #0b0c0e);
            color: var(--fg, #f8fafc);
            font-family: var(--font-body, Inter, system-ui, sans-serif);
            pointer-events: none;
          }

          .sms-clip {
            position: absolute;
            inset: 0;
            overflow: hidden;
          }

*(truncated for brevity)*

---



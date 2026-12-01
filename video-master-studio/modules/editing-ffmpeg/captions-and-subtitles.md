# editing-ffmpeg — Captions And Subtitles

> Consolidated best-of-all rules, numeric specs & code recipes (mined from `896` domain files across `134` repos).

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


## 4. WORKFLOW (edit mode)
*Source: `pihu26112005` | signal=38.4*

**Step 1 — Ingest and analyse.**
- Run `ffprobe` for size, fps, duration, audio.
- Detect scene cuts with `select='gt(scene,0.3)'`; if none, retry 0.12–0.2; confirm each cut visually.
- Look at 2–4 frames per scene (view them).
- Build the scene table:

| Scene | Start–End | Shot type | Subject | Face box (x,y,w,h as fractions) | Face top / bottom | Giant band (free, face-safe, low-face, none) | Lane clear? | Crop anchor |
|---|---|---|---|---|---|---|---|---|

- Speech timing: use speech-to-text word timestamps only to time the user's own words. Otherwise run `silencedetect=n=-30dB:d=0.12` and spread the words by syllable weight, with a 0.15 s pause at commas and 0.3 s at full stops. No speech: spread phrases across each shot (1.0–2.5 s each).

**Step 2 — Safe zones.** Face never covered while speaking. Decide per scene: giant band from the face top (moments.md 1.3), caption lane shift (C3), whether footage text clashes.

**Step 3 — Caption chunks and keywords.**
- 2–5 words per chunk, split at punctuation, never end on an article, preposition or conjunction, end at a footage cut when possible. Chunk start = first word's spoken start; chunk end per moments.md C1.
- Pick giant words: one meaning-carrying noun or verb per phrase, at most one per chunk, ≥ 1.5 s apart, 4–5 per 10 s at most. Remove each giant from its caption line.
- Pick one caps keyword (K1) per chunk where useful, never the giant word.
- Output a caption table: `# | Start–End | Text | Giant word | Caps keyword | Lines`. Run the caption audit.

**Step 4 — Hook points.**

| Hook point | How to spot it | Typical moments |
|---|---|---|
| Opening line | First sentence, first 0.5 s | C1, T1 on the topic word |
| Theme or topic word | The noun the whole video is about | T1 |
| Contrast or turn | "but", "isn't", "instead", "never", "the truth" | K1 or T1 |
| Person → B-roll cut | Scene table | end/start chunks on the cut; T3 if the shot has no face |
| B-roll → person cut | Scene table | new chunk, T1 face-safe |
| List or steps | "first", "second", 3+ parallel phrases | T1 or K1 per item |
| Numbers, amounts, time phrases | Digits, "one year", "every day" | T1/T3 on the number or unit word |
| Long pause | Silence > 0.5 s | clean gap, no caption |
| Single punchy word | One-word beat | C2 |
| Payoff or call to action | Last line | T1 on the last key word, E1 |

**Step 5 — Choose moments.**
- Signature moments are mandatory in every output: **C1** (caption block), **K1** (caps keyword in most chunks) and **T1** (giant keyword, T3 on face-free shots). For a video shorter than 3 s, use one chunk and one giant; never drop them. If no shot has a legal giant band, say so and keep C1 + K1 only.
- Density: a text change at least every ~1.5–2.5 s while speech runs; a giant every 2–3 s; never two giants within 1.5 s.
- Variety: T2 only for a real two-word idea on a face-free shot; C2 at most 2×; different videos get different plans.
- Output the plan table:

| # | Moment ID | Start–End | ✎ Text/content | ✎ Position/anchor | Reason (because the caption says… / because the shot shows…) |
|---|---|---|---|---|---|

**Step 6 — Adapt.** Copy each moment's spec; change only the ✎ fields. Check every frame of the plan: faces safe, captions inside the frame (≥ 0.07W from the edges), giants ≥ 0.03W from the edges, nothing across a cut.

**Step 7 — Build.**
- Python + ffmpeg: decode raw frames one at a time, composite per frame with Pillow, encode with `libx264 -crf 16 -preset slow -pix_fmt yuv420p -r <src fps>`, `-map 1:a -c:a copy`.
- Pre-render every word and every giant once at 2× and downscale with LANCZOS; shadows baked in. Variable font: set the weight and optical-size axes (Bodoni Moda axes are [weight, optical size]).
- Use letter-by-letter drawing with tracking (giant −0.035em, caption −0.01em). Fit each giant to 0.93W, then limit by the band's cap height. Shrink a chunk's font when a single word is wider than 0.86W.
- Download fonts from the Google Fonts GitHub repo if missing, else use the fallbacks. Measure text before drawing; lay out each chunk completely before its first word appears.
- Keep the render script in a scratch folder.
- No code execution: write an editor build sheet instead (layers, keyframes, text, CapCut or After Effects steps, SRT).

**Step 8 — Check before delivering.**
- Make a contact sheet at 3–4 fps plus frames around every cut and every giant. Look at them.
- Checklist: captions correct, in order and readable on every shot; giants uppercase

*(truncated for brevity)*

---


## 4. WORKFLOW (edit mode)
*Source: `pihu26112005` | signal=37.8*

**Step 1 — Ingest and analyse.**
- Run `ffprobe` for size, fps, duration, audio.
- Detect scene cuts with `select='gt(scene,0.3)'`; if none, retry 0.12–0.2; confirm visually.
- Look at 2–4 frames per scene (view them).
- Build the scene table:

| Scene | Start–End | Shot type | Subject | Face box (x,y,w,h fractions) | Caption-zone luminance (0–1) | Title strip clear? | Crop anchor |
|---|---|---|---|---|---|---|---|

- Speech timing: use speech-to-text word timestamps only to time the user's own words. Otherwise `silencedetect=n=-30dB:d=0.12` + syllable-weighted spreading, 0.15 s pause at commas, 0.3 s at full stops. No speech: spread phrases across each shot (1.0–2.5 s each).

**Step 2 — Safe zones.** Apply moments.md 1.7 per scene: caption baselines, title strip height, footage text.

**Step 3 — Caption chunks.**
- 2–5 words, 0.6–1.5 s, split at punctuation, never end on an article, preposition or conjunction, prefer boundaries on cuts.
- One keyword group per chunk (1 meaning-carrying word, or 2 for K2); at most 1 chunk in 3 without a keyword (C2); plain words after the keyword go to line 2 (K1).
- Output a caption table: `# | Start–End | Moment | Line 1 | Line 2 (lime)`. Run the caption audit.

**Step 4 — Hook points.**

| Hook point | How to spot it | Typical moments |
|---|---|---|
| Opening line | First sentence, first 0.5 s | T1, C1 |
| Theme or topic word | The noun the video is about | T1 title word, keyword |
| Contrast or turn | "but", "isn't", "instead", "never" | keyword, C3 |
| Any cut | Scene table | X1 |
| List or steps | Parallel phrases | C1 per item, K2 |
| Numbers, amounts, time phrases | Digits, "one year" | K2 |
| Long static shot (> 2 s) | Scene table | caption variety (C2 → C1) |
| Payoff or call to action | Last line | T2, E1 |

**Step 5 — Choose moments.**
- Signature moments, mandatory: **C1** (the caption system) and **T1** (opener title). Add **T2** for a payoff word when the video is longer than 6 s and a quiet shot with the title strip clear exists. For a video shorter than 3 s, shorten T1's hold, never drop it.
- A visible change every ~1–2.5 s (new chunk). Never two titles at once; T1 and T2 ≥ 3 s apart. C3 ≤ 2×.
- Output the plan table:

| # | Moment ID | Start–End | ✎ Text/content | ✎ Position | Reason |
|---|---|---|---|---|---|

**Step 6 — Adapt.** Copy each spec; change only ✎ fields. Check every frame: faces safe, glyphs ≥ 0.04W from edges, white words readable on bright footage.

**Step 7 — Build.**
- Python + ffmpeg: decode raw frames one at a time, composite per frame with Pillow and NumPy, encode `libx264 -crf 16 -preset slow -pix_fmt yuv420p -r <src fps>`, `-map 1:a -c:a copy`.
- Pre-render every word and title once at 2x (glow, shadow, gradient, outline baked in); downscale with LANCZOS when pasting.
- Fonts: Inter (wght 600), Barlow Black Italic, Anton; download from the Google Fonts GitHub repo if missing, else the fallbacks.
- Lay out each chunk completely before its first word appears. The floor scrim is multiplied into the footage once per frame.
- Keep the render script in a scratch folder.
- No code execution: write an editor build sheet instead (layers, keyframes, text, CapCut or After Effects steps, SRT).

**Step 8 — Check before delivering.**
- Contact sheet at 1–3 fps plus frames around every cut and every title. Look at them.
- Checklist: captions correct, in order and readable; plain words white, keywords lime with glow; no word moves after it appears; faces safe; titles outlined and above the face; margins respected; primary footage in sync; duration, fps, resolution and audio match; signature moments present.
- Fix and re-render. Never deliver unchecked.

**Step 9 — Deliver.** Save as `<original name>_lime_glow.mp4` (claude.ai: `/mnt/user-data/outputs/`). Reply briefly with a compact plan table, assumptions, and what the user may want changed.

---


## 4. WORKFLOW (edit mode)
*Source: `pihu26112005` | signal=34.3*

**Step 1 — Ingest and analyse.**
- Run `ffprobe` for size, fps, duration, audio.
- Detect cuts with `select='gt(scene,0.3)'`; if none, retry 0.12–0.2; confirm visually.
- View 2–4 frames per scene. Build the scene table:

| Scene | Start–End | Shot type | Subject | Face box (x,y,w,h as fractions) | Face bottom edge | Lane busy/bright (0–1) | Lane shift | Footage text in lane |
|---|---|---|---|---|---|---|---|---|

- Speech timing: speech-to-text word timestamps only to time the user's own words; else `silencedetect=n=-30dB:d=0.12` and syllable-weighted spreading, 0.15 s pause at commas, 0.3 s at full stops. No speech: spread phrases across each shot (1.0–2.0 s each).

**Step 2 — Safe zones.** Face never covered while speaking. Per scene decide lane centre (moments.md 1.7), whether a title fits, and whether text on the footage needs a lane shift.

**Step 3 — Caption chunks.** C1 rules: 2–6 words, ≤ 28 characters per line, split at punctuation, never end on an article, preposition or conjunction, prefer changes near cuts. One K1 keyword per chunk (a second only in chunks of ≥ 5 words); never an article. Output the caption table `# | Start–End | Text | Keyword | Lines`. Run the caption audit.

**Step 4 — Hook points.**

| Hook point | How to spot it | Typical moments |
|---|---|---|
| Opening line | First sentence, first 0.5 s | T1 |
| Theme or topic word | The noun the video is about | T1 title, K1 |
| Contrast or turn | "but", "isn't", "instead", "never" | K1 |
| Person → B-roll cut | Scene table | X1 |
| B-roll → person cut | Scene table | X1 |
| Any later cut | Scene table | X1 |
| List or steps | "first", numbered or 3+ parallel phrases | one chunk per item with K1 |
| Numbers, amounts, names | Digits, proper nouns | K1 or C3 |
| Long static shot (> 2 s) | Scene table | chunk rhythm only |
| Section change without a cut | Pause, new topic word | T2 |
| Payoff or call to action | Last line | C3, E1 |

**Step 5 — Choose moments.** Signature moments mandatory in every output: **C1** (all captions), **K1** (underlined italic keyword in every chunk that has one). T1 and C3 are strongly recommended; E1 always. A visible change every ~1.5–3 s; C3 at most 2×; T2 only for a real new topic. Output the plan table:

| # | Moment ID | Start–End | ✎ Text/content | ✎ Position/anchor | Reason |
|---|---|---|---|---|---|

**Step 6 — Adapt.** Copy each spec; change only ✎ fields. Check every frame: faces safe, text inside the frame, nothing colliding.

**Step 7 — Build.**
- Python + ffmpeg: decode raw frames one at a time, composite with Pillow and NumPy, encode `libx264 -crf 16 -preset slow -pix_fmt yuv420p`, `-map 1:a -c:a copy`.
- Pre-render each word's glyph mask and shadow mask once at 2× then downscale; tint per frame. Download fonts from the Google Fonts GitHub repo if missing, else use fallbacks.
- Measure words with `font.getlength`; lay out each chunk completely before its first word appears. Align sans and serif baselines using font ascents.
- Variable fonts: set axes explicitly (check the axis order with `get_variation_axes`).
- Style notes: keyword weight ≥ 500; underline = 3 px gradient under the glyph advance; shadow 90 % black blurred 6 px.
- Keep the render script in a scratch folder. No code execution: write an editor build sheet (layers, keyframes, text, SRT).

**Step 8 — Check before delivering.** Contact sheet at 3–4 fps plus frames at every cut and moment. Look at them. Checklist: captions correct and in order; ghost-to-white fade visible; keywords italic with underline; no word moves; text inside margins; face clear; title and captions never overlap; no effects on cuts; audio, fps, resolution, duration match. Fix and re-render.

**Step 9 — Deliver.** Save as `<original name>_ghost_underline.mp4`. Reply with a compact plan table, assumptions and what the user may want changed.

---


## 1.5 Motion language
*Source: `pihu26112005` | signal=34.2*

| Family | Easing | Typical duration |
|---|---|---|
| Cloud drop | ease-out cubic (1−(1−t)³), slides from above the frame | 0.34 s (8 f) |
| Cloud lift | ease-in cubic, leaves upward | 0.34 s (8 f) |
| Title pop | alpha 0 → 1 with scale 0.88 → 1, ease-out | 0.20 s (5 f) |
| Blob rise | ease-out, circles grow from 0 and rise, staggered 0.10 s | 0.34 s each |
| Paper rise | ease-out cubic, bottom to top | 0.60 s (14 f) |
| Hand pop-in | enters 0.25 s before the snip from 0.34H below, ease-out; leaves 0.2 s after, ease-in | 0.25 s in, 0.2 s out |
| Scissor snap | open-close cycle (blade angle 3° → 22° → 3°), 14 steps per second, only during the 0.4 s snip beat | beat 0.6–0.85 s |
| Paper drop-away | ease-in cubic, the band falls out through the bottom | 0.36 s (9 f) |
| Caption word | ease-out alpha ramp, no movement | 0.125 s (3 f) |
| Caption chunk exit | hard cut, same frame as the next chunk | 1 f |

Never: bounce, overshoot, spring, rotation, shake, flashes, colour grading, letter-by-letter typing, wipes other than the paper, glitch, scale pops on captions.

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


## 4. WORKFLOW (edit mode)
*Source: `pihu26112005` | signal=32.4*

**Step 1 — Ingest and analyse.**
- Run `ffprobe` for size, fps, duration, audio.
- Detect scene cuts with `select='gt(scene,0.3)'`; if none, retry 0.12–0.2; confirm each cut visually.
- Look at 2–4 frames per scene (view them).
- Build the scene table:

| Scene | Start–End | Shot type | Subject | Face box (x,y,w,h as fractions) | Watermark or logo corner? | Lower-third luminance (0–1) |
|---|---|---|---|---|---|---|

- Speech timing: use speech-to-text word timestamps only to time the user's own words. Otherwise run `silencedetect=n=-30dB:d=0.12` and spread the words by syllable weight, with a 0.15 s pause at commas and 0.3 s at full stops. No speech: spread phrases across each shot (1.0–2.0 s each).

**Step 2 — Safe zones.** Face box clear; pair block at y ≥ 0.70H; if a subject's face sits in the lower half (low-angle or close-up), raise the whole block by up to 0.12H but keep it below the face. Note any watermark corner.

**Step 3 — Caption chunks.**
- Chunk 3–6 words, 0.9–2.0 s; split at punctuation; never end a chunk on an article, preposition or conjunction when the next word can join it; prefer chunk changes at cuts.
- Per chunk pick ONE keyword (a meaning-carrying noun or verb). Words before it go in the pre row, words after it in the post row (≤ 2). A chunk without a good keyword becomes C2. A video needs at least 3 keyword blocks.
- Start = first word start; end = min(last word end + 0.1, next chunk start − 0.05); minimum 0.8 s.
- Output a caption table: `# | Start–End | Moment | Pre | Keyword | Post | Side`. Run the caption audit.

**Step 4 — Hook points.**

| Hook point | How to spot it | Typical moments |
|---|---|---|
| Opening line | First sentence, first 0.5 s | T1 (optional), C1 |
| Theme or topic word | The noun the whole video is about | C1 keyword |
| Contrast or turn | "but", "isn't", "instead", "never" | C2 then C1 |
| Person → B-roll or later cut | Scene table | block change on the cut frame |
| List or steps | 3+ parallel phrases | one C1 each, alternate side L and R |
| Numbers, amounts, names, time phrases | Digits, proper nouns | keyword or C3 |
| Long static shot (> 2 s) | Scene table | C1 + C2 alternation |
| Payoff or call to action | Last line | K1 + E1 |

**Step 5 — Choose moments.**
- Signature moments are mandatory: **C1** (at least 3 blocks) and **C2** (at least 1 line when the text has a connective phrase). Unless physically impossible: for a video under 3 s use one C1 only.
- A visible change every ~1.5–3 s. C3 at most 2× and ≥ 3 s apart. K1 once. T1/T2 only if the user's text has a real topic phrase.
- Output the plan table:

| # | Moment ID | Start–End | ✎ Text/content | ✎ Side/anchor | Reason |
|---|---|---|---|---|---|

**Step 6 — Adapt.** Copy each moment's spec; change only the ✎ fields. Check every frame: face clear, text inside the frame, no overlap with a title, post caps clear of any watermark corner.

**Step 7 — Build.**
- Python + ffmpeg: decode raw RGB frames, composite per frame with Pillow, encode `libx264 -crf 16 -preset slow -pix_fmt yuv420p -r <src fps>`, `-map 1:a -c:a copy`.
- Pre-render each word at 2x and downscale to 1x, then add the shadow; place words with sub-pixel-free integer positions computed before the first frame.
- Fonts: Montserrat (variable, wght 600) and Playfair Display Italic (wght 500); download from the Google Fonts GitHub repo if missing, else use the fallbacks.
- Keyword: start at 0.18W; shrink in steps of 0.006W until width ≤ 0.84W.
- Rows are clamped to 0.07W–0.93W; check crops (`box offset can't be negative` → clamp).
- Keep the render script in a scratch folder.
- No code execution: write an editor build sheet (layers, keyframes, text, CapCut or After Effects steps, SRT).

**Step 8 — Check before delivering.** Contact sheet (3–4 fps) plus frames around every chunk change; look at them. Checklist: captions correct and in order; caps small, keyword large; no word moves after appearing; face clear; nothing outside the frame; no title/caption overlap; accent used once at most; footage in sync; duration, fps, resolution, audio match. Fix and re-render. Never deliver unchecked.

**Step 9 — Deliver.** Save as `<original name>_caps_swash_pairs.mp4` (claude.ai: `/mnt/user-data/outputs/`). Reply briefly with a compact plan table, assumptions, and what the user may want changed.

---

# explainers — Manim Stem

> Consolidated best-of-all rules, numeric specs & code recipes (mined from `1225` domain files across `135` repos).

## prompt
*Source: `GODGOD126` | signal=47.8*

I want an animated explainer made in the "Psychedelic Poster" visual style (Cosmic & Psychedelic). Below is the complete source code of a reference animation in this exact style, plus a small sound-effects kit. Use them as your style guide and rebuild it around my content.

MY CONTENT:
[Describe your topic, or paste your script here. If this is left as is, ask me for it before building.]


STORYBOARD FIRST: before building the animation, make a VISUAL storyboard and wait for my OK.
- One HTML page (show it as an artifact if you can) with a grid of panels, one per beat (about 6-10). Each panel is a canvas showing that beat's key frame drawn in this style: use the H library and the reference's own drawing, texture and finishing functions so the panels already look like the finished piece. Still frames only, no animation or sound yet.
- Under each panel: the beat number, its start and end time, the exact on-screen text, how it gets there from the previous panel (continuous: which elements carry over and how they move or change; or a scene change: which transition, and why the story wants one), and its key sounds.
- Below the grid, list any facts or numbers you had to assume.
When I approve it (or after my changes), build the full animation exactly as storyboarded, reusing the storyboard's drawing code.

WHAT TO BUILD
One self-contained HTML file (show it as an artifact if you can):
- A 1280x720 canvas, scaled to fit the window with letterboxing, and a small control bar: play/pause, a scrub slider, the current time, a sound on/off toggle, and loop on by default.
- A new `explainer(ctx, W, H_, t)` that tells MY CONTENT in this style. Aim for 12-30 seconds unless my content needs more; set the length in a DURATION constant.
- A `scoreSound(k)` function that schedules the sound effects with the SOUND kit below (see SOUND). Play it in sync from the player: on play call `stopSound = SOUND.live(scoreSound, currentT, { voiceover: false })`, and call `stopSound()` on pause, on seek and when the sound toggle is turned off.
- Include the H helper library and the SOUND kit below unchanged, and keep the reference's own helper functions where they are useful.
- Load these Google Fonts before the first draw (await document.fonts.load for each spec you use): Righteous, Shrikhand
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Righteous&family=Shrikhand&display=block">
- Expose `window.seek = (t) => { /* draw frame at time t */ }`, `window.DURATION` and `window.scoreSound`, so the animation can be rendered frame by frame to video later.

HOW TO STAY IN THE STYLE
- Reuse the reference's rendering techniques, palette, textures, lettering, line quality, arrows, labels, number treatment, transitions and timing feel. Change the story, the text and the things being drawn; do not change the medium.
- Draw every subject accurately for my topic. Don't carry over the reference's props and drawing recipes (its characters, robots, cats and dogs, rings, icons) unless they genuinely fit, and double-check that the science and facts shown in the visuals are right.
- The surface texture and finishing passes are what make the style read as the real medium (paper grain, ink pooling, misregistration, grain, glow, scanlines and so on). Copy those functions from the reference and run them on every frame at the same strength. Don't simplify or skip them to save effort.
- Every frame is a pure function of t: create all randomness from H.rng(seed) / H.makeNoise(seed) inside the draw (never Math.random), so the same t always gives the same frame. Caching static textures across frames is fine.
- It is video, often watched on a phone: at 1280x720 keep headlines >= 44px, every label or caption the story depends on >= 28px (including small annotations and the corner header), key numbers >= 64px, and frame each beat so it fills most of the screen. Keep frames fast (well under 100 ms each if you can).
- In the reference, `explainer()` is the explainer (it explains "How does AI learn?"), `draw()` is the single hero frame of the style, and `explainerSound(k)` is its sound design. Study them, but do not reuse that topic unless my content asks for it.

STRUCTURE
- Structure it like a real explainer, not a title card: a hook that gets out of the way within ~2 s, then beats where something changes every 1-2 s; arrows that draw on to show cause and flow; labels that land on what they label; any full scene change done the medium's own way (see the refe

*(truncated for brevity)*

---


## prompt
*Source: `GODGOD126` | signal=47.8*

I want an animated explainer made in the "Whiteboard Explainer" visual style (Hand-Drawn). Below is the complete source code of a reference animation in this exact style, plus a small sound-effects kit. Use them as your style guide and rebuild it around my content.

MY CONTENT:
[Describe your topic, or paste your script here. If this is left as is, ask me for it before building.]


STORYBOARD FIRST: before building the animation, make a VISUAL storyboard and wait for my OK.
- One HTML page (show it as an artifact if you can) with a grid of panels, one per beat (about 6-10). Each panel is a canvas showing that beat's key frame drawn in this style: use the H library and the reference's own drawing, texture and finishing functions so the panels already look like the finished piece. Still frames only, no animation or sound yet.
- Under each panel: the beat number, its start and end time, the exact on-screen text, how it gets there from the previous panel (continuous: which elements carry over and how they move or change; or a scene change: which transition, and why the story wants one), and its key sounds.
- Below the grid, list any facts or numbers you had to assume.
When I approve it (or after my changes), build the full animation exactly as storyboarded, reusing the storyboard's drawing code.

WHAT TO BUILD
One self-contained HTML file (show it as an artifact if you can):
- A 1280x720 canvas, scaled to fit the window with letterboxing, and a small control bar: play/pause, a scrub slider, the current time, a sound on/off toggle, and loop on by default.
- A new `explainer(ctx, W, H_, t)` that tells MY CONTENT in this style. Aim for 12-30 seconds unless my content needs more; set the length in a DURATION constant.
- A `scoreSound(k)` function that schedules the sound effects with the SOUND kit below (see SOUND). Play it in sync from the player: on play call `stopSound = SOUND.live(scoreSound, currentT, { voiceover: false })`, and call `stopSound()` on pause, on seek and when the sound toggle is turned off.
- Include the H helper library and the SOUND kit below unchanged, and keep the reference's own helper functions where they are useful.
- Load these Google Fonts before the first draw (await document.fonts.load for each spec you use): Kalam, Permanent Marker
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Kalam:wght@400;700&family=Permanent+Marker&display=block">
- Expose `window.seek = (t) => { /* draw frame at time t */ }`, `window.DURATION` and `window.scoreSound`, so the animation can be rendered frame by frame to video later.

HOW TO STAY IN THE STYLE
- Reuse the reference's rendering techniques, palette, textures, lettering, line quality, arrows, labels, number treatment, transitions and timing feel. Change the story, the text and the things being drawn; do not change the medium.
- Draw every subject accurately for my topic. Don't carry over the reference's props and drawing recipes (its characters, robots, cats and dogs, rings, icons) unless they genuinely fit, and double-check that the science and facts shown in the visuals are right.
- The surface texture and finishing passes are what make the style read as the real medium (paper grain, ink pooling, misregistration, grain, glow, scanlines and so on). Copy those functions from the reference and run them on every frame at the same strength. Don't simplify or skip them to save effort.
- Every frame is a pure function of t: create all randomness from H.rng(seed) / H.makeNoise(seed) inside the draw (never Math.random), so the same t always gives the same frame. Caching static textures across frames is fine.
- It is video, often watched on a phone: at 1280x720 keep headlines >= 44px, every label or caption the story depends on >= 28px (including small annotations and the corner header), key numbers >= 64px, and frame each beat so it fills most of the screen. Keep frames fast (well under 100 ms each if you can).
- In the reference, `explainer()` is the explainer (it explains "How does AI learn?"), `draw()` is the single hero frame of the style, and `explainerSound(k)` is its sound design. Study them, but do not reuse that topic unless my content asks for it.

STRUCTURE
- Structure it like a real explainer, not a title card: a hook that gets out of the way within ~2 s, then beats where something changes every 1-2 s; arrows that draw on to show cause and flow; labels that land on what they label; any full scene change done the medium's own way (s

*(truncated for brevity)*

---


## prompt
*Source: `GODGOD126` | signal=47.8*

I want an animated explainer made in the "Claymation Set" visual style (Paper & Craft). Below is the complete source code of a reference animation in this exact style, plus a small sound-effects kit. Use them as your style guide and rebuild it around my content.

MY CONTENT:
[Describe your topic, or paste your script here. If this is left as is, ask me for it before building.]


STORYBOARD FIRST: before building the animation, make a VISUAL storyboard and wait for my OK.
- One HTML page (show it as an artifact if you can) with a grid of panels, one per beat (about 6-10). Each panel is a canvas showing that beat's key frame drawn in this style: use the H library and the reference's own drawing, texture and finishing functions so the panels already look like the finished piece. Still frames only, no animation or sound yet.
- Under each panel: the beat number, its start and end time, the exact on-screen text, how it gets there from the previous panel (continuous: which elements carry over and how they move or change; or a scene change: which transition, and why the story wants one), and its key sounds.
- Below the grid, list any facts or numbers you had to assume.
When I approve it (or after my changes), build the full animation exactly as storyboarded, reusing the storyboard's drawing code.

WHAT TO BUILD
One self-contained HTML file (show it as an artifact if you can):
- A 1280x720 canvas, scaled to fit the window with letterboxing, and a small control bar: play/pause, a scrub slider, the current time, a sound on/off toggle, and loop on by default.
- A new `explainer(ctx, W, H_, t)` that tells MY CONTENT in this style. Aim for 12-30 seconds unless my content needs more; set the length in a DURATION constant.
- A `scoreSound(k)` function that schedules the sound effects with the SOUND kit below (see SOUND). Play it in sync from the player: on play call `stopSound = SOUND.live(scoreSound, currentT, { voiceover: false })`, and call `stopSound()` on pause, on seek and when the sound toggle is turned off.
- Include the H helper library and the SOUND kit below unchanged, and keep the reference's own helper functions where they are useful.
- Load these Google Fonts before the first draw (await document.fonts.load for each spec you use): Fredoka
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fredoka:wght@400;600;700&display=block">
- Expose `window.seek = (t) => { /* draw frame at time t */ }`, `window.DURATION` and `window.scoreSound`, so the animation can be rendered frame by frame to video later.

HOW TO STAY IN THE STYLE
- Reuse the reference's rendering techniques, palette, textures, lettering, line quality, arrows, labels, number treatment, transitions and timing feel. Change the story, the text and the things being drawn; do not change the medium.
- Draw every subject accurately for my topic. Don't carry over the reference's props and drawing recipes (its characters, robots, cats and dogs, rings, icons) unless they genuinely fit, and double-check that the science and facts shown in the visuals are right.
- The surface texture and finishing passes are what make the style read as the real medium (paper grain, ink pooling, misregistration, grain, glow, scanlines and so on). Copy those functions from the reference and run them on every frame at the same strength. Don't simplify or skip them to save effort.
- Every frame is a pure function of t: create all randomness from H.rng(seed) / H.makeNoise(seed) inside the draw (never Math.random), so the same t always gives the same frame. Caching static textures across frames is fine.
- It is video, often watched on a phone: at 1280x720 keep headlines >= 44px, every label or caption the story depends on >= 28px (including small annotations and the corner header), key numbers >= 64px, and frame each beat so it fills most of the screen. Keep frames fast (well under 100 ms each if you can).
- In the reference, `explainer()` is the explainer (it explains "How does AI learn?"), `draw()` is the single hero frame of the style, and `explainerSound(k)` is its sound design. Study them, but do not reuse that topic unless my content asks for it.

STRUCTURE
- Structure it like a real explainer, not a title card: a hook that gets out of the way within ~2 s, then beats where something changes every 1-2 s; arrows that draw on to show cause and flow; labels that land on what they label; any full scene change done the medium's own way (see the reference); an emphasis move o

*(truncated for brevity)*

---


## House rules
*Source: `sepi2p` | signal=40.8*

**Render contract**
- Every frame is a pure function of time. Manim scenes are; keep any randomness seeded (`particles(seed=...)`,
  `np.random.default_rng(seed)`). Launch pages: `window.renderFrame(t)` with no timers, CSS transitions,
  requestAnimationFrame or state carried between frames. The renderer re-seeds `Math.random` per frame, but prefer
  `P.rng(seed)`.
- **Stepped motion divides the frame rate.** Anything animated on a clock (line boil, characters on twos, sparkles,
  shuffles) steps at a rate that divides the fps: at 30 fps every 2, 3, 4, 5 or 6 frames (15, 10, 7.5, 6, 5 per second);
  at 24 fps 12, 8 or 6. Write `Math.floor(t * rate + 1e-6)` so t = i/fps never lands a hair below a step. Rates like 8/s
  or 12/s at 30 fps redraw at uneven gaps (4,4,4,3 / 3,2,3,2): an irregular ~8 Hz pulse that YouTube's re-encode turns
  into visible flicker. `scripts/check_cadence.py <video>` finds it (exit 1); run it on every draft.

**Pace: the picture never waits for the voice** (user feedback on a 15-minute draft: "the visuals stay the same while
the voice talks")
- Under speech, something on screen changes at least every 2 s, cued to the words it illustrates (E.cue): a part
  arrives, a number counts, a highlight moves, an arrow draws, a slip slides. No still picture over 2.5 s while the
  narrator talks.
- The camera moves at least every 5-6 s: push in to the detail being named, pull out to show where it sits, pan to the
  next actor. Alternate wide and close; a cut to a close-up counts.
- Break every mechanism down on screen: build it part by part as it is explained (input, step, output), animate the
  flow through it, then show it run on the example. A card that is read aloud while it holds still is not a breakdown.
- On-screen text never repeats the narration word for word: show the thing, label it in 1-4 words.
- Settle beats show the solution working again, in motion; they don't restate it.
- Check every draft: `scripts/check_static.py <video> --timeline timeline.json` (exit 1 = too still).

**Script pace**
- No line restates the previous one; say each result once (one "3 of 3", not one per beat); cut rule cards that only
  repeat what was just shown. Tighten every line to its information; a 15-minute draft lost 30 % this way without
  losing a fact.

**Look: banned defaults** (the giveaways of generic AI video)
- A centred title on a gradient as a shot; everything fading in; decorative corner labels and frame borders; glow on UI
  chrome; particle bursts that stand for nothing. Our status tag and source line are not decoration: one small, fixed place.
- Things arrive by moving: from where they come from, by morph, wipe, scale or a spring, not by opacity alone.
- One display face, one text face (Inter, Vazirmatn for Persian, a mono for code). One accent colour unless project.json
  "palette" says otherwise; colours keep one meaning for the whole video.

**Pace**
- The hook is in the first 2 s: the most striking real image, number or failure, not a title card.
- Something new happens every 2-4 s. In an explainer, every beat has a transformation; in a launch video, something changes
  on every beat of the grid.

**Motion with mass** (the spring helpers below are in the launch-video engine; in HyperFrames templates use GSAP eases,
and never let a value with meaning overshoot)
- Springs instead of fixed curves: they accelerate, overshoot a hair and settle. Manim:
  `rate_func=spring("snappy"), run_time=spring_time("snappy")`. Pages: `P.sp(t, start, 'snappy')`.
  Presets: snappy (buttons, leading edges), base (cards, camera), heavy (big type, logo lockups: no overshoot),
  playful (stickers, mascots: visible overshoot). Tiny overshoot on UI, none on type.
- A value that changes target several times (a cursor, a width) is a sum of springs, one per change: `P.track(t, keys)`.
- Text inside a morphing container enters after the morph starts and leaves before the next one (`P.swapAlpha`).
- Continuity: when it fits, one element morphs from state to state instead of cutting (a photo becomes pixels, pixels
  become maps; a button becomes a loader becomes a check).

**Real things only**
- Real screenshots, real outputs, real data (the accuracy rules). Never invent UI, results or screens.

**Readable on a phone** (these sizes are for 16:9 landscape; vertical shorts at 540x960 use the sizes in shorts.md)
- The key words of each shot are at least 5 % of the frame height (Manim `T(size >= 30)`; pages >= 54 CSS px on the
  1

*(truncated for brevity)*

---


## prompt-explainer
*Source: `GODGOD126` | signal=37.8*

I want an animated explainer made in the "Flat-Vector Science" visual style (Popular Explainer Looks). Below is the complete source code of a reference animation in this exact style, plus a small sound-effects kit. Use them as your style guide and rebuild it around my content.

MY CONTENT:
[Describe your topic, or paste your script here. If this is left as is, ask me for it before building.]


STORYBOARD FIRST: before building the animation, make a VISUAL storyboard and wait for my OK.
- One HTML page (show it as an artifact if you can) with a grid of panels, one per beat (about 6-10). Each panel is a canvas showing that beat's key frame drawn in this style: use the H library and the reference's own drawing, texture and finishing functions so the panels already look like the finished piece. Still frames only, no animation or sound yet.
- Under each panel: the beat number, its start and end time, the exact on-screen text, how it gets there from the previous panel (continuous: which elements carry over and how they move or change; or a scene change: which transition, and why the story wants one), and its key sounds.
- Below the grid, list any facts or numbers you had to assume.
When I approve it (or after my changes), build the full animation exactly as storyboarded, reusing the storyboard's drawing code.

WHAT TO BUILD
One self-contained HTML file (show it as an artifact if you can):
- A 1280x720 canvas, scaled to fit the window with letterboxing, and a small control bar: play/pause, a scrub slider, the current time, a sound on/off toggle, and loop on by default.
- A new `explainer(ctx, W, H_, t)` that tells MY CONTENT in this style. Aim for 12-30 seconds unless my content needs more; set the length in a DURATION constant.
- A `scoreSound(k)` function that schedules the sound effects with the SOUND kit below (see SOUND). Play it in sync from the player: on play call `stopSound = SOUND.live(scoreSound, currentT, { voiceover: false })`, and call `stopSound()` on pause, on seek and when the sound toggle is turned off.
- Include the H helper library and the SOUND kit below unchanged, and keep the reference's own helper functions where they are useful.
- Load these Google Fonts before the first draw (await document.fonts.load for each spec you use): Fredoka, Nunito
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fredoka:wght@400;600;700&family=Nunito:wght@400;700;900&display=block">
- Expose `window.seek = (t) => { /* draw frame at time t */ }`, `window.DURATION` and `window.scoreSound`, so the animation can be rendered frame by frame to video later.

HOW TO STAY IN THE STYLE
- Reuse the reference's rendering techniques, palette, textures, lettering, line quality, arrows, labels, number treatment, transitions and timing feel. Change the story, the text and the things being drawn; do not change the medium.
- Draw every subject accurately for my topic. Don't carry over the reference's props and drawing recipes (its characters, robots, cats and dogs, rings, icons) unless they genuinely fit, and double-check that the science and facts shown in the visuals are right.
- The surface texture and finishing passes are what make the style read as the real medium (paper grain, ink pooling, misregistration, grain, glow, scanlines and so on). Copy those functions from the reference and run them on every frame at the same strength. Don't simplify or skip them to save effort.
- Every frame is a pure function of t: create all randomness from H.rng(seed) / H.makeNoise(seed) inside the draw (never Math.random), so the same t always gives the same frame. Caching static textures across frames is fine.
- It is video, often watched on a phone: at 1280x720 keep headlines >= 44px, every label or caption the story depends on >= 28px (including small annotations and the corner header), key numbers >= 64px, and frame each beat so it fills most of the screen. Keep frames fast (well under 100 ms each if you can).
- In the reference, `explainer()` is the explainer (it explains "How does AI learn?"), `draw()` is the single hero frame of the style, and `explainerSound(k)` is its sound design. Study them, but do not reuse that topic unless my content asks for it.

STRUCTURE
- Structure it like a real explainer, not a title card: a hook that gets out of the way within ~2 s, then beats where something changes every 1-2 s; arrows that draw on to show cause and flow; labels that land on what they label; any full scene change done the me

*(truncated for brevity)*

---


## Prompt template (hand PATHS, never paste files)
*Source: `brewed-ops` | signal=37.4*

```
You are a HyperFrames scene worker building two scenes of a <N>s narrated 16:9 explainer, "<TITLE>" (<language>
narration, a cartoon presenter on its own lip-synced overlay in the LEFT third, branded <brand>, an APPLE
product-page look: sleek, premium, restraint).

PROJECT_DIR: <abs path>
Your frames: <id> (<dur>s) and <id> (<dur>s). <id> = <one line, start to end>. <id> = <one line>.

Start by reading PROJECT_DIR/references/worker-brief.md and follow it exactly. Then read
.hyperframes/frame-packets/_role.md, .hyperframes/frame-packets/<id>.md, .hyperframes/frame-packets/<id>.md,
frame.md (all of it - especially Style, Emphasis + zoom, the spine, Smoothness law),
references/scene-starter.html (copy its sp() spring helper verbatim), assets/kit.css (the APPLE LAYER at its end),
references/snippets.html (APPLE LAYER section at its end), references/icons-solar.html (the only icons allowed).

Hard facts (these win):
- SIZE + ZONE LAW: headlines 60-84px (top band x 640-1460, y 60-190, centred on x ~1050), body >= 36px, UI text
  >= 30px effective (Geist, .kit-zoom at its closest-shot size, never transform scale > 1). The presenter owns
  x 40-620, y 420-1060: NOTHING may enter x < 640 at ANY time, including the peak of a camera push - report the
  measured leftmost x at every push peak. Corner logo owns x > 1500, y < 150. Stage x 640-1860, y 200-1020: use
  its full width and height.
- Put headlines in their own 2D layer above the camera rig so pushes never move or crop them.
- Every ZOOM and EMPH beat in your blocks is required. One camera leg at a time per property; legs >= 0.8s; cam
  and drift at identity on the first and last frame.
- No arrival starts before 0.12 (a "0.1s early" start near t=0 goes negative and the timeline clamps it to 0 -
  the word shows in frame 1 and the seam fails). Exits done by dur - 0.08.
- Springs: sp(response, damping) from the scene-starter for every arrival - back.* / elastic are BANNED. Pulses
  never above scale 1.1.
- ICONS = SOLAR only (references/icons-solar.html: bold-duotone hero, linear chrome) - never Lucide/Phosphor.
- Colour = meaning: <the film's code>. Coloured TEXT uses the -ink token (contrast). Colour per WORD span, never a
  whole line. Exact strings from the blocks; basic English on screen.
- Never invent a number, name or relation. Use only what the blocks and references give; report what is missing.
- Quality bar: would this frame sit on an Apple product page? Big tight Geist type, air, glass, soft long shadows.
  UI windows sized to fill the stage and centred vertically (no dead band under the headline).
- NO EMPTY STAGE: from ~0.5s to the exit the stage holds a picture. If the block's first object lands late (a
  headline-only opening), bring a supporting picture forward on an earlier word. Content centred on stage y ~610 -
  never all in y 300-700 with the lower half bare.
- Text floors at contact-sheet scale: chips/labels 52px+, card titles 48px, sublines 34px+, tags 36px. Filled
  green chips use dark text (white on the green accent fails contrast).

Seams you must hit exactly (frame.md): <start/end per scene>.

Write compositions/<id>.html and compositions/<id>.html (+ .motion.json each). Test with
`node <ENGINE>/scripts/test-scene.mjs <id> "<t1,t2,...>"` at every beat midpoint plus 0 and dur, read the contact
sheet, iterate until lint has 0 errors, check shows no error or TRAP and the frames match the blocks. Run
`<PY> <ENGINE>/scripts/fromto-scan.py compositions/<id>.html ...` (0 hits). Report briefly: files, lint + check,
contact sheet paths, leftmost x at push peaks, anything not done.
```

For a PORTRAIT port the prompt says PORT (start from `references/src-16x9/<id>.html`, keep copy/beats/cues/colours/
icons/seam poses, re-author layout + camera only) and carries the portrait zone law instead (SKILL.md).

---


## vox-annotate
*Source: `heygen-com` | signal=33.3*

import { CatalogDetail, CatalogSlot } from "/snippets/catalog-detail.jsx";
import { InstallCommand } from "/snippets/install-command.jsx";

<div className="hf-ve-static-head not-prose">
  <h1>Vox Annotate</h1>
  <p>The Vox-style annotate gesture: a keyword in a held sentence gets a hand-drawn marker while a thin connector draws up to a mono callout label, all as one choreographed beat on the cue.</p>
</div>

<CatalogDetail
  previewSrc="/public/catalog/components/vox-annotate.json"
  compositionId="vox-annotate"
  compositionSrc="compositions/components/vox-annotate.html"
  title="Vox Annotate"
  variables={[{"id":"text","type":"string","role":"content","label":"Text","description":"Full line of display text.","default":"Ship the story, not the spec"},{"id":"keyword","type":"string","role":"content","label":"Keyword","description":"First case-insensitive substring match in text receives the marker and annotation. Empty or unmatched draws nothing.","default":"story"},{"id":"note","type":"string","role":"content","label":"Note","description":"Mono callout label at the end of the connector. Empty draws the marker only.","default":"the annotate beat"},{"id":"style","type":"enum","role":"style","label":"Marker style","description":"Shape of the hand-drawn marker stroke.","default":"highlight","options":[{"value":"highlight","label":"Highlight"},{"value":"circle","label":"Circle"},{"value":"underline","label":"Underline"},{"value":"scribble","label":"Scribble"}]},{"id":"draw_at","type":"number","role":"timing","label":"Draw at","description":"Second (from mount start) the annotate gesture starts. Clamped so the gesture completes before any exit.","default":0.9,"min":0,"step":0.1,"unit":"s"},{"id":"accent","type":"enum","role":"style","label":"Accent","description":"Annotation ink color from the contract token map.","default":"green","options":[{"value":"green","label":"Green"},{"value":"blue","label":"Blue"},{"value":"violet","label":"Violet"}]},{"id":"exit","type":"enum","role":"timing","label":"Exit","description":"Optional departure. Default none: the lockup holds until the frame cuts.","default":"none","options":[{"value":"none","label":"None"},{"value":"fade","label":"Fade"},{"value":"up","label":"Up"}]}]}
  meta={{"category":"Typography & Text","badge":"Stable","codeLines":477}}
  attribution={{"path":"registry/components/vox-annotate","tags":["motion-primitive","typography","annotation","marker","deterministic"]}}
  hasCode
  rawUrl="https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry/components/vox-annotate/vox-annotate.html"
>

<CatalogSlot slot="code">

```html vox-annotate.html
<!doctype html>
<!--
  vox-annotate: HyperFrames video primitive (text effects / annotation)

  The Vox-style annotate gesture: a keyword inside a held sentence gets a
  hand-drawn marker WHILE a thin connector draws from the marker up to a
  mono callout label that fades in at the connector's end. Marker, connector,
  and label are ONE choreographed beat on the cue, not three events.

  Absorbs marker-highlight: the four marker stroke styles and the
  getTotalLength dash law are inherited from that donor verbatim (never the
  pathLength attribute, never non-scaling-stroke on a dashed path; dash
  geometry is set from the measured length and revealed by an explicit
  fromTo on strokeDashoffset, so reverse seeks never leave stale paint).

  Variables:
    text (string): the full line.
    keyword (string): first case-insensitive substring match inside text
      gets the marker and the annotation. Empty or unmatched renders the
      line with no annotation. Keep it a word or short phrase; it stays on
      one line.
    note (string): the mono callout label at the end of the connector.
      Empty draws the marker only (no connector, no label).
    style (highlight | circle | underline | scribble): marker shape.
    draw_at (seconds): cue for the gesture, relative to mount start.
      Clamped so the whole gesture completes before any exit begins.
    accent (green | blue | violet): annotation ink via the contract token map.
    exit (none | fade | up, default none): frame roots own transitions;
      holds end films.

  Envelope, fixed IN and OUT with elastic HOLD only (never time-scaled):
    IN_BASE      = 0.55s  text rises into place
    GESTURE_BASE = 0.96s  anchored at draw_at: marker 0.60s, connector
                          0.45s from 0.36s, label fade-up 0.30s from 0.66s,
                          settle pop o

*(truncated for brevity)*

---


## 🎨 配色方案
*Source: `AIPMAndy` | signal=33.0*

<table>
<tr>
<th>3Blue1Brown</th>
<th>Cyberpunk</th>
<th>Nature</th>
<th>Minimal</th>
</tr>
<tr>
<td>

```python
PRIMARY = "#00FFFF"
SECONDARY = "#FF00FF"
ACCENT = "#FFFF00"
BG = "#171717"
```

</td>
<td>

```python
PRIMARY = "#FF00FF"
SECONDARY = "#00FFFF"
ACCENT = "#FFFF00"
BG = "#0A0E27"
```

</td>
<td>

```python
PRIMARY = "#7CFC00"
SECONDARY = "#FF69B4"
ACCENT = "#FFD700"
BG = "#1B2631"
```

</td>
<td>

```python
PRIMARY = "#000000"
SECONDARY = "#404040"
ACCENT = "#808080"
BG = "#FFFFFF"
```

</td>
</tr>
</table>

---

---


## 1. Camera rules for 3D Shorts and explainers
*Source: `codepawl` | signal=32.6*

- **One set, one continuous camera on cutaway builds:** keep under **1 hard cut per 10 seconds** (0 to 0.4 cuts/10 s).
  Frequent location cuts (1.9 to 2.6 cuts/10 s) confuse viewers and cause Shorts swipe-aways.
  - *Exception:* when the closing payoff names real distant places (*"from Madagascar to Hawaii"*), use a fast **sideways
    whip pan** (sliding laterally so the back of the cutaway slab never shows) to land on an instant landmark icon.
  - *Hard cut rule:* when the character must go somewhere the set cannot show (around a hill to a cliff top), walk him
    past the frame edge, place both cut keys inside a **single frame interval** (so no intermediate frame renders
    halfway), and walk him in.
- **Inside one set, change the angle with a move, not a cut:** a smooth dolly or arc of 0.6 to 1.2 s keeps the viewer
  oriented. Never cut to a reverse angle (more than 90 degrees around the subject). Check every frame of the camera
  path: a jump over **0.3 m or 15 degrees** in one frame that is not a planned cut in the shot list fails.
- **Eye-tracked camera for character storytelling:** in Blender or Three.js, add a `Track To` constraint (or damped
  look-at target) aimed at the character's **eye (`eyeball.R`) or upper chest**, with keyframed **Influence**:
  - Keep influence around `0.4 to 0.7` during close emotional reactions or dialogue.
  - Ramp influence down to `0.0` over 8 to 15 frames when a wide physical event (a cabin tipping over, a bridge
    collapsing) needs the whole set in frame.
- **No stiff camera:** a camera keyed in code is interpolated with a monotone cubic spline, never linear or linear mixed with an ease, and each channel turns back only at an extreme. Run `visualize-in-3d` `scripts/camera-smoothness.mjs` on the camera function before every preview; it fails on speed jumps and zigzags.
- **Smooth camera spacing:** never place camera keyframes 2 or 3 frames apart. Space camera keys at least **5 to 8
  frames apart** (or use critically damped springs / smoothstep curves) so the frame never stutters.
- **Frame named parts straight on:** when the voice names a technical part and pops up its 3D leader-line label, point
  the camera at it and yaw slightly so the part reads as a 3D solid and the label panel covers nothing. Hold the framing
  until the label fades out (1.5 to 2 s after the word); never start panning to the next beat while a label is still up.
- **Viewport Passepartout (`1.0`):** in Blender (`1080x1920` at `30 FPS`), set Camera `Passepartout` to `1.0` so everything
  outside the vertical 9:16 frame is blacked out while staging. Use `0.99` instead when you still need to select things
 outside the frame.
- **Why a move works (camera on a path, rebuilt and checked in Blender 5.2):**
  - **Orbit with a locked target = parallax.** Camera on a curve, aim at a separate target empty: the subject stays
    centred while ears, backpack and background slide across it, which is what reads as depth
 (, measured in our rebuild).
  - **Speed is a choice.** Default Bezier starts slow and stops slow; use it when the stop is the point. For shots cut to
    music, Linear on camera and target gives constant speed, so the flow is not broken at each cut
. Ease only the last key if the camera must settle
. Linear on the camera but Bezier on its target looks wrong: match them
.
  - **A bend needs a curve, not a third key.** Three linear keys give a harsh turn at the middle key; put the camera on a
    path with preview resolution 64 and keep the distance to the subject steady (no far, close, far)
.
  - **Motivated handheld.** A walking operator gives the motion its reasons: eye height about 1.7 m (gravity on), a slow
 steady push in, a pause, a fast pass, a settle. Record it by hand, then
    bake and smooth (about 30 smooths removed the jitter, 10x less in our test) instead of keying every pose
.
 - **Lens choice.** 20 mm for walk-through depth and a wide opening reveal,
 30 mm to get close to a single subject without leaving it; re-check the
    framing after any lens change, 85 mm cropped our subject hard. Clip Start 0.01 for close passes.
  - **Reveal by cut or by move.** Change shot with one camera and a second path whose influence swaps in one frame, instead
 of piling up cameras.
 - **Format.** 21:9 and 60 fps made the dolly feel cinematic and smooth (,
 ). Depth of field: focus on an object that is inside the frame, then lower
 the F-Stop.
  - Same move in three.js, Godot, Unity, Unreal: `use-3d-s

*(truncated for brevity)*

---


## Before And After
*Source: `logitsolutionsai` | signal=32.4*

Take the fictional example in [`examples/maya/`](examples/maya): Maya Okafor, an invented ceramicist, with 221 messages across a WhatsApp chat and a Slack workspace (all synthetic). Here is a message from her sealed test set, which the clone never saw, answered by her clone and by a bare model:

```text
them:   I am thinking of quitting social media for a month.
clone:  honestly yes do it
        fill the gap with stuff with no screens, bikes, trains, the coast
        report back on day 3 lol
bare:   Do it! I did two weeks last year and felt so much calmer. Just warn people so they know where to find you.
```

`selfclone test score` compares both with the replies Maya actually sent:

```text
Style match 89% (bare model 41%); your real held-out replies: 99%
```

| Step | What runs | What you get |
| --- | --- | --- |
| 1 | `selfclone ingest` | her 221 messages, with a wifi password, an email and a phone number scrubbed, and 20 of her replies sealed away as a test set |
| 2 | `selfclone fingerprint` | her habits: 98.9% of messages start lowercase, 6.6% end in punctuation, every contraction drops its apostrophe, median 9 words, and "u", "lol" and "ur" are her top shorthand |
| 3 | Claude reads the distill pack | [`maya-okafor-clone`](examples/maya/out/maya-okafor-clone), a skill whose every voice rule and opinion cites the message ids it came from |
| 4 | Two fresh subagents answer the 20 sealed prompts | one loads the clone skill, one has nothing |
| 5 | `selfclone test score` | the score above, and where the clone drifts: it laughs too often (60% of replies against her 27%) and always splits replies into several lines ([full report](examples/maya/workspace/report.md)) |
| 6 | `selfclone game` | a Can You Tell page where friends guess which reply is real |
| 7 | `selfclone voicecheck` | a voice match for any draft, and what to fix |
| 8 | `selfclone export` | [ready-to-paste files](examples/maya/out/maya-okafor-clone/export) for ChatGPT, a Claude Project, any system prompt and `AGENTS.md` |

`selfclone voicecheck` on a formal paragraph someone else wrote:

```text
Voice match 25% against Maya Okafor: Does not sound like you yet.
  Medium confidence: 53 words.
To sound more like you:
  - You start 100% of messages lowercase; this draft starts 1 of 1 line with a capital. Start in lowercase.
  - You use no semicolons; this has 1. Take it out.
  - Your typical reply is 17 words (9 in 10 are 30 or fewer); this draft is 53. Cut it down.
```

On voicecheck, her own 20 held-out replies score 100%, the clone's 86% and the bare model's 7%.

---


## Premium motion (P194–P237)
*Source: `sirioberati` | signal=32.3*

Use the hero effects on the one hero element of a board, not on everything.
| Board | For | Recipe |
|---|---|---|
| P195 Anticipation + overshoot | the one hero element | wind-up `x:-60, .25 s power2.in`, then `x:680, .7 s back.out(1.4)` |
| P196 Kinetic type | a punchline with numbers | `from {scale:2.2, y:-30, opacity:0, blur(8px)}, .35 s back.out(2)` on its word; 1-frame shake on the big hit; numbers biggest; whole block fades together |
| P197 Mask line reveal | a statement title | SplitText lines with mask, `yPercent:110`, stagger .15, .9 s power4.inOut; soft blue marker under the key line; exit upward the same way |
| P198 Odometer roll | a payoff number | digit strips roll through 0–9 twice and land, 1.4 s power3.out, .25 s apart left to right |
| P199 Scramble decode | a code-ish name | scrambleText 1.2 s, chars `#%&@$*+=01`, revealDelay .2; Mono; seeded glyphs |
| P200 Line draw + follow | "from here to there" | drawSVG 2.4 s power2.inOut + dot on motionPath; stops pop (back.out); one path per board |
| P201 Parallax layers | a slow sideways move | far 80, mid 200, near 380 px, 4.5 s; no scale, no zoom |
| P202 3D chrome title | hook or trailer title card | CSS preview; final pass Blender (title-sequence-3d) or Three.js with 3d-metal-material; tilt rotX 18→8, rotY −10→10, 4 s sine.inOut, shine `backgroundPosition 200% 0` |
| P203 Grain, leak, glitch | finishing looks | one look per piece, low strength; grain for texture, light leak for a warm transition, glitch only on a hard cut (RGB split + slice for 6 frames); from the HyperFrames catalog (`npx hyperframes catalog grain` / `light leak` / `glitch`) or shader-dev |
| P204 Grid wave | "many of something" | `scale:0, rotation:-45, back.out(1.7), .5 s, stagger {grid:[5,10], from:"center", amount:.6}`; leave the same way |
| P205 Squash + follow-through | a stamp or sticker landing | fall `y:-420, .5 s power2.in`; squash `scaleX 1.25 / scaleY .75, .08 s yoyo`; tag swings `elastic.out(1,.3)`; shadow grows; squash under 25 % |
| P206 Liquid metal blob | slow premium accent behind one label | border-radius morph `63% 37% 41% 59%/58% 63% 37% 42%`, rotation 60, 3 s sine.inOut yoyo forever; render via registry block or threejs-shaders |
| P207 SFX timing | placing sound | pop on the exact frame the element appears; whoosh starts ~.2 s before the move and peaks as it arrives; keep SFX under the voice; never on every element; rendered by HyperFrames on the audio clock |
| P208 Shape morph | "this turns into that" | morphSVG 1.2 s power4.inOut; colour follows; label swaps as it lands; same point count on every shape |
| P209 Card flip | before / after on one card | rotationY 180, 1 s power3.inOut; one flip per idea; don't flip back unless the story does |
| P210 Iris reveal | transition from what you point at | `circle(0% at X Y)` → `circle(80% ...)`, 1.1 s power4.inOut; ring pulses at the start point; never the centre by default |
| P211 Deck fan-out | "there are N of these" | `x:(i-2.5)*150, rotation:(i-2.5)*13, origin 50% 120%, stagger .05, back.out(1.3), .8 s`; hold, gather back |
| P212 Elastic snap | "these parts fit together" | dashed empty slots first; pieces fly in `y:-300, rotation:15, x random ±260, stagger .45, elastic.out(1,.5), 1.1 s` |
| P213 Scribble highlight | "look at this word" | loop drawSVG .9 s power2.inOut on the word, arrow .5 s, then a note; only on text and numbers, never faces |
| P214 Marquee ticker | all the tools / names in a trailer | two tilted bands, opposite directions, `xPercent:-50, 14 s, linear, repeat forever`; list doubled for a seamless loop |
| P215 3D carousel | a set of options | cards at `rotationY i*45`, origin `50% 50% -420px`; ring turns `-360, 8 s power2.inOut`; the camera never moves |
| P216 Mosaic dissolve | a reveal that feels built | dark grid tiles `scale .4, opacity 0, .4 s, stagger {each:.03, from:"random"}, power3.out`; seeded order |
| P217 Live cable | two things connected while they move | bezier rebuilt from node positions every update; accent dots flow along it |
| P218 Loader → done | it runs, then it's finished | spinner `rotation 1080, 2.6 s linear`, then mint disc pops (back.out(2)), tick draws .4 s, label swaps |
| P219 Chat + typing | talking to an agent | your bubbles from the right, replies from the left after a three-dot indicator (.8 s), reply `y 20, scale .9, back.out(2)`; each bubble on the word it's quoted |
| P220 Letter wave | one emphasised word held | SplitText chars `y:-70, rotation:-6, yo

*(truncated for brevity)*

---

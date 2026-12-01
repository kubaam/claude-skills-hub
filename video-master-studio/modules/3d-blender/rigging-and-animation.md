# 3d-blender — Rigging And Animation

> Consolidated best-of-all rules, numeric specs & code recipes (mined from `992` domain files across `61` repos).

## 8.B Character & illustration (budget idioms)
*Source: `EGSECDA` | signal=47.2*

#### B01 · 一枚絵カメラ — one-illustration multiplane
- **Look:** a single illustration feels like a camera move through space.
- **When:** every verse; the establishing shot of each section.
- **How:** split the illustration into 3–6 depth layers (sky, far city, mid props, character, foreground wires/grass). Codex can generate layers separately on transparent backgrounds. Parallax: offset_i = camOffset / z_i; scale_i = 1 + (camZoom − 1)/z_i. Slow push 1.00 → 1.08 over 8 bars with `sineInOut`; add K04 handheld at 0.2 %.
- **Beat:** the push speeds up 5 % on downbeats (ease in and out of a tiny kick) so the camera breathes with the music.

#### B02 · 線ゆれ — line boil
- **Look:** contours wobble subtly and discontinuously, like a drawing re-traced every other frame. The tegaki signature.
- **When:** always on for drawn layers; amplitude ×2 in emotional peaks; off for 3D renders unless they go through B11.
- **How:** re-seed a noise displacement every 2 or 3 frames (12 or 8 fps). The amplitude is small: 0.7–1.6 px at 1080p. Better still, apply it to the line layer only (codex can generate line and fill separately, or use a Sobel/threshold line extraction).
- **Beat:** switch to 8 fps (3s) in tired or dragging lines, 12 fps in energetic ones.

```glsl
uniform float uBoilFps;   // 12 (on 2s) or 8 (on 3s)
uniform float uAmpPx;     // 0.7..1.6 px @1080p
uniform float uFreq;      // noise frequency per px, ~0.015
void main(){
  float k = floor(uTime * uBoilFps);
  vec2 px = vUv * uRes;
  vec2 n = vec2(vnoise(px * uFreq + k * 17.13), vnoise(px * uFreq + vec2(91.7, 13.1) + k * 23.71)) - .5;
  fragColor = texture(uTex, vUv + n * 2. * uAmpPx / uRes);
}
```

#### B03 · ループ作画 — 2–3 frame loops
- **Look:** hair strands, a ribbon, heat shimmer or tears cycling through 2–3 drawings.
- **When:** held character shots (> 2 beats).
- **How:** generate 3 variants (codex: "same image, hair slightly shifted left / centre / right"), or fake them with B04 mesh-warp keyed at 3 poses. Play 1-2-3-2 (ping-pong) at 8 fps.
- **Beat:** loop period = 1 beat (4 drawings × 2.79 frames at 24 fps, rounded).

#### B04 · メッシュ変形パペット — mesh-warp puppet
- **Look:** a single illustration tilts its head, breathes and sways, Live2D-lite.
- **When:** singer performance shots (verses, choruses).
- **How:** WebGL: a textured grid (e.g. 24×36) whose vertices are displaced by weighted "bones" (head pivot at the neck, torso pivot at the hips); weights come from painted masks or radial falloff. Canvas2D fallback: per-triangle affine `drawImage` clipped to each destination triangle (expand 0.5 px against seams); ~200 triangles is fine offline. Head yaw as in メズマライザー's 5-point idea: eye and ear widths scale with `cos(yaw)`, features shift by `sin(yaw)·r`. Limit yaw to ±12° so a flat drawing doesn't break.
- **Beat:** head nods on downbeats (2° dip, spring back via B09); torso sways at bar rate.

```js
// Affine that maps source triangle s -> destination triangle d, as ctx.setTransform(a, b, c, d, e, f).
function triAffine(s, d) {
  const [[x0, y0], [x1, y1], [x2, y2]] = s, [[u0, v0], [u1, v1], [u2, v2]] = d;
  const den = x0 * (y1 - y2) + x1 * (y2 - y0) + x2 * (y0 - y1);
  const a = (u0 * (y1 - y2) + u1 * (y2 - y0) + u2 * (y0 - y1)) / den;
  const c = (u0 * (x2 - x1) + u1 * (x0 - x2) + u2 * (x1 - x0)) / den;
  const e = (u0 * (x1 * y2 - x2 * y1) + u1 * (x2 * y0 - x0 * y2) + u2 * (x0 * y1 - x1 * y0)) / den;
  const b = (v0 * (y1 - y2) + v1 * (y2 - y0) + v2 * (y0 - y1)) / den;
  const dd = (v0 * (x2 - x1) + v1 * (x0 - x2) + v2 * (x1 - x0)) / den;
  const f = (v0 * (x1 * y2 - x2 * y1) + v1 * (x2 * y0 - x0 * y2) + v2 * (x0 * y1 - x1 * y0)) / den;
  return [a, b, c, dd, e, f];
}
```

#### B05 · まばたき・呼吸 — blink and breath
- **Look:** the living minimum.
- **When:** any character hold.
- **How:** blink every 2.5–5 s (seeded) using open / half / closed / half / open drawings on frames 1, 1, 2, 1 (24 fps). Breath: shoulders and chest scale y 1.000 → 1.008 at 0.2–0.3 Hz. Never blink during a キメ close-up; a stare is stronger.
- **Beat:** blinks may land on phrase ends (a "listening" blink).

#### B06 · 口パク — lip flaps
- **Look:** 3 mouth shapes (closed, half, open) switching with the vocal.
- **When:** medium shots of the singer only; close-ups use held expressions.
- **How:** drive from the centre-channel 300–3500 Hz envelope (`analysis/asr/center16k.wav` exists), with hysteresis and a 2-frame minimum hold. Open 1 frame early.
- **Beat:** vocal-driven, not beat-driven.

```js
// env: per

*(truncated for brevity)*

---


## Acting Principles (from 2026-11-06 gap study, `references/reports/acting_gap.md`)
*Source: `fahniazz` | signal=41.8*

**Reference numbers (measured):**
- 2-3 body keys/second on acting lead
- Lean-ins ~28° in 4 frames
- ~28% overshoot, then hold
- Arm reach 1.5 W
- ~3.7 expression swaps/second on speaker
- Falls rotate to 85° over 12 f, then dust + flying hat
- **No body squash**

**Key curves (cast.ts) — NEVER use `smooth()`:**
- `hit(n, d=4, os=0.28, s=8)` — fast out, 28% overshoot, then hold
- `keys(f, [[f0,v0], [f1,v1], ...])` — chains hit() keys
- `pulse(n)` — one-shot accent that swings back

**stand() options:**
- `lean` — whole-body lean in degrees (upper body turns at hips, knees push other way)
- `armRaw: true` — armK already eased with hit(), may overshoot
- `talkBeat: <line>` — head nods on every word onset with dip before, head tilt changes every 3 words

**Swap pop:** 1.5% squash, 2% stretch, 3° roll pulse (no body squash in reference)

**Toon arms:**
- `point` = real reach (hand lands ~1.5 W from torso)
- New kinds: `reach`, `shrug`

**Body rules:**
- Act with whole body, not just face: shock throws torso back, sadness drops shoulders, anger leans in
- Every body action = 3 stages: anticipation (3-6 f opposite), action, follow-through/settle (overshoot then rest)
- Nobody is ever frozen (user rule 2026-11-10, overrides the old "Idles: none"): background figures breathe, sway and tip their heads (cast.ts stand(), automatic); they cheer, wave or hop only inside cue windows taken from words.json, time-offset so the crowd is never uniform.
- Acting layer in rail cast.ts (monalisa f852323): hit() has a 3 f, 7 % anticipation before every key; arms given armK default to armRaw (keep the overshoot); a ghost pass (world.ts runs stage() 2 f earlier) gives each person their angular speed, from which hats/hair/curl drag up to 6 deg behind (FrontOpts/SideOpts.drag) and the card stretches up to 3.5 %; talkers beat their held pose on every word, empty hands open a new gesture every 3 words; Opt.laugh = shoulders bounce every 5 f; expression "aha" = brows shot up. Bridge/palace have the toon side (drag, aha) but not the cast layer.
- One distinct silhouette per lead (hat, posture, colour) readable from wide
- Push expressions past natural — mild faces vanish at phone size
- **Acting line per shot (write it in the shot plan before animating, 2026-11-16):**
  ```
  SHOT 07 (2.1 s) "the whole court laughed"
    thought:      what the character knows or wants right now (one line)
    anticipation: eyes/brows move first, ~4 f before the head or body
    action:       the main move lands ON the stressed word (frame from words.json)
    hold:         ~10 f on the result so it reads, idle keeps running (never frozen)
  ```
  Every move starts with a look: eyes lead, then head, then body. No move without a thought behind it. Mouth/expression
  accents go on stressed words. This adds a "think first" beat; the never-frozen idle rule still wins.
- **Physics timing (falls, drops, throws):** free fall t = sqrt(2h/g). At 30 fps and real scale: 10 cm ≈ 4 f,
  30 cm ≈ 7-8 f, 1 m ≈ 14 f, 2 m ≈ 19 f. Ease-in (accelerate), contact on one exact frame, the hit SFX on that frame.
  Slower reads as floaty; only slow it on purpose (comic hang, slow-mo beat) and say so in the plan.

**Face v3 — the channel's face language (rail toon.ts, `FACE_V3 = true`; approved 2026-11-11 from monalisa):**
- Parametric `V3: Record<Expr, FaceV>` replaces the fixed eye/mouth kinds. Per eye: upper lid 0..1, lower lid / cheek line,
  pupil size, look; brows per side `[inner, outer]` (clamped -8..+12u, forehead band); mouth `{w, c curve, tilt, open,
  round, teeth 0/1 band/2 gritted, tongue, wave, lick}`; fx sweat / tears / ticks. Pairs index [back, front].
- Six house rules: (1) deadpan baseline; (2) the upper lid tilts with the brow; (3) brows travel far and may be uneven;
  (4) white eyes only at peaks, pupil size carries it; (5) mouths never symmetric except deadpan; (6) a real smile has
  a cheek line under the eye (FACS AU6).
- Talking keeps the expression: the mouth opens to max(open, 0.12 + 0.5·TALK) on its own curve, no swap to "o".
- 41 names: the 26 v2 names (scene files unchanged) + skeptic, determined, sheepish, awe, disgust, fake_smile, smug,
  bored, confused, fear, terror, cry, furious, joy, idea. Tune values in V3 only; `FACE_V3 = false` gives v2 back.
- Reference sheet + mixer (prints a FaceV line): https://claude.ai/artifact/8MwLeEkddyFV2vtckrzALa
- Bridge/palace still draw v2 (older face code; port by hand when a short uses them).
- **Expression morph (added

*(truncated for brevity)*

---


## 7. Animation (shots, low-res QA)
*Source: `Harishisonline` | signal=41.8*

Read `references/CLEAN_ANIMATION.md` (the shot grammar and the EP2 post-mortem) and copy patterns from
`kit/templates/EP2_poor_boy_school_shots.py` and `examples/EP3_friend_secret/shots*.py`. Write `<ep>/shots.py`:

```python
from shotkit import *                     # Video, @S(id, word_a, word_b, desc) keyed to words.json indices
from rbx.shotlib import *                 # frame_on, hold, kneel_down, belly_laugh, crowd_laugh, game_screen, appear, car_door, seat_and_type, ...
from rbx import props3 as P3, cast, motion as mo, acting, qa, look
V = Video(__file__); install_snaps()
```
Helpers go **above** the `@S` decorator line, or the decorator swallows them. `V.shot(i, t0, t1, desc)(fn)` takes a zero-arg fn.

The grammar that makes it look clean (each rule fixed a mistake the channel owner caught in a posted video):
- **Cut each beat into simple shots** like the reference reels: MCU to the lens, OTS/POV, a straight-on readable insert, the
  aftermath. Hide big transitions in the cut (a car exit is three cuts: door opens, feet land, stands - never a float).
- **Frame by measurement:** `frame_on(chars, t0, t1, shot="mcu"|"med"|"cowboy"|"full")` for every character shot. A cut-off
  main character is a failure; a background kid's head at the edge can be fine.
- **Contact by construction:** `hold(ch, prop, ...)` puts the fists on the prop and the prop under the fists every frame;
  `P3` props carry grips (+X is the holder's left). Sit before the shot, never during it. Hands touch sleeves and props they
  interact with (`qa.touch`).
- **Acting:** `belly_laugh`/`crowd_laugh(target=...)` keep heads on the target (laughing kids "dancing" or looking away
  was a real complaint); `kneel_down` instead of a pose snap; heads down means head down, not turned away.
- **Readable props and screens:** phone/app/game screens are real UI images straight-on and big, never a number on a slab.
- **Camera and motion follow `references/DRIPDYL_STYLE_GUIDE.md`** (per-beat camera recipes with real `cams.py`
  calls, framing, focus, blur, motion density, pre-render pass/fail checklist; Gemini-written, checked against the code).
  EP4 root causes: 31 of 34 cameras were `frame_on` straight-on (pitch 4, 35 mm, 6 % push, f/2.8 focused between
  characters), 25 of 69 shots idle-only and 1 `strike()` in 96 s, shutter 0.5 on every shot including frame 0.
  **Kit v5 (2026-11-17) makes the fixes the defaults:** `frame_on` alternates +/-22 deg yaw, pitch -4, 45 mm, 15 % push
  from frame 1, f/2.8 solo / 5.6 two-shot, focus on `chars[0]`'s head; motion blur is off unless a shot calls
  `look.motion_blur(0.35-0.5)` (whips, crash zooms, throws, runs); `mo.strike(ch, t, pose, **mo.SNAP)` for comedy hits.
  You still choose: pass only the active character(s) to `frame_on`; use the beat recipes (crash_zoom, whip_pan, dutch,
  impact_shake, run_follow, hero_low, ots) for at least a third of the shots and always for the hook; key a strike, turn
  or gesture every 0.5-0.7 s; idle-only shots at most 15 % and never two in a row.
- **Smooth like the winners (apply and judge on the contact sheet):** no linear keys - ease in-out for moves, overshoot
  ease-out for pops and reactions, ease-in for falls; 2-3 frames of anticipation before jumps, throws, kneels and pick-ups;
  snap into an impact or shock pose in 3-6 frames and hold 8-12 frames with tiny drift; 5-10 deg torso/shoulder counter-
  rotation and head tilt on every pose (Gemini: our upper bodies stay "squared off"); 3/4 low or high angles for reactions
  instead of flat eye-level mediums; the camera always alive (5-8 % eased push-in on every static shot, whip pans or
  match-cut zooms between places); face swaps stepped, 1-2 frames **before** the sound, shock/anger/laugh mouths 20-30 %
  bigger, each big face swap with a head tilt or shoulder pop; motion blur only on fast flights, projectiles and whips,
  never on holds or frame 0; cuts every 0.5-2.5 s (ours already average ~1.4 s: 69 shots in 96 s). Overlays that carry
  the premise: floating counters, comic starbursts ("STRIKE THREE!"), phone pop-ups, sweat drops, "!" and hearts. Keep
  in-world UI in the top 60 % so captions never collide with it. 60 fps is a test (render cost doubles), not a default.
  Indoor and night scenes: test +10-15 % exposure at look-dev so characters pop on a phone (Gemini); the person decides.
- **Prop contact:** Gemini saw props hovering in front of flat hands (EP4 books, keyboard, paycheck; EP3 handshake, phone,
  money bag). U

*(truncated for brevity)*

---


## 3. Topic and script (gate: script + title)
*Source: `Harishisonline` | signal=38.8*

If the person did not name a topic, propose 3 one-line premises tied to the research or the catalogue and let them pick.
Then write the script. The model for structure and density is `examples/EP3_friend_secret/SCRIPT_AND_PLAN.md`
(and EP2's). What makes these work:

- **Script v3 (kit v6.0, VIRAL_V6 section 1; gate `python3 tools/script_lint_v3.py <ep>/script.txt [--tier lite]` = 0
  FAIL):** measured on 6 viral transcripts (16-34M views) vs ours. The real gaps are length (viral 549-708 words, ours
  ~330), a "Then one night / Last Friday at sunset" trigger (6/6 viral, 0/3 ours), "You see," / "The rule is simple."
  mechanics (5/6), "Me? I'm 12, and ..." / "My name is X, and ..." (4/6), a clock (6/6), flowing told-to-a-friend
  sentences joined with and/so/but (3.9-6.7 per 100 words) and fewer 1-3-word fragments (dripdyl 9-11 %, ours 30-49 %).
  Order: rule -> "You see," mechanics + a sound word -> 4-6 named/numbered world examples as little chain reactions ->
  "Me?" + proof -> my person with a planted detail -> trigger -> fast chain reaction + clock -> the narrator uses the
  rule's loophole -> the planted detail pays off -> 3-12-word wry last line, hard cut.
- **Length by format and tier (owner 2026-11-19, kit v6.0; numbers in `FORMATS.json` in_this_world.tiers):**
  In-this-town **full** 100-165 s (450-720 words, like the giants) and **lite** 60-78 s (250-340 words, for volume and
  experiment E2); Blox City 90-120 s (300-370 words). (Superseded: 80-120 s, 2026-11-18.) **Long videos**
  are ~20-minute compilations of videos already on the channel (2 a week, no new animation, built from finished
  `out/final.mp4` files; YouTube long-form watch hours count toward YPP separately from Shorts views). Kit v5.1 delivers
  ~3.8-4.2 words/s for In-this-town (TEMPO 1.12, 0.24 s meme pauses). Write `story.json` with
  `"format"` (`in_this_town` / `blox_city`), `"tier"` (`short`; `long` = compilation) and `"hook_word"` (the twist word that must land
  by 2.5 s); the kit reads them. Count words with a script, don't guess; if over the tier, cut pauses first, then a line.
- **Hook = the whole promise in one breath:** "I told my best friend one secret. By lunch, the whole school knew. And he
  got paid for it." The viewer decides in two seconds.
- **One line = one beat**, each beat a picture the camera can show. Concrete, visual details (a duck night-light, a shoe
  with a hole a pencil fits through) carry the story and become the props and callbacks.
- **Character voices on quoted lines (owner 2026-11-19, replaces "narrator reads everything"):** 1-6 short quoted
  lines per Short, written `{grandma} "Nico, sweetie!"` in `tts_script.txt`, voices mapped in `audio/voices.json` (ids
  only from the ElevenLabs voice list, shown to the owner).
- **Meme SFX marks** `[RECORD SCRATCH]`, `[BRUH]`, `[FAHHH]`... sit after a full stop, in a word gap, never on a word.
  Plan 15-20 per episode, but at most 8 get a pause (0.24 s); the others play in word gaps with `"no_pause": true` in
  `meme_cues.json`. They are never spoken.
- **Reversal + callback:** the wronged kid wins by character, not revenge, and the last story line returns to the opening
  object ("The hole still fits a pencil." / "half my class ordered duck night-lights").
- **What to make: `references/VIRAL_PLAYBOOK.md`.** Premises from the 7 families scored 1-5 on mute test, 3x
  escalation, buildable with the kit, reverse-rule climax and shareability; propose only premises at >= 20/25 (show the
  score on the white card), with a personal stake + clock early and a visible counter when the rule has a number. Write
  with its beat template (template B stretched to 80-120 s; template A 45-60 s and the 35-45 s "lite" format are not
  used for now - owner 2026-11-18), its first-sentence formulas and its ending formulas. Check COMPETITORS.md so a
  premise is not a recent hit (copy mechanisms, never premises, titles or characters).
- **Hard idea criteria (owner 2026-11-19), all four or the premise is dropped:** the rule is about something everyone has
  or does (your first word, your laugh, your last meal - never "I'm a sock"); a friend or family member is at stake; a
  visible counter or clock; a twist that pays off the rule. Then the 20/25 score.
- **In-this-town = the 12 beats (owner 2026-11-19, Crealix formula, matches our template):** 1 the rule in one line ->
  2 how it works, with visible details -> 3 a small case and a huge one -> 4 the legend (one crazy thing that once
  happe

*(truncated for brevity)*

---


## scramble-reveal
*Source: `heygen-com` | signal=33.3*

import { CatalogDetail, CatalogSlot } from "/snippets/catalog-detail.jsx";
import { InstallCommand } from "/snippets/install-command.jsx";

<div className="hf-ve-static-head not-prose">
  <h1>Scramble Reveal</h1>
  <p>A deterministic hacker-style text reveal that cycles fixed glyph rows and locks the target string from left to right.</p>
</div>

<CatalogDetail
  previewSrc="/public/catalog/components/scramble-reveal.json"
  compositionId="scramble-reveal"
  compositionSrc="compositions/components/scramble-reveal.html"
  title="Scramble Reveal"
  variables={[{"id":"text","type":"string","role":"content","label":"Text","description":"Target string that resolves from deterministic wrong glyphs.","default":"HYPERFRAMES"},{"id":"accent","type":"enum","role":"style","label":"Accent","description":"Color used by the text, prefix, and optional terminal frame.","default":"green","options":[{"value":"green","label":"Green"},{"value":"blue","label":"Blue"},{"value":"violet","label":"Violet"}]},{"id":"style","type":"enum","role":"style","label":"Style","description":"Terminal frame or clean text-only presentation.","default":"terminal","options":[{"value":"terminal","label":"Terminal"},{"value":"clean","label":"Clean"}]},{"id":"exit","type":"enum","role":"timing","label":"Exit","description":"Optional departure. Default none: the locked string holds until the frame cuts.","default":"none","options":[{"value":"none","label":"None"},{"value":"fade","label":"Fade"},{"value":"up","label":"Up"}]}]}
  meta={{"category":"Typography & Text","badge":"Stable","codeLines":289}}
  attribution={{"path":"registry/components/scramble-reveal","tags":["motion-primitive","text-effects","scramble","reveal","deterministic"]}}
  hasCode
  rawUrl="https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry/components/scramble-reveal/scramble-reveal.html"
>

<CatalogSlot slot="code">

```html scramble-reveal.html
<!doctype html>
<!--
  scramble-reveal: HyperFrames video primitive (text effects / reveal)

  A target string begins as deterministic wrong glyphs, then resolves one
  character at a time from left to right. Every visible frame comes from one
  fixed-seed LCG table built before the timeline is registered.

  Variables:
    - text (string, default "HYPERFRAMES"): the target string.
    - accent (green | blue | violet, default "green"): text and frame color.
    - style (terminal | clean, default "terminal"): optional terminal frame.
    - exit (none | fade | up, default "none"): optional departure.

  Envelope, fixed IN and OUT with elastic HOLD only:
    IN_BASE  = 1.65s, curved arrival and the complete left-to-right lock
    HOLD     = max(0, D - IN - OUT), subtle drift followed by 0.30s stillness
    OUT_BASE = 0.45s departure when exit is fade or up, 0s when exit is
               none (the default: the locked string holds until the cut)
    If D is shorter than IN_BASE + OUT_BASE, IN and OUT compress together.
    The timeline is never time-scaled.

  Determinism: frameTable is computed exactly once during synchronous
  timeline construction from fixed LCG seed 0x27c0ffee. Timeline sets only
  read authored rows from that table, so repeated or reverse seeks produce
  the same string for the same time.

  Mount contract: the runtime clones only this template. #root fills the host
  box, establishes the container query basis, has no data-width or data-height,
  and registers one paused timeline under the literal scramble-reveal key.
-->
<html
  lang="en"
  data-composition-id="scramble-reveal"
  data-composition-duration="3"
  data-composition-variables='[
    { "id": "text", "type": "string", "role": "content", "label": "Text", "description": "Target string that resolves from deterministic wrong glyphs.", "default": "HYPERFRAMES" },
    { "id": "accent", "type": "enum", "role": "style", "label": "Accent", "description": "Color used by the text, prefix, and optional terminal frame.", "default": "green", "options": [{ "value": "green", "label": "Green" }, { "value": "blue", "label": "Blue" }, { "value": "violet", "label": "Violet" }] },
    { "id": "style", "type": "enum", "role": "style", "label": "Style", "description": "Terminal frame or clean text-only presentation.", "default": "terminal", "options": [{ "value": "terminal", "label": "Terminal" }, { "value": "clean", "label": "Clean" }] },
    { "id": "exit", "type": "enum", "role": "timing", "label": "Exit", "description": "Optional departure. Default none: the locked string

*(truncated for brevity)*

---


## Tested demo
*Source: `qualixar` | signal=31.2*

This is the look from `art-forms/looks-toon.js`, which `tests/art_forms/check_looks.mjs` draws in a real browser: it must paint, change over time, and give the same pixels when the same time is drawn twice. View it: open `art-forms/gallery.html?look=brick-toy` through a local server. The helpers it calls (`held`, `frameOf`, `jit`, `hash`, `grain`, `prog`, the easings) are at the top of `art-forms/looks.js`. Take the technique, not the picture.

```js
  'brick-toy': { kind: '2d', fps: 12, draw(g, t, W, H) {
    // everything built from studded plastic bricks on a baseplate: bricks drop in one at a time, each with its studs, a bright edge and a glossy highlight, drawn on twos
    const ts = held(t, 12), sky = g.createLinearGradient(0, 0, 0, H); sky.addColorStop(0, '#dbe9fb'); sky.addColorStop(1, '#f6f9ff'); g.fillStyle = sky; g.fillRect(0, 0, W, H); g.lineJoin = 'round';
    const base = [iso(0, 0, 0), iso(12, 0, 0), iso(12, 10, 0), iso(0, 10, 0)];
    polyFill(g, [iso(0, 10, 0), iso(12, 10, 0), iso(12, 10, -0.35), iso(0, 10, -0.35)], '#1f7a3c', 'rgba(0,0,0,.35)', 1.2); polyFill(g, [iso(12, 0, 0), iso(12, 10, 0), iso(12, 10, -0.35), iso(12, 0, -0.35)], '#17602f', 'rgba(0,0,0,.35)', 1.2); polyFill(g, base, '#2e9b4f', 'rgba(0,0,0,.35)', 1.2);
    for (let i = 0; i < 12; i++) for (let j = 0; j < 10; j++) stud(g, i + 0.5, j + 0.5, 0, '#2e9b4f', 0.4);
    const WH = '#f4f1ea', CR = '#f2d9a0', RD = '#d6342a', BL = '#2f6fdf', YL = '#f5c518', BR = '#7a4a22', GR = '#2e9b4f', DK = '#2a2a33', list = [];
    for (let z = 0; z < 4; z++) { const c = z % 2 ? CR : WH; for (const x of [2, 4, 6]) { list.push([x, 6, z, 2, 1, z < 3 && x === 4 ? BR : (z === 1 || z === 2) && x === 6 ? BL : c]); list.push([x, 3, z, 2, 1, c]); } list.push([2, 4, z, 1, 2, c], [7, 4, z, 1, 2, c]); }
    for (const x of [2, 4, 6]) list.push([x, 3, 4, 2, 4, RD]); for (const x of [3, 5]) list.push([x, 3, 5, 2, 4, RD]); list.push([4, 3, 6, 2, 4, RD], [6, 3, 5, 1, 1, YL], [6, 3, 6, 1, 1, YL]);
    for (let z = 0; z < 3; z++) list.push([10, 1, z, 1, 1, BR]); list.push([9, 0, 3, 3, 3, GR], [9, 1, 4, 2, 2, GR], [9, 1, 5, 1, 1, GR]);
    list.push([1, 8, 0, 1, 1, YL], [1, 8, 1, 1, 1, RD], [1, 8, 2, 1, 1, YL], [1, 8, 3, 1, 1, DK], [3, 8, 0, 2, 1, BL], [3, 8, 1, 1, 1, YL]);
    list.map((b, i) => ({ b, i, st: 0.1 + i * 0.075 })).sort((a, b) => (a.b[0] + a.b[3] + a.b[1] + a.b[4]) - (b.b[0] + b.b[3] + b.b[1] + b.b[4]) || a.b[2] - b.b[2]).forEach(({ b, st }) => {
      const k = prog(ts, st, 0.4); if (k <= 0) return; const drop = (1 - easeOut(k)) * 6, [gx, gy, gz, w, d, col] = b;
      g.save(); g.translate(0, -drop * ISO.bh); g.globalAlpha = clamp(k * 3); brick(g, gx, gy, gz, w, d, col); g.restore();
    });
  } }
```

To use a look in a HyperFrames composition, drive it from the timeline the way `references/threejs.md` shows: a paused GSAP timeline tweens a plain object's `t` from 0 to the duration with `ease: "none"`, and `onUpdate` calls `draw` with that `t`. Vendor GSAP and three.js into the project first.

---


## Characters and props from GLB files
*Source: `ww-w-ai` | signal=28.8*

A film can load models instead of building everything from primitives in the page: characters
you model yourself in Blender, and free props, scenery and lighting from asset libraries.

**Modelling in Blender by script.** Blender runs headless: `blender --background --python make.py`
builds meshes, an armature and actions, exports a GLB (`bpy.ops.export_scene.gltf`, format
`GLB`, `export_animation_mode="ACTIONS"`) and renders EEVEE preview stills — confirmed on an
Apple M2 with Blender 5.2, about a minute per character including previews. Use this only
when the local Blender probe passes. Otherwise use existing GLBs or build geometry and
animation in Three.js; no Blender installation is needed. Things that cost a build to learn:

- **Look at the preview stills before the film uses a model.** Shape, proportion and whether a
  pose reads are judgments only a picture answers; render front and three-quarter stills of each
  action and fix the script until they read. Judge colour later, in three.js ("The cast stage").
- **Weight rigid parts to one bone each** (a vertex group per part, weight 1.0) when a character
  is assembled from separate primitives. Automatic weights fail on disconnected pieces. Rigid
  pieces cannot fold, so they never tear into flaps.
- **A skin-blended (welded) body has its own traps.** A colour border inside a blend band tears
  into flaps, so put colour borders on piece borders. A blended shoulder stretches the torso side
  in raised poses and would need corrective shapes. Decimating a remesh makes slivers; set the
  triangle budget with the remesh voxel size instead. Metaballs shrank some parts and left others
  floating.
- **Author bone rotations about world axes**, converted into the bone's rest frame
  (`rest⁻¹ · R · rest`). A bone's local axes depend on its direction and roll; keying a guessed
  local axis sent a waving arm behind the head.
- **Key a vertical root bone's offsets on its local Y.** A bone pointing up has local Y = world up
  and local Z = world −Y. Offsets keyed on local Z slid seated characters backward instead of
  lowering them.
- **Split a head turn, nod or tilt between the neck and head bones** (about 40/60), so it reads
  soft.
- **Check every gesture pose against the head** from the film's own camera angles. Big gestures
  come from the shoulder with a modest elbow. A raised arm can hide behind a big head at
  three-quarter view; stage waves toward the camera.
- **Name nodes with underscores.** GLTFLoader strips dots from node names (`hand.R` becomes
  `handR`). Sockets, faces, props and sub-nodes named with underscores keep their names.
- **One action per clip, `use_fake_user = True`**, then export with animation mode `ACTIONS`;
  every action becomes a named clip in the GLB.
- Build one parameterized script (species, colours, clothes) when a film needs several
  characters: they share proportions and one skeleton, so every clip works on all of them.

**Props, sets and cloth.** Build them in the same generator, sized to the cast:

- **Size hand props to the character's hands**, not to real size, and bake the scale into the
  meshes in the generator.
- **Scale sets to the characters** (a door fits the character), with one factor per set, not to
  real-world size. Record the factor in the contract.
- **A seated character's origin sits on the seat top**, and the sit clips drop the root by a fixed
  amount so the body rests there. Record each seat's top height.
- **Moving sub-parts** (a door leaf, a hanging board, clock hands, a bell) are child nodes with
  their origin at the pivot. Model a stream or rope one unit long along its axis, so its scale
  equals its length.
- **An accessory worn only in some scenes** is a separate node, hidden by default and switched per
  scene.
- **Cloth over a posed character** (a blanket): drape the sheet over the character's real posed
  vertices in the generator, and store the second state as a morph target driven from `t`. Between
  the draped poses the body can poke through ("Covers and soft bodies: nothing pokes through").

**Free assets.** Prefer CC0 (Kenney, Quaternius, Poly Haven HDRIs); CC-BY is fine with its
credit line in the film's credits; never NC. Verify the licence on the source page, record each
asset's source URL and licence in `FILM.md`, and keep the look consistent with your own models —
mixed styles (blocky props next to smooth characters) read as a collage; render a test still
before committing to a set. Restyle downloa

*(truncated for brevity)*

---


## 2.3 No state persistence between execute_blender_code calls
*Source: `RobLe3` | signal=28.6*

**Problem**: We assumed we could spread one workflow across multiple `execute_blender_code` calls and pass Python variables between them.

**Reality** (verified at `addon.py:421-436`):
```python
def execute_code(self, code):
    namespace = {"bpy": bpy}        # ← FRESH NAMESPACE EACH CALL
    capture_buffer = io.StringIO()
    with redirect_stdout(capture_buffer):
        exec(code, namespace)
    return {"executed": True, "result": capture_buffer.getvalue()}
```

**Implications**:
- Python variables defined in call N **DO NOT EXIST** in call N+1
- Only `bpy` is provided; everything else (json, math, mathutils) must be re-imported each call
- **bpy.data persists** (it's the global Blender state) — so we identify objects by `bpy.data.objects['Name']`, not by Python variable
- **Output capture is via stdout** — to inspect results, our code must `print(json.dumps(info))`, then Claude parses the stdout from the tool result

**Correct pattern**:
```python
# Call 1 — create object
import bpy
curve_data = bpy.data.curves.new('GEO-lens-right', 'CURVE')
# ...
print("created:GEO-lens-right")    # ← signal back via stdout

# Call 2 — operate on it
import bpy   # MUST re-import even though it was imported in call 1
obj = bpy.data.objects['GEO-lens-right']   # ← identify by name
# ...
print(f"verts:{len(obj.data.vertices)}")
```

This means our code generators must:
1. Always emit complete, self-contained code blocks
2. Use stable `bpy.data.objects['name']` references, not Python variables
3. Print output as structured strings (JSON in stdout) for Claude to parse

---

---


## Tested demo
*Source: `qualixar` | signal=28.2*

This is the look from `art-forms/looks-toon.js`, which `tests/art_forms/check_looks.mjs` draws in a real browser: it must paint, change over time, and give the same pixels when the same time is drawn twice. View it: open `art-forms/gallery.html?look=pop-up-book` through a local server. The helpers it calls (`held`, `frameOf`, `jit`, `hash`, `grain`, `prog`, the easings) are at the top of `art-forms/looks.js`. Take the technique, not the picture.

```js
  'pop-up-book': { kind: '2d', fps: null, draw(g, t, W, H) {
    // an open book seen at an angle: the right page swings open, then layered card pieces stand up off the pages, each with a fold shadow, a card edge and a shadow on the page
    const open = easeInOut(prog(t, 0, 1.2)), X0 = 480, FW = 400, BW = 340;
    const P = (side, u, v, ox = 1) => [X0 + side * u * (FW - (FW - BW) * v) * ox, 472 - v * 270];
    g.fillStyle = '#cdb48a'; g.fillRect(0, 0, W, H); const wood = g.createLinearGradient(0, 0, 0, H); wood.addColorStop(0, 'rgba(255,255,255,.18)'); wood.addColorStop(1, 'rgba(90,60,20,.2)'); g.fillStyle = wood; g.fillRect(0, 0, W, H);
    ell(g, 480, 490, 470, 36, 'rgba(60,35,10,.3)');
    polyFill(g, [[X0 - FW - 16, 484], [X0 + FW + 16, 484], [X0 + BW + 20, 188], [X0 - BW - 20, 188]], '#7a1f2b', '#4a1019', 3);
    const rx = Math.cos(Math.PI * (1 - open)), page = (side, ox) => polyFill(g, [P(side, 1, 0, ox), P(side, 0, 0), P(side, 0, 1), P(side, 1, 1, ox)], '#f6efdc', '#b8a97f', 2);
    page(-1, 1); page(1, rx);
    const sp = g.createLinearGradient(X0 - 50, 0, X0 + 50, 0); sp.addColorStop(0, 'rgba(60,40,20,0)'); sp.addColorStop(0.5, 'rgba(60,40,20,.38)'); sp.addColorStop(1, 'rgba(60,40,20,0)'); g.fillStyle = sp; g.fillRect(X0 - 50, 200, 100, 276);
    const pieces = [
      [1, 0.5, 0.96, 330, 150, 1.0, (w, h) => { polyFill(g, [[-w / 2, 0], [-w / 2, -h * 0.55], [-w * 0.25, -h * 0.9], [0, -h * 0.7], [w * 0.25, -h], [w / 2, -h * 0.6], [w / 2, 0]], '#7cc576', '#3f7a45', 3); }],
      [-1, 0.5, 0.96, 120, 190, 1.1, (w, h) => { ell(g, 0, -h * 0.6, w / 2, w / 2, '#ffd23f', '#c99a0f', 3); g.strokeStyle = '#c99a0f'; g.lineWidth = 3; path(g, [[0, -h * 0.1], [0, 0]], false); g.stroke(); }],
      [1, 0.45, 0.62, 160, 150, 1.5, (w, h) => { polyFill(g, [[-w / 2, 0], [-w / 2, -h * 0.7], [w / 2, -h * 0.7], [w / 2, 0]], '#e8a0a0', '#9a5a5a', 3); for (const d of [-1, 1]) { polyFill(g, [[d * w * 0.5 - 22, -h * 0.7], [d * w * 0.5 - 22, -h], [d * w * 0.5 + 22, -h], [d * w * 0.5 + 22, -h * 0.7]], '#d98a8a', '#9a5a5a', 3); polyFill(g, [[d * w * 0.5 - 28, -h], [d * w * 0.5, -h * 1.28], [d * w * 0.5 + 28, -h]], '#4a5fb5', '#26346d', 3); } for (let i = -3; i <= 3; i++) g.fillRect(i * 18 - 6, -h * 0.7 - 9, 12, 9); polyFill(g, [[-18, 0], [-18, -h * 0.38], [0, -h * 0.5], [18, -h * 0.38], [18, 0]], '#5a2f1a', '#2a140a', 3); }],
      [-1, 0.5, 0.5, 130, 120, 1.8, (w, h) => { polyFill(g, [[-w / 2, 0], [-w / 2, -h * 0.6], [w / 2, -h * 0.6], [w / 2, 0]], '#f4e3b0', '#a89458', 3); polyFill(g, [[-w * 0.62, -h * 0.6], [0, -h * 1.05], [w * 0.62, -h * 0.6]], '#c0392b', '#7a1f18', 3); polyFill(g, [[-10, 0], [-10, -h * 0.34], [10, -h * 0.34], [10, 0]], '#5a2f1a'); }],
      [1, 0.8, 0.34, 70, 130, 2.1, (w, h) => { g.fillStyle = '#8a5a2b'; g.fillRect(-7, -h * 0.5, 14, h * 0.5); ell(g, 0, -h * 0.72, w * 0.55, h * 0.3, '#2e9b4f', '#1b6b32', 3); }],
      [-1, 0.25, 0.12, 60, 80, 2.4, (w, h) => { g.strokeStyle = '#2e9b4f'; g.lineWidth = 4; path(g, [[0, 0], [0, -h * 0.7]], false); g.stroke(); ell(g, 0, -h * 0.8, 16, 16, '#ff6b8a', '#a8334f', 2); }],
      [1, 0.3, 0.1, 60, 90, 2.6, (w, h) => { g.strokeStyle = '#2e9b4f'; g.lineWidth = 4; path(g, [[0, 0], [0, -h * 0.7]], false); g.stroke(); ell(g, 0, -h * 0.8, 16, 16, '#ffd23f', '#a87f0f', 2); }],
    ];
    pieces.sort((a, b) => b[2] - a[2]).forEach(([side, u, v, w, h, st, draw]) => {
      const k = clamp(overshootK(prog(t, st, 0.55))); if (k <= 0.001 || open < 0.6) return;
      const [px, py] = P(side, u, v), sc = 1 - 0.15 * v; g.save(); g.translate(px, py);
      ell(g, 8 * k, 2, w * 0.5 * sc, 7 * k * sc, 'rgba(50,30,10,.28)'); g.save(); g.scale(sc, sc * k); g.translate(5, 0); g.globalAlpha = 0.5; g.fillStyle = '#000'; draw(w, h); g.restore();   // the card edge, offset to one side
      g.save(); g.scale(sc, sc * k); draw(w, h); g.restore();
      const fold = g.createLinearGradient(0, 0, 0, -14); fold.addColorStop(0, 'rgba(40,20,0,.35)'); fold.addColorStop(1, 'rgba(40,20,0,0)'); g.fillStyle = fold; g.fillRect(-w * 0.5 * sc, -14 * k, w * sc, 14 * k);

*(truncated for brevity)*

---


## Video mocap (Boss 22/10: «use motion capture… infuse in the rigged model»; hands «no guessing… triangle gap measurement»)
*Source: `HUNGPHAM789` | signal=27.8*

Tools in `~/mocap` (Mac, no CUDA): GVHMR pip fork `gv_venv` (SMPL-X from the `lithiumice/models_hub` mirror that ComfyUI-MotionCapture
auto-downloads) = BODY + world trajectory; SAM 3D Body `sam-3d-body/.venv` (HF gated, access granted; patched `.cuda()` → model device,
no EGL on darwin; ~30–45 s/frame CPU) = best ARMS/HANDS; DWPose/RTMW3D `op_venv` = 2D/3D wholebody check.
```
gv_venv/bin/gvhmr demo vao/<clip>.mp4 -s -o ra_gvhmr ; gv_venv/bin/python scripts/smplx_sang_mp.py ra_gvhmr/<clip>/hmr4d_results.pt <out>.json 30
op_venv/bin/python scripts/chay_dwpose.py vao/<clip>.mp4 ra_dwpose        # bbox source for SAM 3D
cd sam-3d-body && .venv/bin/python ../scripts/chay_sam3d.py ../vao/<clip>.mp4 ../ra_dwpose/dwpose.json ../ra_sam3d <t0> <t1> cpu
TAY_TU=~/mocap/ra_sam3d/sam3d_mp.json CHU_KY=0,<T> blender -b -P animate.py -- mocap --mp <gvhmr json> --tu <t0> --den <t1+0.05> ...
```
- Cycle = measured from data (wrist-above-shoulder peaks), never by eye (eyeballed 0.67–1.73 s was wrong; GVHMR peaks 0.58/1.75/2.92 s).
- `tay_theo_nguon`: wrist POSITION in the torso triangle (shoulders + hip mid) × target torso height, elbow toward the source elbow
  (2-bone solve), hand from index/pinky. Copying arm angles only left wrists 18 % off (arm/torso proportions differ). Reports
  `tay_lech_than_pct` (8.9 % on 4JKeYagLMFk, reach-limited at f17) + per-frame table `TAY_BANG` (hand gap within 2 %).
- `CAM_Z`/`CAM_X` env set the render camera (CAM_Z 10 ≈ front like the source video).
- AXE from mocap (`qua_hai_nam` prop): handle passes through both fists; wrists pulled onto the axis with a 2-bone solve + elbow
  swivel (wrist ≤ 40° deviation; reach-limited arms may pull ≤ 6 cm); fist axis = handle; lower fist at −0.28. Handle DIRECTION is
  measured, never guessed: `~/mocap/scripts/do_riu.py` tracks axe pixels (light, outside the SAM body mask and static tree) → blade
  point → camera ray ∩ sphere(grip, L); trusted only when the axe shows ≥ 72 % of its length (windup blade over hair = 17–43 %);
  gaps ≤ 4 source frames interpolated; elsewhere the SAM knuckle axis (pinky→index; head on the right-hand side). Knuckles alone
  matched the real axe in only 3/8 key frames. Codex round 3 (22/10): grips OK; remaining notes = source style (no impact hold).
- TWIST (Boss 22/10 «cây rìu xoay 360 độ… hai cánh tay xoắn theo»): direction-only retarget leaves bone ROLL free ⇒ flips. Fixes now in
  `qua_hai_nam`: fist-axis sign LOCKED per hand (re-choosing per frame flipped hands 160–180°); blade +X from the right hand, roll limited
  25°/frame; forearm gets 50 % of hand twist; axe depth root by Viterbi over the whole clip with physics (no axe through head, blade near the
  measured 3D tree at the hit — tree base = lowest static-pole pixel ∩ ankle ground plane). SAM2 tracks the axe head in all frames
  (`~/mocap/scripts/bam_riu_sam2.py`, env sam2_venv). SAM 3D wrist ROTATIONS (pred_global_rots, MHR frame = F·coords, F = diag(1,−1,−1))
  disagreed with the measured axe by 75–131° on this cartoon clip ⇒ `TAY_XOAY=nguon` only on request. Palm "out/in" rule held in only
  ~50–60 % of frames (palms rotate with the swing) ⇒ not used as an absolute target.
  Gate ⑯ (animate.py, mocap axe): axe roll step ≤ 30°/frame, hand/forearm twist step ≤ 60°/frame; reverse-tested (limit off ⇒ rc=1, 102°).
  Gate ⑮ now also on mocap axe (delivered range only). Result 4JKeYagLMFk v3: Codex PASS, Telegram 5260–5263.

---


## Tested demo
*Source: `qualixar` | signal=27.0*

This is the look from `art-forms/looks-3d.js`, which `tests/art_forms/check_looks.mjs` draws in a real browser: it must paint, change over time, and give the same pixels when the same time is drawn twice. View it: open `art-forms/gallery.html?look=stylised-3d` through a local server. The helpers it calls (`held`, `frameOf`, `jit`, `hash`, `grain`, `prog`, the easings) are at the top of `art-forms/looks.js`. Take the technique, not the picture.

```js
  'stylised-3d': { kind: '2d', fps: null, draw(g, t, W, H) {
    // a soft, rounded 3D cartoon chef: a tomato with a big readable face, a soft key light from the upper left, a cool rim light on the right, warm light bleeding through the skin, and a contact shadow
    const breath = Math.sin(t * 2.2) * 0.012, bob = Math.abs(Math.sin(t * 1.6)) * 10, blink = (t % 3.1) < 0.12, wave = Math.sin(t * 5) * 0.35;
    const wall = g.createLinearGradient(0, 0, 0, H); wall.addColorStop(0, '#ffe9cf'); wall.addColorStop(1, '#f2b97a'); g.fillStyle = wall; g.fillRect(0, 0, W, H);
    for (let i = 0; i < 12; i++) { const x = hash(i, 1) * W, y = hash(i, 2) * 300, r = 18 + hash(i, 3) * 40; g.fillStyle = `rgba(255,255,255,${0.05 + hash(i, 4) * 0.12})`; g.beginPath(); g.arc(x, y, r, 0, TAU); g.fill(); }   // out-of-focus kitchen lights
    g.fillStyle = '#c98a52'; g.fillRect(0, 440, W, 100); g.fillStyle = 'rgba(255,255,255,.2)'; g.fillRect(0, 440, W, 6);
    const sh = g.createRadialGradient(480, 468, 10, 480, 468, 170); sh.addColorStop(0, `rgba(70,30,10,${0.5 - bob * 0.02})`); sh.addColorStop(1, 'rgba(70,30,10,0)'); g.save(); g.translate(0, 468); g.scale(1, 0.18); g.translate(0, -468); g.fillStyle = sh; g.fillRect(280, 280, 400, 400); g.restore();
    g.save(); g.translate(480, 440 - bob); g.scale(1 + breath, 1 - breath); g.translate(-480, -440);
    for (const d of [-1, 1]) { ball(g, 480 + d * 52, 428, 36, 24, [74, 44, 36], { warm: false }); g.strokeStyle = '#f4e8d8'; g.lineWidth = 16; g.lineCap = 'round'; g.beginPath(); g.moveTo(480 + d * 52, 420); g.lineTo(480 + d * 50, 386); g.stroke(); }   // legs and shoes
    g.lineCap = 'round'; g.lineWidth = 34; g.strokeStyle = '#c93a2a'; g.beginPath(); g.moveTo(340, 330); g.quadraticCurveTo(300, 360, 306, 396); g.stroke(); g.lineWidth = 12; g.strokeStyle = 'rgba(255,190,150,.5)'; g.beginPath(); g.moveTo(334, 322); g.quadraticCurveTo(292, 354, 298, 392); g.stroke(); ball(g, 306, 402, 28, 26, [250, 246, 238]);
    g.save(); g.translate(620, 312); g.rotate(-0.5 - wave); g.lineWidth = 34; g.strokeStyle = '#c93a2a'; g.beginPath(); g.moveTo(0, 0); g.quadraticCurveTo(50, -10, 76, -52); g.stroke(); g.lineWidth = 12; g.strokeStyle = 'rgba(255,190,150,.5)'; g.beginPath(); g.moveTo(0, -8); g.quadraticCurveTo(48, -18, 70, -58); g.stroke(); ball(g, 80, -60, 30, 28, [250, 246, 238]); g.restore();   // the waving arm
    ball(g, 480, 300, 158, 142, [226, 56, 40]);
    polyFill(g, star(480, 168, 58, 22, 7, -1.57, 0.3, 4), '#4f9a3a'); g.fillStyle = 'rgba(255,255,255,.25)'; g.beginPath(); g.ellipse(466, 160, 16, 6, -0.4, 0, TAU); g.fill();
    for (const [x, y, r] of [[420, 112, 40], [480, 92, 48], [542, 112, 40]]) ball(g, x, y, r, r * 0.92, [252, 250, 244], { warm: false }); g.fillStyle = '#f4efe6'; g.beginPath(); g.roundRect(424, 124, 112, 40, 12); g.fill(); g.fillStyle = 'rgba(0,0,0,.12)'; g.fillRect(424, 150, 112, 14);   // the chef's hat
    for (const d of [-1, 1]) {
      const ex = 480 + d * 52, ey = 292;
      if (blink) { g.strokeStyle = '#3a1a14'; g.lineWidth = 7; g.lineCap = 'round'; g.beginPath(); g.arc(ex, ey + 6, 22, 0.15 * Math.PI, 0.85 * Math.PI); g.stroke(); continue; }
      ball(g, ex, ey, 31, 36, [255, 255, 255], { warm: false }); ball(g, ex + d * -1 + 4, ey + 4, 17, 20, [58, 30, 24], { warm: false, rim: false }); ell(g, ex - 2, ey - 3, 6, 7, '#fff'); ell(g, ex + 8, ey + 10, 3, 3, 'rgba(255,255,255,.8)');
      g.strokeStyle = '#3a1a14'; g.lineWidth = 8; g.lineCap = 'round'; g.beginPath(); g.moveTo(ex - d * 24, ey - 46 + d * 4); g.quadraticCurveTo(ex, ey - 62, ex + d * 28, ey - 44 - d * 6); g.stroke();
    }
    for (const d of [-1, 1]) { g.fillStyle = 'rgba(255,120,110,.4)'; g.beginPath(); g.ellipse(480 + d * 100, 340, 22, 13, 0, 0, TAU); g.fill(); }
    g.fillStyle = '#4a1a1a'; g.beginPath(); g.moveTo(436, 350); g.quadraticCurveTo(480, 410, 524, 350); g.quadraticCurveTo(480, 366, 436, 350); g.fill(); g.fillStyle = '#fffaf0'; g.fillRect(452, 352, 56, 9);
    g.restore();
  } }
```

To use a look in a HyperFrames composition, drive it from the t

*(truncated for brevity)*

---

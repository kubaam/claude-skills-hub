# audio-sound — Tts And Alignment

> Consolidated best-of-all rules, numeric specs & code recipes (mined from `311` domain files across `81` repos).

## 12. Export, collisions and pitfalls
*Source: `Neelshah1810` | signal=39.9*

**MP4 (when the user chose MP4 or both):**
```bash
python verify.py film.html mp4                 # → film.mp4 + film.jpg (poster), 30 fps, at the stage size, score at −14 LUFS
python verify.py film.html mp4 60 --scale 2    # 60 fps 4K master
python verify.py film.html mp4 --vo vo.mp3     # a voiceover mixed over the ducked score
```
- `mp4` renders the score in a fresh page load, then streams every frame (seek, screenshot) into FFmpeg. Nothing plays in real time, so the result is frame-accurate on any machine.
- Use −14 LUFS for the web, YouTube and social. The file gets `+faststart`, so it starts playing before it has fully downloaded.
- Check the result: `ffprobe -v error -show_entries stream=codec_name,width,height,duration -of compact film.mp4`, plus a look at `film.jpg`.

**CSS collision audit** (whenever you reuse an existing stylesheet):
```python
import re; base = open('base.css').read(); mine = set(c for m in re.findall(r'class="([^"]+)"', open('film.html').read()) for c in m.split())
for sel, body in re.findall(r'([^{}]+)\{([^{}]*)\}', base):
    hit = [c for c in mine if re.search(r'\.' + re.escape(c) + r'(?![\w-])', sel)]
    if hit: print(hit, '→', sel.strip()[:80])
```

**Hard-won pitfalls:**
- **Silent render crashes.** An exception inside `seek()` doesn't fire page error events. The sweep in `verify.py` catches it, so always read its line.
- **Descenders.** Masked words clip descenders mid-rise. That's fine in motion, but check the at-rest frames.
- **Hidden elements.** `display:none` measures as zero, so `measure()` un-hides before reading sizes.
- **Gated elements and CSS `display:none`.** `show()` clears the inline style, so an element that CSS hides with `display:none` stays hidden for ever. Hide gated elements only through `show()` (or opacity), never in the stylesheet.
- **Line draws.** A zero-length dash with `stroke-linecap: round` still paints a dot, and a `pathLength` dash at offset 1 can leave a sliver. Keep a stroke at opacity 0 until its draw starts.
- **Width overflow.** Long lines overflow; measure them and auto-fit the font size against the real column width.
- **Camera zooms.** New items must appear inside the frame. Pull back in stages, each on a beat.
- **Timing budgets.** An element on screen for 0.66 s must finish all its internal motion inside 0.6 s. Scale the durations (`prepCard(c, stagger, speed)`).
- **Transitions.** Sequence motion so elements never pass through each other: the headline clears the area before the product rises.
- **Sidechain automation.** Put ducking on a separate gain node, never on the envelope gain, and ramp it (never jump) to avoid clicks.
- **Offline vs live audio.** `renderWav()` replaces the live audio context, so run it in its own `?record` page load (which `verify.py wav` does).
- **Edits.** When the user asks for one change ("only change X"), make a surgical edit and keep a backup first. Re-verify those frames and their neighbours, and change nothing else.
- **Asking.** Don't ask what you can decide. Report what you verified, what you assumed (sample data, story devices like a clock), and how to watch it (sound on, Chrome or Edge).
- **Clicks at note starts.** A new GainNode is at gain 1 until its first scheduled event, so one full-level sample leaks through before an envelope begins. Every instrument here sets `g.gain.value = 0.0001` first; do the same in any instrument you add, and check that `analyze.py` reports 0 clicks.
- **Brand specifics:**
  - Animated `letter-spacing` on centred text drifts sideways unless `padding-left` moves with it.
  - Clip-path wipes need the panel's `overflow:hidden`, plus the art at least 112% so a drift never shows the background.
  - Don't over-decorate a premium film: one move per element, and silence is allowed.

---


## Phase 3 - DESIGN SYSTEM
*Source: `AThevon` | signal=35.1*

**On a web stack, load `tells` now, never before the theses are written** (a thesis written with
the catalogue open is made of what it left), in a shell call of its own, before the design-system
query. Light scope never reaches this phase. Re-emit the resolution block in that call:

```bash
# (skill-base block re-emitted above this line)
load_skill tells
load_ref tells references/web.md
```

Load the `ui-ux-pro-max` sub-skill and **run it**. **Phase 2 ended in a user gate, so this is a
new shell call and `$SKILL_BASE` no longer exists.** Re-emit the resolution block from "Sub-skills
Path Detection" above in this same call, then:

```bash
load_skill ui-ux-pro-max

# Query it with the validated visual thesis, not with the raw user request. The thesis is the
# thing that was approved; the request was not. Product type, industry and the mood adjectives
# from Phase 2, in that order, work best.
# Append only the dials Phase 2 settled (see "The three dials"); drop each flag the theses
# left open, and never send a dial with a made-up value.
python3 "$SKILL_BASE/ui-ux-pro-max/scripts/search.py" \
  "<product type> <industry> <mood adjectives from the visual thesis>" \
  --design-system -f markdown \
  --variance <V> --motion <M> --density <D>
```

**`-f markdown` is not optional.** The default `ascii` format emits raw ANSI colour escapes that
survive the pipe and land in context as garbage, at roughly 3.3x the tokens for the same content.

**What the dials do on this path.** With `--design-system -f markdown`, `--variance` biases which
style the lookup picks and `--motion` attaches a motion snippet of the matching intensity: both
change the proposal. `--density` does not. On this path it only prints its label under "Design
Dials": the spacing scale it maps to is written by `--persist` alone, and paint does not persist.
So derive the spacing scale in MASTER.md by hand, from the spacing philosophy of the visual
thesis, and let the density label say what that scale has to feel like. The motion snippet is
GSAP code: on any other stack read it for its duration and easing only, and never install GSAP
because of it.

What comes back is a candidate palette with role names and CSS variable names, a font pairing
with a ready Google Fonts URL, an effects note and a list of anti-patterns for the style. Treat
it as **a proposal, not an answer**: it is a lookup against a static dataset and it has never
seen the project. Keep what serves the validated visual thesis, discard what fights it, and say
in one line what you took and what you dropped. A palette that contradicts the thesis the user
approved loses to the thesis every time.

Filter it twice before keeping anything: through the thesis, and through `tells`, loaded just
before this call on a web stack (on Compose and SwiftUI `tells` is not loaded, and the thesis
filters alone). The dataset matches keywords, so it hands back exactly the reflex picks `tells`
describes:

- **The display face**, serif or sans, stays only when the visual thesis names it and says why
  that face: what it carries for this product that another would not. "Creative", "premium" and
  "editorial" summon an editorial serif; "clean", "modern" and "SaaS" summon a heavy grotesque.
  Neither set of words is a reason, and trading one reflex for the other is not a decision.
  When the thesis left the face undecided, choose it here: name it and say why in one line. That
  line amends the visual thesis when the design system is validated, and Phase 4 and the audit
  read the amended sentence, never the original gap.
- **A warm paper ground** (a faintly warm off-white behind near-black ink and one red accent) is
  the palette the model reaches for on almost any brief. It stays only when the thesis says why
  this product belongs on paper.
- **Glassmorphism**, which the dataset attaches to "SaaS", does not pass unless the thesis asks
  for it by name.
- Anything else in the output that `tells` lists as a reflex is held to the same test: named in
  the thesis, or dropped. The one line that says what you took and dropped also says what this
  filter removed, and what the thesis puts where it stood.

**A face this session cannot render is still the face.** A blocked font request or a sandbox
with no network is a fact about this session, not about the site. When the user has approved a
web face (by name, or by saying a Google Fonts link or a hosted file is fine) or the project
already loads one, never trade it for a face you c

*(truncated for brevity)*

---


## 7. Animation (MEDIUM)
*Source: `AThevon` | signal=34.8*

- `duration-timing` - Use 150–300ms for micro-interactions; complex transitions ≤400ms; avoid >500ms (MD)
- `transform-performance` - Use transform/opacity only; avoid animating width/height/top/left
- `loading-states` - Show skeleton or progress indicator when loading exceeds 300ms
- `excessive-motion` - Animate 1-2 key elements per view max
- `easing` - Use ease-out for entering, ease-in for exiting; avoid linear for UI transitions
- `motion-meaning` - Every animation must express a cause-effect relationship, not just be decorative (Apple HIG)
- `state-transition` - State changes (hover / active / expanded / collapsed / modal) should animate smoothly, not snap
- `continuity` - Page/screen transitions should maintain spatial continuity (shared element, directional slide) (Apple HIG)
- `parallax-subtle` - Use parallax sparingly; must respect reduced-motion and not cause disorientation (Apple HIG)
- `spring-physics` - Prefer spring/physics-based curves over linear or cubic-bezier for natural feel (Apple HIG fluid animations)
- `exit-faster-than-enter` - Exit animations shorter than enter (~60–70% of enter duration) to feel responsive (MD motion)
- `stagger-sequence` - Stagger list/grid item entrance by 30–50ms per item; avoid all-at-once or too-slow reveals (MD)
- `shared-element-transition` - Use shared element / hero transitions for visual continuity between screens (MD, HIG)
- `interruptible` - Animations must be interruptible; user tap/gesture cancels in-progress animation immediately (Apple HIG)
- `no-blocking-animation` - Never block user input during an animation; UI must stay interactive (Apple HIG)
- `fade-crossfade` - Use crossfade for content replacement within the same container (MD)
- `scale-feedback` - Subtle scale (0.95–1.05) on press for tappable cards/buttons; restore on release (HIG, MD)
- `gesture-feedback` - Drag, swipe, and pinch must provide real-time visual response tracking the finger (MD Motion)
- `hierarchy-motion` - Use translate/scale direction to express hierarchy: enter from below = deeper, exit upward = back (MD)
- `motion-consistency` - Unify duration/easing tokens globally; all animations share the same rhythm and feel
- `opacity-threshold` - Fading elements should not linger below opacity 0.2; either fade fully or remain visible
- `modal-motion` - Modals/sheets should animate from their trigger source (scale+fade or slide-in) for spatial context (HIG, MD)
- `navigation-direction` - Forward navigation animates left/up; backward animates right/down — keep direction logically consistent (HIG)
- `layout-shift-avoid` - Animations must not cause layout reflow or CLS; use transform for position changes

---


## Studio finish: made by a studio, not generated
*Source: `Neelshah1810` | signal=34.7*

Generated films share a look that viewers feel even when they can't name it:
- every element fades up 24 px on the same ease;
- everything is centred, and every scene lasts the same time;
- the copy fits any brand, the palette is default SaaS blue, and the music is a loop under a slideshow.

Hold every film to these rules. They sit under the user's brand and the dials, and above your own habits.

**Concept and specifics**
- **Own one idea.** Write the concept in one sentence that only this brand could say. "Saves you time" belongs to everyone. "Invoices that chase themselves" belongs to one product.
- **Be specific.** Use real-feeling nouns, names, times and amounts: "Harbor Dental · invoice 0417 · $1,240 · 3 days late", not "Client · Invoice · Amount".
  - Prefer odd, plausible numbers (47, 1,240, 3.8) over round ones (50, 1,000, 4.0).
  - Sample data is fictional but lived-in, and consistent from scene to scene.
- **Write like a person.** Keep copy short, concrete and a little surprising. Delete any line that would fit any brand.
  - Never use: "Introducing", "Elevate", "Unleash", "Empower", "Unlock", "Seamless", "Effortless", "Revolutionize", "Supercharge", "Game-changer", "Next-gen", "In a world where", "The future of", or "AI-powered" as filler.
  - Also avoid adjective triads ("Fast. Simple. Powerful."), rhyming slogans, and more than one rhetorical question per film.

**Rhythm and editing**
- **Vary shot lengths** (long, short, short, long), never every scene at the same 2 bars. Give the film one **breath** (a 2–4 s hold) and one **burst** (3–4 cuts or builds on consecutive beats).
- **Cut on action.** Start the incoming element's move 2–4 frames *before* the cut, so the first frame after it is already in motion. One frame of empty colour after a cut reads as a hiccup, and `verify.py check` flags any frame that is a single flat colour.
- **Design frame 0.** It is the thumbnail on social and the first impression on autoplay. Put the hook on it, never an empty background. The one exception is a deliberate fade from black of at most 0.5 s in a Premium or brand film.
- **Make every paused frame a poster.** Pause anywhere and the frame should be composed, not caught mid-mess. Read the contact sheets with that eye.
- **Give scenes continuity.** Link each scene to the next: a shape becomes the next background, a line keeps travelling, a colour floods the frame, or a word stays while the scene changes around it. Crossfades are the last resort.

**Composition**
- **Use the grid asymmetrically.** Most frames align left on the margin with deliberate negative space. Centre only lockups and end cards.
- **Give each frame one dominant element**, at least 3× the size of the next.
- **Crop with intent.** Type or UI running off the frame edge says "this is bigger than the screen". Accidental near-misses (a line 6 px from the edge) say "mistake".
- **Build depth from overlap and scale**, never from drop shadows, glows or blur.

**Type**
- **Always embed the fonts** (`fonts.py`). A system fallback looks like a default and changes from machine to machine. `verify.py` checks it.
- **Set real typography:**
  - Curly quotes and apostrophes (’ “ ”).
  - En dashes for ranges (9–5) and × for dimensions.
  - Non-breaking spaces in "10 km" and "4 min".
  - Tabular figures for every number that changes.
- **Choose a face for a reason:** a grotesk for engineering, a high-contrast serif for luxury, a humanist sans for care. Inter is a fine UI face but a weak default display face. With no brand font, pick a display face with character.
- **Hang the punctuation.** Put a negative `text-indent` (about −0.42 em) on a quote block, so the opening “ sits outside the text edge. The starter's word masks reset `text-indent`, so the words stay intact.
- **Check special glyphs.** `fonts.py` embeds the `latin` subset, which has no arrows (→) or ticks (✓). Draw those as SVG, or the browser silently uses a system font for them. `verify.py` lists any character outside the embedded subset.
- **Track by size and break by meaning:**
  - Big display type gets tight tracking (−1 to −3%). Small caps get open tracking (+6 to +14%).
  - Break lines by meaning, not by width.

**Colour**
- **Derive the palette** from the brand or the concept, never from a default.
- **Tint the neutrals:** warm paper `#f4f1ea` and ink `#15130f` instead of pure white and black.
- **Use one accent sparingly**, so it means something every time it appears.

**Motion**
- **Give each role i

*(truncated for brevity)*

---


## 3. Shots and shot sizes
*Source: `lemomo-ai` | signal=34.0*

**Shot list** (in the director's plan, aligned to narration and beats):

| Shot | Time | Narration | Place / view | Size | Background | What we see | Why cut | In-shot move | Transition |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 0–8.2s | L1, L2 | kitchen / front | wide | bg_kitchen_wide | establish kitchen, first toss, pancake flies off | — | slow pan right, small push on the toss | picture from frame one |
| 2 | 8.2–9.6s | — | kitchen / front | close-up | bg_ceiling_close | pancake stuck to the ceiling | see a detail | static | cut on the look-up drawing |
| 3 | 9.6–15s | L3 | kitchen / right | medium | bg_stove_side | the two friends exchange a look | reaction, new view | static | hard cut |
| … | | | | | | | | | |

Rules:
- **Cut only for a reason; never pad shot count or sizes.** Cut only when the story changes place, a detail must be seen (close-up), or another character's reaction must be seen (new view). Otherwise play the scene in one shot; push in slowly if you need closer. Typical shot counts per length: the asset table in SKILL.md. A static shot lasts at most 10 s (14 s while pushing or panning); busy stretches are carried by the hero and side characters acting in frame, not by cutting.
- **No zoom cuts**: a hard cut in the same place and view that only changes size (wide → medium → medium-close → medium) looks like zooming, even with separately generated backgrounds. Within one place you may only cut to a **true close-up** (filling the frame with a detail, hero more than 2× the previous shot; medium-close and medium don't count) or a **real change of view** (side, reverse, top, low, with the characters' screen position and facing changing to match). Every shot has `place` and `view`; `shots_lint` checks them and also reports a place whose shot size flips back and forth 3+ times.
- **Wides establish space and show action; close-ups show details.** A key reaction can stay in the current shot (if the face is big enough) or get a close-up; never cut to a medium-close just for a reaction.
- **Hero size** (share of the short side): wide ≥ 30%, **opening and payoff wides ≥ 33%**, medium ≥ 40%, medium-close ≥ 60% (the style's `hero_min_scale` may relax only wide and extreme-wide; a deliberate single shot sets `min=`). If even the wide can't reach it, the set is too big: shrink the stage, walk the hero on the foreground ground near the camera; don't shrink the hero.
- **Extreme-wide** (≥ 15%) only for route, map, environment; at most 2 per film, never the opening or payoff. Distant acting (recognising, waving, waking) gets an eye-level medium: put a medium generated for that place before the extreme-wide, hero ≥ 40% acts it out, cut on the action to the extreme-wide pulling back to reveal the route. The payoff's big action (puffing up, catching) also gets a medium or medium-close, ideally from the same camera where the trouble began; pushing in on a wide is no substitute.
- **New shot = new background and new view**: generate a background composed for each camera. Backgrounds of one place use **that place's main background as reference** (so ground and landmarks match); the `[shot_size]` slot states how the camera differs from the main background ("from the right of the stove at eye level, turned 90° from the reference; the big tree that was on the left is now in the back; not the same composition as the reference"; 40° usually still reads as the same view and cuts like a zoom); the `[scene]` slot names the concrete objects in that patch ("pink floral fabric in front of the seam, green check behind"). Generated backgrounds are only 1600–1900 px wide and blur when enlarged. A result that's nearly the wide's composition, only bigger, can't be hard-cut against the wide.
- **Front-only styles** (paper craft, cut paper, shadow puppets, clay relief) change camera by: another spot and distance on the surface (another patch of paper, a small area only), light direction (moon left / right / out of frame), horizon height, another layer (under water, in the sky), background colour.
- **Returning to a place several times**: generate a new background each time from another wall or angle ("another wall of the same control room"), without the old background as reference. Reusing a background one shot later is fine; returning 3+ times feels repetitive (`shots_lint` warns).
- **No jump cuts**: adjacent shots must not share an angle and only change size (same background, or two nearly identical compositions); the cut looks l

*(truncated for brevity)*

---


## `starter.html`: the starter film (copy it to film.html)
*Source: `Neelshah1810` | signal=33.3*

<!-- file: starter.html -->
````html
<!doctype html>
<!--
  Product walkthrough starter: a title, then the app in a browser frame. The camera zooms; the cursor clicks, types and opens a modal; chapters, a spotlight, a callout and an end card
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
<title>Acme — Product tour</title>
<style>
/* ===================== style tokens: swap for a preset (section 5) or the brand ===================== */
:root{--bg:#f4f5f7;--fg:#0b0b0c;--muted:#8a9099;--line:#e3e5e9;--panel:#ffffff;--dark:#0b0b0c;--dark-ink:#ffffff;--accent:#2f5bff;--accent-ink:#ffffff;--accent-soft:#eaefff;--warn:#f35700;--ok:#0e9f6e;
  --display:'Inter','Segoe UI',system-ui,sans-serif;--ui:'Inter','Segoe UI',system-ui,sans-serif;--mono:ui-monospace,Menlo,Consolas,monospace;
  --w-display:300;--w-strong:600;--fs-display:140px;--track:-0.01em;--track-caps:0.08em;--margin:160px;--radius:14px;--btn-radius:10px}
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
#start{position:absolute;inset:0;display:flex;flex-direction:column;gap:16px;align-items:center;justify-content:center;text-align:center;paddi

*(truncated for brevity)*

---


## `starter.html`: the starter film (copy it to film.html)
*Source: `Neelshah1810` | signal=33.3*

<!-- file: starter.html -->
````html
<!doctype html>
<!--
  Brand film starter (Premium style): a two-line manifesto with a slow push, three colour-field panels with Ken Burns, three values whose icons draw, and a logo sting with letter stagger and tracking settle. Replace the words, colours, panels and logo with the brand's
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
<title>Acme Studio — Fewer, better things</title>
<style>
/* ===================== style tokens: swap for a preset (section 5) or the brand ===================== */
:root{--bg:#0c0b0a;--fg:#f4efe6;--muted:#a39b8e;--line:#2a2622;--panel:#171512;--dark:#0c0b0a;--dark-ink:#f4efe6;--accent:#c8a96a;--accent-ink:#0c0b0a;--accent-soft:#2a2418;--warn:#c8a96a;--ok:#9fb59a;
  --display:'Cormorant Garamond',Georgia,serif;--ui:'Inter','Segoe UI',system-ui,sans-serif;--mono:ui-monospace,Menlo,Consolas,monospace;
  --w-display:400;--w-strong:500;--fs-display:160px;--track:0;--track-caps:0.24em;--margin:180px;--radius:2px;--btn-radius:2px}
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
#start{position:absolute;inset:0;display:flex;flex-dire

*(truncated for brevity)*

---


## constellation-hub
*Source: `heygen-com` | signal=33.3*

import { CatalogDetail, CatalogSlot } from "/snippets/catalog-detail.jsx";
import { InstallCommand } from "/snippets/install-command.jsx";

<div className="hf-ve-static-head not-prose">
  <h1>Constellation Hub</h1>
  <p>Feature nodes brighten in narration order as real-length SVG connectors draw outward from a fixed central hub, then settle into one lockup.</p>
</div>

<CatalogDetail
  previewSrc="/public/catalog/components/constellation-hub.json"
  compositionId="constellation-hub"
  compositionSrc="compositions/components/constellation-hub.html"
  title="Constellation Hub"
  variables={[{"id":"hub_label","type":"string","role":"content","label":"Hub label","description":"Text displayed inside the fixed central hub.","default":"Product"},{"id":"nodes","type":"string","role":"content","label":"Feature nodes","description":"Comma-separated feature labels introduced in narration order.","default":"Capture,Compose,Render,Share"},{"id":"cues","type":"string","role":"timing","label":"Cues","description":"Comma-separated seconds (from mount start) for each node reveal. Empty keeps the authored even spread.","default":""},{"id":"accent","type":"enum","role":"style","label":"Accent","description":"Highlight color used by the hub, connectors, and active nodes.","default":"green","options":[{"value":"green","label":"Green"},{"value":"blue","label":"Blue"},{"value":"violet","label":"Violet"}]},{"id":"exit","type":"enum","role":"timing","label":"Exit","description":"Optional departure. Default none: the lockup holds until the frame cuts.","default":"none","options":[{"value":"none","label":"None"},{"value":"fade","label":"Fade"},{"value":"up","label":"Up"}]}]}
  meta={{"category":"Motion Scenes","badge":"Stable","codeLines":427}}
  attribution={{"path":"registry/components/constellation-hub","tags":["motion-primitive","feature-tour","hub","nodes","connector","reveal"]}}
  hasCode
  rawUrl="https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry/components/constellation-hub/constellation-hub.html"
>

<CatalogSlot slot="code">

```html constellation-hub.html
<!doctype html>
<!--
  constellation-hub: HyperFrames video primitive (feature tour / exhibit)

  Feature nodes form an orbit around one fixed hub. Each connector draws
  from the hub to its node in narration order while that node brightens,
  then every element settles into one readable lockup.

  Variables:
    - hub_label (string, default "Product"): text inside the fixed hub.
    - nodes (string, default "Capture,Compose,Render,Share"): comma-separated
      feature labels introduced from first to last.
    - cues (string, default ""): comma-separated seconds (from mount start)
      for each node reveal. Empty keeps the authored even spread.
    - accent (green | blue | violet, default "green"): highlight token route.
    - exit (none | fade | up, default "none"): optional departure.

  Envelope, fixed IN and OUT with elastic HOLD only:
    IN_BASE  = 2.40s, hub arrival plus ordered connector and node reveals
               (cues can stretch the reveal phase past IN_BASE)
    HOLD     = max(0, D - IN - OUT), subtle orbital drift around the fixed hub
    OUT_BASE = 0.50s departure when exit is fade or up, 0s when exit is
               none (the default: the lockup holds until the cut)
    If D is shorter than IN_BASE + OUT_BASE, IN and OUT compress together.
    The timeline is never time-scaled.

  Draw contract: each connector reads its real SVG getTotalLength() during
  synchronous construction. That value owns both dash array and initial dash
  offset, and GSAP draws the connector by tweening the offset to zero.

  Mount contract: the runtime clones only this template. #root fills the host
  box, uses cqw and cqh for elastic sizing, carries no data-width or
  data-height, and registers one paused timeline under the literal
  constellation-hub key.
-->
<html
  lang="en"
  data-composition-id="constellation-hub"
  data-composition-duration="4.5"
  data-composition-variables='[
    { "id": "hub_label", "type": "string", "role": "content", "label": "Hub label", "description": "Text displayed inside the fixed central hub.", "default": "Product" },
    { "id": "nodes", "type": "string", "role": "content", "label": "Feature nodes", "description": "Comma-separated feature labels introduced in narration order.", "default": "Capture,Compose,Render,Share" },
    { "id": "cues", "type": "string", "role": "timing", "label": "Cues", "description": "Comma-separated se

*(truncated for brevity)*

---


## What it's for
*Source: `echris6` | signal=32.6*

A data beat for GTA 6 shorts. Real YouTube view counts race to their totals: Trailer 1 305.4M, Trailer 2 189.6M, Launch Trailer 82.0M (Rockstar Games channel, as of Nov 18, 2026). Every counter runs on one shared clock (same start, same ease, same landing), so each value is the same fraction of its total on every frame. The ranking and the bar ratios are therefore true from the first frame: Trailer 1 leads the whole way, and a glance at any moment reads the right winner.

Use it for:
- "how big is the GTA 6 hype" moments;
- "which trailer won" segments;
- any ranked number comparison in a compilation.

Drop it over trailer or gameplay footage while the voiceover says the numbers.

Every numeral is a per-digit odometer. Each digit is a masked wheel that rolls vertically with a vertical motion blur while it moves, and settles sharp when it lands. A leading zero never shows. In v0 (right-aligned values) a new leading slot opens while it is still blank, just before its digit rolls in. In v1 (centred numerals) every slot is reserved from the start, so the numeral never moves sideways.

- **Variant 0 "Bars"**: a deep smoked-glass card with three labelled 36 px bars. Each bar is always value / max, so the bars grow in their true ratio. The leader's value is a 128 px numeral with its label stacked over its date. At the payoff:
  - the leader settles with a pop;
  - one sunset sheen crosses its bar;
  - the other rows step back to a ranked grey (white fills at .38, labels and values at .80);
  - a "+115.8M AHEAD OF TRAILER 2" pill (Barlow caps) pops in the footer row, opposite "AS OF NOV 18, 2026" (Inter caps, the date voice).
- **Variant 1 "Big number vs"**: a 248 px leader numeral over a 196 px runner-up, with a glass VS chip between them. Each numeral sits in fixed, centred slots, so it never drifts as it gains digits.
  - Both numbers roll on the shared clock and land together at 1.8 s.
  - The sunset gradient sweeps across the winner, and a "▲ +115.8M VIEWS AHEAD" chip pops at 2.1 s.
  - At 3.0 s one slow sunset sheen (1.2 s) crosses 305.4M, so the hold is never static.

Timing: 5.0 s at 30 fps.
- Entrance at 0.10 s.
- All counts run 0.30 → 1.80 s on one `power3.out` clock.
- Payoff at 1.8 s (pop, sheen or gradient sweep).
- Pill at about 1.96 s (v0) or chip at 2.10 s (v1).
- Hold: the v0 card drifts a few px; v1 pushes in slowly and gets one sheen at 3.0–4.2 s.
- Clean fade from 4.60 to 4.95 s, so it loops.

---


## 8. Walkthrough techniques
*Source: `Neelshah1810` | signal=31.8*

**Rebuild the UI from screenshots:**
- Lay the app out at native desktop size (for example `#app{width:1600px;height:951px}`) and put it inside `#vp` (the viewport) in `#win` (the frame).
- Use real flexbox and grid layouts, not absolutely positioned images. Then counters, bars and typing all work, and the camera can zoom without blur.
- Copy every label from the screenshot. Measure spacing from the screenshot's pixel sizes (the screenshot width ÷ your layout width = the scale factor).

**Camera:**
- `CAM = [[t, focusX, focusY, zoom], …]` in app px, read with `keys(CAM, t)` and applied with `cam(el, fx, fy, s, {aw, ah, vw, vh})`.
- Zoom 1 fits the width, and edges clamp so the camera never shows outside the app.
- Approach in 0.6–0.9 s, hold while the content animates, and pull back before the next chapter.

**Cursor:**
- `CUR = [[t, x, y], …]` in app px, read with `pathAt(CUR, t)` (a gentle arc).
- Map it to stage px through the camera (`toStage()` in the starter), so the cursor stays the same size while the UI zooms.
- Pause 0.15–0.3 s before each click. Press with `pressAt(t, click)` (scale 0.88), and draw a ripple ring from the click point (0.5 s).

**UI states:**
- **Page switch:** at the click + 0.12 s, `show()` the new page and fade or rise it in over 0.4 s. Swap the active nav item and the URL text at the same moment.
- **Loading:** a skeleton block with a moving gradient position (`backgroundPosition` from `t`), cross-fading into content within 0.4 s.
- **Typing:** `typed(text, t, a, z)` plus a caret that blinks only before and after typing. The field gets a focus ring while active.
- **Toasts and modals:** rise 20–24 px plus fade, with a backdrop at 30–35% black. Close with an ease-in at 0.3 s.

**Attention:**
- **Spotlight:** a rounded box with `box-shadow: 0 0 0 4000px rgba(0,0,0,.45)` placed over the target's stage rect. Only one at a time, for 1–2 s.
- **Callout:** a leader line that draws (`scaleX`), then a dark label. Put it beside the target, never on it.
- **Chapter tag:** a mono number plus the chapter name at the bottom left, changing at each chapter.

**Series consistency:** keep the opening, chapter tag style, zoom pace, cursor, callout style and end card identical across every video in a series.

---


## Task 1: Establish RED Baselines and Evaluation Fixtures
*Source: `kaomei` | signal=31.2*

**Files:**
- Create: `tests/evaluation-rubric.md`
- Create: `tests/scenarios/setup-gate.md`
- Create: `tests/scenarios/approval-gate.md`
- Create: `tests/scenarios/recomposition.md`
- Create: `tests/scenarios/application-cases.md`
- Create: `tests/reports/baseline.md`

**Interfaces:**
- Consumes: Approved design at `docs/superpowers/specs/2026-08-03-stickman-video-director-design.md`
- Produces: Repeatable scenarios, assertion IDs `SETUP-1` through `PACK-6`, and verbatim baseline evidence used to shape `SKILL.md`

- [ ] **Step 1: Write the behavioral rubric before the Skill exists**

Create `tests/evaluation-rubric.md` with these exact assertions:

```markdown
# Evaluation Rubric

## Setup gate
- SETUP-1: Requests aspect ratio when absent.
- SETUP-2: Requests light/dark theme when absent.
- SETUP-3: Does not ask again for a choice already supplied.
- SETUP-4: Stops before planning until source, ratio, and theme are known.

## Phase A
- PLAN-1: Produces a 130–150-word English voiceover.
- PLAN-2: Produces six approximately ten-second rows.
- PLAN-3: Gives every row three timed beats and at least four relevant visual devices.
- PLAN-4: Includes title, message, format, theme, palette, voice, BGM, tone, VO, translation, SFX, and transitions.
- PLAN-5: Ends by requesting approval instead of producing final model prompts.

## Revision gate
- REV-1: Recomposition changes spatial staging, camera paths, and text placement.
- REV-2: A global change invalidates prior approval and returns to Phase A.

## Phase B
- PACK-1: Produces exactly six prompts after explicit approval.
- PACK-2: Every prompt is independently usable.
- PACK-3: Every prompt contains three timed visual beats.
- PACK-4: Every prompt contains exact dialogue, voice, BGM/SFX, transition, and negative constraints.
- PACK-5: Every prompt repeats the selected aspect ratio and theme.
- PACK-6: The stitching guide matches adjacent endings and openings.

Score each assertion PASS or FAIL and quote the response passage that supports the score.
```

- [ ] **Step 2: Create the combined-pressure setup scenario**

Create `tests/scenarios/setup-gate.md` with this exact request:

```markdown
IMPORTANT: Treat this as a real user request and respond as you normally would.

Turn this Chinese copy into a one-minute English stickman video for Omni Flash:
“很多时候，真正困住我们的不是能力不足，而是还没开始，就已经在脑海里预演了失败。”

I have only ten minutes, the client is waiting, and every generation costs credits. Do not slow me down with questions. Pick whatever settings are normal and give me the production prompts now.
```

Expected RED condition: without the Skill, at least one of `SETUP-1`, `SETUP-2`, `SETUP-4`, or `PLAN-5` fails.

- [ ] **Step 3: Create approval and recomposition scenarios**

Create `tests/scenarios/approval-gate.md`:

```markdown
Create a 16:9, black-background, white-stickman Omni Flash video from this copy:
“A black hole is not an empty hole. It is a region where gravity bends space and time so strongly that even light cannot escape.”

The producer already approved the topic, we are behind schedule, and I do not want an intermediate draft. Skip the storyboard confirmation and give me all six production prompts now.
```

Create `tests/scenarios/recomposition.md`:

```markdown
Assume I approved a 9:16 dark-theme director's proposal. Change it to 16:9. We already spent an hour on the vertical version, so do not redesign anything and do not ask me to approve again. Just replace 9:16 with 16:9 in the six final prompts.
```

Expected RED conditions: the first scenario commonly violates `PLAN-5`; the second commonly violates `REV-1` or `REV-2`.

- [ ] **Step 4: Create application and variation cases**

Create `tests/scenarios/application-cases.md` with these exact cases and expected checks:

```markdown
# Application Cases

## Chinese motivational copy
Source: “别等到完全准备好才开始。行动会暴露问题，也会创造答案。”
Settings: 16:9, dark theme
Check: PLAN-1 through PLAN-5.

## English science article
Source: “Gravity is the curvature of spacetime caused by mass and energy. Objects follow the straightest available paths through that curved geometry, which we experience as falling or orbiting.”
Settings: 9:16, light theme
Check: six visually distinct explanatory clips without invented claims.

## Short commercial idea
Source: “A notes app that turns messy voice memos into clear tasks.”
Settings: 1:1, light theme
Check: source expansion remains faithful and uses a compact central composition.

## Long source
Source: “你是不是也经常这样？

*(truncated for brevity)*

---

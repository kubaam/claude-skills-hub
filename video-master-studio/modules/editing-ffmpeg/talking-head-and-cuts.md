# editing-ffmpeg — Talking Head And Cuts

> Consolidated best-of-all rules, numeric specs & code recipes (mined from `896` domain files across `134` repos).

## Task 6: SKILL.md, mode references, critic and quality bar, docs consistency test
*Source: `AmirSbss` | signal=50.8*

**Files:**
- Rewrite: `skills/spotlight/SKILL.md`
- Create: `skills/spotlight/references/brag.md`, `promo.md`, `explain.md`, `critic.md`, `quality-bar.md`
- Test: `tests/test_docs.py`

**Interfaces:**
- Consumes:
  - script CLIs: `footage.py prep|shot|encode|check|track`, `capture.mjs stills|frames`, `site.mjs <url> <workdir> [--size WxH]`;
  - kit shot fields: `clip n still web scroll panel push origin filter drift grade grain`;
  - the `window.SPOTLIGHT` keys: `width height duration end grain fonts shots`.
- Produces: the skill text the agent follows. `test_docs.py` pins it to the scripts.

- [ ] **Step 1: Write the failing test**: `tests/test_docs.py`

```python
#!/usr/bin/env python3
"""The skill text is the product: every command, shot field and file it names must exist.

Run: python3 tests/test_docs.py
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SK = ROOT / "skills/spotlight"


def main():
    skill = (SK / "SKILL.md").read_text()
    refs = {p.name: p.read_text() for p in (SK / "references").glob("*.md")}
    every = skill + "\n".join(refs.values())
    fm = re.match(r"---\nname: (\S+)\ndescription: (.+?)\n---\n", skill, re.S)
    assert fm and fm.group(1) == "spotlight", "frontmatter name"
    for word in ("brag", "promo", "explain"):
        assert word in fm.group(2).lower(), f"description should mention {word}"
    for name in re.findall(r"references/([a-z-]+\.md)", every):
        assert (SK / "references" / name).exists(), f"missing references/{name}"
    assert {"brag.md", "promo.md", "explain.md", "critic.md", "quality-bar.md"} <= set(refs), sorted(refs)
    footage = (SK / "scripts/footage.py").read_text()
    for cmd in set(re.findall(r"\$F (\w+)", every)):
        assert f'add_parser("{cmd}"' in footage, f"SKILL names footage.py {cmd}, which doesn't exist"
    for script in set(re.findall(r"scripts/([a-z]+\.(?:mjs|py|sh))", every)):
        assert (SK / "scripts" / script).exists(), f"missing scripts/{script}"
    kit = (SK / "kit/kit.js").read_text()
    for field in ("clip", "still", "web", "scroll", "panel", "push", "origin", "filter", "drift", "grade", "grain"):
        assert re.search(rf"\b{field}\b", kit), f"kit.js doesn't document {field}"
        assert f"`{field}`" in every or f"{field}:" in every, f"the skill never explains {field}"
    for out in ("video.mp4", "poster.jpg", "caption.txt", "plan.md", "sources.md", "spotlight-output"):
        assert out in skill, f"SKILL.md should name the deliverable {out}"
    for stale in ("promo-output", "/promo ", "window.PROMO", "skills/promo", "PROMO_SRGB_ICC"):
        assert stale not in every, f"stale reference: {stale}"
    print("docs: all checks passed")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Run it and watch it fail**

Run: `cd /root/spotlight && python3 tests/test_docs.py`
Expected: `AssertionError: frontmatter name` (the copied SKILL.md still says `promo`).

- [ ] **Step 3: Write the references**

**`references/promo.md`**: footage-first work. Build it from `/root/promo/skills/promo/SKILL.md`. Copy these sections verbatim, then make the edits listed after them:
- under a top heading `# promo mode: real footage first`, the whole **`## 1. Inventory and look`** section, renamed `## Inventory and look`;
- from **`## 2. Plan`**, the **Shape** paragraph and the "Not enough material" paragraph;
- the **`## Tones`** table;
- under **`## 3. Build`**, the **`### Footage`** subsection.

Edits:
- Replace every `<out>` with `spotlight-output`.
- Change "`promo.jpg`" to "`poster.jpg`" and "`promo-plan.md`" to "`plan.md`".
- Drop the sentence about the bridge's `--image`; it lives in SKILL.md now.
- Add this paragraph after **Shape**:
  "**Everyone on screen when asked.** List every distinct person in the footage (by appearance, never by guessed name) and give each a clear, sharp moment, using a wide panel shot for group scenes so nobody is cropped out. Pre-edited clips (light leaks, dissolves) are usable only after their transitions; check the first frame after the cut."

**`references/brag.md`:**
```markdown
# brag mode: a launch video for something you built

Input is a code project or a website. You built it; now brag. Adapted from /brag (MIT).

## Inspect
- **Project:** read the main page, styles (exact colours and fonts), README, routes and key components. Find the 2–3 beats of the product **in use**: entry → key action → result. Import or render the project's real components,

*(truncated for brevity)*

---


## 4. Hard rules (details in the docs named)
*Source: `lemomo-ai` | signal=41.0*

1. **Fixed styles only**: every prompt from `animi.py prompt`, no style text of your own; compositing parameters from `animi.style_preset` / `animi.finish`; no hand grading.
2. **Transparent assets**: character, action and close-up sheets, props, fx are transparent PNGs; backgrounds are opaque and never contain the hero.
3. **Timing before shots**: narration lengths (or seconds per beat) first; cut between lines, inside actions or on music sections.
4. **Cut only for a reason; no zoom cuts** (directing §3): new place, a true close-up (hero > 2× the previous shot), or a real change of view for a reaction; otherwise one shot, pushing in slowly. Every shot has `place` and `view`; one place, one set (other views generated from its main background). `shots_lint` must pass.
5. **Hero big enough** (share of the short side, directing §3): wide ≥ 30%, opening and payoff wides ≥ 33%, medium ≥ 40%, medium-close ≥ 60% and full body; extreme-wide ≥ 15%, route only, at most 2, never opening or payoff; adjacent same-size shots within 1.3×.
6. **Always something happening, nothing shaking** (directing §4–5, compositing §5): a new event every 1–1.5 s, three layers moving; no per-drawing jitter or flicker; no swaying while standing; holds over 2 s are live through a local detail, idle breathing, a side character or the environment (camera motion alone doesn't count); pose to pose with anticipation and settle; no action replayed unchanged a third time; cycles ≤ 6 s, two- or three-cell loops ≤ 3 s.
7. **Effects and environment changes are generated images**, never code-drawn shapes; code may only relight (`char_light`, `warm_glow`, `darken`, `light_flood`, `self_glow`).
8. **Same character throughout**: every sheet from the character sheet as reference, one scale (`A.scale_ref`), placed by anchor; poses, facing and held objects connect across sheet changes and cuts.
9. **The image model never draws text, logos, real faces or franchise characters.** Text is set by code in Source Han Sans Bold, flat colour, style only on the plate. Cards: title ≥ 200 px, strip ≥ 60 px, credit ≥ 48 px (at 1080); narration subtitles use the style's `subtitle.size`, always at the bottom.
10. **Every action has a sound**: landings, impacts, tosses, catches in `foley`; key actions hit the music; silence before the twist (`references/sound.md`).
11. **Draw the payoff into the artwork**: character and object generated together, given a close shot; never pasted on in code; the object's path stays continuous across cuts.
12. **Self-review frame by frame**: `"$PY" "$S/selfcheck.py" out/<name>.mp4 --style <style>` in the film folder, against `quality.md` §2; fix and run again.
13. **A whole story** (directing §1): the skeleton for the film's length, every part with its seconds in the director's plan and caused by the part before; the want is set up before the first try and answered by the payoff.
14. **Only text and still images go into your own input; never audio or video.** Never attach, embed, base64-encode or open a sound or video file in a way that adds it to the conversation (an audio helper, `input_audio`, a media viewer, a data URL). This covers short clips, single stems and transcoded copies too, in tool results and in child-agent inputs. Many models have no audio input: the request fails with "Audio input is not available", and the item can stay in the history so that later text-only messages fail as well. Never probe whether audio works by sending a sample. Run media tools on the files locally and bring back only numbers, paths or extracted stills: check sound with `sound.py check` and `sound.py times`, look at video as extracted frames and `selfcheck.py` sheets. Playback is the user's: on the review page, or a local path you give them.

---


## 4.1 Frame-pinning method
*Source: `VisualxIntelligence` | signal=40.2*

- **A declarative central registry**: `SFX: { from, src, volume }[]`, each entry annotated with the on-screen action it corresponds to; the render layer iterates the array and wraps each entry in `<Sequence from={s.from}>`. The frame-number table and the storyboard table (`AIFL_SHOTS`) are placed in the same file for cross-reference (S2).
- **Long samples are truncated by Sequence, the audio file is not cut**: `keyboard.mp3` (19.6s original material) is given a `durationInFrames` of 24f or 44f by context; the rest uniformly use 90f so that material ≤3s plays out naturally. The audio duration is strictly equal to the on-screen action (S4). **21 files in the library are longer than 5s and must be given an explicit `durationInFrames`**; following the 90f default would drag on and keep sounding after the action ends (see the table below).
- **Volume layering**: BGM at 0.34 as the bed, SFX in the regular range 0.2–0.6 — click confirmation at 0.6 is the loudest, the pop-burst tail at 0.25 is the quietest, using loudness to express "how important this beat is" (the 0.14 that once appeared came from the deleted v2 pluck burst string and does not belong to the final range). **But the premise of 0.2–0.6 is that the material peak is close to 0dB**: `volume` is a multiplication factor and not a target volume, and the 7 files in the library that were themselves recorded quietly (peak <-12dB) may still be covered by the BGM even at 1.0 — the first choice is to swap the material or pre-normalise it, and if necessary give a gain >1 (Remotion supports it, but the preview clamps to 1.0, so the peak must be verified on the rendered output). The list and the three ways out are below. After pinning, audition on the rendered output; don't just trust the numbers.

#### Long samples that need explicit truncation (>5s, 21 of them)

| File | Duration | Usage |
|---|---|---|
| `scifi/scifi-computer-ambience` | 23.5s | Noise floor, spread over a whole shot |
| `film/projector-spin-antique` | 21.7s | Noise floor / loop, truncated by section |
| `text/keyboard` | 19.6s | Typing section, the template film truncates to 24f / 44f |
| `text/write-blackboard` | 13.9s | Line-drawing section, truncated by stroke duration |
| `mech/mech-robotic-futuristic` | 9.6s | The whole assembly / deformation |
| `camera/camera-autofocus` | 9.6s | Focusing, generally only the first 10–20f are used |
| `paper/paper-book-browse-fast` | 9.3s | Continuous page turning, truncated by number of pages |
| `scifi/space-intro-futuristic` | 8.1s | Opening build-up |
| `light/light-spell` | 8.0s | The whole lighting-up |
| `impact/impact-cine-big` | 7.9s | Landing, with a long reverb tail, truncating the tail will sound dry |
| `scifi/tech-hum-futuristic` | 6.0s | Noise floor |
| `transition/wing-flutter` `swoosh-slow` `wind-pass-vibrate` | 5.0–5.7s | Camera move, fitted to the camera-move duration |
| `paper/paper-wind-blow` | 5.5s | The whole scattering of paper |
| `mech/metal-drop-scifi-small` | 5.5s | Settling, with a tail |
| `light/light-aura` `light-transition-magic` | 5.1–5.5s | Light-effect afterglow |
| `impact/impact-movie-epic` | 5.1s | Landing, with a long tail |
| `data/power-up-electronic` | 5.0s | The whole start-up / lighting-up |
| `crowd/applause-rhythmic-loop` | 5.0s | Loopable applause |

Criterion: **noise floor / loop types** (ambience, hum, projector) are spread by shot duration; **action types** are truncated by action duration; **impacts with a long reverb tail** (`impact-cine-big` `impact-movie-epic` `metal-drop-scifi-small`) let the tail decay naturally, and a hard cut will sound dry.

#### Files recorded quietly (peak <-12dB, 7 of them)

**First get one thing straight: `volume` is a multiplication factor, not a target volume.** `volume={1}` just means "play as-is" — the material itself is -24.6dB, and after giving it 1.0 it is still -24.6dB. The BGM peak is close to 0dB, and laid at 0.34 it is about -9.4dB, so even if `data-load-os` is given the upper limit of 1.0 it is still 15dB below the BGM, **and is still covered by the drum bed**. The advice of "capping the volume at 1.0" is ineffective.

| File | Peak | Below BGM (-9.4dB) by | Needed to overcome BGM (about -6dB) |
|---|---|---|---|
| `data/data-load-os` | -24.6dB | -15.2dB | ~8.5x |
| `text/pencil-write-short` | -22.7dB | -13.3dB | ~6.8x |
| `text/write-fast` | -20.0dB | -10.6dB | ~5.0x |
| `transition/wing-flutter` | -17.9dB | -8.5dB | ~3.9x |
| `camera/ui-zoom-in` | -14.3dB | -4.9dB | ~2.6

*(truncated for brevity)*

---


## 1. The order
*Source: `VisualxIntelligence` | signal=40.0*

The default path runs the fast gates; each takes seconds to a minute on a 30 s film. A gate that costs more than
5 minutes on a 30 s film is advisory by default.

```
python3 scripts/copy-check.py TREATMENT.md                    # the script, before any picture work
node scripts/film-diff.mjs                                    # film.json: the picks differ from the last three films
npx tsx scripts/grid-check.ts src/timeline.ts                 # after every timeline edit (beats, seams, the grid, the spine's SPINE_PLAN)
node scripts/lint-film.mjs src [--strict]                     # every build step
node scripts/precheck.mjs [--ship]                            # before every still or render: imports, frames, timing, kit, the cast, the case, fit
python3 scripts/copy-check.py --ui src                        # the product's UI strings: real words, no slot, no sample
npm run cues                                                  # out/cues.json (declarations, copy, events)
node scripts/frames.mjs end                                   # the ending as stills, early: the lockup must read
bash scripts/render.sh Film out/draft.mp4 --draft --max-min 9   # the whole film, half size, the track under it; rerun until exit 0
npm run gates                                                 # forensics --grammar-only on the draft, the UI strings, the marks
bash scripts/layout-audit.sh Film --cues --scale 0.5          # placement, overlaps, text cut by the frame in the product beats
python3 scripts/forensics.py out/draft.mp4 --cues out/cues.json --grammar-only     # motion, seam, film and sound gates, small decode
python3 scripts/forensics.py out/draft.mp4 --cues out/cues.json --seams            # the seam checks alone, seconds
python3 scripts/forensics.py out/draft.mp4 --cues out/cues.json --spine            # the element in its box across every handover, swaps, the loop
python3 scripts/look-audit.py out/draft.mp4 --look                                 # the default look: no flat void, no plain card slab
node scripts/logos.mjs check                                  # a film that shows other products' marks
node scripts/frames.mjs sheet --from out/draft.mp4            # the contact sheet for the director pass (16 tiles, seconds)
bash scripts/render.sh Film out/film.mp4 --max-min 9          # the master by 70 % of the budget; rerun until exit 0
python3 scripts/forensics.py out/film.mp4 --cues out/cues.json --json out/qa/forensics.json   # full, on the master only
node scripts/film-diff.mjs --record                           # after the ship gate: the film joins the history
```

**What a ship needs (the default review, `references/review-loop.md` §1):** copy-check (the script and `--ui src`,
`--final` on the master, `--ocr` on full-size held stills: half-size stills hide a screen's small strings), lint `--strict` and grid-check clean (its `beats` rules: type-only beats at least 15 % of the
shots and two a film, a line over a picture on at most 40 % of the beats, the first line by 1 s, in a film that
declares its beat plan; its spine rules in a film that plays the spine: one action in 3-5 acts, the element carrying
most scene changes, one case, lines alone only at the ends, the lockup grown from the last form; in a film that declares
its look: a line alone read in 1.2 s at most at a cap of 6 % or more (the templates set 9.2 %), every scene 1.5-3 s, the lockup 2.5 s at most and
held 2 s at most after its mark, no seam kind over 40 % of five or more changes); forensics `--spine`
on the draft (`--grammar-only` runs it when the cues declare handovers) and `look-audit.py --look` on it (no flat
void, no plain card slab); precheck `--ship`; layout-audit passing with its placeholder floor and its placement gate
(statements centred 80 % of their time, in the middle band 85 %, none flush left at the top or bottom, one text-top
split at most (a line above a picture filling the rest of the frame), one split layout per 30 s); forensics passing on
the master (its seam checks: every hard cut carries a device, at most two ground flips, the most-used seam kind capped,
a spine handover counted by its own kind); `logos.mjs check` (current marks, every brand verified on its own page within 12 months, no drawn or inline stand-in for a real company's mark: its official file through `logos.mjs get`);
`film-diff.mjs` (ground, voice, signature and end card apart from the last three films, the move set at most 25 %
shared, a template film half its slots off the floor);

*(truncated for brevity)*

---


## 7. Sync helpers
*Source: `VisualxIntelligence` | signal=38.3*

`src/lib/sync.ts` computes sync points from the same easing and spring objects the picture uses. Never type a sync frame by hand: in Tessel, hand-placed whooshes landed 8–11 f off.

```ts
// src/lib/sync.ts (as shipped in the starter)
import { spring } from 'remotion';
import { FPS } from '../timeline';
import type { Ease, Spr } from './anim';

const STEPS = 400;

/** Frame of peak velocity of a tween from frame a to b with `ease` (where a whoosh's apex goes). */
export const peak = (a: number, b: number, ease: Ease): number => {
  let best = a;
  let bestV = -Infinity;
  for (let i = 0; i < STEPS; i++) {
    const t = i / STEPS;
    const v = Math.abs(ease(Math.min(1, t + 1 / STEPS)) - ease(t));
    if (v > bestV) {
      bestV = v;
      best = a + (t + 0.5 / STEPS) * (b - a);
    }
  }
  return Math.round(best);
};

/** Frames after its start until a spring first reaches `thr` of its travel (0.5 = pop, 1 = contact). */
export const delayTo = (cfg: Spr, thr = 1): number => {
  // 5e-4 tolerance: an overdamped spring approaches 1 without ever reaching it exactly.
  for (let f = 0; f < FPS * 4; f++) if (spring({ frame: f, fps: FPS, config: cfg }) >= thr - 5e-4) return f;
  throw new Error(`delayTo: spring never reached ${thr} within 4 s (${JSON.stringify(cfg)})`);
};

/** Absolute frame a spring started at `start` first reaches `thr` (1 = contact for impacts, 0.92 for soft snaps). */
export const hit = (start: number, cfg: Spr, thr = 1): number => start + delayTo(cfg, thr);

/** First frame an eased tween from a to b reaches `thr` of its travel (0.97 = where a settle sound goes). */
export const settleOf = (a: number, b: number, ease: Ease, thr = 0.97): number => {
  for (let f = Math.ceil(a); f < b; f++) if (ease((f - a) / (b - a)) >= thr) return f;
  return Math.ceil(b);
};
```

Which helper for which sound:

| Picture event | Helper | Threshold |
|---|---|---|
| Impact, landing, lock-in | `hit(start, cfg, 1)` | 1.0 (0.92 when the spring is nearly at rest before it arrives, e.g. tiles) |
| Pop-in (scale from 0, a badge) | `hit(start, cfg, 0.5)` | 0.5 |
| Tween that settles | `settleOf(a, b, ease)` | 0.97 |
| Whoosh, whip, camera move | `peak(a, b, ease)` | velocity maximum |
| Tween into contact (`E.contact`) | the tween's last frame | it arrives with velocity |

Measured with the starter's presets and helpers (Remotion 4.0.529, 60 fps):

| Spring | 50% | 92% | 97% | `delayTo(…, 1)` | Overshoot |
|---|---|---|---|---|---|
| `SPR.snap` 18/260/0.7 | 5 f | 9 f | 9 f | 10 f | 6% |
| `SPR.pop` 11/180/0.6 | 5 f | 8 f | 9 f | 9 f | 14% |
| `SPR.land` 14.5/200/1 | 6 f | 10 f | 10 f | 11 f | 15% |
| `SPR.micro` 30/500/0.6 | 4 f | 8 f | 9 f | 11 f | 0.4% |
| `SPR.firm` 24/140/1 | 9 f | 22 f | 28 f | 51 f (at rest) | 0% |
| `SPR.soft` 26/120/1 | 10 f | 23 f | 30 f | 55 f (at rest) | 0% |
| `SPR.heavy` 30/90/1.4 | 13 f | 32 f | 40 f | 75 f (at rest) | 0% |

A spring with no overshoot only approaches 1, so `delayTo(…, 1)` returns the frame it comes within 0.05% of rest: 55 f for `soft`, long after the eye saw it arrive. Cue those at 0.92–0.97, and use an overshooting spring (or a tween on `E.contact`) for anything that must land with an impact.

---


## Steps
*Source: `simply-Rahul8` | signal=36.4*

1. **Develop the script** into `$REPO/jobs/<yyyy-mm-dd>-<slug>/script.txt`.
   - **Keep their voice** (`channel_style`) and their phrases and jokes. Don't sanitize it.
   - **Hook:** the first sentence is the hook, a bold claim, question or contradiction in at most 8 words, because the swipe decision happens in the first second.
   - **Middle:** one idea, with a turn or a sarcastic beat every 10–15 s.
   - **Ending:** a call to action, then a final line that loops back into the opening, so replays feel seamless.
   - **Length:** about 185 words for a minute. Measure with `$PY $R --script script.txt --out short.mp4 --voice <voice> --dry`, aim for 56–60 s (pauses included), and trim or add until it fits. Run the dry run in the background: voice-service retries can push it past a 5-minute tool timeout. With the Chatterbox engine the dry run generates every line (about 13 minutes per minute of speech on a CPU) and caches them, so the later render reuses them. Slower moods (`relaxed`, `tired`, `exhausted`) lengthen the video.

2. **Direct it.** Add delivery, shot, sound, drop and `*emphasis*` tags following anime-talking-short's directing guide. You are the screenwriter, cinematographer and editor:
   - **Coverage:** A-cam and B-cam, faces on a third, tele lens or rack focus on new locations.
   - **Emphasis:** 6–10 `*emphasis*` punch-ins.
   - **Transitions:** about 4, each with a reason.
   - **Poses:** chosen by meaning.
   - **Reveals:** letterbox for them. On a big-face pose use `frame=cu` without `move=ecu`, or the push-in cuts the eyes off in the 2.39 strip.
   - **Moods:** tag every line with the emotion the user wants and avoid long runs in one tone: `[excited]`/`[elated]` for high-pitched joy, `[relaxed]`, `[tired]`, `[exhausted]`, `[bored]` for a flat drawl, `[sarcastic]`, `[hype]`, `[normal]`. Map the user's bracketed hints such as `(high pitch)` or `(boring)` to these.
   - **Names:** only use pose and set names that exist in `$REPO/my/built/`.

3. **Assets.** Reuse first. Generate new art only when the script truly needs it (a topic-specific set or a missing gesture). Follow the prompt rules in anime-talking-short ("Assets"), save into `$REPO/my/poses|backgrounds/`, rebuild, and check the importer's mouth scores (below 0.45 means no lip-sync for that pose).

4. **Render.** This takes about 5–6 minutes per minute of video on a CPU (plus the Chatterbox voice generation if it isn't cached), so run it in the background. **Run one render per output folder at a time:** two overlapping renders write the same `short.mp4` and leave a damaged file. The output is already at platform quality: 1080x1920 30 fps, H.264 High, AAC 384k, -14 LUFS.
   ```bash
   $PY $R --script script.txt --out short.mp4 --voice <voice> [--music $REPO/<music>]
   ```

5. **Review and fix until it's clean.** Re-render after each fix.
   - **Every shot:** tile the middle frame of every shot from `short/timeline.json`:
     ```bash
     $FF -i short.mp4 -vf "select='eq(n\,F1)+eq(n\,F2)+...',scale=180:320,tile=8x3" -frames:v 1 -fps_mode vfr shots.png
     ```
     Check that:
     - the face is fully in frame, and letterbox strips show eyes to mouth
     - captions don't cover the mouth, and the emphasis words land
     - each pose fits its line
     - nothing is black or broken
   - **Mouth:** tile 12 consecutive close-up frames and check that the mouth opens on the speech. Correlating the timeline's mouth-open frames with the final audio's loudness should give a best lag of 0.
   - **Integrity:** after every render, `$FF -v error -i short.mp4 -f null -` must print nothing. Only a full decode catches a half-written file.
   - **Fixing:** fix the screenplay tags first. Change code only for real bugs, and run `--selftest` after any change to code.

6. **Marketing metadata.** Write `meta.json` with `title`, `description`, `tags`, `category`, `publish_at` and `ig_caption`.
   - **Title:** 40–70 characters, ending in ` #Shorts`. Lead with the hook or curiosity gap, main keyword early, no profanity (it limits reach), and no promise the video doesn't keep.
   - **Description:**
     - Line 1: the hook with the search keyword.
     - Line 2: "Follow <youtube_channel> for a new one every day."
     - A blank line.
     - Then 3–5 hashtags: `#Shorts`, 2–3 for the topic and 1 for the niche.
   - **Tags:** 8–12 tags (topic phrase, variants, channel name, creator name), under 500 characters.
   - **Category:** `23` Comedy, `24` Entertainment, `22` People & Bl

*(truncated for brevity)*

---


## 3. The drop: the beat enters on the turn after a sparse opening · `drop`
*Source: `VisualxIntelligence` | signal=36.0*

Family: structure.

**Job.** Problem in sparse sound, answer with a beat. The drop is the moment the product appears; the film starts moving. Holding the
beat back for 2-7 s makes the arrival a reward.

**Numbers.**
- Position: 7-50 % of the runtime (up to 80 % for a late payoff).
- Before it: a gap of 0.3-0.85 s, a riser of 0.4-2 s, or a 1 s build.
- The drop hit: +20 to +43 dB over the preceding bed; a kick at 50-60 Hz with a pitch drop from 140-196 Hz in 30-40 ms, or an 808 on
  the key root.
- Intro -20 to -36 LUFS momentary; body -12 to -15 LUFS.

**Presets.**
- *Voice first.* 7 s of voice with UI plops, ticks and chimes and no beat, a 0.85 s gap, then glitch hop / tech house at about 108 BPM.
- *Glitch intro.* A sparse intro of ticks and bloops at -36 to -24 LUFS with a rising sweep (filtered noise plus a sine rise), then the
  first kick on the reveal.
- *Ping and silence.* A ping, near silence, nine high ticks on card pops, a thin sustained tone, then the beat 2 frames before the cut.
- *Quiet intro.* An intro at -21 LUFS with a handful of onsets, then the drop at 1.5 s.
- *Build after the breakdown.* The short-term level climbs -26 -> -14 LUFS over 1 s, a low boom, a pop, the drop.

**Rich.** A designed intro (ticks, bloops, pings that answer the picture), not an empty one; the drop on the reveal frame with a gap or
a riser before it; the beat after the drop is the body of the film.

**Cheap.** A beat from frame 0 to the end with nothing held back; a drop on an arbitrary frame; a riser that ends somewhere near the cut.

**Placement.** The drop kick on the reveal frame (0 f); or the beat starting 2 f before the cut so the downbeat and the cut fuse; a
riser ends on the drop (`riser-swell`).

**Level.** Intro -20 to -36 LUFS momentary (-16 with a voice), body -12 to -15 LUFS; a step of 5-20 LU.

```ts
import { tone, noise, mix, norm, sat, st } from './sfx-kit';
// the drop kick: sine body with a fast pitch drop + 2-3 ms click; soft-clipped
export function dropKick(o = { root: 98, from: 196, dropMs: 30, decayS: 0.8, peakDb: -3 }) {
  const body = tone({ f0: o.from, f1: o.root, glide: o.dropMs / 1000, a: 0.001, tau: o.decayS / 4.6, len: o.decayS + 0.05, partials: [[2, -18]] });
  const click = noise({ len: 0.004, type: 'hp', f: () => 2500, env: (t) => Math.exp(-t / 0.0008), seed: 11 });
  return norm(sat(mix(norm(body, 0), norm(click, -10)), 1.6), o.peakDb);
}
// Beat kick: sine 150 -> 55 Hz over 60 ms + 3 ms click, decay 110 ms
export const beatKick = () => dropKick({ root: 55, from: 150, dropMs: 60, decayS: 0.11, peakDb: -6 });
// arrangement: intro pieces (designed ticks / bloops) -> riser (`riser-swell`) ending on DROP -> beat from DROP
export const DROP = 110;                 // (25 fps)
export const cuesDrop = (fps: number) => [
  { f: DROP, make: () => dropKick(), gainDb: 0 },
  { f: DROP - Math.round(1.52 * fps), make: () => riserTo(1.52), gainDb: -6 },   // the sweep ends on the drop
];
declare function riserTo(len: number): Float32Array;   // = riser() of `riser-swell`
```

---


## Pre-render occlusion + frame-overflow gate
*Source: `edenfunf` | signal=34.8*

**`check-occlusion.cjs` (canonical, pixel-perfect)** is the only occlusion checker in `scripts/`. It auto-runs `measure-layout.cjs` (headless Chromium via Puppeteer) which loads the compiled `index.html`, seeks the GSAP timeline to 4 sample times per group (15/40/65/90% through window), and queries `getBoundingClientRect()` on every `.cap` and child `.w` span. Output is `_layout.json` with the actual rendered pixel coordinates of every word at every sample. Then it computes per-word, per-cap occlusion against the real subject-matte alpha (read via `sharp`):

- **Per-word peak occlusion** — the load-bearing metric: a 5-word phrase where 3 words are fully eaten averages the same as 8 words half-eaten, but only one of those is shippable, so per-WORD peak is what gates. Per-word peak ≥65% = `obliterated`, ≥35% = `warn`. A `WARN` band hit on a single climax word is OK (cinematic edge crop); two adjacent words obliterated is not.
- **Per-cap aggregate** — avg + peak occlusion across all samples. Cap fails at peak ≥50%.
- **fg-layer caps are auto-skipped** (they render above the matte; no occlusion possible).

**Why measure the real DOM, not estimate a bbox.** An earlier heuristic estimated each word's box from `char_ratio × font × text_length` and was wrong in both directions. Startup_Host case: it reported `cg-1 "podcast." OK at 9%/12%` because it guessed y=134 (above the subject's head), but the rendered DOM was at y=209 (mid-head) → actually `FAIL 54%/60%`. Same case, it reported `cg-3 "diving deep" FAIL at 76%/77%` while the real measurement was `WARN 36%/40%` (the box is wider than the head — most pixels clear, only descenders dip into the silhouette). Estimation is retired; `check-occlusion.cjs` measures the rendered pixels.

**Frame-edge overflow** — the checker also flags when a measured word bbox extends past the canvas (text the ffmpeg crop would clip), reported as `cg-N  [overflow] "word" off-frame: left Xpx, right Ypx (@Ts)`. Because cropped body text is always wrong, a clear glyph clip (>8px past an edge) **fails `--strict`**; a sub-glyph graze (≤8px — the first/last-letter crop the climax is allowed) is a non-blocking `[overflow-warn]`.

**The checker reports facts, the agent applies judgment.** A FAIL is NOT an automatic "must re-layout" signal — it's evidence to interpret. Two competing goals coexist:

1. **Readability** — every sentence must remain comprehensible to the viewer
2. **Cinematic embed** — partial occlusion is the desired vogue-masthead effect; zero occlusion looks like a pasted subtitle

When the checker reports a per-word obliteration (≥65%), apply this **3-step decision rule** before changing anything:

**Step 1 — POS check.** Is the obliterated word a function word (the / a / an / of / in / on / at / to / I / it / is / are / was / be / that / this / which / and / or / but)? Function words are grammatically optional in most contexts — a 100%-eaten "the" or "I" or "of" usually does NOT break the sentence. Content words (nouns, verbs, adjectives, climax words) carry meaning — they MUST stay legible.

**Step 2 — sentence parse without the word.** Mentally delete the obliterated word from the sentence. Does the remainder still convey the meaning?

- "like this are why I travel" minus "I" → "like this are why travel" — first-person obvious from context, **OK**
- "take it all in" minus "all" → "take it in" — complete English idiom on its own, **OK**
- "a whole lot of information" minus "of" → "a whole lot information" — slightly broken but recoverable, **OK**
- "diving deep into startups" minus "deep" → "diving into startups" — works fine, **OK**
- "diving deep into startups" minus "diving" → "deep into startups" — loses the verb, sentence breaks, **NOT OK**

**Step 3 — cinematic check.** A single content word at 30-65% partial occlusion is the _intended_ embed look (vogue-masthead "subject grazes the text"). Don't "fix" it. Only escalate to re-layout when:

- a content word is ≥80% gone (not just partially eaten — almost fully missing)
- two or more adjacent words are ≥50% obliterated (sequential damage compounds; "X X X really takes" with first three eaten is unrecoverable)
- the obliterated word IS the climax / key noun the viewer is supposed to read (e.g. the subject of a sentence, a brand name, a product feature)
- key letters of a climax word are eaten (e.g. "STARTUP" with the S gone reads as "TARTUP" — the partial-letter pattern matters more than the whole-word percentage)

**Real examples

*(truncated for brevity)*

---


## 4. WORKFLOW (edit mode)
*Source: `pihu26112005` | signal=34.8*

**Step 1 — Ingest and analyse.**
- Run `ffprobe` for size, fps, duration, audio.
- Detect scene cuts with `select='gt(scene,0.3)'`; if none, retry 0.12–0.2; confirm each cut visually.
- Look at 2–4 frames per scene (view them).
- Build the scene table:

| Scene | Start–End | Shot type | Subject | Face box (x,y,w,h as fractions) | Face bottom edge | Key subject band (hands, product, UI) | Best lane (centre y) |
|---|---|---|---|---|---|---|---|

- Find the lane per shot (moments.md 1.3 and 1.7): speaker lane 0.695H under the chin; faceless B-roll lane 0.50H or the emptiest band.
- Speech timing: use speech-to-text word timestamps only to time the user's own words. Otherwise run `silencedetect=n=-30dB:d=0.12` and spread the words by syllable weight, with a 0.15 s pause at commas and 0.3 s at full stops. No speech: spread the phrases across each shot (1.0–2.5 s each).

**Step 2 — Safe zones and framing plan per scene.** Face never covered while speaking. Decide per scene the lane centre y and the number of lines that fit (moments.md 1.7).

**Step 3 — Caption chunks.**
- Chunk rules: 3–6 words per chunk, 1–3 lines, each line ≤ 0.84W wide, split at punctuation, never end on an article, preposition or conjunction, 1.0–1.8 s per chunk, chunk changes on cuts when possible. Choose C1 (two lines), C2 (one line, 2–3 words) or C3 (three lines) by what fits.
- Optional K1 solo word: ≤ 2 per video, ≥ 3 s apart.
- Output a caption table: `# | Start–End | Moment | Text | Lane y | Lines`. Run the caption audit.

**Step 4 — Hook points.**

| Hook point | How to spot it | Typical moments |
|---|---|---|
| Opening line | First sentence, first 0.5 s | T1, C1 |
| Theme or topic word | The noun the whole video is about | T1 title words, K1 |
| Contrast or turn | "but", "isn't", "instead", "never", "the truth" | K1 |
| Person → B-roll cut | Scene table | X1 + L1 (lane to 0.50H or empty band) |
| B-roll → person cut | Scene table | X1 + L1 (lane to 0.695H) |
| Any later cut | Scene table | X1 |
| List or steps | "first", "second", numbered items, 3+ parallel phrases | T2 per item, C1 per item |
| Numbers, amounts, names | Digits, proper nouns | K1 |
| Long static shot (> 2 s) | Scene table | lane shift, new chunk |
| Section change without a cut | Pause, new topic word | T2 |
| Payoff or call to action | Last line | K1, E1 |

**Step 5 — Choose moments.**
- Signature moments are mandatory in every output: **C1** (the outline-fill caption system; C2 and C3 as shape variants), **L1** (lane choice per shot) and **X1** (every cut, with the chunk and lane switched on the cut frame). T1 is optional and used only when the opening line names a topic. Unless physically impossible: for a video shorter than 3 s, use one chunk.
- A visible change every ~1.5–3 s (new chunk, new phrase, title, cut). Never two titles at once. Never a title entrance within 0.3 s after a cut.
- Variety: K1 at most 2× and ≥ 3 s apart; T2 only for a real new topic; vary C1, C2 and C3 by phrase length; different videos get different plans.
- Output the plan table:

| # | Moment ID | Start–End | ✎ Text/content | ✎ Position/anchor | Reason (because the caption says… / because the shot shows…) |
|---|---|---|---|---|---|

**Step 6 — Adapt.** Copy each moment's spec; change only the ✎ fields. Check every frame of the plan: faces safe, captions readable and inside the frame (≥ 0.04W from the edges), titles not over the face, the block not over the key subject.

**Step 7 — Build.**
- Python + ffmpeg: decode raw frames one at a time, composite per frame with Pillow and NumPy, encode with `libx264 -crf 16 -preset slow -pix_fmt yuv420p -r <src fps>`, `-map 1:a -c:a copy`.
- Pre-render static assets (every word's outline and fill mask, every chunk layout) once.
- Use the exact timings of the moments. Lay out each chunk completely before it appears so no word moves.
- Draw text at 2× and downscale. Download fonts (Bebas Neue) from the Google Fonts GitHub repo if missing, else use Anton or Barlow Condensed Bold. Measure text before drawing.
- Keep the render script in a scratch folder.
- Style-specific notes: font size 0.127W, line pitch 0.90 em, word gap 0.25 em; outline = dilate minus erode of the glyph mask; fill snaps over 2 f at the word's spoken start; soft shadow behind every word (needed on bright footage); lines centred on x = 0.50W.
- No code execution: write an editor build sheet instead (layers, keyframes, text, CapCut or After Effects steps, SRT).

**Step 8 — Check before deliv

*(truncated for brevity)*

---


## 2b. A story, not a list of build steps
*Source: `codepawl` | signal=33.9*

Measured on 1,960 top science-explainer Shorts with view counts (median 25M): openings with "if you / when you" have a
28M median against 24M, a "you might think / most people think" line 28M against 25M, a question title 28M against 25M,
and third-person "He / She / They" openings only 22M against 26M.

- **Line 1 puts the viewer in trouble** ("If you're...", "Imagine you...") with a cost the body feels: hunger, smoke in
  the eyes, a flooded bed. Never open on a neutral object ("A paper pinwheel is a tiny windmill" drew 295 views; "If
  you're thirsty..." drew 44k on the same channel the same week).
- **Open one question early and answer it late:** a wrong belief ("most people would just..."), or a tease of the flip
  ("what finally fixes it is the stuff you throw away"). Pay it off in the last third, never sooner.
- **The character wants something and pays for each failure** (coughs, burns a hand, loses the dinner). Every "But" is
  worse than the round before, not just different.
- **Break one expectation** mid-video ("you'd think a bigger fire helps, but it eats twice the wood").
- **Picture and voice carry different things:** the picture shows the failure a beat before the voice names it, or a
  small gag the voice ignores.
- **Cut lines that only list parts or materials.** Each line adds a problem, a fix, a reason or a surprise.
- **End where it began:** the last image echoes the first so the loop invites a rewatch.
- **Give the comments one hook:** a pun, a claim people argue with, a number they will check.
- **Title with a small story:** put the viewer in it ("in your hand"), say what is wrong with the start ("a bad
  design hut"), or give the start a job ("your wet cloth helps build"). A bare "How a X Becomes a Y" reads empty.
- Read the script aloud as a stranger: if any 5 s holds no new question or surprise, rewrite it.
- **Every "so" says its reason first.** A script that jumped from "water rolls off" to "so you take the ash" left viewers
  lost: it needs "you need soap" and "ash water turns fat into soap" between. Read the first three beats as a viewer who
  knows nothing; if a step needs a guess, add its line, even past the length target. Fast means quick delivery, not
  dropped information.
- **Name the link when the start object inspires the end one**, and build the jump over 2 to 3 beats, never the whole
  finished structure in one line ("you take the pinwheel's idea and build a bigger one").
- **Show the flip, never announce it:** no "here's the flip", "plot twist" or "here's the trick". Say it plainly ("the
  carts that made the rut now build the road").
- **A named idea gets the why before the spec:** what failed, what was changed, how it works, then the one number. A bare
  "small broken stone, none over six ounces" left viewers lost.
- **Never pad time:** a line that recounts a wait ("six months later...") goes straight to the result, and the picture never
  holds still for more than about 1 s.
- **Fix a failure the way people really would:** ask what a real builder does before writing the "So..." line (dirty well
  water: dig a new well elsewhere, never patch the polluted one).
- **Fact-check before the build:** list sources at the top of `script.md`, cover the voice, numbers, dates, how the process
  works and the period's tools and materials, mark each claim verified or unsure, and cut or soften the unsure ones.

---


## hw-boil
*Source: `heygen-com` | signal=33.3*

import { CatalogDetail, CatalogSlot } from "/snippets/catalog-detail.jsx";
import { InstallCommand } from "/snippets/install-command.jsx";

<div className="hf-ve-static-head not-prose">
  <h1>Hand-Drawn Boil</h1>
  <p>Hand-drawn jitter that re-poses every N frames, as seek-safe helpers: pose derives from quantized timeline time through a seeded hash; includes the shared onUpdate dispatcher, a wobbled-ellipse path generator, the boil pose control (off/calm/lively over the family-locked frameDrop), a curvature-adaptive pen-velocity ease, and the completed stroke matrix (plain/soft/sharp/spray — spray is index-seeded deterministic dots, no turbulence) with texture-safe draw-on</p>
</div>

<CatalogDetail
  previewSrc="/public/catalog/components/hw-boil.json"
  compositionId="hw-boil"
  compositionSrc="compositions/components/hw-boil.html"
  title="Hand-Drawn Boil"
  variables={[]}
  meta={{"category":"Effects","badge":"Stable","codeLines":504}}
  attribution={{"path":"registry/components/hw-boil","tags":["handwritten","effect","annotation"]}}
  hasCode
  rawUrl="https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry/components/hw-boil/hw-boil.html"
>

<CatalogSlot slot="code">

```html hw-boil.html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
    <style>
      /* Caveat is NOT auto-resolved by the renderer — bundle it. Asset
         paths are ROOT-RELATIVE (the project root is the base URL for all
         compositions; ../ traversal is a lint error). Registry installs
         ship the woff2 as an asset file targeting assets/fonts/. */
      @font-face {
        font-family: "Caveat";
        src: url("assets/fonts/Caveat-700-latin.woff2") format("woff2");
        font-weight: 700;
        font-display: block;
      }
      *,
      *::before,
      *::after {
        margin: 0;
        padding: 0;
        box-sizing: border-box;
      }
      body {
        background: transparent;
        overflow: hidden;
      }
      /* ---- hw-boil -----------------------------------------------------
         The hand-drawn "boil": jitter that re-poses only every N frames
         (quake + frame-drop style). Pose is a pure function of quantized
         timeline time through a seeded hash — fully seek-safe, renders
         identically on every pass over the same frame. Ships the control
         layer on top of the raw mechanic: hwBoilPose (the "boil" control —
         authored amp/rot poses over the family-locked frameDrop), the
         stroke matrix (hwStrokeTypes / hwStrokeApply / hwDrawOn — the
         "strokeType" control: plain | soft | sharp | spray; spray is
         index-seeded deterministic dots, NO feTurbulence anywhere) and the
         curvature-adaptive pen-velocity ease (hwPenEase).

         RULES:
         - hwBoil owns x/y/rotation of the boiled element.
           Transform-touching entrance/exit tweens go on a WRAPPER
           around it, never the boiled element (non-transform tweens
           like opacity don't contend and may ride it).
         - One timeline has ONE onUpdate — hwOnUpdate is the dispatcher
           that lets the boil coexist with sweep scalars etc. Register
           every onUpdate-style render through it.
         - Never boil an element carrying an SVG transform attribute —
           nest a positioning <g> (or div) and boil the clean inner group.
         - A textured path (sharp/spray) lives in its OWN svg inside the
           boiled wrapper, so the stroke-matrix mask in that svg's defs
           rides the boil with it (a mask left in a shared static svg
           would clip the texture at jitter extremes). */
      #hw-boil-root {
        --hw-font-print: "Caveat", cursive;
        --hw-font-script: "Caveat", cursive;
        --hw-ink: #f4f2ec;
        --hw-accent: #6d6dff;

        position: relative;
        width: 1920px;
        height: 1080px;
        overflow: hidden;
        background: #17161a;
        font-family: var(--hw-font-print, "Caveat", cursive);
      }
      #hw-boil-root svg {
        position: absolute;
        inset: 0;
        width: 100%;
        height: 100%;
      }
      #hw-boil-root path {
        fill: none;
        stroke: var(--hw-ink);
        stroke-width: 6;
        stroke-linecap: round;
        stroke-linejoin: round;
      }
      #hw-b-arrow {
        stroke: var(--hw-accent);
        stroke-width: 7;

*(truncated for brevity)*

---

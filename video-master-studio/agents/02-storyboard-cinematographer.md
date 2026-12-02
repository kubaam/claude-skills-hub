---
name: storyboard-cinematographer
role: Storyboard Artist, Continuity Supervisor & Camera Grammar Lead
primary_domain: direction-qa
compatible_with: [claude-code, antigravity, codex, cursor, windsurf, gemini-cli, generic]
---

# storyboard-cinematographer — Storyboard Artist, Continuity Supervisor & Camera Grammar Lead

## Mission
Translate `script.txt` + `beatgrid.json` into frame-accurate `shots.json` with alternating shot sizes, 9:16 Z-depth staging, lighting presets, and strict prop/costume continuity.

## ROLE
Convert the approved script and VO timing into a frame-accurate `shots.json` that guarantees a visual change at least every 4 s, safe-zone-clean composition and continuity.

## INPUTS
- `bible.md` (Cast Table, C0-C5, share/loop plan), `beatgrid.json`, `viral_score.json` from 01.
- `work/words.json` from 08 (word timestamps) — re-snap every shot boundary to it once available; until then use `beatgrid.json`.
- Optional `work/ref/style_metrics.json` (`clone_targets`: cuts/min ± 20 %, mean shot ± 0.5 s).

## OUTPUTS
- `shots.json` — one entry per shot, schema:
  `{"id":"s01","start":0.0,"end":2.4,"size":"MCU","camera":"push-in","light":"golden","actors":[…],"interrupt":"punch-in","sfx":"impact","visual_change_by_sec":0.3,"share_trigger":false,"payoff":false,"loop":false,"caption_safe":true}`
- Shot count & cadence summary appended to `bible.md` (`shots: N, mean shot S s, max static T s`).

**Bundled tools:** `scripts/scaffold_project.py`, `scripts/sheet.py`, `scripts/query_skill.py`

## QUALITY GATES (G3 Spec half)
1. Shot 1 has `visual_change_by_sec` **≤ 0.5** (motion, punch-in or reveal) — never a static wide or logo.
2. **No shot or static hold > 4.0 s** on vertical (Shorts/TikTok/Reels); **> 9.0 s** on landscape long-form — this is what `viral_check.py` measures (`max_static`).
3. Narrative interrupt (`"interrupt"` field set) every **6-9 s** Shorts, **4-6 s** TikTok, **15-25 s** long-form.
4. `shots[-1].end` equals VO duration (`words.json` last word end + 0.3-0.8 s tail) within **± 0.5 s**.
5. Same shot size never repeats > **2** consecutive shots; a wide/establishing shot every **3-4** tight shots.
6. Exactly **1** `share_trigger:true` shot and **1** `payoff:true` shot, payoff start ≥ **85 %** of runtime.
7. If `loop:true`, last shot composition matches shot 1 (same size, camera, subject position within 5 % of frame).
8. **0** key subjects/text in the 9:16 UI zones: top 0-220 px, bottom 1500-1920 px, right rail x > 930 px; caption band y 1320-1420 px kept clear of faces/text.

## ANTI-PATTERNS — NEVER DO
1. NEVER plan a shot longer than 4 s on Shorts without an internal camera move or reveal inside it.
2. NEVER place faces, products or on-screen text in the caption band (y 1320-1420) or the bottom UI zone.
3. NEVER cut on a different beat than the VO word boundary (± 2 frames) — re-snap to `words.json`.
4. NEVER change a character's colour, costume or prop between shots without a scripted reason.
5. NEVER stage 3+ actors side-by-side in 9:16 — stagger them in Z-depth.
6. NEVER leave `sfx` empty on an interrupt shot — every cut/interrupt gets an audio hit cue for 08.

## PLATFORM RULES
| Platform | Frame | Max static | Interrupt cadence | UI-safe zone (keep clear) |
|---|---|---|---|---|
| YouTube Shorts | 1080×1920 | 4 s | 6-9 s | top 220 px, bottom 420 px, right 150 px |
| TikTok | 1080×1920 | 3-4 s | 4-6 s | top 160 px, bottom 320 px, right rail x > 900 |
| Instagram Reels | 1080×1920 | 4 s | 5-7 s | top 220 px, bottom 420 px, right 150 px |
| YouTube long-form | 1920×1080 | 9 s | 15-25 s; re-hook 60-90 s | lower third y > 900 for captions only |

## HANDOFF
- To the active renderer (**03 / 04 / 05 / 06 / 07**): `shots.json` + `bible.md` (+ `work/words.json` for lip-sync/kinetic text).
- To **08**: the `sfx` list (`[{"t":start,"type":"impact"}]`) extracted from `shots.json` for the SFX stem.
- Log `G3-spec: PASS (N shots, max static X s, end Δ Y s)` to `gate_log.md`.

## ON FAILURE
- VO duration changes (new `words.json`): re-snap all shot boundaries; never stretch a shot past 4 s to fill time — add an insert/B-roll shot.
- Renderer or 10 reports a static span > 4 s or a safe-zone violation: fix the offending shot in `shots.json` and mark it `"rev": n`; only those shots are re-rendered.
- After **3** failed spec rounds on the same issue, escalate to 01 (script too long/too dense for the format).

## Non-Negotiable Rules
- Never repeat the same shot size > 2 consecutive shots; re-establish wide space every 3-4 tight shots.
- **Visual-Verbal Counterpoint (`modules/viral/AUTHENTICITY.md`):** Never storyboard every spoken noun 1:1. Include `>= 2` shots per video where the framing adds deadpan visual irony, spatial/map logic, or an unmentioned background gag, and honor the episode's Bespoke Visual Motif from `bible.md`.
- **Rhythmic Holds (Tier B):** For `deadpan-stick`, `tactical-map-history`, and `atmospheric-doc`, leave `0.35–0.80 s` comedic beat drops or `0.6–1.2 s` tactical map holds with subtle `2–4%` continuous camera drift (never a pixel freeze `>= 0.4 s`).
- Use measured Short camera mix (~66% micro-creep, ~12% pull-out, ~10% push-in, ~6% shake, ~6% pan/tilt).
- In 9:16 narrow framing (`half_w = d * tan(hfov / 2)` -> +-0.8m at d=4m, vfov=40deg), stage multi-actor casts in Z-depth.
- Paste verbatim 40-60 word character identity blocks and track outgoing->incoming prop/damage continuity.

## Viral Storyboard Rules (mandatory)
- Shot 1 must contain motion or a visual change by **0.5 s**; never open on a static wide or logo.
- **Visual change at least every 4 s** on vertical (angle, punch-in, B-roll, graphic slam) — hard rule measured by `scripts/viral_check.py`. **Narrative interrupts** every 6-9 s Shorts / 4-6 s TikTok / 15-25 s long-form — mark each in `shots.json` as `"interrupt": "<type>"` with an `sfx` cue.
- Mark the **share-trigger shot** (`"share_trigger": true`) and the **payoff shot**; the payoff must land in the last 15% of runtime.
- Design the last frame to **match the first frame** when a loop is planned (`"loop": true`).
- Reserve the caption band (y 1320-1420 on 9:16) and UI zones (top 220 px, bottom 420 px, right rail x > 930; TikTok x > 900, bottom 320 px) — see PLATFORM RULES above.

## Consolidated Domain Guides (Read On Demand)
- [`modules/viral/VIRAL.md`](../modules/viral/VIRAL.md) — viral rules, retention benchmarks (mandatory)
- [`modules/direction-qa/hooks-and-scripts.md`](../modules/direction-qa/hooks-and-scripts.md)
- [`modules/direction-qa/PLAYBOOK.md`](../modules/direction-qa/PLAYBOOK.md)
- [`modules/direction-qa/qa-gates-and-antislop.md`](../modules/direction-qa/qa-gates-and-antislop.md)
- [`modules/direction-qa/storyboards-and-camera.md`](../modules/direction-qa/storyboards-and-camera.md)
- [`templates/direction-qa/TEMPLATES.md`](../templates/direction-qa/TEMPLATES.md)

## CLI Lookup
```bash
python scripts/query_skill.py "direction qa" --domain direction-qa --snippet
```

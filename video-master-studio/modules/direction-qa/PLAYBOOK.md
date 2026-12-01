# Direction, Storyboard, Script & QA (Hook Gate, Shot Ladder, Anti-Flicker, 7-Axis Critic)

- **Domain ID**: `direction-qa`
- **Consolidated Guides**: `3` focused markdown guides (distilled from `1711` raw docs across `132` repos)
- **Curated Production Templates**: `12` best-of-all templates in `templates/direction-qa/`

## Quick Query
```bash
python scripts/query_skill.py "<keyword>" --domain direction-qa --snippet
```

## Consolidated Domain Guides
- [`hooks-and-scripts.md`](hooks-and-scripts.md) — 12 top-scored deduplicated sections (42 KB)
- [`storyboards-and-camera.md`](storyboards-and-camera.md) — 10 top-scored deduplicated sections (46 KB)
- [`qa-gates-and-antislop.md`](qa-gates-and-antislop.md) — 10 top-scored deduplicated sections (46 KB)

## Top Curated Templates & Code Recipes
- [`templates/direction-qa/01_lattice_deform.py`](../../templates/direction-qa/01_lattice_deform.py) — """Lattice deform with linear interpolation is exact trilinear interpolation — a runnable example. (`458 lines`, from `TMHSDigital`)
- [`templates/direction-qa/02_evidence-log.py`](../../templates/direction-qa/02_evidence-log.py) — usr/bin/env python3 (`193 lines`, from `viettranx`)
- [`templates/direction-qa/03_retention_curve_checker.py`](../../templates/direction-qa/03_retention_curve_checker.py) — usr/bin/env python3 (`388 lines`, from `AIPMAndy`)
- [`templates/direction-qa/04_validate-shot-motion.py`](../../templates/direction-qa/04_validate-shot-motion.py) — usr/bin/env python3 (`332 lines`, from `hyt315`)
- [`templates/direction-qa/05_deliver.py`](../../templates/direction-qa/05_deliver.py) — requires-python = ">=3.10" (`225 lines`, from `alchaincyf`)
- [`templates/direction-qa/06_scene_cuts.py`](../../templates/direction-qa/06_scene_cuts.py) — usr/bin/env python (`377 lines`, from `VisualxIntelligence`)
- [`templates/direction-qa/07_validate.py`](../../templates/direction-qa/07_validate.py) — """Deterministic quality gates. An LLM cannot mark its own work approved.""" (`180 lines`, from `PintoKub`)
- [`templates/direction-qa/08_validate-beat-sync.mjs`](../../templates/direction-qa/08_validate-beat-sync.mjs) — usr/bin/env node (`284 lines`, from `VisualxIntelligence`)
- [`templates/direction-qa/09_story.py`](../../templates/direction-qa/09_story.py) — """Story / script engine for RBLX ANIMATES (rules: docs/STORY_ENGINE.md). No audio, no API calls. (`269 lines`, from `Harishisonline`)
- [`templates/direction-qa/10_test_film_build.py`](../../templates/direction-qa/10_test_film_build.py) — test_film_build.py (`295 lines`, from `qualixar`)
- [`templates/direction-qa/11_mcq.py`](../../templates/direction-qa/11_mcq.py) — """mcq: short answers while keying a Minecraft-mode short, so an agent asks one question per call instead of (`335 lines`, from `fahniazz`)
- [`templates/direction-qa/12_PanelToCanvasMaterialize.tsx`](../../templates/direction-qa/12_PanelToCanvasMaterialize.tsx) — panel-to-canvas-materialize —— miro-promo 84–92s (`352 lines`, from `howznguyen`)



## Production Recipe (agents 01 / 02 / 10)
1. **Agent 01 — concept (G1):** write 3 concepts, score each on the Viral Score (VIRAL.md §1, 5 signals × 0-4); keep only ≥ 12/20. Write `input/script.txt` with a hook whose first spoken words land in 0-0.2 s and state the paradox in ≤ 3 s.
2. **Agent 02 — storyboard (G2):** write `shots.json` (id, start, end, framing, motion, interrupt type, caption-safe flag). Every shot changes something within 0.5 s of its start; no shot static > 4 s vertical / 9 s long-form; a narrative interrupt every 6-9 s Shorts (4-6 s TikTok, 5-7 s Reels, 15-25 s long-form).
3. **Stills review (G4):** `python scripts/sheet.py work/preview_stills --out work/stills_sheet.jpg`; reject any frame with text in the top 220 px or bottom 420 px (320 px TikTok).
4. **Agent 10 — verification (G6-G8):**
   - `python scripts/qa_check.py out/final.mp4 --platform shorts --expected-fps 30 --sheet out/qa_sheet.png` → `QA GATE: PASS` (G6); save the report with `--json > out/qa_report.json`.
   - `python scripts/viral_check.py out/final.mp4 --platform shorts --words work/words.json --out out/viral_report.json --verbose` → `VIRAL GATE: PASS` (G7).
   - Human checks in `critic.md`: 7 axes each ≥ 8/10, sound-off test ≥ 4/5, Viral Score re-scored ≥ 15/20 (G8).
5. On any FAIL, route the defect to its owner (AGENTS.md "Defect → owner routing"); 3 attempts per gate, then escalate to agent 01; cap 8 critic rounds, else label `NOT APPROVED`.

## Quality Gates (measurable)
| Gate | Owner | PASS |
|---|---|---|
| G1 Concept | 01 | Viral Score ≥ 12/20; hook paradox stated ≤ 3 s |
| G2 Storyboard | 02 | `shots.json` valid; change ≤ 0.5 s per shot; interrupts on platform cadence |
| G4 Stills | 02/10 | 0 safe-zone violations; contact sheet reviewed |
| G6 Technical | 10 | `qa_check.py` → `QA GATE: PASS` (−14 ±1.0 LUFS, ≤ −1 dBTP, yuv420p, CFR, craft ≥ 6.5) |
| G7 Viral | 10 | `viral_check.py` → `VIRAL GATE: PASS`, score ≥ 75, 0 HARD fails |
| G8 Human | 10 | 7 axes ≥ 8; sound-off ≥ 4/5; Viral Score ≥ 15/20 |

## Viral Rules (from [`modules/viral/VIRAL.md`](../viral/VIRAL.md))
- Score every concept on the five signals before any production starts (VIRAL.md §1).
- Plan the retention curve against the C0-C5 checkpoints; each checkpoint needs a new open loop (§2).
- Pick interrupts from the catalog, never repeat the same type twice in a row (§3).
- Design one share trigger (§4) and one re-watch loop (§5) into the storyboard, not into the edit.
- Reject on any anti-viral pattern (§9): slow intro, logo opener, "in this video", dead tail.

## Anti-Patterns — NEVER
1. Approving a video because it "looks good" without both report files passing.
2. Hooks that start with greetings, context or "Did you know…" without a visual paradox.
3. Storyboards without timings, or shots that only "hold" for atmosphere on vertical.
4. Agent 10 fixing the video itself — it routes defects, it does not edit.
5. Counting a tool crash as a gate attempt, or skipping the retry log in `gate_log.md`.
6. Shipping a video marked `NOT APPROVED` as final.

## Worked Example
*Shorts "The bridge that sings", 29 s.*
- G1: concept B scored 14/20 (paradox 4, emotion 2, identity 2, punchline 3, rewatch 3) → chosen.
- G2: 11 shots, max static 2.8 s, interrupts at 6.1 / 12.9 / 19.4 / 25.7 s.
- G6: `QA GATE: PASS` (−14.2 LUFS, craft 7.4). G7: first attempt FAIL `hook_dead_air` 0.48 s → routed to 09, trimmed → `VIRAL GATE: PASS` (88).
- G8: axes 8-9, sound-off 5/5, Viral Score 16/20 → APPROVED.

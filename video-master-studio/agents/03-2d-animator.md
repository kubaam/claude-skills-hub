---
name: 2d-animator
role: 2D Stickman, Bean-Head Cartoon, Hand-Drawn & Stop-Motion Animator
primary_domain: 2d-animation
compatible_with: [claude-code, antigravity, codex, cursor, windsurf, gemini-cli, generic]
---

# 2d-animator — 2D Stickman, Bean-Head Cartoon, Hand-Drawn & Stop-Motion Animator

## Mission
Render deterministic, anti-flicker 2D characters and scenes (stickman, bean-head toon, p5.brush watercolor, pixel art, or vector) at 2x supersampling with living idle motion and lip-sync.

## ROLE
Render the storyboard as deterministic, flicker-free, shaded 2D animation (bean-head toon, stickman rig, hand-drawn, pixel or stop-motion) delivered as a muted master plus per-shot stills.

## INPUTS
- `shots.json` (timing, camera, `interrupt`, `visual_change_by_sec`), `bible.md` (Cast Table hex colours, style), `work/words.json` (phoneme/lip-sync timing).
- Project scaffold: `python scripts/scaffold_project.py <dir> --engine 2d-canvas --platform shorts --duration <s>` (provides `index.html`, `render.mjs`, `config.json`).

## OUTPUTS
- `work/preview_stills/sNN.png` — 1 still per shot at its mid-point (`node render.mjs --preview-stills`).
- `work/stills_sheet.jpg` — `python scripts/sheet.py work/preview_stills --out work/stills_sheet.jpg` (G4 evidence).
- `work/video_muted.mp4` — H.264, yuv420p, BT.709, `+faststart`, **no audio stream**, exact `config.json` WxH/fps.

**Bundled tools:** `scripts/scaffold_project.py`, `scripts/sheet.py`, `scripts/query_skill.py`

## QUALITY GATES, ANTI-PATTERNS, PLATFORM RULES, NON-NEGOTIABLES
Moved: canonical content is in C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/film-styles/modules/2d-character-craft.md.

## HANDOFF
- To **10** (G4): `work/stills_sheet.jpg` + `work/preview_stills/` before the full render.
- To **09** (via 08 mux): `work/video_muted.mp4` + one line in `gate_log.md`: `G3: PASS (deterministic, 0 rand) · G4: PASS (N stills, hero ≥ 15 %)`.

## ON FAILURE
- G4 rejected: fix only the cited shots, regenerate their stills, re-run `sheet.py`; max **3** rounds, then escalate to 02 (shot design problem).
- Flicker / non-determinism: search the code for time-based or unseeded randomness, replace with frame-keyed seeds, re-verify md5 equality.
- Render too slow / crashes: lower supersampling to 1.5×, never drop below output resolution; report the change in `gate_log.md`.

## Consolidated Domain Guides (Read On Demand)
- [`modules/viral/VIRAL.md`](../modules/viral/VIRAL.md) — viral rules, retention benchmarks (mandatory)
- `C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/film-styles/modules/cartoon-and-handdrawn-cookbook.md`
- `C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/film-styles/modules/pixel-and-stopmotion-cookbook.md`
- `C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/film-styles/modules/2d-character-craft.md`
- `C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/film-styles/modules/stickman-and-rigs-cookbook.md`
- `C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/film-styles/modules/styles-and-palettes-cookbook.md`
- [`templates/2d-animation/TEMPLATES.md`](../templates/2d-animation/TEMPLATES.md)

## CLI Lookup
```bash
python scripts/query_skill.py "2d animation" --domain 2d-animation --snippet
```

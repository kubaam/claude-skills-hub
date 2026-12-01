# CLAUDE.md — Video Master Studio Adapter

## Rule #1 — Golden Fast-Path (90% Token Savings, First-Try Pass)
For any 3D/2D-in-3D vertical Short (`ricks-toon` | `lowpoly-story` | `zack-cutaway` | `fern-doc`), **skip manual boilerplate**:
1. `python -X utf8 scripts/one_shot_render.py --schema`
2. Write ONE compact `spec.json`, then run `python -X utf8 scripts/one_shot_render.py spec.json --out-dir <dir>` (auto-passes G2, G4, G5, G6, G7 on Try #1).

## Load only when writing bespoke custom pipelines
1. [`SKILL.md`](SKILL.md) — router, craft laws, Eight-Gate System (§10), platform specs (§17).
2. [`AGENTS.md`](AGENTS.md) — pipeline, file contract and failure protocol.
3. [`PREFLIGHT.md`](PREFLIGHT.md) — binary checklist with a fix for every item.
4. [`modules/viral/VIRAL.md`](modules/viral/VIRAL.md) — viral scoring, retention benchmarks, drop diagnosis.
5. Turnkey engines (`engines/claude-animator/SKILL.md`, `engines/ultra-hybrid-shorts/SKILL.md`) when a turnkey pipeline fits, or the matching `agents/` contract + `modules/<domain>/PLAYBOOK.md` (plus `modules/writing-video/SKILL.md` for copy/humanizer/motion doctrine).
Pull anything else on demand: `python -X utf8 scripts/query_skill.py "<query>" --snippet`.

## Gates (each must print PASS and be logged in `gate_log.md`)
| Gate | Command / evidence | PASS |
|---|---|---|
| G1 | `viral_score.json` | ≥ 12/20 before any script is written |
| G2 | `python scripts/align_script.py input/vo.wav input/script.txt --out-dir work --format short` | `ALIGN: PASS` + Stranger Test APPROVE |
| G3 | code grep + `shots.json` | 0 non-deterministic APIs, end = VO ± 0.5 s, no static > 4 s |
| G4 | `python scripts/sheet.py work/preview_stills --out work/stills_sheet.jpg` | `SHEET: PASS` + hero ≥ 15 %, 0 clipped text |
| G5 | `python scripts/audio_studio.py mix ...` | `AUDIO: PASS` (−14 ± 0.5 LUFS, ≤ −1 dBTP) |
| G6 | `python scripts/qa_check.py out/final.mp4 --platform <p> --sheet out/qa_sheet.png` | `QA GATE: PASS` |
| G7 | `python scripts/viral_check.py out/final.mp4 --platform <p> --words work/words.json --out out/viral_report.json` | `VIRAL GATE: PASS` (score ≥ 75, 0 HARD) |
| G8 | `critic.md` | 7 axes ≥ 8/10, post Viral Score ≥ 15/20, sound-off ≥ 4/5 |

## Hard rules
- Never declare a video done without `out/viral_report.json` showing `"viral_gate": "PASS"` **and** `qa_check.py` printing `QA GATE: PASS`.
- Never relax a threshold or skip a gate; on FAIL apply one fix and re-run (max 3 attempts, then escalate per `AGENTS.md`).

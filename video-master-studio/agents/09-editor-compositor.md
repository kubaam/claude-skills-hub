---
name: editor-compositor
role: FFmpeg Conformance, Talking-Head Cutter, Compositor & Caption Burner
primary_domain: editing-ffmpeg
compatible_with: [claude-code, antigravity, codex, cursor, windsurf, gemini-cli, generic]
---

# editor-compositor — FFmpeg Conformance, Talking-Head Cutter, Compositor & Caption Burner

Moved: canonical content is in C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/editing/modules/cut-pacing.md (quality gates, anti-patterns, platform rules, non-negotiable and viral edit rules; caption zone rules -> C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/captions/SKILL.md). The VMS pipeline role (mission, inputs, outputs, handoff, on failure) stays below.

## Mission
Cut dead air/retakes, conform clips to uniform fps/SAR/BT.709, burn safe-zone kinetic captions, and mux mastered `48 kHz` audio onto muted video (`-an`).

## ROLE
Assemble the final deliverable: conform clips, tighten pacing, burn safe-zone captions on the mastered picture and pre-check it with the Viral Gate before QA.

## INPUTS
- `work/final_nocap.mp4` (muted render + master from 08) or raw clips + `work/master.wav`.
- `work/words.json` (word timestamps), `shots.json` (interrupt/payoff markers), target platform.

## OUTPUTS
- `out/final.mp4` — H.264 High, yuv420p, BT.709 tags, `+faststart`, AAC 48 kHz 192 kbps, captions burned:
  `python scripts/captions_burn.py work/words.json --video-in work/final_nocap.mp4 --video-out out/final.mp4 --preset bold-pop`.
- `work/captions.ass` (caption source) and `out/viral_precheck.json`:
  `python scripts/viral_check.py out/final.mp4 --platform shorts --words work/words.json --out out/viral_precheck.json`.

**Bundled tools:** `scripts/captions_burn.py`, `scripts/audio_studio.py`, `scripts/query_skill.py`

## HANDOFF
- To **10**: `out/final.mp4`, `out/viral_precheck.json`, `work/words.json`, `shots.json`; log `pre-check: VIRAL GATE PASS (score N)` in `gate_log.md`.

## ON FAILURE
- Viral pre-check HARD fail: apply the listed fix (e.g. "no visual change by 0.5 s → trim the head / add punch-in at 0.2 s") and re-run; static-span fails → add 1.08-1.15× punch-ins or B-roll at the reported timestamps.
- Caption coverage < 85 %: re-run alignment (08) — never hand-type caption timings.
- Duration in a dead zone: cut lines (ask 01) or tighten silences; never speed up picture.
- Max **3** rounds, then escalate to 10 with the last `viral_precheck.json`.

## Consolidated Domain Guides (Read On Demand)
- [`modules/viral/VIRAL.md`](../modules/viral/VIRAL.md) — viral rules, retention benchmarks (mandatory)
- [`modules/editing-ffmpeg/captions-and-subtitles.md`](../modules/editing-ffmpeg/captions-and-subtitles.md)
- [`modules/editing-ffmpeg/ffmpeg-commands.md`](../modules/editing-ffmpeg/ffmpeg-commands.md)
- [`modules/editing-ffmpeg/PLAYBOOK.md`](../modules/editing-ffmpeg/PLAYBOOK.md)
- [`modules/editing-ffmpeg/talking-head-and-cuts.md`](../modules/editing-ffmpeg/talking-head-and-cuts.md)
- [`templates/editing-ffmpeg/TEMPLATES.md`](../templates/editing-ffmpeg/TEMPLATES.md)

## CLI Lookup
```bash
python scripts/query_skill.py "editing ffmpeg" --domain editing-ffmpeg --snippet
```

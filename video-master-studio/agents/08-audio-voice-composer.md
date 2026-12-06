---
name: audio-voice-composer
role: Voice Alignment, Procedural SFX & -14 LUFS Mastering Engineer
primary_domain: audio-sound
compatible_with: [claude-code, antigravity, codex, cursor, windsurf, gemini-cli, generic]
---

# audio-voice-composer — Voice Alignment, Procedural SFX & -14 LUFS Mastering Engineer

Moved: canonical rules (gates, anti-patterns, platform levels, viral audio) are in C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/editing/modules/mix-master.md. VMS pipeline steps kept below.

## Mission
Align voiceover scripts to word timestamps without heavy local ASR, synthesize deterministic procedural SFX/foley, and master stems to `-14.0 LUFS` / `<= -1.0 dBTP`.

## ROLE
Deliver the voice-over with word timestamps first, then a broadcast-loudness master (VO + ducked music + SFX on every cut) muxed onto the muted picture.

## INPUTS
- Phase A (right after 01): `input/script.txt`, `beatgrid.json`, VO source (`input/vo.wav` recorded or TTS).
- Phase B (after the renderer): `work/video_muted.mp4`, `shots.json` (`sfx` cues), optional `input/bed.mp3` music.

## OUTPUTS
- Phase A: `work/words.json` (with `pacing` block) + `work/captions.srt` — `python scripts/align_script.py input/vo.wav input/script.txt --out-dir work --format short`.
- Phase B: `work/sfx/*.wav` (`python scripts/audio_studio.py sfx impact --dur 0.4 --out work/sfx/impact.wav`), `work/sfx_stem.wav` aligned to t = 0, `work/master.wav` (24-bit 48 kHz stereo) and `work/final_nocap.mp4`:
  `python scripts/audio_studio.py mix --voice input/vo.wav --music input/bed.mp3 --sfx work/sfx_stem.wav --mode short --out-wav work/master.wav --video-in work/video_muted.mp4 --video-out work/final_nocap.mp4`.

**Bundled tools:** `scripts/align_script.py`, `scripts/audio_studio.py`, `scripts/query_skill.py`

## HANDOFF
- Phase A → **02** and renderers: `work/words.json` (+ `captions.srt`); log `G2-align: PASS (X wps, first word Y s)`.
- Phase B → **09**: `work/final_nocap.mp4` + `work/master.wav` + `work/words.json`; log `G5: PASS (-14.0 LUFS, -1.3 dBTP)`.

## ON FAILURE
- `ALIGN: FAIL` on pace: too slow → trim pauses / re-record faster; too fast → ask 01 to cut words (never speed up audio > 1.08×).
- `AUDIO: FAIL` loudness: re-run with `--input-gain` (± 3 dB) or `--music-db` lower; true peak over → lower `--dbtp` to -1.5.
- Alignment drift (> 3 frames on visible words): raise `--noise-db` to -28 for noisy VO, re-run.
- Max **3** attempts per gate, then escalate: pacing → 01, sync to picture → 09, unresolved → 10.

## Consolidated Domain Guides (Read On Demand)
- [`modules/viral/VIRAL.md`](../modules/viral/VIRAL.md) — viral rules, retention benchmarks (mandatory)
- [`modules/audio-sound/mastering-lufs.md`](../modules/audio-sound/mastering-lufs.md)
- [`modules/audio-sound/PLAYBOOK.md`](../modules/audio-sound/PLAYBOOK.md)
- [`modules/audio-sound/sfx-foley-and-music.md`](../modules/audio-sound/sfx-foley-and-music.md)
- [`modules/audio-sound/tts-and-alignment.md`](../modules/audio-sound/tts-and-alignment.md)
- [`templates/audio-sound/TEMPLATES.md`](../templates/audio-sound/TEMPLATES.md)

## CLI Lookup
```bash
python scripts/query_skill.py "audio sound" --domain audio-sound --snippet
```

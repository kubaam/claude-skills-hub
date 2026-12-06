# Audio, Voice & Mastering (Alignment, Procedural SFX, -14 LUFS / -1.0 dBTP Mastering)

Moved: canonical content is in C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/editing/modules/mix-master.md.

Non-project VMS tooling kept below.

## Quick Query
```bash
python scripts/query_skill.py "<keyword>" --domain audio-sound --snippet
```

## Top Curated Templates & Code Recipes
- [`templates/audio-sound/01_koubo.py`](../../templates/audio-sound/01_koubo.py) — usr/bin/env python3 (`423 lines`, from `alchaincyf`)
- [`templates/audio-sound/02_score.py`](../../templates/audio-sound/02_score.py) — no copyrighted music). Replaces the old house track that was reused on every video. (`804 lines`, from `Harishisonline`)
- [`templates/audio-sound/03_kokoro_bridge.py`](../../templates/audio-sound/03_kokoro_bridge.py) — """Standalone Kokoro helper executed by a Python 3.11 runtime.""" (`209 lines`, from `AmitSubhash`)
- [`templates/audio-sound/04_validate_audio.py`](../../templates/audio-sound/04_validate_audio.py) — usr/bin/env python3 (`355 lines`, from `shuyicc`)
- [`templates/audio-sound/05_generate_edge_tts.py`](../../templates/audio-sound/05_generate_edge_tts.py) — usr/bin/env python3 (`312 lines`, from `shuyicc`)
- [`templates/audio-sound/06_audio.py`](../../templates/audio-sound/06_audio.py) — """按画面事件表合成配乐和音效，再和画面合成成片。 (`140 lines`, from `GODGOD126`)
- [`templates/audio-sound/07_toon_mix.py`](../../templates/audio-sound/07_toon_mix.py) — kinds: tap click pop whoosh thud ding paper bell alarm boing stab ticks roll slam buzz blip zip rise (`430 lines`, from `BetaVersionHQ`)
- [`templates/audio-sound/08_build_narration.mjs`](../../templates/audio-sound/08_build_narration.mjs) — fs.mkdirSync(audioDir, { recursive: true }); (`379 lines`, from `Mr-funny`)
- [`templates/audio-sound/09_test_audio_encode.py`](../../templates/audio-sound/09_test_audio_encode.py) — """Controlled synthetic tests; neither real-reference skill nor listening approval.""" (`220 lines`, from `Anelse0`)
- [`templates/audio-sound/10_audioLeveller.ts`](../../templates/audio-sound/10_audioLeveller.ts) — "Even Out Levels" — the first of the adaptive scripts. (`239 lines`, from `heygen-com`)
- [`templates/audio-sound/11_audio.py`](../../templates/audio-sound/11_audio.py) — usr/bin/env python3 (`61 lines`, from `Anil-matcha`)
- [`templates/audio-sound/12_audioCarve.ts`](../../templates/audio-sound/12_audioCarve.ts) — Voiceover carve: find the bands a voice occupies and dip a music bed there, (`761 lines`, from `heygen-com`)



## Production Recipe (agent 08)
1. Record/generate a dry VO at 48 kHz → `input/vo.wav`; the script in `input/script.txt` must match it word for word.
2. Align and check pace: `python scripts/align_script.py input/vo.wav input/script.txt --out-dir work --format short` (explainer: `--format explainer`, long-form: `--format long`) → `work/words.json`, `ALIGN: PASS`.
3. Build SFX from `shots.json` beats: `python scripts/audio_studio.py sfx impact --dur 0.4 --out work/sfx/hook.wav` (whoosh = transition, pop = text in, riser = pre-reveal, sting = reveal/ending). Place each 0-3 frames **before** its visual event; assemble into `work/sfx_stem.wav` aligned to t = 0.
4. Mix + master: `python scripts/audio_studio.py mix --voice input/vo.wav --music work/bed.wav --sfx work/sfx_stem.wav --mode short --out-wav work/master.wav --video-in work/video_muted.mp4 --video-out work/final_nocap.mp4` → `AUDIO: PASS`.
5. Listen once on phone speakers and once on headphones; log both in `gate_log.md`.


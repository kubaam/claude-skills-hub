# Audio, Voice & Mastering (Alignment, Procedural SFX, -14 LUFS / -1.0 dBTP Mastering)

- **Domain ID**: `audio-sound`
- **Consolidated Guides**: `3` focused markdown guides (distilled from `311` raw docs across `81` repos)
- **Curated Production Templates**: `12` best-of-all templates in `templates/audio-sound/`

## Quick Query
```bash
python scripts/query_skill.py "<keyword>" --domain audio-sound --snippet
```

## Consolidated Domain Guides
- [`tts-and-alignment.md`](tts-and-alignment.md) — 11 top-scored deduplicated sections (43 KB)
- [`sfx-foley-and-music.md`](sfx-foley-and-music.md) — 10 top-scored deduplicated sections (44 KB)
- [`mastering-lufs.md`](mastering-lufs.md) — 20 top-scored deduplicated sections (45 KB)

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

## Quality Gates (measurable)
| # | Check | PASS |
|---|---|---|
| 1 | Integrated loudness | −14 LUFS ±0.5 (master), ±1.0 at QA |
| 2 | True peak | ≤ −1.0 dBTP |
| 3 | Format | 48 kHz, 24-bit WAV master; AAC 192 kbps in MP4 |
| 4 | Pace (`align_script.py`) | 3.5-4.1 wps short; 2.5-2.8 explainer; 2.3-2.8 long |
| 5 | Music under VO | ducked −6 to −8 dB (short) / −10 to −14 dB (explainer) |
| 6 | SFX timing | 0-3 frames before the visual event; 0 late SFX |
| 7 | Silence | none ≥ 0.35 s in 0-3 s; none ≥ 0.8 s anywhere |
| 8 | Alignment | 100 % of script words present in `words.json` |

## Viral Rules (from [`modules/viral/VIRAL.md`](../viral/VIRAL.md))
- Hook audio starts at 0.0 s: first word or impact SFX inside the first 0.2 s (VIRAL.md §1 Signal 1).
- Use SFX hits as audio pattern interrupts on every 6-9 s visual interrupt (§3).
- Silence Echo loop: a 0.2-0.3 s drop to silence right before the punchline, never longer than 0.35 s in the hook (§5 Recipe 4).
- The video must still work sound-off (captions carry it); audio is the amplifier, not the crutch (§9).

## Anti-Patterns — NEVER
1. Single-pass `loudnorm` or a master outside −14 ±0.5 LUFS.
2. Music bed louder than the voice, or un-ducked under speech.
3. SFX landing after the cut (feels laggy) or on every single word (fatigue).
4. Copyrighted music without a licence; use procedural SFX or licensed beds.
5. Re-aligning captions after the edit changes timing without re-running `align_script.py`.
6. Clipping (> −1.0 dBTP) or 44.1 kHz assets mixed into the 48 kHz chain.

## Worked Example
*Shorts, 28 s VO, 106 words.*
- `align_script.py --format short` → 3.8 wps, `ALIGN: PASS`.
- SFX: impact at 0.00 s, 4 whooshes on cuts (2 frames early), riser 1.2 s before the reveal at 19.4 s, sting at 26.9 s.
- `audio_studio.py mix --mode short` → bed ducked −7 dB, master −14.1 LUFS / −1.3 dBTP, `AUDIO: PASS`.

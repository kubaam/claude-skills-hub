# Editing, FFmpeg & Captions (Silence Cut, Beat Sync, Safe-Zone ASS Captions, Conformance)

- **Domain ID**: `editing-ffmpeg`
- **Consolidated Guides**: `3` focused markdown guides (distilled from `896` raw docs across `134` repos)
- **Curated Production Templates**: `12` best-of-all templates in `templates/editing-ffmpeg/`

## Quick Query
```bash
python scripts/query_skill.py "<keyword>" --domain editing-ffmpeg --snippet
```

## Consolidated Domain Guides
- [`ffmpeg-commands.md`](ffmpeg-commands.md) — 13 top-scored deduplicated sections (45 KB)
- [`talking-head-and-cuts.md`](talking-head-and-cuts.md) — 11 top-scored deduplicated sections (45 KB)
- [`captions-and-subtitles.md`](captions-and-subtitles.md) — 11 top-scored deduplicated sections (43 KB)

## Top Curated Templates & Code Recipes
- [`templates/editing-ffmpeg/01_sound.py`](../../templates/editing-ffmpeg/01_sound.py) — usr/bin/env python3 (`149 lines`, from `montorox`)
- [`templates/editing-ffmpeg/02_make_sfx.py`](../../templates/editing-ffmpeg/02_make_sfx.py) — usr/bin/env python3 (`343 lines`, from `razamit`)
- [`templates/editing-ffmpeg/03_verify.py`](../../templates/editing-ffmpeg/03_verify.py) — usr/bin/env python3 (`347 lines`, from `Neelshah1810`)
- [`templates/editing-ffmpeg/04_bs.py`](../../templates/editing-ffmpeg/04_bs.py) — usr/bin/env python3 (`406 lines`, from `Fryingcasie`)
- [`templates/editing-ffmpeg/05_audio.py`](../../templates/editing-ffmpeg/05_audio.py) — usr/bin/env python3 (`426 lines`, from `Anelse0`)
- [`templates/editing-ffmpeg/06_assemble.py`](../../templates/editing-ffmpeg/06_assemble.py) — usr/bin/env python3 (`785 lines`, from `Ayan200712`)
- [`templates/editing-ffmpeg/07_test_film_sfx.py`](../../templates/editing-ffmpeg/07_test_film_sfx.py) — NAMES = ["whoosh", "tick", "thud", "paper", "typewriter", "riser", "hit"] (`118 lines`, from `qualixar`)
- [`templates/editing-ffmpeg/08_tts_lines.py`](../../templates/editing-ffmpeg/08_tts_lines.py) — """TTS 合成 + 字幕时间轴 —— math-concept-film 的唯一脚本工具。 (`260 lines`, from `liangdabiao`)
- [`templates/editing-ffmpeg/09_test_film_mix.py`](../../templates/editing-ffmpeg/09_test_film_mix.py) — test_film_mix.py (`262 lines`, from `qualixar`)
- [`templates/editing-ffmpeg/10_build_demos.py`](../../templates/editing-ffmpeg/10_build_demos.py) — usr/bin/env python3 (`219 lines`, from `Anelse0`)
- [`templates/editing-ffmpeg/11_renderer.py`](../../templates/editing-ffmpeg/11_renderer.py) — usr/bin/env python3 (`304 lines`, from `ashryaagr`)
- [`templates/editing-ffmpeg/12_verify_view.py`](../../templates/editing-ffmpeg/12_verify_view.py) — usr/bin/env python3 (`571 lines`, from `ythx-101`)



## Production Recipe (agent 09)
1. Conform every clip to the master spec before cutting: `ffmpeg -i in.mp4 -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,fps=30,format=yuv420p" -c:v libx264 -crf 18 -preset slow -an work/clips/sNN.mp4`.
2. Cut on the word: every shot boundary in `shots.json` snaps to a word start/end in `work/words.json` (±2 frames). Remove pauses ≥ 0.35 s in the first 3 s and ≥ 0.8 s elsewhere.
3. Concat → `work/video_muted.mp4`; mux `work/master.wav` from agent 08 → `work/final_nocap.mp4`.
4. Burn captions: `python scripts/captions_burn.py work/words.json --preset bold-pop --video-in work/final_nocap.mp4 --video-out out/final.mp4` (explainers: `--preset editorial`; TikTok: keep text x < 900).
5. Viral pre-check: `python scripts/viral_check.py out/final.mp4 --platform shorts --words work/words.json --out out/viral_precheck.json --verbose`. Fix every listed item before handing to agent 10.
6. Tech check: `python scripts/qa_check.py out/final.mp4 --platform shorts --sheet work/qa_sheet.jpg` → `QA GATE: PASS`.

## Quality Gates (measurable)
| # | Check | PASS |
|---|---|---|
| 1 | Video codec / pixel format / SAR | H.264 High, yuv420p, 1:1, BT.709, `+faststart` |
| 2 | Frame rate | CFR 30 (or 24/60 as briefed), no VFR |
| 3 | Audio stream | AAC 48 kHz ≥ 192 kbps, A/V duration Δ ≤ 0.10 s |
| 4 | Visual change | first change ≤ 0.5 s; no static > 4 s vertical / 9 s long-form |
| 5 | Silence | none ≥ 0.35 s in 0-3 s; none ≥ 0.8 s anywhere |
| 6 | Caption coverage / baseline | ≥ 85 % of words; baseline y 1320-1420; x 60-930 |
| 7 | Black / freeze frames | 0 black ≥ 0.1 s, 0 freeze ≥ 1.0 s |
| 8 | `viral_precheck.json` | `VIRAL GATE: PASS`, score ≥ 75 |

## Platform Export Specs
| Platform | Canvas | Duration window | Bottom UI safe zone | Flag |
|---|---|---|---|---|
| YouTube Shorts | 1080×1920 | 13-20 / 25-35 / 45-58 s (avoid 61-89 s) | 420 px | `--platform shorts` |
| TikTok | 1080×1920 | 7-15 / 21-34 s | 320 px + right rail x > 900 | `--platform tiktok` |
| Reels | 1080×1920 | 7-15 / 15-30 s | 420 px | `--platform reels` |
| YouTube long-form | 1920×1080 | 8-20 min | lower-third only | `--platform youtube --format long` |

## Viral Rules (from [`modules/viral/VIRAL.md`](../viral/VIRAL.md))
- First frame is already moving; no fade-in, no logo, no title card (VIRAL.md §1 Signal 1, §9).
- Place a pattern interrupt (zoom punch, cut, SFX hit, colour flip) every 6-9 s on Shorts, 4-6 s TikTok (§3).
- Loops: last frame matches the first composition so the replay is seamless (§5 Recipe 2 Circular Composition).
- Fix retention drops at C0-C5 by trimming, not by adding filler (§2).

## Anti-Patterns — NEVER
1. Mixing clips with different fps / SAR / pixel formats without conforming first.
2. Fade-from-black openers or end cards with a "thanks for watching" dead tail.
3. Captions inside the bottom 420 px (320 px TikTok) or behind the right action rail.
4. Re-encoding the final master more than once (generation loss) or exporting VFR.
5. Handing to agent 10 without a passing `viral_precheck.json` and `QA GATE: PASS`.
6. Cutting mid-word or leaving breath gaps ≥ 0.35 s in the hook.

## Worked Example
*Shorts, 31 s, 9 shots.*
- Conformed 9 clips at 1080×1920/30 fps; cut points snapped to `words.json` (max offset 1 frame).
- Removed 3 pauses (0.42 s, 0.9 s, 0.6 s) → duration 33.4 → 31.5 s, inside the 25-35 s window.
- `captions_burn.py --preset bold-pop` → coverage 96 %, baseline 1380.
- `viral_check.py --platform shorts` → first motion 0.07 s, interrupts every 6.8 s, `VIRAL GATE: PASS` (91); `qa_check.py` → `QA GATE: PASS`.

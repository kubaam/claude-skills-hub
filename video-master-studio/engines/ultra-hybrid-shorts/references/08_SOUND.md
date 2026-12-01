# Sound: voice is the clock, everything else is measured against it

Merged from animated-shorts-kit (levels from reference channels), inkbeat (levels, loudness, SFX density),
cartoon-short-kit (level lock, synthesized stems, twist sting), Stick3D-Pack and stick-figure-shorts (sparse SFX).
All tools are in `code/tools/` and need only Python 3.10+, numpy and ffmpeg.

## Pipeline (per video; work folder `code/work/<VIDEO>/`)
```bash
python tools/audio/words.py work/02_x/voice.wav work/02_x/words.json            # word timings (faster-whisper / whisper)
python src/engine/tools/timeline.py work/02_x/script.txt work/02_x/words.json work/02_x/voice.wav src/videos/02_x/timeline.ts
# ... build and lock the picture ...
python tools/audio/music.py work/02_x/music.wav --dur 58.4 --style march --stop 51.2
python tools/audio/sfx.py   work/02_x/cues.json work/02_x/sfx.wav --dur 58.4
python tools/audio/mix.py   work/02_x/voice.wav work/02_x/mix_raw.wav --music work/02_x/music.wav --sfx work/02_x/sfx.wav --dur 58.4
```
Then render with render.bat / render.command: when `work/<VIDEO>/mix_raw.wav` exists it masters and QA-checks
automatically (`tools/finish.py`). `--dur` = the composition length in seconds (TOTAL / 30).

## Levels (defaults in mix.py; decisions)
| Stem | Level | Why |
|---|---|---|
| voice | untouched | the clock; never edit or re-time it |
| music bed | -14 dB under the voice (gated RMS), allowed -20..-6 | inkbeat ~14 dB, ask-kit 10-15 dB; cartoon-short-kit's -6 dB measured too loud |
| SFX | gated <= -9 dB vs voice, every peak <= 0.4 x voice peak (-8 dB) | inkbeat: peaks ~8 dB under the voice so no hit pokes out |
| master | -14 LUFS integrated, -1 dBTP limiter, one linear gain | Shorts/TikTok/Reels norm; no compression so the ratios stay |
No ducking by default: with the bed 14 dB down it is not needed, and ducking changes the ratios you set.

## Music (music.py)
- Styles: `march` (cartoon-story default, curious and bouncy), `pluck` (light explainer), `tension` (it gets worse),
  `wonder` (reveal / night). One bed per video; `--stop` at the twist line: the groove stops, a low drone carries.
- The bed never stops before the twist (ask-kit: a bed that never stops). Fade-out at the end is built in.
- Pure synthesis: no samples, no licences, no content claims.

## SFX (sfx.py, cues.json)
`[{"t": 3.27, "kind": "whoosh"}, {"t": 5.10, "kind": "thunk", "gain": 1.2}]` with kinds: whoosh, whoosh_up, thunk,
pop, ting, sting, rumble, crash, click, boing, splash, scrape, tick, riser, swell.
- Story sounds on picture beats, 0-2 frames BEFORE the visual impact. Whooshes on big camera moves, a sting on the
  twist, thunk/crash on impacts, ting on reveals.
- Sparse: 6-8 per 20 s at most (inkbeat), never on every word, hits preferably in voice pauses (stick-figure-shorts).
- Lock picture timing before making sound. Any timing change = re-run sfx.py and mix.py.

## Honest limit
Claude cannot hear audio. Levels are set by measurement; the user's ears are the final judge. Ask the user to listen to
the preview once with headphones and once on a phone speaker.

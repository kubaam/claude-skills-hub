# Module: ffmpeg audio (loudness, ducking, voice clean-up, tempo, mixing)
Source: merged from kajisho5/ffmpeg-skill (scripts/loudness.py, audio.py, join.py, check.py, _common/decision.py, references/gotchas.md) and ychoi-kr/claude-ffmpeg-skill (SKILL.md audio section), MIT; loudnorm and ducking graphs re-run on FFmpeg 9.1 (Windows).

The YT factory's own master chain (BS.1770 meter, VO chain, SFX gains) is in `video-master-studio/modules/audio-sound/mastering-lufs.md` and `editing-ffmpeg/ffmpeg-commands.md`; this module adds the generic rules behind them.

## Loudness targets
| Destination | Integrated | True peak |
|---|---|---|
| YouTube, Shorts, TikTok, Reels, streaming | -14 LUFS | -1 dBTP |
| Podcast (Apple/Spotify) | -16 LUFS | -1.5 dBTP |
| EBU R128 broadcast | -23 LUFS | -1 dBTP |
| Japanese broadcast (ARIB TR-B32) | -24 LUFS | -1 dBTP |

loudnorm accepts I -70..-5 and TP -9..0. Check results within about 1-2 LU.

## Two-pass loudnorm (linear)
1. Measure: `ffmpeg -hide_banner -nostats -i in.wav -af "aresample=192000:filter_size=128:cutoff=0.995,loudnorm=I=-14:TP=-1:LRA=11:print_format=json" -f null -`. The JSON is the `{ ... }` block at the end of stderr, surrounded by other log lines: cut from the first `{` line to the `}` line before parsing.
2. Apply: `-af "aresample=192000:filter_size=128:cutoff=0.995,loudnorm=I=-14:TP=-1:LRA=11:measured_I=<input_i>:measured_TP=<input_tp>:measured_LRA=<input_lra>:measured_thresh=<input_thresh>:offset=<target_offset>:linear=true:print_format=summary,aresample=48000:filter_size=128:cutoff=0.995"`.
- Why 192 kHz: loudnorm's true-peak limiter works oversampled and outputs 192 kHz anyway. Always resample back explicitly; the default resampler (16 taps, cutoff 0.97) lost 0.6 dB at 20 kHz on a 48k-192k-48k round trip, `filter_size=128:cutoff=0.995` keeps it within 0.03 dB.
- `linear=true` is only a request. loudnorm falls back to dynamic mode (it compresses the range and can miss the target) when `measured_TP + (target_I - measured_I) > TP`, when `measured_LRA > LRA`, or when a measurement is unusable (`input_tp` 99, `input_thresh` -70, `input_lra` 0, `input_i` 0). Predict the mode from pass 1, and read `normalization_type` in pass 2's JSON. A test tone with LRA 0 always runs dynamic (verified).
- When linear is impossible because the peak is too high: put a true-peak limiter before loudnorm (below), or accept dynamic and say so.
- Pass 1 is per target: `target_offset` depends on I/TP/LRA, so re-measure for each target version.
- Measure after writing: a lossy encoder (AAC/MP3/Opus) overshoots true peak. If the written file exceeds the ceiling, re-encode with the loudnorm TP lowered by the overshoot, or raise the bitrate.
- Do not add a speech gate before measuring: EBU R128 integrated loudness already gates at -70 LUFS absolute and -10 LU relative (a speech-span gate moved results at most 0.6 LU).

## Check loudness and true peak
- Quick read: `-af ebur128=peak=true -f null -` (summary at the end of stderr: I, LRA, true peak).
- "Normalised" audio can still clip: always check true peak, not only LUFS.
- Ambience rule: a clip measured at -40 LUFS or below is room tone, wind or nothing. Do not raise it to a speech target (25 dB of gain raises noise, not content); leave the level and add narration or music.

## True-peak limiter
`aresample=192000:filter_size=128:cutoff=0.995,alimiter=limit=0.891251:level=disabled:latency=1,aresample=48000:filter_size=128:cutoff=0.995` (0.891251 = -1 dBFS; oversampling makes the sample-peak limiter act on true peaks; `latency=1` compensates its look-ahead delay; `level=disabled` stops auto make-up gain).

## Music ducking under speech (exact depth)
The sidechain compressor's depth depends on how far speech rises over the threshold (0 dB and 3 dB "amount" both ducked 9.7 dB, 60 dB ducked 18 dB). A sidechain gate gives an exact cut. Verified graph, `[music]` = bed, `[sc]` = speech key, AMOUNT dB of ducking, cut = 1 - 10^(-AMOUNT/20) (12 dB -> 0.749):
```
[music]asplit=2[mdry][mraw];[mraw]apad[mwet];
[sc]dcshift=shift=0.000001[key];
[mwet][key]sidechaingate=threshold=0.05:ratio=9000:range=0:knee=1:attack=20:release=250[mspeech];
[mspeech]volume=-0.749[mcut];
[mdry][mcut]amix=inputs=2:duration=first:normalize=0[ducked]
```
- The gate passes the bed only under speech; that copy, inverted and scaled, is added to the dry bed, leaving 10^(-AMOUNT/20) under speech and full level in pauses.
- `threshold=0.05` is linear (-26 dBFS); `knee=1` is a hard knee (the default soft knee 2.83 opened only about 2 dB over the threshold); `ratio=9000` closes the gate fully.
- `dcshift` puts a -120 dBFS offset on the key: agate's detector left the gate open on a key that starts with exact zeros.
- `apad` on the gated copy: since FFmpeg 7 each input is read on its own thread and sidechaingate forwards the first input's EOF without draining the key, so a bed ending before the speech lost the gate's tail. The final `amix` ends with the dry bed.
- Simple version when exactness does not matter (the compressor kajisho5 used before the gate): `[music][speech]sidechaincompress=threshold=0.05:ratio=8:attack=20:release=250[ducked]`; the depth then varies with the speech level.

## Voice clean-up chains
- Light: `highpass=f=80,acompressor=threshold=-18dB:ratio=2:attack=5:release=80:makeup=1`.
- Medium: `highpass=f=80,deesser=i=0.4,afftdn=nf=-25:tn=1,acompressor=threshold=-18dB:ratio=3:attack=5:release=80:makeup=2`.
- Strong: medium, then `deesser=i=0.6,acompressor=threshold=-24dB:ratio=4:attack=5:release=120:makeup=3` and the true-peak limiter above.
- Noise reduction alone: `afftdn=nf=-25:tn=1` (nf -80..-20 dB; tn tracks the noise floor).
- EQ bands: `equalizer=f=1000:t=q:w=1.0:g=3` (peak), `lowshelf=f=120:g=-2`, `highshelf=f=8000:g=1.5`, `highpass=f=40`.

## Mixing, sync and timing
- Add music, keep the original track out: `-i video.mp4 -i music.mp3 -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -shortest out.mp4`.
- Mix two tracks: `[0:a][1:a]amix=inputs=2:duration=first:normalize=0[a]`. `normalize=0` keeps levels; the default divides every input by the input count.
- Delay a track: `adelay=500|500` (ms per channel) or `adelay=24000S:all=1` (samples, all channels).
- Align a late-starting stream to zero and keep sync: `aresample=async=1:first_pts=0`.
- Tempo without pitch change: `atempo` takes 0.5-2.0 per stage (newer builds up to 100); chain stages so the product is the factor (`atempo=2,atempo=1.5` = 3x).
- Join audio-only clips: one sample rate and layout first (`aformat=sample_rates=48000:channel_layouts=stereo,asetpts=PTS-STARTPTS`), then `acrossfade=d=1:c1=tri:c2=tri` or `concat=n=N:v=0:a=1`.
- Mono to stereo before music/ducking when the deliverable is stereo: `-ac 2` or `pan=stereo|c0=c0|c1=c0`.
- Do not combine `adelay`+`apad` in `-af` with a separate `-vf` on one input: FFmpeg 7.1.1 (conda) and 8.0.1 deadlock (no CPU, no progress). Put both streams in one `-filter_complex`.
- Sync two recordings: cross-correlate loudness envelopes (coarse 20 ms, refine at 1 ms); trust it only with a clear peak, never as lip-sync proof. Takes over about 10 minutes from separate devices drift: correct the rate (`atempo` by the drift ppm) as well as the offset, then re-measure the output (offset and drift near 0).

## Silence
- Find: `-af silencedetect=noise=-35dB:d=0.5 -f null -` (stderr `silence_start/silence_end`); for content QC use -50 dB.
- Remove: cut the kept ranges with `atrim`/`trim` (or segment cuts) and join, keeping about 0.12 s of margin on each side so trailing words are not clipped. Listen at every cut where the level is not near silence.
- Dropout detection: pad the end (`apad=pad_dur=2`) before `silencedetect=noise=-80dB` so a tail running into the end is not reported as a dropout.

## Conversions (from ychoi)
- Extract MP3: `-vn -c:a libmp3lame -q:a 2 out.mp3`; WAV: `-vn -c:a pcm_s16le -ar 48000 -ac 2 out.wav`; AAC: `-c:a aac -b:a 192k out.m4a`.
- The output extension sets the codec; a `.wav` must be PCM, never AAC in WAV.
- Pick a track when there are several: `-map 0:a:1` (phones, OBS and iPhone files often carry extra tracks; most tools take only the first).

## Sources
- kajisho5/ffmpeg-skill (MIT licence, (c) 2026 kajisho5): scripts/loudness.py, scripts/audio.py, scripts/join.py, scripts/check.py, scripts/_common/decision.py, scripts/_common/probe.py, scripts/_common/eq.py, references/gotchas.md, references/ci-platform-pitfalls.md.
- ychoi-kr/claude-ffmpeg-skill (MIT licence, (c) 2025 Yong Choi): SKILL.md (audio operations).

# audio-sound — Mastering Lufs

> Consolidated best-of-all rules, numeric specs & code recipes (mined from `311` domain files across `81` repos).

## 4. Mix
*Source: `ww-w-ai` | signal=39.6*

- Master to **-16 LUFS integrated**, true peak ≤ -1 dBTP (render does this) with one static gain
  measured over the whole mix, never a single-pass `loudnorm`: it ramps its gain as it reads, so
  the start comes out quiet. When the gain needs the peak limiter, the limiter takes some loudness
  back, so the result is measured again and the gain corrected (at most 3 times, to within
  0.3 LU). The gain is capped at **+12 dB**: a mix that measures under -28 LUFS
  stays under -16. `render.mjs` prints `master gain capped at +12 dB: ...` with the gap in dB when
  that happens, and `review.mjs` prints a `note:` under the audio line when a file sits more than
  0.5 dB under -16 LUFS. Both are facts; raise the page's own sound level (below) or accept the level.
- If you mix with ffmpeg yourself, every `amix` sets `normalize=0`. Its default divides the sum by
  the inputs still playing, so the voice gets louder each time a line or an effect ends.
  `tests/amix-normalize.test.mjs` fails on any bundled `amix` without it.
- Narration is the loudest element; effects sit clearly under it; the bed lower still. The
  scaffold's `renderSfx` masters its own (bed + cues) mix to **-15 dBFS peak** by default, so with
  no cues the ducked bed alone sits around **-28 LUFS short-term during narration windows** —
  well under a -16 LUFS voice.
- **Ducked under the voice**: library cue sounds dip by `meta.sound.sfxDuckDb` (default **-2.5 dB**)
  while a narration line speaks, with **0.8 s** ramps in and out (`scripts/lib/duck.mjs`, shared by
  `render.mjs` and `dub.mjs`) — set it to `0` to turn ducking off. Gaps between lines shorter than
  **1.5 s** stay ducked: the windows merge, so the sound rises only in a real pause, never in the
  breath between two lines (a bed that rises and drops again there is heard as pumping). The
  music bed keeps its own, deeper **-10 dB** duck inside the page (`reel-audio.js` `duck()`, 120 ms
  ramps): words stay clear, effects stay audible, the bed all but disappears under speech.
- **Music that carries the film is dipped, not ducked away** (EV-55). When the music is a featured
  element and not a documentary bed (a scored Short, a build or timelapse film with a few narrated
  lines), it dips only about **2.5 dB** under a line, with **0.8 s** linear ramps and the same
  1.5 s window merge as the cue duck, over a static bed level about 4 LU under the voice. An
  11 dB duck in a project mix was heard as "the music drops almost to silence under narration"
  (owner 2026-10-31). The page's own -10 dB duck does not suit such a film: turn it off there and
  mix the music this way. Measure the result on the separate stems, not by ear: momentary loudness
  of voice and music during lines and of the music in the gaps (that film: voice -14.4, music
  -23.7 during lines, music -19.7 in gaps, -16 LUFS master), and write the numbers in `FILM.md`.
- **Fades.** Fade every decrease in sound level. Choose `fadeOutSec: 0` only for an intentional hard cut.
  `meta.sound.fadeOutSec` sets the final bed fade (default 30 ms); narration keeps its own clip fades.
  A file cue (a library file or a clip's sound) takes optional fade fields, in `plan.json`
  `cues` and in the entries `__reel.soundCues()` returns: `fadeInSec`, `fadeOutSec`, `endsAtCut`
  (the sound ends where the picture cuts) and, for cues on one `track`, `crossfadeSec`. The default
  fade-out is 30 ms; with `endsAtCut` it is 0.6 s (at most half the cue), so music or a clip's
  sound does not stop dead at a cut. A cue with `crossfadeSec` runs that long past the start of the
  next cue on its `track` and fades out over it while that cue fades in over the same span. Each
  cue is peak-normalised first and faded after, so a fade is never undone by the level; give the
  mix the unfaded source and the fade fields, not a file faded in advance. `scripts/lib/audio-mix.mjs`
  `resolveCueFades` is the rule; the filter graph shows it as `afade` after `volume`.
- **The music ends, it is not cut** (EV-65). A film that ends on music lets the piece resolve: a
  composed piece lands its final chord right after the last spoken line, nothing new starts after
  it, and it rings and fades over the last 2–3 s (one narrated Short: final chord 0.05 s after the
  last word, 2.5 s fade, end = last line + about 4 s). A piece shortened to the film is ended on a
  cadence, never stopped mid-phrase; a mix tool never cuts a narration line at the music's end, and
  ducks over each line's real file lengt

*(truncated for brevity)*

---


## 9. Master and verification
*Source: `VisualxIntelligence` | signal=35.2*

`master.py` (imported by `score.py`, also standalone) runs loudness passes: measure integrated loudness, gain to the target, then a true-peak lookahead limiter (4× oversampled detection, 4 ms lookahead, 80 ms release, ceiling 0.77 linear = −2.3 dBFS), repeated until within 0.05 LU, then fades the edges (3 ms in from zero at sample 0, at least 10 ms out onto the last sample). The ceiling leaves room for AAC, which adds 0.5–1 dB of peak. With a track, `finish(..., glue=False)` skips the saturation and air; `stage(x, lufs)` gain-stages a bed; `--measure` adds PLR.

```bash
python3 scripts/audio/master.py mix.wav public/audio/soundtrack.wav --lufs -14          # any mix
python3 scripts/audio/master.py --measure public/audio/soundtrack.wav --json -           # I, TP, LRA, PLR, loudest moment
```

**Loudness per film.** With a track, −14 LUFS integrated: streaming and social players normalise loud films down to about that and never turn quiet ones up. A sting of 8 s or less with a track may sit at −16. An effects-only film defaults to −18 LUFS: its loudness comes from a handful of accents, and pushing them to −14 puts the limiter on every one (−16 to −18 is the range; raise it only while the limiter stays under 1.5 dB). Set `"master": {"lufs": …}` or pass `--lufs`. Keep −1 dBTP after the encode either way.

Targets: the film's LUFS ±0.5; true peak ≤ −1.5 dBTP on the WAV and ≤ −1 dBTP after the encode; limiter under 1.5 dB at the payoff; LRA 5–8 LU for a film with a track of 20 s or more; the payoff 2–3 LU over the median momentary loudness, about 75–90% into the film; the end card 8–20 dB under the peak; the lockup element after a `stop` at −9 to −6 dBFS peak and 2 LU or more under the payoff; the tail's last 50 ms under −45 dB.

You cannot listen, so measure what a listener hears:

- **Sync:** `check-sync.py` cross-correlates the muxed audio with the WAV, then measures every placed effect and the music at every cut on the delivered file against its frame (±1 f), placing a ringing take (a tine, a bell) by its attack; it reports the share of cuts and of key state changes (the hit cues) that carry an onset within a frame and warns under 75 %: cuts land on the track's hits, and every key state change has its sound. `av-audit.py` matches onsets to intended times (`cues_sounded.json`) within ±2 f.
- **Levels:** the report's `over_bed` (each effect over the bed it was levelled against, per role) and `masked` (each effect over the bed in its best band: 3 dB for roles 4 dB or less over the bed, 6 dB for the rest). The payoff, the lockup or a structural sound that reads under the music in its best band fails, whatever the over-bed range says (audibility wins: raise its role's `bed_db` or cast another sound); more than 30 % of the effects masked warns.
- **Arc:** the momentary-loudness curve (`master.blocks()`): the intro under the body, the payoff highest, the dip, the ending.
- **Timbre:** `kit.py audition` (and `--over-bed`), `kit.py check`, and `listen.py`'s sound sheet.

---


## Evidence
*Source: `codepawl` | signal=32.4*

Read 2026-11-04 (V = at the owning source, R = reported by a secondary source or an abstract):

- [V] EBU R128 s1 (2020), short-form up to about 2 min: -23 LUFS broadcast, short-term max target + 5 LU, -1 dBTP,
  no LRA limit. https://tech.ebu.ch/docs/r/r128s1.pdf. EBU R128 s2 (2023): smartphones may get -20 to -16 LUFS.
- [V] Spotify: -14 LUFS, true peak under -1 dBTP, or -2 dBTP for masters louder than -14, for lossy transcodes.
  https://support.spotify.com/us/artists/article/loudness-normalization/
- [V] YouTube Stable volume narrows loud and quiet parts on playback (off for official music).
  https://support.google.com/youtube/answer/16619284. [R] YouTube's reference level is -14 LUFS; TikTok, Reels and X
  publish none (vendors say about -14 and -1 dBTP).
- [R] Torcoli et al., JAES 67(12) 2019, background ducking: at least 10 LU commentary over music, 15 LU over ambience;
  non-experts prefer about 4 LU more. Geary, Torcoli et al., JAES 68(11) 2020: voice over voice at least 20 LU.
- [V] De Man et al., AES 138 (2015), 98 mixes: preference rose with micro-dynamics (+0.26) and fell with 4 kHz octave
  energy (-0.21) and side-to-mid ratio (-0.32). https://joshreiss.github.io/documents/2015/DeMan%20Reiss%20-%20AES138.pdf
- [R] Re-recording mixer and editor tutorials (YouTube `Sh6kPfNDy5o`, `sbCd91VG22w`): dialogue first, subtractive EQ,
  music 10 to 20 dB under dialogue, effects set per cue, fade long effects up then duck them.
- [R] Phone speakers roll off between about 100 and 250 Hz; harmonics let the ear infer the missing fundamental.
Settled 2026-11-04 (second pass):

- Ducking: 10 ms detector, 30 ms early, 150 ms hold, 300 ms release, -8 dB start. [R] Resolve ducker guidance:
  recovery 300-600 ms (150-300 for fast short-form), rise 50-300 ms; Fairlight compressor default release 93 ms,
  hold 0-4000; [R] Premiere Auto Ducking defaults -8 dB, 500 ms fades; creator guides 6-12 dB, release 250-700 ms.
  The hold is a choice (no source has a number). Depth is not fixed: `auto_level` lowers music and beds until the
  voice is 11 LU over them, because the 10 LU rule is the goal and the dip only a means.
- Lossy headroom, measured: four clips mastered at -14 LUFS, ceilings -1, -1.5 and -2 dBTP, through ffmpeg AAC 128k
  and 96k, Opus 128k and 64k, MP3 128k. Decoded true peak rose 0.5 to 3.2 dB over the master's (worst: Kevin MacLeod
  "Latin Industries" through AAC 128k, -3.19 to -0.02 dBTP), so no fixed ceiling is safe for every clip. `mix.py`
  encodes the master to AAC 128k and Opus 64k, decodes, and lowers the ceiling until both stay under -0.3 dBTP
  (`codec_check`, default on), flagging a loudness miss over 0.5 LU if that costs loudness.
- Platform files, measured on downloads 2026-11-04: TikTok (MrBeast, 6) median -15.6 LUFS, range -23.4 to -11.7;
  YouTube Shorts (MrBeast, 6) median -13.3, range -16.5 to -9.1, true peak up to +1.0 dBTP; X (4 viral videos) median
  -17.8, range -22.2 to -15.1. No platform levels files on upload, so -14 stays: on target for YouTube, in the louder
  half of TikTok and X feeds. Instagram was not measured (needs a sign-in).
- De-essing, measured: per voiced STFT frame, energy at 5-10 kHz over 125-4000 Hz. Four approved
  narrations (four documentary Shorts): p99.9 +23.1 to +24.6 dB, max +24.2 to +25.4 dB. A cloned
  horror voice reached max +30.8. Rule: no harsher than anything the owner approved; frames over +25 dB get the 5-10 kHz band
  lowered by the excess, at most 4 dB ([R] tutorials 2-4 dB usual, 3-6 upper; [V] FabFilter: split band for mixes,
  s-sounds about 8-10 kHz; [V] Apple: sibilance 5-8 kHz female, 3-6 kHz male). On the cloned voice it cut 280 ms of
  60 s, max 30.8 to 27.5 dB. `deess: false` on a voice stem turns it off.
- Voice chain: high-pass 80 Hz on voice stems ([R] tutorial consensus 80-100 Hz, above 120 Hz thins). No compressor
  and no presence boost by default: ElevenLabs voices arrive level, and the owner prefers a soft top.
- SFX against music: no source has numbers for trailers, explainers or games ([R] NHK: preferred dialogue over
  background 0-13 LU, mean 7). The house rule stays ours, calibrated on cues the owner did not hear: every cue +6 dB(A) over
  the ducked music. [R] Trailers get impact from contrast (a dip or silence before the hit), not raw level.
- Panning: voice centre; effects follow the picture up to 75% (`foley.py` clamps `x`), an impact's body and tail at
  half its pan so the weight stays central, bass under 100 Hz mono. [R] sound

*(truncated for brevity)*

---


## Checking the finished film's sound
*Source: `alexgreensh` | signal=30.0*

Before the film goes to anyone, put numbers on the mix that was actually delivered. Two tools take
the rendered file and do it (give a film name for `out/<name>.mp4`, or point at a `.wav` or `.m4a`):

```
node tools/soundcheck.mjs <film|file>                 # the scorecard; exit 1 on any FAIL
node tools/soundcheck.mjs <film> --json --out x.json  # the same, as data
node tools/soundcheck.mjs <film> --allow 3.1:3.6      # the silence there is a declared held breath
node tools/soundsheet.mjs <film> -o out/<film>-sound.png   # one picture of it all
```

Each metric in `soundcheck` gets a status line: PASS, WARN or FAIL when it has a range, INFO when
it is only reported. Under them comes **START HERE**, the changes to make ranked by importance, and
every one is specific about where and what: "3.4 s hole at 0:03.4", "crowded body, strongest near
630 Hz: notch it a couple of dB", "mids decorrelated: narrow the stereo width below 2 kHz". The
numbers fall into five groups:

- level: integrated LUFS, true peak, loudness range, loudest 3 s, intro and end level, an
  11-point arc, the loudest moment;
- shape: when the first sound arrives, any holes mid-film, dead air after the last sound, the fade,
  the closing moment, an ending that cuts off, how many onsets and accents (sudden jumps in level)
  there are per second, and held breaths (short dips that come straight back);
- spectrum: how the energy splits across five bands (rumble, warmth, body, bite and sparkle,
  20 Hz to 16 kHz), plus the centroid;
- stereo: side vs mid, L/R correlation overall and per band (150 Hz-2 kHz is where phones comb
  the body away), and how much more than the expected 3 dB the mix loses folded to mono;
- picture (any file with video): frame-difference events, the share with an onset within 100 ms
  against a chance baseline, the events with no sound, and the median onset offset. INFO only:
  not every picture change is meant to be a cue.

The built-in ranges are for drawing films: -16 to -13 LUFS (web target -14, gentle films -16),
true peak at or under -1 dBTP, LRA at most 9 LU, sound by 0.5 s, no hole over 0.25 s, at most
0.5 s of silence at the end, 150 Hz-2 kHz correlation at least 0.3, at most 1.5 dB of extra mono
loss, and the rumble (under 80 Hz) at or under -5 dB of the energy.

When the user has films whose sound they love, score against those instead:
`node tools/soundcheck.mjs profile <films...> -o references/music/sound-profile.json`, then pass
`--profile references/music/sound-profile.json`. The profile shifts the ranges that are a matter
of taste (loudness, bands, width). The ranges a delivery must meet (true peak, first sound, holes,
end silence, mono loss) do not move.

`soundsheet` lays the whole soundtrack out on one timeline, top to bottom: a strip of frames, the
spectrogram, the waveform, momentary and short-term loudness with the integrated level and -14
marked, then rows of onsets, accents and picture events (a picture event turns red when no sound
lands on it). Holes and dead air at the end are shaded. Look at it before handing the film over;
a gap, a silent ending or a late accent is obvious on the page.

The metrics live in `engine/src/canvas-core/music/soundcheck.ts`, tested on synthetic faults in
`engine/test/soundcheck.test.ts`.

---


## Loudness is a register choice
*Source: `VisualxIntelligence` | signal=27.9*

The medians are −18.1 LUFS for Skale (25 of 28 quieter than −14) and −18.4 for the acclaimed set (14 of 18 quieter). In the acclaimed set, loudness follows length (Spearman ρ = −0.57, n = 18; Skale's films lean the same way only weakly): the four hotter acclaimed films all run 38 s or less (Figma glass, Granola 2.0, Material 3 Expressive, Arc on Windows: −12.1 to −13.0 LUFS); the three quietest are 55–69 s in-house AI walkthroughs (Claude Cowork, Linear Agent, Cursor 2.0: −32.6 to −35.8), which platforms will not raise. Register E alone spans −17 to −33 LUFS, and length separates its two films (Raycast 38.6 s at −16.9, Linear Agent 54.9 s at −32.9). Skale's voice films sit at −21.7; Extend reached 589k views at −31.1. earshot's 7 unnamed, mostly music-led films have a median of −14.8 (−22.2 to −7.3), so a −14 target belongs to that register, not to launch films in general ([[earshot-reconciliation]]).

- **−1 dBTP true peak, always.** 5 of 18 acclaimed films reach 0 dBTP or above; Skale's Wonder (first film) hits +1.2 and Contra x fal +0.7.
- **−14 LUFS is one option** for muted-autoplay feeds, not a standard. Write the target next to the register; [[launch-video-review]] checks both numbers.
- **Check on phone speakers.** Everything under 200 Hz vanishes there, so the sub cannot be the only thing carrying a sync point, and a sub-only gap must coincide with the picture's stillness ([[launch-video-motion]]) or a mid-band dip to register on a phone.

---


## Dynamics — how level behaves over time
*Source: `heygen-com` | signal=24.6*

| Effect | Parameters |
| --- | --- |
| `gain` | `gain` −60–12 dB (0) **AUTO** |
| `compressor` | `threshold` −60–0 dB (−24) · `ratio` 1–20 (4) · `attack` 0.01–2000 ms (20, log) · `release` 0.01–9000 ms (250, log) · `knee` 1–8 (2.83) · `makeup` 0–36 dB (0) · `mix` 0–1 (1) |
| `limiter` | `limit` −24–0 dB (−1) · `attack` 0.1–80 ms (5) · `release` 1–8000 ms (50, log) · `level_out` −24–24 dB (0) |
| `truepeak` | `ceiling` −24–0 dBTP (−1) · `lookahead` 0.5–10 ms (3) · `release` 10–2000 ms (80, log) |
| `gate` | `threshold` −80–0 dB (−35) · `range` −80–0 dB (−24) · `ratio` 1–20 (10) · `attack` 0.01–9000 ms (1, log) · `release` 0.01–9000 ms (100, log) · `knee` 1–8 (2.83) |

Cuts on `gain` reach −60 dB, boosts stop at +12: it is a level stage for making
room, and a chain that could add 40 dB would clip long before that was useful.
`knee` of 1 is a hard corner. `mix` below 1 blends the dry signal back in
(parallel compression). `range` is how far down the gate pulls when closed.

`limiter` is an envelope follower: it reacts to the level of the signal, has no
lookahead, and can let a sample peak or an inter-sample peak through. `truepeak`
is the one to use for a delivery ceiling. It estimates the true peak on a 4x
oversampled signal, reads `lookahead` ms ahead so the gain is already down when
the peak arrives, and holds that estimate at `ceiling`. Channels share one
gain. It delays its output by `lookahead` plus about 0.3 ms (3.3 to 10.3 ms across
the range): the offline render trims that delay, live preview plays it, so the
sound is that much behind the picture. A seek clears the limiter's delay line and
held gain on a group or master bus. Changing `lookahead` rebuilds the node.

The ceiling is held against that 4x estimate, not against the waveform itself. A
4x interpolator cannot see the peaks of content close to Nyquist, so the true peak
can end above `ceiling`. Measured against an ideal 16x interpolation, tones, pink
noise and a dense mix ended at most 0.6 dB over. Full-band white noise driven 8 dB
or more into the limiter ended 1.2 to 1.7 dB over (median 1.4 dB, 28 runs of 10
to 30 s). A meter that also reads at 4x, such as ffmpeg's `ebur128=peak=true`,
reports that same noise about 0.1 dB over, so it will not show the miss. Under a
hard delivery limit set `ceiling` at least 2 dB below it: −3 dBTP for a −1 dBTP
limit.

---


## 8. Mix
*Source: `VisualxIntelligence` | signal=24.6*

| Stage | With a track | Effects-only | Why |
|---|---|---|---|
| Bed | the edit's segments and joins, staged to −18 LUFS integrated, then `music.gain_db`; no EQ, no saturation | none | a mastered track at −8..−10 LUFS comes down 8–10 dB, which leaves headroom for effects at bed + 8 dB |
| Stop-down | before every hit, drop and swell (§8.1) | the 0.2–0.7 s with no effect before the lockup | the breath is what makes the hit land |
| Ducking | none, anywhere | none | effects ride the bed by timing and spectrum, not by level |
| Effects | the takes at the plan's gains, dry, a 30 Hz high-pass | the takes at `level_db`, landings and moves through a 0.7 s room, keys and clicks dry | the launch members carry their own short space, and the pop-in thumps and sub hits keep their low end |
| Silences | everything mutes, effects included | the same | true silence for a designed freeze |
| Master | 28 Hz high-pass → mono below 120 Hz → 2:1 bus compressor above −14 dBFS → no glue (the track is already mastered) → loudness passes with the true-peak limiter | the same with soft saturation and an air shelf | §9 |
| End | the music's own ending (its ring, a 2–3 s fade, a hit that rings) inside the tail; the bed and the effects fade over `master.fade` (1.3 s) to zero 30 ms before the end; last 480 samples zero | the same | the delivered audio ends on a decay into digital silence, never a cut |

---


## 8. 已做的自检（我听不到声音，全部靠数据）
*Source: `VisualxIntelligence` | signal=24.2*

**验证了什么**
1. **音高**：全部 97 件采样乐器的每个采样都用 yin 测过基频，写进 `index.json`；按八度一致性投票修正了文件名的八度约定（VSCO/VCSL 多数 +12，Karoryfer −12，定音鼓用频谱主振动模）。61 件乐器的首音**单独渲染后用 librosa.pyin 抽查：59/61 在 ±50 音分内，通过者中位偏差 +3.7 音分、最大 16 音分**；2 个“失败”都是已知且核对过的：管钟（虚拟音高，频谱 2:3:4 分音确认击音正确）、`organ`（16′ 音栓，基频低八度）。在成片混音里直接抽查同样 61 个首音：57/61 通过，另外 4 个（钟琴、管钟、二胡、班卓）是被上一件乐器的余音干扰或虚拟音高，单独渲染/频谱核对均正确（钟琴单独渲染频谱峰 = D6 +12 音分）。
2. **物理建模**：11 个预设 × 2–3 个音高全部 pyin 命中（±1 音分内）；古琴 `bend` 的 pyin 轨迹与设定一致（0.8→1.4 s 从 50 滑到 52）；泛音音高正确；琵琶轮指实测 13.3 次/秒（设定 14）；三味线 sawari 开/关的持续段频谱重心 2030 Hz / 1500 Hz；衰减时间 guqin≈4.3 s、pipa≈2.1 s、shamisen≈0.9 s、banjo≈1.0 s（-30 dB 外推的 T60）。
3. **成片数值**：85.5 s、48 kHz 立体声、无 NaN/Inf、峰值 −2.0 dBFS、0 个削波样本；0.5 s RMS 中位 −24 dBFS。
4. **长音延长**：小提琴组/大提琴组/长笛/小号/圆号/单簧管/双簧管/手风琴/风笛/二胡/萨克斯/管风琴渲染 14–25 s 长音，延长段无静音洞、电平与原录音一致（见上条数据）。
5. **所有乐器**都实际加载并渲染过一次（无异常、无 NaN），所有打击变体各打一次，峰值已按变体归一到 ~0.4。

**没法验证的**
- 主观音色是否"像"、混音是否好听、力度层切换是否平滑、延长拼接处是否有可闻的相位/音色跳变——只能靠数据间接判断，建议第一次用时自己耳朵听一下（每件乐器弹一个小动机即可）。
- 物理建模的"民族味"（古琴的松沉、三味线的 sawari 质感）只按物理参数和频谱趋势调过，没有和真实录音做听感对比。
- 微分音、超出采样音域 ±6 半音以上的移调音色。

---

---


## Done when, checked against the original brief
*Source: `qualixar` | signal=23.4*

| Requirement | Status | Evidence |
|---|---|---|
| final.mp4 1080x1920, 30 fps, exactly 15.0 s, H.264 + AAC | met | `check_delivery.sh --size 1080x1920`: h264, yuv420p, 1080x1920, 30/1, duration 15.000000s, aac 48 kHz stereo, -14.0 LUFS, true peak -1.5 dBTP. Result: PASS |
| Background #101114, text #F7F5F0, accent #FFB224, Space Grotesk Bold | met | CSS tokens in `index.html`. Stills show Space Grotesk loaded from `vendor/fonts` (its flagged "1" and open "y" in `t_005.50s.png`, `t_003.00s.png`), not a fallback face |
| Every line spelled exactly | met | Read in `checks/t_001.00s.png` ("Your animations feel cheap?", set on three rows), `t_003.00s.png` ("3 rules." / "15 seconds."), `t_005.50s.png`, `t_008.50s.png`, `t_011.50s.png` (rules 1 to 3, one row each) and `t_014.50s.png` ("Save this.") |
| First frame (0.0 s) already shows the hook text, and it is moving | met | `checks/t_000.00s.png` shows the full hook (ink x 206-743, y 655-957). `t_000.10s.png` differs: y 651-953, so it has drifted 4 px up in 0.1 s (power2.out drift from t = 0) |
| Hook at 96 px, "3 rules. 15 seconds." at 80 px, "Save this." at 120 px | met | `index.html`: `#t1` 96 px, `#t2` 80 px, `#t6` 120 px. Rules are 60 px (the brief gives no size) |
| Stills at 1.0, 3.0, 5.5, 8.5, 11.5, 14.5 s: all text and the dot inside the safe box | met | `bounds.py --safe top=288,bottom=672,left=64,right=192`, inside = true on every one. Boxes: 1.0 s x 206-743, y 629-931; 3.0 s x 250-698, y 694-843; 5.5 s x 193-756, y 543-787; 8.5 s x 222-771, y 543-787; 11.5 s x 148-802, y 543-787; 14.5 s x 199-750, y 723-810. Also true at 0.0 s, 4.3 s, 8.6 s (dot right edge x 885 of the 887 limit) and 14.9 s |
| Every line at most 824 px wide, centred in the box | met | Ink widths (`bounds.py` per line): hook rows 204, 504, 538; "3 rules." block 449; rule lines 564, 508, 655; "Save this." 552. Widest is 655. Ink centres fall at x 474.5-475 against the box centre 476 |
| Rule 1 eases out: at 4.6 s the dot has covered more than half | met | `t_004.60s.png`: dot centre x 398.5. Start centre 86, rest centre 475.5, so it has covered 312.5 of 389.5 px = 80 % (power3.out at one third of the way predicts 80 %) |
| Rule 2 eases in: at 7.8 s the dot has covered less than a fifth | met | `t_007.80s.png`: dot centre x 480.5, rest 475.5, end 865.5. It has covered 5 of 390 px = 1.3 % (power3.in at one third predicts 1.2 %) |
| Rule 3 is linear: 10.5, 11.0 and 11.5 s show the same 90 degree step (within 5) | met | Dot centres (orbit centre 475.5, 767.5): 10.5 s (555.5, 767.5), 11.0 s (475.5, 847.5), 11.5 s (395.5, 767.5). Angles 0.0, 90.0, 180.0 degrees: each step 90.0. Orbit radius 80 px (a 160 px circle) |
| "Save this." fully on screen and unmoving from 13.3 s to 15.0 s | met | Ink box x 199-750, y 723-810 at 13.3, 14.0, 14.5 and 14.9 s, identical to the pixel. `freezedetect` reports a freeze from 13.13 s to the end. Fully on screen at 13.3 s (`t_013.30s.png`) |
| Captions: none | met | No caption layer in `index.html`; the only text is the six lines |
| Sound: quiet bed with a tick at 2.0, 4.0, 7.0, 10.0, 13.0 s | met | Level above 1.5 kHz in a 0.1 s window: 1.5 s -35.8 dB, 2.0 s -3.8, 3.0 s -37.9, 4.0 s -2.6, 5.5 s -21.1, 7.0 s -2.7, 8.5 s -14.0, 10.0 s -3.7, 11.5 s -11.9, 13.0 s -4.0, 14.0 s -21.2. Each tick is 10 dB or more above the bed around it |

---


## Reference
*Source: `VisualxIntelligence` | signal=23.4*

| `tick` | Bad | Good |
|---|---|---|
| Length | 640 ms, reverb tail | 70 ms, last 10 ms faded |
| Channels, rate | stereo, 48 kHz | mono, 44.1 kHz, 16-bit WAV source |
| Lead-in | 12 ms before the hit | 0 ms above −60 dBFS |
| Peak | −0.2 dBFS | −3 dBFS |
| Low end | full range | high-passed at 180 Hz |
| Shipped as | the WAV | `tick.mp3` at 128 kbps, or Opus |

Gold example: the files `scripts/sound-family.mjs` writes (leading silence trimmed below −60 dBFS, tail cut, 10 ms fade, peaked to −3 dBFS); compare yours against them.

Check: `ffprobe` each file for channels, sample rate and duration against its category band, and `ffmpeg -i tick.wav -af astats -f null -` for the peak. Then play each tick beside a −16 LUFS reference tick, by ear, on a laptop speaker.

---


## 9. Navigation Patterns (HIGH)
*Source: `AThevon` | signal=22.3*

- `bottom-nav-limit` - Bottom navigation max 5 items; use labels with icons (Material Design)
- `drawer-usage` - Use drawer/sidebar for secondary navigation, not primary actions (Material Design)
- `back-behavior` - Back navigation must be predictable and consistent; preserve scroll/state (Apple HIG, MD)
- `deep-linking` - All key screens must be reachable via deep link / URL for sharing and notifications (Apple HIG, MD)
- `tab-bar-ios` - iOS: use bottom Tab Bar for top-level navigation (Apple HIG)
- `top-app-bar-android` - Android: use Top App Bar with navigation icon for primary structure (Material Design)
- `nav-label-icon` - Navigation items must have both icon and text label; icon-only nav harms discoverability (MD)
- `nav-state-active` - Current location must be visually highlighted (color, weight, indicator) in navigation (HIG, MD)
- `nav-hierarchy` - Primary nav (tabs/bottom bar) vs secondary nav (drawer/settings) must be clearly separated (MD)
- `modal-escape` - Modals and sheets must offer a clear close/dismiss affordance; swipe-down to dismiss on mobile (Apple HIG)
- `search-accessible` - Search must be easily reachable (top bar or tab); provide recent/suggested queries (MD)
- `breadcrumb-web` - Web: use breadcrumbs for 3+ level deep hierarchies to aid orientation (MD)
- `state-preservation` - Navigating back must restore previous scroll position, filter state, and input (HIG, MD)
- `gesture-nav-support` - Support system gesture navigation (iOS swipe-back, Android predictive back) without conflict (HIG, MD)
- `tab-badge` - Use badges on nav items sparingly to indicate unread/pending; clear after user visits (HIG, MD)
- `overflow-menu` - When actions exceed available space, use overflow/more menu instead of cramming (MD)
- `bottom-nav-top-level` - Bottom nav is for top-level screens only; never nest sub-navigation inside it (MD)
- `adaptive-navigation` - Large screens (≥1024px) prefer sidebar; small screens use bottom/top nav (Material Adaptive)
- `back-stack-integrity` - Never silently reset the navigation stack or unexpectedly jump to home (HIG, MD)
- `navigation-consistency` - Navigation placement must stay the same across all pages; don't change by page type
- `avoid-mixed-patterns` - Don't mix Tab + Sidebar + Bottom Nav at the same hierarchy level
- `modal-vs-navigation` - Modals must not be used for primary navigation flows; they break the user's path (HIG)
- `focus-on-route-change` - After page transition, move focus to main content region for screen reader users (WCAG)
- `persistent-nav` - Core navigation must remain reachable from deep pages; don't hide it entirely in sub-flows (HIG, MD)
- `destructive-nav-separation` - Dangerous actions (delete account, logout) must be visually and spatially separated from normal nav items (HIG, MD)
- `empty-nav-state` - When a nav destination is unavailable, explain why instead of silently hiding it (MD)

---


## Loudness
*Source: `VisualxIntelligence` | signal=22.2*

| Sound | Integrated loudness | Notes |
|---|---|---|
| Taps, ticks, toggles | −18 to −14 LUFS | Below speech, above silence |
| Notifications | ≈ −12 LUFS | The one class allowed to be louder |
| Launch-video master | −1 dBTP true peak; integrated loudness stated for the register (medians ≈ −18 LUFS; beat-cut sizzles median ≈ −13, 3 of 4 at −12 to −13; the three quietest films, Linear Agent, Cursor 2.0 and Claude Cowork, sit at −33 to −36) | Loudness-normalizing players (YouTube-style) turn loud masters down and do not raise quiet ones — [[launch-video-sound]] |

Peak every file at **−3 dBFS** (−1 dBTP for delivered video). Set the *design* level in the file and the *user* level in the mixer — never bake "a bit quieter" into the asset. Interface sounds stay subordinate to speech and media; convey urgency with timbre and rhythm, not volume.

Integrated LUFS is unstable on files under ~400 ms — for ticks and taps, match by ear against a reference tick at −16 LUFS and check the peak, rather than trusting the meter.

---


## On-screen text
*Source: `AmirSbss` | signal=22.1*

| Time | Text | Source |
|---|---|---|
| 0–3.6 | Why does spotlight check its own videos? | The user's brief, "Why spotlight checks its own videos", as a question (authored hook) |
| 3.7 | 01 · Measured | Chapter label (authored), from quality-bar.md heading "## Measured" |
| 3.85 | It measures every render | Authored chapter title; README.md "renders, measures the result"; quality-bar.md "`footage.py check` measures the first block" |
| 6.45 | Frozen time · ≤ 1 s per 30 s | quality-bar.md, Measured table: "Frozen time \| ≤ 1 s per 30 s; …" |
| 7.35 | Loudness · −14 LUFS | quality-bar.md: "Loudness \| −14 LUFS integrated (±1); …" |
| 8.4 | Frames · Exactly duration × 30 | quality-bar.md: "Frames \| Exactly duration × 30" |
| 10.15 | README demo · frozen | check-readme-demo.json is the README demo's check (its `file` is examples/demo/video.mp4; the path is not shown) |
| 10.3 | Bar chart: Frozen "0.8s", Budget "0.72s" | check-readme-demo.json `frozen.total` 0.8, `frozen.budget` 0.72; the strings "0.8s" / "0.72s" are verbatim from its `warnings[0]` |
| 12.9 | frozen 0.8s, over the budget of 0.72s (1s per 30s) | check-readme-demo.json `warnings[0]`, verbatim (a warning: `failures` is `[]`) |
| 18.4 | 02 · A draft | check-brag-draft.json (file name: a brag draft) |
| 18.55 | The numbers passed | Authored title for check-brag-draft.json `failures: []`, `holds: []` (it has one warning, about loudness range, so not "every check") |
| 18.8 | "holds": [] / "failures": [] | check-brag-draft.json `frozen.holds` and `failures`, verbatim |
| 25.9 | Critic · round 1 | critic-round-1-brag.md title "Critic 1: …"; it reviews the same render as check-brag-draft.json (its Sound section quotes "-14.0 LUFS, TP -2.4, LRA 1.4", the draft's numbers) |
| 26.05 | A critic sees the rest | Authored chapter title; README.md "has a second agent critique it before you see it" |
| 26.4 | Dead air in the hook. | critic-round-1-brag.md, §3: "**Dead air in the hook.**" |
| 29.9 | The same words appear twice | critic-round-1-brag.md, §1 S2: "The same words appear twice, in two serifs." |
| 31.3 | Five of eight are buried · effects | critic-round-1-brag.md, §3 Effects: "But five of eight are buried, in-band against the bed" (capitalised) |
| 34.3 | Verdict | Authored label for the critic's closing verdict line below |
| 34.65 | ONE MORE PASS. | critic-round-1-brag.md, last line: "**ONE MORE PASS.**" |
| throughout | Source: <file> (under each claim) | The input file each claim on that screen is quoted from, named as in `inputs/` |
| 36.95 | 03 · The loop | Chapter label (authored) |
| 37.0–46.3 | Render → Measure → Fresh critic → Fix → (back to Render) … SHIP | README.md "How it works": "After the render, a fresh agent that didn't build the video looks through its frames and measurements and writes down what's wrong. The builder fixes those things, and another fresh agent confirms the fixes."; critic.md "Stop at SHIP" |
| 43.5 | 3 rounds max | README.md "This goes on for up to three rounds."; critic.md "At most 3 rounds." |
| 48.35 | A video ships only after it passes its own checks | README.md, Ground rules, verbatim (sentence continues ": nothing sits still …") |
| 48.9 | README.md · Ground rules | file and heading |
| 53.05 | spotlight | README.md title |
| 53.35 | github.com/AmirSbss/spotlight | The user's request ("End on github.com/AmirSbss/spotlight"); README.md install lines name `AmirSbss/spotlight` |
| 53.2 | Point your AI agent at a website, some footage or a topic, and get back a finished short video. | README.md line 3, verbatim |
| backdrops | the scrolled files | README.md, quality-bar.md, the three check JSONs (keys loudness/frozen/warnings/failures only), README minus its badge, image and examples/ link lines, critic-round-1-brag.md, rendered verbatim |

---


## Measured
*Source: `echris6` | signal=21.3*

| Check | Target | How |
|---|---|---|
| Frozen time | Total stretches with frame-diff below threshold ≤ ~1s per 30s; no single hold > 0.6s except the final CTA | `scripts/frozen-time.sh` |
| Loudness | −14 LUFS for punchy launch-style pieces; about −16 LUFS for calm pieces; true peak ≤ −1 dBFS | `scripts/loudness.sh` |
| Dynamics | Energetic scores: loudness range ≥ ~3 LU (a flat wall of sound reads as stock). Calm/chill scores: ~1.5–3 LU is fine, as long as the track doesn't die before the ending | `scripts/loudness.sh` |
| Effects vs music | ~+4 dB lift within each effect's own frequency band over the music-only mix; never inaudible, never poking out (clicks/ticks spiking 10+ dB at 2–8 kHz read as annoying) | Band-passed 50ms peak vs music-only render |
| Text contrast | WCAG AA on all settled text (transitional fades excepted) | Framework check / manual sampling |
| Brand colour | Sampled backgrounds match brand tokens (tone mapping in 3D shifts colours, so measure) | Crop + average pixel |
| Determinism | Same frame rendered twice from different seek orders gives identical pixels | Seek-consistency test |

---


## 3.6 Acting (frames @30)
*Source: `Harishisonline` | signal=20.2*

- Anticipation 3-5 f before every big move; overshoot 10-15% then settle 4-6 f.
- Head leads body by 2-3 f; eyes lead head by 2 f on looks.
- Shock: 2 f hold, 4 f snap back (head + shoulders up 8 cm), eyes pop to circles on frame of snap.
- Run cycle: 12 f per stride (2.5 strides/s), arms pump +/-60 deg, body lean 10-15 deg, 2-3 cm bob.
- Cry: shoulder shudder 3 Hz amp 2 deg, tear drop decal slides over 20 f.
- Laugh (chief): head tilt back 15 deg, torso bounce 4 Hz, eyes closed arcs.
- Every character always has idle breath (chest scale 1.00-1.02 over 75 f) and blinks every 2-4 s.

---


## 人声和出镜视频
*Source: `Azure12355` | signal=19.2*

```sh
SRC=<录制原件>.MOV
# 人声：先测响度，增益调到 −19 LUFS（ep26：原片 −22.7 LUFS → +3.6 dB）
ffmpeg -nostats -i "$SRC" -vn -af ebur128 -f null - 2>&1 | grep -E '^\s+I:'
ffmpeg -y -i "$SRC" -vn -af "volume=<增益>dB,alimiter=limit=0.8:level=false" -ar 48000 -ac 2 -c:a pcm_s16le public/audio/<期>/voice.wav
# 出镜视频：居中裁方形、720×720、30fps、H.264、去音轨（小窗静音，人声只走 voice.wav）
ffmpeg -y -i "$SRC" -an -vf "crop='min(iw,ih)':'min(iw,ih)',scale=720:720,fps=30" -c:v libx264 -crf 20 -preset medium -pix_fmt yuv420p -movflags +faststart public/footage/<期>/host.mp4
```

人物不在画面正中时，把 `crop` 的 x / y 偏移写上（`crop=w:h:x:y`），保证脸在方框上三分之一。

---


## Sources
*Source: `VisualxIntelligence` | signal=18.8*

- Envato, *UI sound design with AI* — LUFS targets by class, duration bands, mono, the 0–5 ms trim.
- Toptal, *A Quick Guide to Designing UX Sounds* — the 300 ms-over-animation rule; mid-range guidance.
- uisfx.com, *UI Sound Design* — subordinate to speech, urgency by timbre not volume, one-shots vs loops.
- EBU R 128 (−23 LUFS, −1 dBTP max) and streaming practice (≈ −14 LUFS): platform reference levels, not what launch films ship at (medians −18.1 LUFS for 28 Skale client films and −18.4 for 18 acclaimed films, measured by AgentsORG 2026-09-28, `docs/research/launch-films/`).
- Related: [[duration-table]], [[sound-palette]].

---


## Mixing practice
*Source: `codepawl` | signal=18.6*

The order a re-recording mixer works in, with the numbers this script uses:

1. Voice first. Set it, then everything else is placed against it. Dialogue EQ is subtractive (high-pass about 80 Hz,
   cut mud, no boost); noise reduction no more than 3 to 5 dB.
2. Music under voice: about 10 LU or more below the voice while it speaks (12 LU for a general audience); carve 1-4 kHz
   a few dB when the voice is on rather than ducking the whole track further.
3. Effects per cue: each event its own sound (foley.md), 2 to 3 layers at most, bused. A long loud effect (engine,
   crowd, rain) fades up to make its point and is ducked back under speech.
4. Beds and ambience: 15 LU under the voice, sparse and peaky rather than a flat wall of noise. `mix.py` flags a bed
   that moves under 6 dB between quiet and loud moments. With no voice or music, one bed leads (the sea, the street)
   and the others sit 6 LU or more under it. A hiss bed such as steady wind goes in as gusts, not a constant layer.
5. Master: -14 LUFS integrated, -1.5 dBTP, short-term within +5 LU, bass under 100 Hz mono. Do not compress the master
   harder for loudness: micro-dynamics correlated with listener preference, and YouTube's Stable volume evens playback.
6. Check on a phone speaker's terms: anything that only lives under 200 Hz is gone there.

---


## Verification
*Source: `VisualxIntelligence` | signal=18.6*

Never call a mix done off the filter graph's own report. Measure the delivered file.

```bash
# integrated loudness and true peak, on the file you will actually ship
ffmpeg -i renders/video-v1.mp4 -af ebur128=peak=true:framelog=quiet -f null - 2>&1 \
  | grep -E "^\s+(I|Peak|LRA):"
```

Expected: `I: -14.0 LUFS`, `Peak: ≤ -0.8 dBFS`. (AAC encoding can add a hair above the
limiter ceiling; that is normal.)

And prove each cue you added is present, by comparing the same window in the old and new
masters:

```bash
./scripts/verify-cue.sh renders/video-v1.mp4 10.72 0.76
```

In the reference film that window went from **−4.6 dB peak (inaudible cue)** to
**−1.4 dB peak (audible keystrokes)** — which is the evidence that the fix worked. "It
sounds better to me" is not evidence, especially at 11pm on the machine that rendered it.

---


## sources
*Source: `GODGOD126` | signal=18.3*

本片：手把手复刻 Vibe 知识大赏 · 完整 HTML 视频，150 秒。
原声与人物：10月27日(1).mov 的既有129.033秒精剪媒体；Astra 修正版单行字幕。人声音轨增益设为+3 dB（相对于原口播音轨，送入既有混音限幅前）；口播剪辑和内容不变，结束时改为姓名与结语的大字排版。
口播背景音乐：用户提供的 D:/AI启蒙课/营销/素材/通用bgm.mp3，使用前129.033333秒，素材增益+10.7 dB，开头0.65秒淡入，127.55–129.033333秒淡出；本地依赖 assets/bgm-voice-bed.wav，48kHz双声道PCM。该素材文件实测平均-19.0 dBFS、综合响度-17.8 LUFS、真峰值-4.4 dBFS；按最新试听反馈，播放时音乐轨再降低10 dB，送入混音前平均约-29.0 dBFS。此曲在口播结束时停止，129.9秒开始的完整马里奥演示不叠加此BGM。
开场六作品与后续举例：本项目 Anthropic、西游记、奥卡姆剃刀、黑洞、减肥的真相、马里奥剪辑台。原项目不修改；奥卡姆、马里奥使用已有 960×540 / 30 fps 视频缓存。
86种风格：Futurepedia / AI Style Atlas，来自所选 Skill 的已归档原始视频和封面。https://www.futurepedia.io/resources/ai-style-atlas/view
86个真实视频分别缩小后合成一条 1920×720 / 30 fps、8秒动态素材；每张卡片对应独立原视频。最终只解码这一条视频，所有飞入位置由主时间轴控制。
具体参考：013 Product Launch Reveal、046 Glassmorphism UI、083 International Typographic Style；内容演示还使用 021 Ukiyo-e Woodblock 的原始视频、提示词摘句、源代码片段和各风格原始封面。
四张热度截图来自相邻项目 用codex做出opus5.5/素材；图中数字为爱心数，不作为已验证播放量。1000万是口播表达的概念动画，不是六个作品的实际指标。
Codex 图标：依用户要求采用官方 ChatGPT 黑色结形图标。本机 OpenAI 官方应用 app.asar /webview/assets/openai_logo_regular-ceb75a1754fa.svg，原样保存为 assets/chatgpt-logo.svg。
Codex 操作画面为重绘演示，非真实操作录屏。模型胶囊、向上展开菜单与输入框参照当前官方图；按口播显示 GPT-6 Astra · Max，不展示企业专属 Daybreak 开关。
官方模型选择器：https://developers.openai.com/images/codex/daybreak/daybreak-model-picker-v2.webp
官方界面资料：https://learn.chatgpt.com/use-cases/getting-started-with-daybreak-blue
官方 Skills 入口与调用方式：https://learn.chatgpt.com/docs/build-skills
官方桌面产品选择器：https://learn.chatgpt.com/docs/use-chatgpt
GitHub 卡片为 2026-10-27 实际公开页面截图，原图保留；网址：https://github.com/GODGOD126/opus-5-5-86-styles-in-motion
440 MB 沿用原口播对 Skill 大小的表达；选题段不使用虚构流量数据。
壁纸：此前经确认的 Codex ImageGen 原生米白苹果风格壁纸，未重新生成或编辑。
粗圆大字：阿里妈妈方圆体 VF 完整可变 TTF（1.001，7043 字形），wght 700 / BEVL 100，并用同色描边强化饱满度；未修改字体文件，口播字幕字体不变。
字体官网：https://www.alibabafonts.com/#/more
字体文件镜像：https://github.com/huiikeung/jsdelivr/blob/main/AlimamaFangYuanTiVF-Thin.ttf
字体授权：https://www.yuque.com/alimama_ai-font/vfse9w/fco5g1gifud8lls2?singleDoc
音效：本地 sound-kit.js 合成库；按甩出、落位、文件汇聚、点击与关键切换编写独立时间表。无逐字提示音、循环装饰音或逐个86卡片的敲击声。
提示词翻页：前代 claude-opus-5-5-style 技能已归档的 Motion Engineering 制作提示词，作者 rari / @0xwhrrari；仅展示原文摘录，不将其表述为用户逐字输入的聊天记录。
原文：https://x.com/0xwhrrari/status/2105643919119696297
86种风格原始示例与源码：Futurepedia · AI Style Atlas。原归档版权标注 © 2026 Futurepedia LLC. All rights reserved. 片尾画面已署名。
片尾完整马里奥：本地马里奥剪辑台原场景，1600×900 / 30 fps / 20秒，原始时间0–20秒完整导出，无变速；从全片129.9秒播放。包含原项目完整音乐与动作音效。
片尾音乐："Pinball Spring 160" — Kevin MacLeod (incompetech.com)，CC BY 4.0。
曲目：https://incompetech.com/music/royalty-free/index.html?Search=Search&isrc=USUAN1100742
许可：https://creativecommons.org/licenses/by/4.0/
沿用原项目的20秒节选、音量与淡入淡出，详细说明见 works/mario/assets/music-credits.txt。原项目未修改。

---

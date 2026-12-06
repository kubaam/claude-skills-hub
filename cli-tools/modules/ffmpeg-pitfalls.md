# Module: ffmpeg pitfalls (colour/HDR, VFR, fonts, Windows quoting, version bugs, devices)
Source: merged from kajisho5/ffmpeg-skill (references/gotchas.md, devices.md, ci-platform-pitfalls.md, process-pitfalls.md, scripts/_common/color.py, decision.py, drawtext.py) and ychoi-kr/claude-ffmpeg-skill (validate.py checks), MIT; Windows items re-run on FFmpeg 9.1 gyan.dev in Git Bash and via Python argv.

## Things that look right but are wrong
- ffmpeg exits 0 on many silent failures: tofu boxes for missing glyphs, dropped alpha, dropped audio/subtitle/chapter tracks, a monochrome emoji. Verify the output (probe it, look at one frame), not the exit code.
- A `-c copy` cut can start on a wrong or frozen frame (see recipes module, Cut).
- 10-bit is a pixel-format property, HDR is a colour property: GoPro HEVC 10-bit is SDR (`yuv420p10le`, bt709). Decide HDR from `color_transfer` (`smpte2084` PQ, `arib-std-b67` HLG) or Dolby Vision side data, never from bit depth.
- BT.2020 primaries on an SDR transfer are not HDR but are not BT.709 either: convert the gamut before an SDR-only delivery.
- Most tools map only the first audio track (iPhone, OBS, Zoom files carry more); timecode/metadata/GPMF data tracks are dropped. Check `-map` and say what was dropped.

## Colour and HDR
- SDR delivery: H.264 `yuv420p` tagged BT.709. A BT.601-tagged source (`smpte170m`, `bt470bg`, also `fcc`, `smpte240m`) needs a real conversion (`colorspace=all=bt709` or `scale=out_color_matrix=bt709`), not only a BT.709 label. Untagged sources: treat as BT.709 and leave the pixels alone.
- RGB inputs (PNG/JPEG stills, logos, PNG sequences, qtrle) are converted to YUV with BT.601 by default on 5.1-7.0 and on 7.1+ when the link is unspecified. Convert explicitly: `scale=out_color_matrix=bt709:out_range=tv,format=yuv420p`. The same applies to colours the graph draws (pad, `color=` sources, drawbox, drawtext): pure red showed as (255,24,0) when drawn BT.601 under a BT.709 tag.
- FFmpeg 7.1+: output options `-colorspace/-color_primaries/-color_trc` feed libavfilter's colour negotiation, and on an untagged source ffmpeg inserts a real matrix conversion (a no-op grade came back at about 24 dB PSNR). Tag through the encoder VUI instead (`-x264-params colorprim=bt709:transfer=bt709:colormatrix=bt709`, x265 the same). A fixture drawn with `scale=out_color_matrix=bt709` is not untagged on 7.1+: relabel with `setparams=colorspace=unknown`.
- Option name mismatch: ffprobe prints `bt470m`/`bt470bg` for transfer, but `-color_trc` wants `gamma22`/`gamma28`; `-colorspace` wants `rgb`, not `gbr`.
- RGB-stage filters (exposure, colortemperature, colorbalance) on a BT.709-tagged source desaturated about 8 % at identity on 6.1/7.1 (yuv-to-rgb by BT.709, back by the BT.601 default). Wrap them in explicit conversions.
- Keep HDR when the destination accepts it (YouTube, phones): HEVC Main10 `yuv420p10le` with the source's colour tags and `master-display`/`max-cll` in `-x265-params`. Never tag BT.709 on BT.2020 pixels.
- HDR to SDR (verified chain, needs `--enable-libzimg`): `zscale=tin=smpte2084:pin=bt2020:min=bt2020nc:rin=tv:t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=hable:desat=0:peak=<source_nits/100>,zscale=t=bt709:m=bt709:r=tv,format=yuv420p`. HLG: `tin=arib-std-b67`, peak 1000 nits (10). `mobius` keeps more highlight detail than `hable`. When the file lacks tags, label first with `setparams=color_primaries=bt2020:color_trc=smpte2084:colorspace=bt2020nc` (6.1's zscale `pin` did not reach untagged frames: "no path between colorspaces").
- BT.2020 SDR to BT.709: the same chain without `tonemap` (a tone map would darken SDR white 235 to 151).
- Tone-mapping 4K runs about 1x realtime: cut first; never tone-map a whole file over 10 minutes while iterating.
- Log footage (S-Log, V-Log, C-Log, D-Log) is tagged SDR and looks grey: apply the maker's `.cube` first, `lut3d=file=look.cube` in an explicit RGB stage. A `.cube` without `LUT_3D_SIZE` and size^3 rows fails lut3d.
- Alpha: H.264 cannot carry it. Keep alpha with ProRes 4444 (`prores_ks -profile:v 4 -pix_fmt yuva444p10le`), qtrle, PNG or VP9 (`libvpx-vp9 -pix_fmt yuva420p` in WebM). FFmpeg's native VP9 decoder drops alpha: decode with `-c:v libvpx-vp9` before `-i`.

## Frame rate and timing
- Phone and screen recordings are VFR until proven otherwise (`r_frame_rate` != `avg_frame_rate`; Android screen recorders run 18-120 fps). VFR drifts against audio after cuts and joins.
- Conform with the `fps` filter in the graph (`fps=30`), which picks the nearest frame per slot. `-fps_mode cfr -r 30` alone let frames run up to two frames late against the sound. Round an average within 0.02 of a whole number (29.98 -> 30, 29.97 stays 29.97); odd averages such as 23.4 fps mean dropped frames: pick 30 or 60 explicitly.
- `reverse` before `fps` keeps VFR gaps in forward time: conform first, then reverse.
- Timestamps in drop-frame SMPTE (`;`) do not convert to seconds directly; non-drop `hh:mm:ss:ff@29.97` does.
- Audio priming: `-avoid_negative_ts make_zero` on a re-encode moved the picture by the AAC priming (about 21 ms) while the sound stayed at 0. Use it for copies, not re-encodes.
- WAV/FLAC have no start time and an `.m4a` start is an edit list decoders do not pad: when extracting audio from a video whose sound starts late, pad the lead (`adelay`) or it plays early against the picture.

## Fonts and text
- Missing glyphs render as empty boxes and ffmpeg still exits 0. Check coverage: `fc-list ":lang=ja" file family` (ja, zh-cn, ko, ar, he, hi, th, ru, el). On Windows use Noto fonts from `C:/Windows/Fonts` or a project fonts dir and pass `fontsdir=` to `subtitles`/`ass`.
- Han characters without kana or hangul read as Chinese: name a JP/KR face explicitly for Japanese kanji-only or Korean hanja lines.
- Shaping: libass (`subtitles=`, `ass=`) shapes Devanagari, Bengali, Tamil, Thai, Lao, Khmer, Myanmar and RTL correctly; drawtext never re-clusters Indic/Thai and does RTL only on a fribidi build. Route those scripts through an ASS file.
- Colour emoji: an installed colour font proves nothing (libass on distro builds draws a monochrome outline, Apple's sbix face draws `.notdef`); drawtext cannot load CBDT/sbix fonts at all (filter init fails). The reliable route is a PNG per glyph (Twemoji `72x72`, Noto `png/128`) overlaid where the text reserves space. Test by rendering one frame.
- drawtext `boxborderw=v|h` needs 6.1+. FFmpeg 8.0, 8.0.1 and 8.1.0 draw a missing-glyph box at each line break of a multi-line drawtext (fixed 8.0.2/8.1.1): draw one drawtext per line or use libass.
- Windows (gyan.dev, winget builds): drawtext crashes with an access violation when it resolves a font by family name through fontconfig. Always pass `fontfile=`.

## Windows: quoting and paths (Git Bash and PowerShell)
- A filter option value is parsed twice (graph level, then the filter's own options), so a drive colon needs escaping. Verified on 9.1 in `-vf` and `-filter_complex`: `subtitles='D\:/dir/c.srt'` (single quotes, one backslash) or bare `subtitles=D\\:/dir/c.srt` work; `subtitles='D:/dir/c.srt'`, bare `D\:` and quoted `D\\:` fail with `Unable to parse "original_size" option value`. Same for `ass=`, `lut3d=file=`, `fontfile=`, `fontsdir=`.
- Simplest: `cd` to the file's directory and use a relative name (`subtitles=c.srt`). Use forward slashes; backslashes in Windows paths become separators only after conversion.
- A `'` in a path needs three backslashes inside a filter value; rename the file instead.
- Git Bash (MSYS) rewrites arguments that look like POSIX paths: a filter string containing `/Temp/...` after `D\\:` reached ffmpeg as `...Program FilesGitTemp...`. Set `MSYS_NO_PATHCONV=1` for the command, or use relative paths.
- Git Bash process substitution (`-i <(printf ...)`) gives `/proc/<pid>/fd/63`, which Windows ffmpeg cannot open: write a real list file.
- Windows ffmpeg builds lack `-pattern_type glob` (gyan.dev 9.1, Chocolatey): use `img_%04d.png` numbering or a concat list file.
- Null output: `-f null -` works everywhere; two-pass logs go to `NUL` in PowerShell/cmd, `/dev/null` in Git Bash.
- PowerShell: wrap the whole filter in double quotes (`-vf "subtitles='D\:/x/c.srt'"`); `$` inside must be backtick-escaped or use single-quoted outer strings; `%` needs no escape. In cmd.exe batch files `%` must be doubled (`%%04d`).
- A crashed ffmpeg reports exit codes like 4294967295 on Windows; test for non-zero, not for a specific value.
- From Python, pass argv as a list (`subprocess.run([...])`) so no shell layer adds its own escaping.

## Version-specific bugs (check `ffmpeg -version` first)
- 8.0 and 8.0.1: `aselect` passes every frame (video gets cut, audio not). Use `atrim` ranges.
- 7.1.1 (conda-forge) and 8.0.1: one input feeding `-vf` plus an `-af` with `adelay`+`apad` deadlocks; use a single `-filter_complex`.
- 7.x+: each input is read on its own thread; filters with two inputs that end at different times (sidechaingate) can lose the tail: pad the input that must outlast the other.
- 5.x (dropped by most tools): `scdet=...:sc_pass=1` drops score-0 frames, `showwaves` runs past the audio end (add `-t`), `-display_rotation` is 6.0+, output files are truncated during option parsing.
- Some static builds ship without drawtext (John Van Sickle 7.0.2) or without libvidstab/zimg: probe `-filters` and render a one-frame test before relying on a filter.
- libvidstab behaves differently between macOS and Linux builds: judge stabilisation by eye.

## Devices (what ffprobe shows, what to do)
| Source | Signature | Action |
|---|---|---|
| iPhone HDR (iOS 15+) | HEVC 10-bit, HLG, Dolby Vision profile 8, VFR, rotation -90/90, extra timecode tracks | Keep HDR for YouTube/phones; tone-map for SDR-only (X, LinkedIn, most web players) |
| Older iPhone / SDR | HEVC or H.264 4K60, mono AAC | Upmix to stereo before music/ducking |
| GoPro | HEVC 4K 10-bit SDR, stereo, GPMF data track | Do not tone-map; 8-bit H.264 delivery unless a 10-bit master is wanted |
| DJI drone | HEVC 4K 50/60, no audio, D-Log looks flat | Skip audio steps; LUT the log profile |
| Android screen recording | H.264, odd sizes (720x1600, 1298x1080), 18-120 fps VFR | Conform fps first, then even-size scale |
| Zoom / Teams | H.264 720-1080p, low bitrate, long, VFR | Preview at fast settings; long timeouts |
| OBS mkv | H.264/HEVC, several audio tracks, VFR on drops | Pick the track; remux to mp4 for clients |
| HDR10 master | PQ, BT.2020, MaxCLL/MDL, 10-bit | Keep or tone-map; cut first |
| ProRes .mov | ProRes 422/4444, PCM, 24/25p | Stream copy; broadcast check at -23 LUFS |
| Web download | H.264 + AAC/MP3, letterboxed 1280x534 | `cropdetect`, then pad/crop to target |

## Environment check (from ychoi validate.py)
`ffmpeg -version`, `ffprobe -version`, `ffmpeg -hide_banner -encoders` (h264/hevc/vp9/av1/aac/mp3/opus), `ffmpeg -hide_banner -formats` (mp4/webm/mov/mkv/gif), `ffmpeg -hide_banner -hwaccels` (cuda, qsv, d3d11va, dxva2 on Windows). Run with a timeout; a missing encoder is a hard stop, not a warning.

## Sources
- kajisho5/ffmpeg-skill (MIT licence, (c) 2026 kajisho5): references/gotchas.md, references/devices.md, references/ci-platform-pitfalls.md, references/process-pitfalls.md, scripts/_common/color.py, scripts/_common/decision.py, scripts/_common/drawtext.py, scripts/cut.py.
- ychoi-kr/claude-ffmpeg-skill (MIT licence, (c) 2025 Yong Choi): validate.py.

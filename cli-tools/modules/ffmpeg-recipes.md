# Module: ffmpeg recipes (encode, reframe, cut, join, captions, GIF, probe)
Source: merged from ychoi-kr/claude-ffmpeg-skill (SKILL.md, examples/conversion.sh, validate.py) and kajisho5/ffmpeg-skill (scripts/, references/, docs/use-cases/), MIT; each recipe here was read from their code, the marked ones re-run on this PC (FFmpeg 9.1 gyan.dev full build, Windows 11).

Related modules: audio (loudness, ducking, voice) `ffmpeg-audio.md`; colour/HDR, VFR, Windows quoting, version bugs `ffmpeg-pitfalls.md`. Project mix/master chains and the NVENC delivery line of the YT factory live in `video-master-studio/modules/editing-ffmpeg/` and `audio-sound/mastering-lufs.md`; this module does not repeat them.

## Rules first
- Probe before any edit: `ffprobe -v error -show_format -show_streams -of json in.mp4`. Read codec, `pix_fmt`, `r_frame_rate` vs `avg_frame_rate` (they differ = VFR), colour tags (`color_space/primaries/transfer`), `side_data_list` rotation, `sample_aspect_ratio`, audio stream count.
- Stream copy (`-c copy`) only for container changes and keyframe-aligned trims; any filter means re-encode.
- Preview with `-t 10` (or `-ss X -t 5`) before a long encode; cut first, then filter (4K 10-bit costs ~20-25 s CPU per 6 s of footage).
- Frame changes (crop, scale, pad) before text: captions burned before a crop land off-frame; captions burned at an intermediate size and upscaled come out soft. Order: fit to delivery size, then caption, then export.
- Never let ffmpeg overwrite the user's existing file directly: write to a sibling temp name and rename on success (ffmpeg 5.x truncated the output during option parsing, before any filter failed).
- Put a wall-clock timeout on every ffmpeg subprocess (a deadlocked graph prints nothing, so a timeout that waits for progress lines never fires).

## Encoder lines (SDR, `.mp4`)
| Use | Video args |
|---|---|
| Default delivery (H.264) | `-c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -movflags +faststart` |
| Smaller web file | `-crf 23` (balanced) / `-crf 28 -preset veryslow` (small) |
| Apple-safe H.264 | add `-profile:v high -level 4.0` |
| HEVC SDR | `-c:v libx265 -preset medium -crf 20 -pix_fmt yuv420p -tag:v hvc1 -x265-params log-level=error` (`hvc1` tag or QuickTime/iOS refuses it) |
| HEVC HDR10 (keep HDR) | `-c:v libx265 -crf 20 -pix_fmt yuv420p10le -tag:v hvc1 -x265-params "colorprim=bt2020:transfer=smpte2084:colormatrix=bt2020nc:range=limited:hdr10-opt=1:master-display=...:max-cll=..."` plus the same three as `-colorspace/-color_primaries/-color_trc` |
| AV1 (SVT) | `-c:v libsvtav1 -preset 6 -crf 30` (x264 preset medium = SVT 6, slow = 4, veryfast = 10) |
| AV1 (aom) | `-c:v libaom-av1 -crf 30 -b:v 0 -cpu-used 6 -row-mt 1` |
| VP9 / WebM | `-c:v libvpx-vp9 -crf 30 -b:v 0 -c:a libopus` |
| ProRes master | `-c:v prores_ks -profile:v 3 -vendor apl0 -pix_fmt yuv422p10le` into `.mov` (4444 + alpha: `-profile:v 4 -pix_fmt yuva444p10le`) |
| Intermediates in a chain | `-preset veryfast`/`superfast`, keep `medium`+ for the final export |
| Fixed size, two-pass | pass 1 `-b:v 2M -pass 1 -an -f mp4 NUL` (Git Bash `/dev/null`), pass 2 `-b:v 2M -pass 2 -c:a aac -b:a 128k` |

- CRF scale (x264): 0 lossless, 18 visually lossless, 23 default, 28 small; x265 needs about +2 for the same look. AV1 range is 0-63.
- Tag BT.709 on SDR output without touching pixels. On FFmpeg 7.1+ the output options `-colorspace bt709 -color_primaries bt709 -color_trc bt709` are no longer just tags: on an untagged source libavfilter inserts a real BT.601-to-BT.709 matrix conversion (colour shift). Use the encoder VUI instead: `-x264-params colorprim=bt709:transfer=bt709:colormatrix=bt709` (x265: same keys in `-x265-params`; SVT-AV1: `-svtav1-params color-primaries=1:transfer-characteristics=1:matrix-coefficients=1`). Verified on 9.1.
- Audio: AAC `-c:a aac -b:a 192k` (video), `256k` for `.m4a`; Opus `-c:a libopus -b:a 128k`; MP3 `-c:a libmp3lame -q:a 2`; WAV `-c:a pcm_s16le` (`-ar 48000` for video work). `-strict experimental` for AAC is obsolete.
- Upscaling: add `-sws_flags lanczos` (or `scale=...:flags=lanczos`); downscale for analysis with `flags=area`.

## Hardware encoders (this PC has `h264/hevc/av1_nvenc`, `_qsv`, `_amf`)
- List what the build has: `ffmpeg -hide_banner -encoders | rg "nvenc|qsv|amf|videotoolbox"`; `ffmpeg -hwaccels` for decoders (cuda, qsv, d3d11va, dxva2).
- Quick NVENC line: `-c:v h264_nvenc -preset p5 -tune hq -rc vbr -cq 19 -b:v 0 -pix_fmt yuv420p -profile:v high -movflags +faststart` (HEVC: `-tag:v hvc1` instead of the profile). Measured 2.7x faster, 1.28x the bytes of x264 at the same quality.
- Split: GPU for intermediates and previews, CPU x264/x265 for the final delivery (smaller file at equal quality). NVENC writes 8-bit SDR here: keep HDR/BT.2020 sources on libx265. H.264 NVENC refuses frames wider than 4096: fall back to CPU.
- Check the result's encoder (`ffprobe -show_entries stream=codec_name,profile`) when a script picks GPU automatically.

## Reframe: scale, pad, crop, 9:16
- Even sizes: `yuv420p` needs even width/height; `scale=-2:720` (not `-1`) keeps the aspect and rounds to even.
- Letterbox / pillarbox to a frame: `scale=W:H:force_original_aspect_ratio=decrease,pad=W:H:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1`.
- Fill by crop: `scale=W:H:force_original_aspect_ratio=increase,crop=W:H` (offset toward the subject: `crop=W:H:(in_w-out_w)*0.3:(in_h-out_h)*0.5`). 16:9 to 9:16 by crop throws away about 70 % of the width; wide shots lose people at the edges, so check a contact sheet and prefer blur-fill or a subject offset over a silent centre crop.
- Blur-fill 9:16 (phone-editor look, verified on 9.1):
  `split[fg][bg];[bg]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=20:2:10:2,eq=brightness=-0.15[bgb];[fg]scale=1080:1920:force_original_aspect_ratio=decrease[fgs];[bgb][fgs]overlay=(W-w)/2:(H-h)/2:format=auto`
  `boxblur` refuses a radius over half the smaller plane (chroma planes are half size in 4:2:0), so clamp it on small frames. Do not dim an HDR (PQ/HLG) background with `eq`: it is not a -15 % dim there.
- Rotation: phone files carry a display-matrix rotation that ffmpeg applies before the filter graph, so filters see the displayed (swapped) size; ffprobe's `width/height` are the stored size. Rotate by hand: `transpose=1` (90 cw), `transpose=2` (90 ccw), `hflip,vflip` (180).
- Non-square pixels (DV, HDV 1440x1080, DVD): scale to square first (`scale=iw*sar:ih,setsar=1`) before placing anything by pixel.
- 60 to 30 fps halves motion samples: fine for talking heads, choppy for sport, games, drone pans; keep 60 where the platform allows. Conform odd rates explicitly with the `fps=30` filter.
- Crop detection: `-vf cropdetect=limit=24:round=2:reset=1 -f null -` and read the last `crop=` line.

## Platform delivery (9:16 Shorts / Reels / TikTok)
- Frame 1080x1920, 30 fps, H.264 or HEVC, SDR (TikTok and Reels are SDR-only; Shorts and YouTube accept HDR), loudness -14 LUFS integrated, true peak -1 dBTP (tolerance about 2 LU).
- Limits as tabled 2026-10-30 (re-check before upload): TikTok 600 s / 4 GiB, Reels 90 s / 4 GiB, Shorts 180 s / 256 GiB, YouTube 12 h / 256 GiB.
- UI safe zones on 1080x1920 (top / bottom / right, left 5-6 %): TikTok 12.5 / 22 / 17 %, Reels 13 / 22 / 17 %, Shorts 15 / 22 / 15 %. Keep captions and text out of them. 16:9 feed destinations (YouTube, X, LinkedIn, Facebook) use a 5 % title-safe border.
- One-shot vertical preset (letterbox): `-vf "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30" -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart`.

## Cut and trim
- Fast, keyframe-snapped: `ffmpeg -ss 10 -i in.mp4 -t 20 -c copy -avoid_negative_ts make_zero out.mp4`. The start lands up to one GOP early (often 1-10 s) and can open on a frozen or wrong frame; VFR sources make it worse. MP4/MOV copies may hide the pre-roll in an edit list, which players that ignore edit lists show.
- Frame-accurate: seek about 1 s early on the input, drop the margin on the output: `ffmpeg -ss 9 -i in.mp4 -ss 1 -t 20 -c:v libx264 -crf 18 ... out.mp4`. A plain input `-ss 9.9` on B-frame HEVC can start at the next keyframe (10.0). For MPEG-TS/PS inputs use a 10 s margin.
- Rule of thumb: re-encode when a copy cut would move the start by more than 0.5 s.
- Do not join segments of different frame rates or sample rates with stream copy; re-encode them to one rate.
- Open-GOP HEVC (iPhone "High Efficiency") cannot be copy-joined cleanly: re-encode, or cut at keyframes and write `.mkv`.
- Audio-only trims: copy cuts land on a packet boundary (a few ms); re-encode to PCM/FLAC for sample-exact. Count in samples with `aformat=sample_rates=48000,apad=whole_len=N,atrim=end_sample=N` rather than seconds rounded to ms (that drifted up to 24 samples).
- Range removal: cut each kept range with `trim`/`atrim` and concat; never `aselect`/`select` for removal on 8.0-8.0.1 (aselect passed every frame there).

## Join
- Concat demuxer (same codec/params, MP4/MOV/MKV): a list file `file 'a.mp4'` per line, `ffmpeg -f concat -safe 0 -i list.txt -c copy out.mp4`. Paths in the list are relative to the list file. Process substitution `-i <(printf ...)` does not work with Windows ffmpeg (it cannot open `/proc/.../fd/63`, verified): always write the list file. Add `-t <total>` when the list repeats the last entry to hold it: some builds over-count by one frame.
- Concat protocol `-i "concat:a.ts|b.ts" -c copy` only for byte-concatenable formats (TS, MPEG-PS, MP3, AAC), never MP4/MOV/MKV.
- Concat filter (different codecs/sizes, re-encode): normalise each input first (`scale,setsar=1,fps=30,format=yuv420p` and `aformat=sample_rates=48000:channel_layouts=stereo,asetpts=PTS-STARTPTS`), then `[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]`.
- Crossfade: `[v0][v1]xfade=transition=fade:duration=0.5:offset=<len0-0.5>[v]` with `[a0][a1]acrossfade=d=0.5:c1=tri:c2=tri[a]`. Write the offset as an exact frame time (`frames/fps` to 6 decimals); 2.567 instead of 2.566667 started the transition a frame late. Transitions: fade, fadeblack, fadewhite, wipeleft, slideleft, circleopen, smoothleft, radial and more.

## Speed, reverse, loop, freeze
- Speed video: `setpts=PTS/2` (2x) or `setpts=2*PTS` (half); audio `atempo` in 0.5-2.0 per stage, chain for more (`atempo=2,atempo=2` = 4x). Say which the user meant: "make it 60 s" by speed vs by trim are different edits.
- Speed ramp: trim the range, `setpts=PTS/F`, then re-grid timestamps to the output rate (`setpts=N/(FPS*TB)`).
- Reverse: `reverse` / `areverse` hold every decoded frame in RAM: cut the part first.
- Freeze a frame: `tpad=stop_mode=clone:stop_duration=2` (video) with `apad=pad_dur=2` (audio); pad the start with `tpad=start_duration=1:color=black`.
- Loop: `-stream_loop 3 -i in.mp4` (input-side), or `loop=loop=3:size=<frames>` in a graph.

## Captions and text
- Burn SRT with style: `subtitles=filename=c.srt:force_style='FontName=Arial,FontSize=20,Outline=2,MarginV=40'`. `FontSize`/`MarginV` are in the ASS 288-line script grid, not output pixels (size 0.0833 of height = 24 units for vertical captions).
- Burn ASS as authored: `ass=filename=c.ass`. libass shapes and reorders Arabic, Hebrew and Indic scripts correctly; `drawtext` does bidi only with `--enable-libfribidi` and never re-clusters Indic/Thai marks.
- Soft subtitles: MP4 `-c:s mov_text`, MKV keeps SRT/ASS; extract `-map 0:s:0 out.srt`.
- Drawn text: put the text in a file and use `drawtext=textfile=t.txt:expansion=none:fontfile='C\:/Windows/Fonts/arial.ttf':fontsize=48:fontcolor=white:x=(w-tw)/2:y=h*0.8` (verified). `expansion=none` is required, or a `%` in the text fails the filter ("Stray %"). Quotes and `% , : ;` in an inline `text=` corrupt `-filter_complex` graphs; the file route avoids that.
- Always give `fontfile=` (a path), not `font=` (family name): drawtext on some Windows builds (gyan.dev) crashes resolving a family through fontconfig.
- Timecode burn-in: `drawtext=text='%{pts\:hms}':fontfile=...:box=1:boxcolor=black@0.55:boxborderw=4`.
- Chapters: write `;FFMETADATA1` then per chapter `[CHAPTER]` `TIMEBASE=1/1000` `START=` `END=` `title=`; mux with `-i chapters.txt -map 0 -map_metadata 0 -map_chapters 1 -c copy`.

## GIF
- Quality GIF in one pass: `ffmpeg -ss 10 -t 5 -i in.mp4 -vf "fps=10,scale=480:-1:flags=lanczos,split[s0][s1];[s0]palettegen[p];[s1][p]paletteuse" -loop 0 out.gif`.
- Two-pass when re-using a palette: `palettegen` to `palette.png`, then `-i in.mp4 -i palette.png -filter_complex "fps=10,scale=480:-1:flags=lanczos[x];[x][1:v]paletteuse"`.

## Stills, thumbnails, contact sheets
- One frame: `ffmpeg -ss 5 -i in.mp4 -frames:v 1 -q:v 2 thumb.jpg` (`-ss` before `-i` = fast seek).
- Every N seconds: `-vf fps=1/10 thumb_%04d.jpg`; the most representative frame of a span: `thumbnail=n=100`.
- Contact sheet: `-vf "select='isnan(prev_selected_t)+gte(t-prev_selected_t\,2)',scale=320:-2,tile=6x4:padding=2:margin=2:color=0x202020" -frames:v 1 sheet.png`.
- Scene cuts: `-vf "scale=320:-2,scdet=threshold=10,metadata=print:file=-" -f null -` (scores per frame; lower threshold = more cuts).
- Image to video: `-loop 1 -framerate 30 -i img.png -t 5 -c:v libx264 -pix_fmt yuv420p`. Sequences: `-framerate 30 -i frame_%04d.png`. `-pattern_type glob` is not supported by Windows builds (verified on 9.1 gyan.dev): use `%04d` numbering or a concat list.

## Clean-up filters
- Denoise video: `hqdn3d=4:3:6:4.5` (luma spatial : chroma spatial : luma temporal : chroma temporal; scale together).
- Deinterlace: `yadif=mode=send_frame:parity=auto:deint=interlaced` (`bwdif` is the sharper alternative).
- Stabilise (two-pass vidstab): `vidstabdetect=shakiness=5:result=t.trf -f null -`, then `vidstabtransform=input=t.trf:smoothing=10:crop=black:zoom=0:optzoom=0`. Results differ between builds (macOS vs Linux libvidstab); judge by eye. Inside Git Bash pass the `.trf` path relative to the working directory.
- Blur a region (redaction): `[0:v]split[a][b];[b]crop=W:H:X:Y,boxblur=10:10[r];[a][r]overlay=X:Y`.
- Remove a logo: `delogo=x=..:y=..:w=..:h=..`.
- Waveform still: `showwavespic=s=1280x240:split_channels=1:colors=white`; animated `showwaves=s=1280x240:mode=cline:rate=30`; spectrum `showspectrum`. `showwaves` keeps emitting after the audio ends: add `-t <duration>`.

## Probing and QC one-liners
- Duration: `ffprobe -v error -show_entries format=duration -of csv=p=0 f.mp4`.
- Frame rate check: `ffprobe -v error -select_streams v:0 -show_entries stream=r_frame_rate,avg_frame_rate -of csv=p=0 f.mp4`.
- Black / frozen / silent spans in one decode: `-vf blackdetect=d=0.1:pix_th=0.10,freezedetect=n=-60dB:d=0.5 -af silencedetect=noise=-50dB:d=0.5 -f null -` (read stderr).
- Build capabilities: `ffmpeg -hide_banner -filters | rg "zscale|drawtext|subtitles|vidstab"`; `ffmpeg -version` shows `--enable-libass/libfribidi/libharfbuzz/libzimg/libvidstab`. A listed `drawtext` can still crash: test-render one frame.

## Batch
- Git Bash: `for f in *.mov; do ffmpeg -n -i "$f" -c:v libx264 -crf 20 -c:a aac "${f%.mov}.mp4"; done`.
- PowerShell: `Get-ChildItem *.mov | ForEach-Object { ffmpeg -n -i $_.FullName -c:v libx264 -crf 20 -c:a aac ($_.BaseName + '.mp4') }`.
- `-n` never overwrites, `-y` always does; batch jobs should use `-n` plus a temp-then-rename for re-runs.

## Sources
- ychoi-kr/claude-ffmpeg-skill (MIT licence, (c) 2025 Yong Choi): SKILL.md, examples/conversion.sh, validate.py.
- kajisho5/ffmpeg-skill (MIT licence, (c) 2026 kajisho5): scripts/*.py, scripts/_common/*.py, scripts/_platforms.py, references/gotchas.md, references/devices.md, references/ci-platform-pitfalls.md, docs/use-cases/*.md.

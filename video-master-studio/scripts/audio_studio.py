#!/usr/bin/env python3
"""
audio_studio.py — Gate G5 (Audio Master): procedural SFX synthesizer + broadcast-spec mixer/muxer.
Zero external samples or cloud APIs. Python stdlib + ffmpeg.

mix pipeline: voice (gain, 80 Hz HPF, de-ess, 3:1 comp) + sidechain-ducked music + SFX stem
  -> two-pass loudnorm (linear) -> true-peak-safe limiter -> verify with ebur128 + ffprobe
PASS = integrated within target +/- 0.5 LU, true peak <= -1.0 dBTP, 48 kHz (and muxed MP4 AAC 48 kHz).

Usage:
  python scripts/audio_studio.py sfx impact --dur 0.6 --out work/sfx_impact.wav
  python scripts/audio_studio.py mix --voice vo.wav --music bed.mp3 --sfx sfx.wav --mode short \
      --out-wav out/master.wav --video-in work/video_muted.mp4 --video-out out/final.mp4
"""

import argparse
import json
import math
import random
import re
import shutil
import struct
import subprocess
import sys
import wave
from pathlib import Path

SR = 48000


def write_stereo_wav(path: Path, samples_lr: list[tuple[float, float]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        buf = bytearray()
        for l_val, r_val in samples_lr:
            l_i = max(-32767, min(32767, int(l_val * 32767.0)))
            r_i = max(-32767, min(32767, int(r_val * 32767.0)))
            buf.extend(struct.pack("<hh", l_i, r_i))
        wf.writeframes(bytes(buf))


def synth_sfx(kind: str, dur: float, seed: int = 42) -> list[tuple[float, float]]:
    rng = random.Random(seed)
    n = max(1, int(dur * SR))
    out = []
    phase = 0.0
    lp = 0.0
    for i in range(n):
        t = i / SR
        u = i / n
        noise = rng.uniform(-1.0, 1.0)
        if kind == "impact":
            freq = 135.0 * math.exp(-12.0 * t) + 34.0
            phase += 2.0 * math.pi * freq / SR
            env = math.exp(-7.5 * t)
            lp = 0.85 * lp + 0.15 * noise
            val = (0.75 * math.sin(phase) + 0.25 * lp) * env * 0.85
        elif kind == "whoosh":
            env = math.sin(math.pi * u) ** 1.6
            alpha = 0.05 + 0.35 * math.sin(math.pi * u)
            lp = (1.0 - alpha) * lp + alpha * noise
            val = lp * env * 0.75
        elif kind == "pop":
            freq = 680.0 + 520.0 * math.exp(-35.0 * t)
            phase += 2.0 * math.pi * freq / SR
            env = math.exp(-28.0 * t)
            val = math.sin(phase) * env * 0.75
        elif kind == "tick":
            freq = 1200.0
            phase += 2.0 * math.pi * freq / SR
            env = math.exp(-55.0 * t)
            val = (math.sin(phase) + 0.3 * noise) * env * 0.65
        elif kind == "riser":
            freq = 90.0 + 520.0 * (u ** 2.2)
            phase += 2.0 * math.pi * freq / SR
            env = (u ** 1.4) * (1.0 if u < 0.96 else (1.0 - u) / 0.04)
            lp = 0.92 * lp + 0.08 * noise
            val = (0.65 * math.sin(phase) + 0.35 * lp) * env * 0.65
        elif kind == "sting":
            f1 = 82.0 * math.exp(-2.2 * t) + 41.0
            phase += 2.0 * math.pi * f1 / SR
            env = math.exp(-2.5 * t)
            val = (math.sin(phase) + 0.35 * math.sin(phase * 1.5)) * env * 0.8
        elif kind == "drone":
            phase += 2.0 * math.pi * 55.0 / SR
            lp = 0.985 * lp + 0.015 * noise
            fade = min(1.0, t / 0.5) * min(1.0, (dur - t) / 0.5)
            val = (0.45 * math.sin(phase) + 0.55 * lp) * fade * 0.35
        else:
            raise ValueError(f"Unknown SFX kind: {kind}")
        out.append((val, val))
    return out


def run(cmd: list) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def measure_loudness(path: Path) -> dict:
    """Integrated LUFS, LRA and true peak via ebur128 (summary lines print at default loglevel)."""
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"])
    i = re.findall(r"I:\s*(-?[\d.]+)\s*LUFS", r.stderr)
    lra = re.findall(r"LRA:\s*([\d.]+)\s*LU", r.stderr)
    tp = re.findall(r"Peak:\s*(-?[\d.]+|-inf)\s*dBFS", r.stderr)
    return {
        "integrated_lufs": float(i[-1]) if i else None,
        "lra_lu": float(lra[-1]) if lra else None,
        "true_peak_dbtp": (float(tp[-1]) if tp[-1] != "-inf" else -99.0) if tp else None,
    }


def probe_audio(path: Path) -> dict:
    r = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(path)])
    if r.returncode != 0:
        raise RuntimeError(f"ffprobe failed on {path}: {r.stderr.strip()}")
    data = json.loads(r.stdout or "{}")
    a = [s for s in data.get("streams", []) if s.get("codec_type") == "audio"]
    v = [s for s in data.get("streams", []) if s.get("codec_type") == "video"]
    return {
        "has_audio": bool(a), "has_video": bool(v),
        "codec": a[0].get("codec_name") if a else None,
        "sample_rate": int(a[0].get("sample_rate", 0)) if a else 0,
        "channels": int(a[0].get("channels", 0)) if a else 0,
        "duration_sec": round(float(data.get("format", {}).get("duration", 0) or 0), 3),
    }


def build_premix_graph(n_music: bool, n_sfx: bool, mode: str, input_gain: float, music_db: float | None) -> tuple:
    """Voice chain: gain -> 80 Hz HPF -> de-ess -> gentle compression (3:1).
    Music is sidechain-ducked under the voice: short = bed -8 dB + ~6 dB duck, explainer = bed -12 dB + ~10 dB duck."""
    fc = [f"[0:a]aresample=48000,aformat=channel_layouts=stereo,volume={input_gain}dB,highpass=f=80,"
          f"deesser=i=0.4,acompressor=threshold=0.125:ratio=3:attack=5:release=80:makeup=2[vc]"]
    labels = []
    idx = 1
    if n_music:
        bed = music_db if music_db is not None else (-8.0 if mode == "short" else -12.0)
        ratio, rel = (4, 250) if mode == "short" else (6, 400)
        fc[0] = fc[0].replace("[vc]", "[vc0]") + ";[vc0]asplit=2[vc][vkey]"
        fc.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume={bed}dB[mpre];"
                  f"[mpre][vkey]sidechaincompress=threshold=0.02:ratio={ratio}:attack=20:release={rel}[m]")
        labels.append("[m]")
        idx += 1
    if n_sfx:
        fc.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume=-4dB[s]")
        labels.append("[s]")
    if labels:
        fc.append(f"[vc]{''.join(labels)}amix=inputs={len(labels) + 1}:duration=first:normalize=0[pre]")
    else:
        fc.append("[vc]anull[pre]")
    return ";".join(fc)


def mix_and_master(voice: Path, music: Path | None, sfx: Path | None, out_wav: Path, mode: str,
                   target_lufs: float, max_dbtp: float, input_gain: float, music_db: float | None,
                   video_in: Path | None, video_out: Path | None) -> dict:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    premix = out_wav.with_name(out_wav.stem + "_premix.wav")
    inputs = ["-i", str(voice)]
    if music:
        inputs += ["-stream_loop", "-1", "-i", str(music)]
    if sfx:
        inputs += ["-i", str(sfx)]
    graph = build_premix_graph(bool(music), bool(sfx), mode, input_gain, music_db)
    r = run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"] + inputs +
            ["-filter_complex", graph, "-map", "[pre]", "-c:a", "pcm_s24le", "-ar", "48000", str(premix)])
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg premix failed: {r.stderr.strip()}")

    # Two-pass loudnorm (pass 1 measure, pass 2 linear correction) = accurate integrated loudness, no pumping.
    lra = 7 if mode == "short" else 9
    r1 = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(premix), "-af",
              f"loudnorm=I={target_lufs}:TP={max_dbtp}:LRA={lra}:print_format=json", "-f", "null", "-"])
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r1.stderr, re.S)
    if not m:
        raise RuntimeError(f"loudnorm measurement failed: {r1.stderr[-400:]}")
    ms = json.loads(m.group(0))
    if ms["input_i"] in ("-inf", "inf"):
        raise RuntimeError("premix is silent — check the voice file")
    ln = (f"loudnorm=I={target_lufs}:TP={max_dbtp}:LRA={lra}:measured_I={ms['input_i']}:"
          f"measured_TP={ms['input_tp']}:measured_LRA={ms['input_lra']}:measured_thresh={ms['input_thresh']}:"
          f"offset={ms['target_offset']}:linear=true")
    ceiling = 10 ** ((max_dbtp - 0.3) / 20)
    r2 = run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(premix), "-af",
              f"{ln},alimiter=limit={ceiling:.4f}:attack=2:release=50:level=false,aresample=48000,aformat=sample_fmts=s32:channel_layouts=stereo",
              "-c:a", "pcm_s24le", "-ar", "48000", str(out_wav)])
    if r2.returncode != 0:
        raise RuntimeError(f"ffmpeg master pass failed: {r2.stderr.strip()}")

    meas = measure_loudness(out_wav)
    # Corrective trim if the limiter pulled integrated loudness outside +/-0.5 LU.
    if meas["integrated_lufs"] is not None and abs(meas["integrated_lufs"] - target_lufs) > 0.5:
        trim = target_lufs - meas["integrated_lufs"]
        tmp = out_wav.with_name(out_wav.stem + "_trim.wav")
        r3 = run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(out_wav), "-af",
                  f"volume={trim:.2f}dB,alimiter=limit={ceiling:.4f}:attack=2:release=50:level=false",
                  "-c:a", "pcm_s24le", "-ar", "48000", str(tmp)])
        if r3.returncode == 0:
            tmp.replace(out_wav)
            meas = measure_loudness(out_wav)
    premix.unlink(missing_ok=True)

    result = {"master_wav": str(out_wav), "loudness": meas, "stream": probe_audio(out_wav)}
    if video_in and video_out:
        video_out.parent.mkdir(parents=True, exist_ok=True)
        mux = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(video_in), "-i", str(out_wav),
               "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
               "-shortest", "-movflags", "+faststart", str(video_out)]
        mres = run(mux)
        if mres.returncode != 0:
            raise RuntimeError(f"ffmpeg mux failed: {mres.stderr.strip()}")
        result["video_out"] = str(video_out)
        result["video_stream"] = probe_audio(video_out)
        result["video_loudness"] = measure_loudness(video_out)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Synthesize procedural SFX and master voice/music/SFX to broadcast spec "
                    "(-14 LUFS +/-0.5, <= -1.0 dBTP, 48 kHz). Exit 0 = PASS, 1 = spec FAIL, 2 = input/tool error.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_sfx = sub.add_parser("sfx", help="Synthesize a procedural 48 kHz stereo WAV sound effect",
                           formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    p_sfx.add_argument("kind", choices=["impact", "whoosh", "pop", "tick", "riser", "sting", "drone"],
                       help="impact=hook hit, whoosh=transition, pop=text/icon in, tick=counter, riser=pre-reveal, "
                            "sting=reveal/ending, drone=tension bed")
    p_sfx.add_argument("--dur", type=float, default=0.6, help="Duration in seconds (0.05-30)")
    p_sfx.add_argument("--seed", type=int, default=42, help="Deterministic RNG seed (change for variation)")
    p_sfx.add_argument("--out", type=Path, required=True, help="Output WAV path")

    p_mix = sub.add_parser("mix", help="Mix voice + optional music/sfx, two-pass master, optionally mux onto muted video",
                           formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    p_mix.add_argument("--voice", type=Path, required=True, help="Voiceover WAV/MP3 (defines the mix length)")
    p_mix.add_argument("--music", type=Path, default=None, help="Optional music bed (looped, sidechain-ducked under VO)")
    p_mix.add_argument("--sfx", type=Path, default=None, help="Optional SFX stem WAV aligned to t=0")
    p_mix.add_argument("--mode", choices=["short", "explainer"], default="explainer",
                       help="short = bed -8 dB + fast ~6 dB duck, LRA 7; explainer = bed -12 dB + ~10 dB duck, LRA 9")
    p_mix.add_argument("--music-db", type=float, default=None, help="Override music bed gain in dB")
    p_mix.add_argument("--input-gain", type=float, default=0.0, help="Gain (dB) applied to the voice before processing")
    p_mix.add_argument("--lufs", type=float, default=-14.0, help="Target integrated loudness (LUFS)")
    p_mix.add_argument("--dbtp", type=float, default=-1.0, help="True-peak ceiling (dBTP)")
    p_mix.add_argument("--tol", type=float, default=0.5, help="Allowed deviation from --lufs for PASS (LU)")
    p_mix.add_argument("--out-wav", type=Path, required=True, help="Mastered output WAV (24-bit 48 kHz)")
    p_mix.add_argument("--video-in", type=Path, default=None, help="Optional muted MP4 to mux the master onto")
    p_mix.add_argument("--video-out", type=Path, default=None, help="Output final MP4 (required with --video-in)")

    args = parser.parse_args()

    def die(msg: str) -> int:
        print(f"ERROR: {msg}", file=sys.stderr)
        print(f"AUDIO: FAIL (input/tool error: {msg})")
        return 2

    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            return die(f"'{tool}' not found on PATH — install ffmpeg")

    if args.cmd == "sfx":
        if not 0.05 <= args.dur <= 30:
            return die("--dur must be between 0.05 and 30 s")
        write_stereo_wav(args.out, synth_sfx(args.kind, args.dur, args.seed))
        info = probe_audio(args.out)
        ok = info["has_audio"] and info["sample_rate"] == SR and abs(info["duration_sec"] - args.dur) < 0.05
        print(json.dumps({"sfx": args.kind, "out": str(args.out), "stream": info}, indent=2))
        print(f"AUDIO: {'PASS' if ok else 'FAIL'} — {args.kind} {info['duration_sec']}s {info['sample_rate']} Hz -> {args.out}")
        return 0 if ok else 1

    for label, pth in (("--voice", args.voice), ("--music", args.music), ("--sfx", args.sfx), ("--video-in", args.video_in)):
        if pth is not None and not pth.is_file():
            return die(f"{label} file not found: {pth}")
    if bool(args.video_in) != bool(args.video_out):
        return die("--video-in and --video-out must be given together")
    try:
        if not probe_audio(args.voice)["has_audio"]:
            return die(f"--voice has no audio stream: {args.voice}")
        if args.video_in and not probe_audio(args.video_in)["has_video"]:
            return die(f"--video-in has no video stream: {args.video_in}")
        res = mix_and_master(args.voice, args.music, args.sfx, args.out_wav, args.mode, args.lufs, args.dbtp,
                             args.input_gain, args.music_db, args.video_in, args.video_out)
    except (RuntimeError, json.JSONDecodeError, KeyError) as e:
        return die(str(e))

    problems = []
    lo = res["loudness"]
    if lo["integrated_lufs"] is None or abs(lo["integrated_lufs"] - args.lufs) > args.tol:
        problems.append(f"integrated {lo['integrated_lufs']} LUFS outside {args.lufs} +/- {args.tol}")
    if lo["true_peak_dbtp"] is None or lo["true_peak_dbtp"] > args.dbtp:
        problems.append(f"true peak {lo['true_peak_dbtp']} dBTP > {args.dbtp}")
    if res["stream"]["sample_rate"] != SR:
        problems.append(f"master sample rate {res['stream']['sample_rate']} != {SR}")
    if "video_stream" in res:
        vs = res["video_stream"]
        if not (vs["has_video"] and vs["has_audio"] and vs["codec"] == "aac" and vs["sample_rate"] == SR):
            problems.append(f"muxed MP4 spec wrong: {vs}")
        vl = res["video_loudness"]["integrated_lufs"]
        if vl is None or abs(vl - args.lufs) > 1.0:
            problems.append(f"muxed MP4 loudness {vl} LUFS drifted > 1.0 LU (check -shortest truncation)")
    res["problems"] = problems
    print(json.dumps(res, indent=2))
    print(f"AUDIO: {'PASS' if not problems else 'FAIL'} — {lo['integrated_lufs']} LUFS (target {args.lufs} +/- {args.tol}), "
          f"{lo['true_peak_dbtp']} dBTP (max {args.dbtp}), LRA {lo['lra_lu']} LU -> {args.out_wav}"
          + (f" + {args.video_out}" if args.video_out else "") + ("" if not problems else " | " + "; ".join(problems)))
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())

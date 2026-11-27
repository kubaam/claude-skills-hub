#!/usr/bin/env python3
"""Level-locked mix: the voice is untouched, music and SFX are set RELATIVE to it by measured gated RMS.

usage: python mix.py voice.wav mix_raw.wav [--music music.wav] [--sfx sfx.wav] [--bed-db -14] [--sfx-db -9]
                     [--sfx-peak 0.4] [--dur SECONDS]

Why levels relative to the voice: measured story-short channels sit the bed 10-15 dB under the narrator
(animated-shorts-kit) and ~14 dB (inkbeat-shorts), with SFX peaks ~8 dB under the voice peak. Defaults follow that:
bed -14 dB, SFX peak 0.4 x voice peak (-8 dB). cartoon-short-kit's -6 dB bed measured too loud against the reference
channels, so -6 is the loud end of the allowed range, not the default.
- music : gated RMS = voice gated RMS + bed_db           (allowed -20..-6 dB)
- sfx   : gated RMS <= voice gated RMS + sfx_db, and every SFX peak <= sfx_peak x voice peak (no hit pokes out)
- no ducking, no compression: one linear gain on the whole mix, so the ratios you set are the ratios you hear.
Prints the measured levels; finish.py then brings the master to -14 LUFS with a -1 dBTP limiter.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audio_io import SR, db, fit, gated_rms, peak, read_audio, undb, write_wav  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("voice", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--music", type=Path)
    ap.add_argument("--sfx", type=Path)
    ap.add_argument("--bed-db", type=float, default=-14.0)
    ap.add_argument("--sfx-db", type=float, default=-9.0)
    ap.add_argument("--sfx-peak", type=float, default=0.4)
    ap.add_argument("--dur", type=float, default=None, help="force the mix length (default: voice length + 0.3 s)")
    a = ap.parse_args()
    if not (-20.0 <= a.bed_db <= -6.0):
        raise SystemExit("--bed-db must be within -20..-6 dB")
    if not (-20.0 <= a.sfx_db <= -3.0):
        raise SystemExit("--sfx-db must be within -20..-3 dB")
    if not (0.2 <= a.sfx_peak <= 1.0):
        raise SystemExit("--sfx-peak must be within 0.2..1.0")

    v = read_audio(a.voice)
    n = int(round((a.dur if a.dur else len(v) / SR + 0.3) * SR))
    if n <= 0:
        raise SystemExit("--dur must be positive")
    v = fit(v, n).astype(np.float64)
    vr, vp = gated_rms(v), peak(v)
    if vr <= 0:
        raise SystemExit(f"{a.voice}: the voice file is silent")
    if db(vr) < -40:
        print(f"warning: the voice is very quiet ({db(vr):.1f} dBFS gated); finish.py will raise it, but noise rises too")
    mix = v.copy()
    report = [f"voice  gated {db(vr):6.1f} dBFS  peak {db(vp):6.1f} dBFS  (reference, unchanged)"]

    if a.music:
        m = fit(read_audio(a.music), n).astype(np.float64)
        mr = gated_rms(m)
        if mr > 0:
            gm = vr * undb(a.bed_db) / mr
            m *= gm
            mix += m
            report.append(f"music  gated {db(mr * gm):6.1f} dBFS  = {db(mr * gm) - db(vr):+5.1f} dB vs voice (target {a.bed_db:+.1f})")
        else:
            report.append("music  silent, skipped")
    if a.sfx:
        s = fit(read_audio(a.sfx), n).astype(np.float64)
        sr_, sp = gated_rms(s), peak(s)
        if sr_ > 0 and sp > 0:
            g = min(vr * undb(a.sfx_db) / sr_, a.sfx_peak * vp / sp)
            s *= g
            mix += s
            report.append(f"sfx    gated {db(sr_ * g):6.1f} dBFS  = {db(sr_ * g) - db(vr):+5.1f} dB vs voice (max {a.sfx_db:+.1f}),"
                          f" peak {sp * g / vp:.2f} x voice (max {a.sfx_peak:.2f})")
        else:
            report.append("sfx    silent, skipped")

    mp = peak(mix)
    g = min(1.0, undb(-1.0) / mp) if mp > 0 else 1.0
    mix *= g
    write_wav(a.out, mix)
    print("\n".join(report))
    print(f"mix    one linear gain {db(g):+.1f} dB (headroom to -1 dBFS) -> {a.out} ({n / SR:.2f} s)")


if __name__ == "__main__":
    main()

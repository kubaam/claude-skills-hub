"""Optional music beds from Lyria (Gemini app) through the owner's nOTERINO subscription.

Off by default: the studio synthesizes its own music. STICKSTUDIO_MUSIC=lyria makes music_bed use one generated
instrumental track per mood, cached in ~/.cache/stickstudio/lyria/<mood>.wav (generated once, reused by every
film, so a render spends no quota after the first). Any failure falls back to the synthesized bed.
NOTER_HOME overrides the nOTERINO checkout.
"""

from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path

import numpy as np

from .sfx import SR

CACHE = Path.home() / ".cache" / "stickstudio" / "lyria"
DEFAULT_HOME = Path(r"C:/Users/jakub/Desktop/chackere/!_AI/nOTERINO")
GENERATE_TIMEOUT_S = 420.0
FFMPEG_TIMEOUT_S = 120.0
LOOP_XFADE_S = 1.5
LEASE_TRIES = 40  # 30 min: other factory jobs hold the browser for whole renders
LEASE_WAIT_S = 45.0
PROMPTS: dict[str, str] = {
    "curious": "playful curious cartoon underscore, pizzicato strings, marimba and light woodwinds, 100 bpm, major key",
    "march": "light comedic march, snare, tuba and piccolo, bouncy and proud, 112 bpm, major key",
    "mystery": "sneaky mystery underscore, soft upright bass, vibraphone and clarinet, 76 bpm, minor key",
    "upbeat": "upbeat happy cartoon groove, ukulele, claps, glockenspiel and bass, 118 bpm, major key",
    "epic": "small-scale epic adventure underscore, low strings ostinato, timpani and horns, 88 bpm, minor key",
}
RULES = ("Instrumental only, no vocals, no lyrics, no spoken words. Steady level from the first bar to the last, "
         "so it loops cleanly under a narrator. About 30 seconds.")


class LyriaError(RuntimeError):
    """Lyria music could not be generated or read; the caller falls back to the synthesized bed."""


def enabled() -> bool:
    return os.environ.get("STICKSTUDIO_MUSIC", "").lower() == "lyria"


def track_path(mood: str) -> Path:
    return CACHE / f"{mood}.wav"


def generate(mood: str) -> Path:
    """One instrumental track for the mood via `noter2 actions run gemini_app.generate_media` (create_music)."""
    if mood not in PROMPTS:
        raise LyriaError(f"no Lyria prompt for mood {mood!r}; moods: {', '.join(PROMPTS)}")
    home = Path(os.environ.get("NOTER_HOME", str(DEFAULT_HOME)))
    exe = home / ".venv" / "Scripts" / "noter2.exe"
    if not exe.is_file():
        raise LyriaError(f"{exe} not found; set NOTER_HOME to the nOTERINO checkout")
    work = CACHE / "raw" / mood
    work.mkdir(parents=True, exist_ok=True)
    payload = json.dumps({"channel_key": os.environ.get("NOTER_CHANNEL", "main"), "tool": "create_music",
                          "prompt": f"{PROMPTS[mood]}. {RULES}", "output_dir": str(work),
                          "timeout_ms": int(GENERATE_TIMEOUT_S * 1000) - 30_000})
    for attempt in range(LEASE_TRIES):  # another factory job may hold the browser profile: wait for it
        try:
            r = subprocess.run([str(exe), "actions", "run", "gemini_app.generate_media", "--payload", payload],
                               cwd=home, capture_output=True, text=True, encoding="utf-8",
                               timeout=GENERATE_TIMEOUT_S, check=False)
        except subprocess.TimeoutExpired as exc:
            raise LyriaError(f"Lyria did not finish within {GENERATE_TIMEOUT_S:.0f} s") from exc
        if r.returncode == 0 or "ProfileLeaseError" not in (r.stderr or "") + (r.stdout or ""):
            break
        if attempt + 1 < LEASE_TRIES:
            time.sleep(LEASE_WAIT_S)
    if r.returncode != 0:
        raise LyriaError(f"noter2 exit {r.returncode}: {(r.stderr or r.stdout)[-500:]}")
    start = r.stdout.rfind("\n{\n")
    try:
        res = json.loads(r.stdout[start + 1:] if start != -1 else r.stdout[r.stdout.find("{"):])
    except json.JSONDecodeError as exc:
        raise LyriaError(f"unreadable noter2 output: {r.stdout[-300:]}") from exc
    src = res.get("cleaned_output_path") or res.get("raw_output_path")
    if res.get("status") != "completed" or not src or not Path(str(src)).is_file():
        raise LyriaError(f"generation {res.get('status')}: {res.get('notes')}")
    out = track_path(mood)
    tmp = out.with_suffix(".tmp.wav")
    try:
        p = subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-i", str(src), "-vn", "-ac", "2", "-ar",
                            str(SR), "-c:a", "pcm_s16le", str(tmp)], capture_output=True, timeout=FFMPEG_TIMEOUT_S,
                           check=False)
    except subprocess.TimeoutExpired as exc:
        raise LyriaError("ffmpeg timed out converting the Lyria track") from exc
    if p.returncode != 0 or not tmp.is_file():
        raise LyriaError(f"ffmpeg could not read {src}: {p.stderr.decode('utf-8', 'replace')[-300:]}")
    os.replace(tmp, out)
    return out


def _read_stereo(path: Path) -> np.ndarray:
    try:
        p = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(path), "-f", "f32le", "-ac", "2", "-ar",
                            str(SR), "-"], capture_output=True, timeout=FFMPEG_TIMEOUT_S, check=False)
    except subprocess.TimeoutExpired as exc:
        raise LyriaError(f"ffmpeg timed out reading {path}") from exc
    if p.returncode != 0 or len(p.stdout) < 8 * SR:
        raise LyriaError(f"{path} is not a readable track of at least 1 s")
    return np.frombuffer(p.stdout, dtype="<f4").reshape(-1, 2).astype(np.float64)


def bed(mood: str, n: int, offset_s: float = 0.0) -> np.ndarray:
    """n stereo samples of the mood's track, looped with an equal-power crossfade, starting offset_s in.

    Generates the track on first use. Raises LyriaError when unavailable."""
    path = track_path(mood)
    if not path.is_file():
        generate(mood)
    x = _read_stereo(path)
    # trim leading/trailing near-silence so the loop has no hole
    env = np.abs(x).max(axis=1)
    loud = np.flatnonzero(env > 0.02 * (env.max() or 1.0))
    x = x[loud[0]:loud[-1] + 1]
    xf = min(round(LOOP_XFADE_S * SR), len(x) // 4)
    start = round(offset_s * SR) % max(1, len(x) - xf)
    out = np.zeros((n, 2))
    pos, src = 0, start
    while pos < n:
        take = min(len(x) - src, n - pos)
        seg = x[src:src + take].copy()
        if pos > 0:  # fade the new pass in over the tail of the previous one
            k = min(xf, take)
            seg[:k] *= np.sin(np.linspace(0, np.pi / 2, k))[:, None]
        if pos + take < n:  # this pass ends inside the bed: fade it out, the next pass overlaps it
            k = min(xf, take)
            seg[take - k:] *= np.cos(np.linspace(0, np.pi / 2, k))[:, None]
            out[pos:pos + take] += seg
            pos += take - k
        else:
            out[pos:pos + take] += seg
            pos += take
        src = 0
    return out


def shape_like(track: np.ndarray, synth: np.ndarray) -> np.ndarray:
    """Give the Lyria track the synthesized bed's level and its silences (gaps before punchlines, the reveal
    stop, the tail fade): gain = the synth bed's smoothed envelope relative to its typical level."""
    n = min(len(track), len(synth))
    track, synth = track[:n], synth[:n]
    win = max(1, round(0.05 * SR))
    env = np.sqrt(np.convolve((synth ** 2).mean(axis=1), np.ones(win) / win, mode="same"))
    ref = float(np.median(env[env > 0.25 * env.max()])) if env.max() > 0 else 0.0
    if ref <= 0:
        return np.zeros_like(track)
    gate = np.clip(env / ref, 0.0, 1.0)
    level = float(np.sqrt((track ** 2).mean())) or 1.0
    return track * gate[:, None] * (float(np.sqrt((synth ** 2).mean())) / level) / max(1e-9, float(np.sqrt((gate ** 2).mean())))

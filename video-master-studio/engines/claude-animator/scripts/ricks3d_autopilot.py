"""Model-agnostic RicksClips 3D spec validator, auto-healer, LLM generator, and audio builder.

Lets ANY AI model (cheap-llm, OpenAI, Gemini, or external ChatGPT/Claude JSON) produce
consistent @RicksClips3000-grade 3D Shorts via declarative scene_spec.json.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request

SKILL_ROOT = Path(__file__).resolve().parent.parent
PROMPT_DOC = SKILL_ROOT / "references" / "ANY-AI-RICKS3D-PROMPT.md"

VALID_SETS = ("office", "home", "lab", "rail")
VALID_OUTFITS = ("hoodie", "vest_tie", "polo", "plaid", "stripes", "pinstripe", "dots")
VALID_HATS = ("cap_back", "cap", "beret", "boonie", "pith", "nonla", "none")
VALID_MARKS = (
    "hero_desk", "desk_0", "desk_1", "desk_2", "desk_3",
    "boss_spot", "center", "whiteboard", "left_side", "right_side", "couch", "kitchen",
)
VALID_ACTIONS = (
    "idle", "type", "click_mouse", "point_board", "point_target",
    "hands_up", "wave", "laugh_belly", "shrug", "facepalm", "sink_down",
)
VALID_MOODS = ("calm", "wide", "shout", "serious", "laugh", "smug", "flat", "pale", "squint", "grin")
VALID_CAMERAS = (
    "establish_crane", "hero_low_push", "ots_screen", "ecu_click_snap",
    "two_shot", "whip_reaction", "dolly_zoom", "whiteboard_insert",
)

_ONES = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
         "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen")
_TENS = ("", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety")


def _int_to_words_en(n: int) -> str:
    if n < 0:
        return "minus " + _int_to_words_en(-n)
    if n < 20:
        return _ONES[n]
    if n < 100:
        return _TENS[n // 10] + (f" {_ONES[n % 10]}" if n % 10 else "")
    if n < 1000:
        rem = n % 100
        return f"{_ONES[n // 100]} hundred" + (f" {_int_to_words_en(rem)}" if rem else "")
    if n < 1_000_000:
        rem = n % 1000
        return f"{_int_to_words_en(n // 1000)} thousand" + (f" {_int_to_words_en(rem)}" if rem else "")
    return str(n)


def sanitize_spoken_numbers(text: str, lang: str = "en") -> str:
    if lang != "en":
        return text
    def _rep(m: re.Match[str]) -> str:
        val = int(m.group(0))
        return _int_to_words_en(val) if val < 100000 else m.group(0)
    return re.sub(r"\b\d+\b", _rep, text)


def validate_and_heal_spec(raw: dict[str, object], channel_key: str) -> tuple[dict[str, object], list[str], list[str]]:
    """Validate and deterministically heal a scene_spec.json from any AI model."""
    lang = "cs" if channel_key.endswith("_cz") else "en"
    warnings: list[str] = []
    errors: list[str] = []

    spec = dict(raw)
    spec["title"] = str(spec.get("title") or "Untitled 3D Short").strip()[:95]
    spec["description"] = str(spec.get("description") or spec["title"]).strip()
    s_name = str(spec.get("set") or "office").lower().strip()
    spec["set"] = s_name if s_name in VALID_SETS else "office"

    raw_cast = spec.get("cast")
    if not isinstance(raw_cast, list) or len(raw_cast) < 2:
        raw_cast = [
            {"id": "hero", "role": "hero", "color": "#ee7a10", "color2": "#b85a08", "outfit": "plaid", "hat": "cap_back", "hat_color": "#e43a2a", "mark": "hero_desk"},
            {"id": "rival", "role": "doubter", "color": "#2f3542", "color2": "#1f2430", "outfit": "vest_tie", "hat": "none", "moust": True, "mark": "desk_1"},
            {"id": "coworker", "role": "witness", "color": "#2fa36b", "color2": "#1f7a4e", "outfit": "polo", "hat": "none", "mark": "desk_0"},
        ]
        warnings.append("cast missing/small -> injected default 3-char RicksClips cast")

    healed_cast: list[dict[str, object]] = []
    default_marks = ("hero_desk", "desk_1", "desk_0", "desk_3")
    for idx, ch in enumerate(raw_cast[:4]):
        c = dict(ch) if isinstance(ch, dict) else {}
        cid = str(c.get("id") or f"char_{idx}").strip()
        outfit = str(c.get("outfit") or "plaid")
        hat = str(c.get("hat") or "none")
        mark = str(c.get("mark") or default_marks[idx % len(default_marks)])
        healed_cast.append({
            "id": cid,
            "role": str(c.get("role") or ("hero" if idx == 0 else "doubter")),
            "color": str(c.get("color") or ("#ee7a10" if idx == 0 else "#2f3542" if idx == 1 else "#2fa36b")),
            "color2": str(c.get("color2") or "#1f2430"),
            "outfit": outfit if outfit in VALID_OUTFITS else VALID_OUTFITS[idx % len(VALID_OUTFITS)],
            "hat": hat if hat in VALID_HATS else "none",
            "hat_color": str(c.get("hat_color") or "#e43a2a"),
            "moust": bool(c.get("moust", False)),
            "mark": mark if mark in VALID_MARKS else default_marks[idx % len(default_marks)],
        })
    spec["cast"] = healed_cast
    cast_ids = [str(c["id"]) for c in healed_cast]
    hero_id = cast_ids[0]
    rival_id = cast_ids[1] if len(cast_ids) > 1 else hero_id

    raw_shots = spec.get("shots")
    if not isinstance(raw_shots, list) or len(raw_shots) < 4:
        errors.append("shots must be a list of >= 4 shot objects")
        return spec, warnings, errors

    healed_shots: list[dict[str, object]] = []
    prev_cam = ""
    fallback_cycle = ("hero_low_push", "two_shot", "ots_screen", "whip_reaction", "whiteboard_insert", "ecu_click_snap", "dolly_zoom", "hero_low_push")

    for i, sh in enumerate(raw_shots):
        s = dict(sh) if isinstance(sh, dict) else {}
        spoken = sanitize_spoken_numbers(str(s.get("spoken") or "").strip(), lang=lang)
        if not spoken:
            errors.append(f"shot {i}: empty spoken line")
            continue

        cam = str(s.get("camera") or "").strip()
        if cam not in VALID_CAMERAS:
            cam = "establish_crane" if i == 0 else fallback_cycle[i % len(fallback_cycle)]
            warnings.append(f"shot {i}: normalized invalid camera to {cam}")
        if i == 0 and cam not in {"establish_crane", "hero_low_push"}:
            cam = "establish_crane"
        if cam == prev_cam:
            cam = next(c for c in fallback_cycle if c != prev_cam)
            warnings.append(f"shot {i}: rotated duplicate camera to {cam}")
        prev_cam = cam

        subj = str(s.get("subject") or hero_id)
        if subj not in cast_ids:
            subj = hero_id
        targ = str(s.get("target") or rival_id)
        if targ not in cast_ids:
            targ = rival_id
        speaker = str(s.get("speaker") or subj)
        if speaker not in cast_ids:
            speaker = subj

        raw_poses = s.get("poses") if isinstance(s.get("poses"), dict) else {}
        poses: dict[str, dict[str, object]] = {}
        for cobj in healed_cast:
            cid = str(cobj["id"])
            rp = raw_poses.get(cid, {}) if isinstance(raw_poses.get(cid), dict) else {}
            mark = str(rp.get("mark") or cobj["mark"])
            act = str(rp.get("action") or ("type" if cid == hero_id and cam in {"ots_screen", "establish_crane"} else "idle"))
            mood = str(rp.get("mood") or "calm")
            pdict: dict[str, object] = {
                "mark": mark if mark in VALID_MARKS else str(cobj["mark"]),
                "action": act if act in VALID_ACTIONS else "idle",
                "mood": mood if mood in VALID_MOODS else "calm",
            }
            if rp.get("look_at") and str(rp["look_at"]) in cast_ids:
                pdict["look_at"] = str(rp["look_at"])
            poses[cid] = pdict

        sh_out: dict[str, object] = {
            "t0": round(float(s.get("t0", i * 3.5)), 3),
            "t1": round(float(s.get("t1", (i + 1) * 3.5)), 3),
            "spoken": spoken,
            "camera": cam,
            "subject": subj,
            "target": targ,
            "speaker": speaker,
            "poses": poses,
        }
        if isinstance(s.get("bubble"), dict) and s["bubble"].get("who") in cast_ids:
            sym = str(s["bubble"].get("symbol") or "!")
            sh_out["bubble"] = {"who": str(s["bubble"]["who"]), "symbol": sym if sym in {"!", "?", "..."} else "!"}
        if isinstance(s.get("screen"), dict):
            sh_out["screen"] = s["screen"]
        if isinstance(s.get("whiteboard"), dict):
            sh_out["whiteboard"] = s["whiteboard"]
        healed_shots.append(sh_out)

    spec["shots"] = healed_shots
    total_words = sum(len(str(s["spoken"]).split()) for s in healed_shots)
    min_w, max_w = (45, 90) if lang == "cs" else (55, 110)
    if not (min_w <= total_words <= max_w):
        errors.append(f"total spoken words {total_words} outside {channel_key} ({lang}) limit [{min_w}..{max_w}]")
    return spec, warnings, errors


def _extract_json_obj(text: str) -> dict[str, object]:
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if not m:
        raise ValueError(f"LLM returned no JSON object: {text[:240]!r}")
    data = json.loads(m.group(0))
    if not isinstance(data, dict):
        raise ValueError("LLM JSON root is not an object")
    return data


def _build_llm_prompt(topic: str, channel_key: str) -> str:
    lang_note = "Write ALL `spoken` lines in natural Czech." if channel_key.endswith("_cz") else "Write ALL `spoken` lines in punchy American English."
    word_band = "62 to 82 spoken words total" if channel_key.endswith("_cz") else "78 to 98 spoken words total"
    base_doc = PROMPT_DOC.read_text("utf-8", errors="replace") if PROMPT_DOC.is_file() else ""
    m = re.search(r"```text\r?\n(.*?)```", base_doc, re.DOTALL)
    template = m.group(1).strip() if m else ""
    prompt = template.replace("<YOUR TOPIC>", topic)
    return (
        f"{prompt}\n\nEXTRA CONSTRAINTS FOR CHANNEL `{channel_key}`:\n"
        f"- {lang_note}\n"
        f"- Target EXACTLY {word_band} across 8 to 10 shots.\n"
        f"- Return ONLY raw valid JSON matching SCHEMA."
    )


def generate_spec_via_llm(topic: str, channel_key: str, llm_mode: str, spec_path: str | None = None) -> dict[str, object]:
    if llm_mode == "spec" or spec_path:
        if not spec_path:
            raise SystemExit("--spec <path.json> is required when --llm spec")
        return json.loads(Path(spec_path).read_text("utf-8"))

    prompt = _build_llm_prompt(topic, channel_key)

    if llm_mode == "cheap-llm":
        exe = shutil.which("cheap-llm.cmd") or shutil.which("cheap-llm")
        if not exe:
            raise SystemExit("cheap-llm CLI not found on PATH")
        with tempfile.TemporaryDirectory() as td:
            out_file = Path(td) / "spec.json"
            proc = subprocess.run(
                [exe, prompt, "-t", "smart", "--json", "-o", str(out_file)],
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180, check=False,
            )
            if proc.returncode != 0 or not out_file.is_file():
                raise SystemExit(f"cheap-llm failed ({proc.returncode}): {(proc.stderr or proc.stdout)[-800:]}")
            raw_obj = _extract_json_obj(out_file.read_text("utf-8", errors="replace"))
            healed, _, errs = validate_and_heal_spec(raw_obj, channel_key)
            if errs:
                prev_file = Path(td) / "prev.json"
                prev_file.write_text(json.dumps(healed, indent=2), encoding="utf-8")
                fb_prompt = f"Fix ONLY these validation errors and output valid JSON again: {'; '.join(errs)}"
                proc2 = subprocess.run(
                    [exe, fb_prompt, "-t", "smart", "--json", "--previous", str(prev_file), "--feedback", "; ".join(errs), "-o", str(out_file)],
                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180, check=False,
                )
                if proc2.returncode == 0 and out_file.is_file():
                    raw_obj = _extract_json_obj(out_file.read_text("utf-8", errors="replace"))
            return raw_obj

    if llm_mode == "openai":
        api_key = os.environ.get("OPENAI_API_KEY", "").strip()
        if not api_key:
            raise SystemExit("OPENAI_API_KEY is not set")
        base_url = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
        body = json.dumps({
            "model": model,
            "response_format": {"type": "json_object"},
            "messages": [{"role": "user", "content": prompt}],
        }).encode("utf-8")
        req = urllib.request.Request(
            f"{base_url}/chat/completions",
            data=body,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=120) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        content = payload["choices"][0]["message"]["content"]
        return _extract_json_obj(content)

    if llm_mode == "gemini":
        api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        if not api_key:
            raise SystemExit("GEMINI_API_KEY is not set")
        model = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        body = json.dumps({
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json"},
        }).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        text = payload["candidates"][0]["content"]["parts"][0]["text"]
        return _extract_json_obj(text)

    raise SystemExit(f"unsupported --llm {llm_mode!r}; use cheap-llm | openai | gemini | spec")


def sync_spec_to_words(spec: dict[str, object], words_path: Path) -> dict[str, object]:
    """Lock every shot's [t0, t1] cleanly to actual voice word boundaries."""
    words = json.loads(words_path.read_text("utf-8"))
    shots = list(spec.get("shots", []))
    by_line: dict[int, list[dict[str, object]]] = {}
    for w in words:
        by_line.setdefault(int(w["line"]), []).append(w)

    prev_end = 0.0
    for i, sh in enumerate(shots):
        mine = by_line.get(i)
        t0 = 0.0 if i == 0 else prev_end
        if mine:
            raw_end = float(mine[-1]["e"])
            nxt = by_line.get(i + 1)
            if nxt and i < len(shots) - 1:
                t1 = round((raw_end + float(nxt[0]["s"])) * 0.5, 3)
            else:
                t1 = round(raw_end + (0.45 if i == len(shots) - 1 else 0.18), 3)
        else:
            t1 = round(t0 + 2.5, 3)
        sh["t0"] = round(t0, 3)
        sh["t1"] = round(max(t0 + 0.6, t1), 3)
        prev_end = float(sh["t1"])

    spec["shots"] = shots
    return spec


def write_ricks3d_audio_py(reel_dir: Path, spec: dict[str, object]) -> Path:
    """Generate deterministic audio.py with synced SFX + RicksClips underscore + -14 LUFS ready mix."""
    shots = spec.get("shots", [])
    dur = float(shots[-1]["t1"]) if shots else 30.0
    events: list[tuple[str, float, float]] = []
    dolly_t0: float | None = None

    for sh in shots:
        t0 = float(sh["t0"])
        t1 = float(sh["t1"])
        cam = str(sh.get("camera", ""))
        poses = sh.get("poses", {}) if isinstance(sh.get("poses"), dict) else {}
        if cam == "whip_reaction":
            events.append(("whoosh", round(t0 + (t1 - t0) * 0.42, 3), 0.32))
        if cam == "ecu_click_snap":
            events.append(("click", round(t0 + (t1 - t0) * 0.56, 3), 0.48))
        if cam == "whiteboard_insert":
            events.append(("chime", round(t0 + 0.08, 3), 0.25))
        if cam == "dolly_zoom":
            dolly_t0 = t0
            events.append(("thud", round(t0 + 0.06, 3), 0.55))
        if isinstance(sh.get("bubble"), dict):
            events.append(("chime", round(t0 + 0.14, 3), 0.28))
        if any(isinstance(p, dict) and p.get("action") == "type" for p in poses.values()):
            for k in range(3):
                events.append(("tick", round(t0 + 0.25 + k * 0.28, 3), 0.22))

    code = f"""import numpy as np, soundfile as sf
from scipy import signal

SR = 44100
DUR = {dur:.3f}
N = int(DUR * SR)
rng = np.random.default_rng(3000)
T = lambda n: np.arange(n) / SR
lp = lambda x, f: signal.lfilter(*signal.butter(2, f / (SR / 2), 'low'), x)
hp = lambda x, f: signal.lfilter(*signal.butter(2, f / (SR / 2), 'high'), x)
bp = lambda x, lo, hi: signal.lfilter(*signal.butter(2, [lo / (SR / 2), min(hi / (SR / 2), 0.99)], 'band'), x)

def place(buf, x, at, g=1.0):
    i = int(at * SR); j = min(len(buf), i + len(x))
    if 0 <= i < len(buf): buf[i:j] += x[:j - i] * g

def whoosh(d=0.30):
    n = int(d * SR); x = rng.standard_normal(n); t = T(n)
    return bp(x, 400, 3200) * (np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.4) * 1.3

def thud(f0=68, d=0.45):
    n = int(d * SR); t = T(n); f = f0 * (1 + 1.4 * np.exp(-t * 25))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9) + lp(rng.standard_normal(n), 700) * np.exp(-t * 35) * 0.45

def chime(f=1320, d=0.65):
    n = int(d * SR); t = T(n)
    return (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2.01 * t)) * np.exp(-t * 6) * np.minimum(1, t / 0.003) * 0.45

def tick():
    n = int(0.045 * SR); t = T(n)
    return hp(rng.standard_normal(n), 2400) * np.exp(-t * 160) * 0.7 + np.sin(2 * np.pi * 1900 * t) * np.exp(-t * 130) * 0.35

def click():
    n = int(0.08 * SR); t = T(n)
    return bp(rng.standard_normal(n), 1500, 5200) * np.exp(-t * 110) * 1.1 + np.sin(2 * np.pi * 1100 * t) * np.exp(-t * 90) * 0.4

def pluck(freq, d=0.42):
    n = int(d * SR); t = T(n)
    return lp(np.sin(2 * np.pi * freq * t) + 0.4 * np.sin(4 * np.pi * freq * t), 2200) * np.exp(-t * 7.5) * np.minimum(1, t / 0.003)

sfx = np.zeros(N)
EVENTS = {events!r}
for kind, at, g in EVENTS:
    if kind == 'whoosh': place(sfx, whoosh(), at, g)
    elif kind == 'thud': place(sfx, thud(), at, g)
    elif kind == 'chime': place(sfx, chime(), at, g)
    elif kind == 'tick': place(sfx, tick(), at, g)
    elif kind == 'click': place(sfx, click(), at, g)

music = np.zeros(N)
dolly_t0 = {dolly_t0!r}
beat = 0.48
t_cur = 0.0; step = 0
notes = [146.83, 174.61, 220.00, 196.00, 146.83, 174.61, 261.63, 220.00]
while t_cur < DUR - 0.3:
    if dolly_t0 is not None and abs(t_cur - dolly_t0) < 0.8:
        t_cur += beat; step += 1; continue
    place(music, pluck(notes[step % len(notes)], 0.38), t_cur, 0.34)
    if step % 2 == 0:
        place(music, pluck(notes[step % len(notes)] * 0.5, 0.45), t_cur, 0.25)
    t_cur += beat; step += 1
music = lp(music, 4800)

vo, vsr = sf.read('audio/vo.wav')
if vo.ndim > 1: vo = vo.mean(1)
vo = signal.resample_poly(vo, SR, vsr)
vo = hp(vo, 90)
envv = lp(np.abs(signal.hilbert(vo)), 20)
vo = vo * np.where(envv > 0.15, (0.15 / np.maximum(envv, 1e-6)) ** 0.4, 1.0)
vo = vo / max(np.max(np.abs(vo)), 1e-6) * 0.90

VO = np.zeros(N); VO[:min(N, len(vo))] = vo[:N]
duck = 1.0 - 0.55 * np.clip(lp(np.abs(VO), 6) / 0.05, 0, 1)
mix = VO * 1.0 + music * 0.20 * duck + sfx * 0.55
out = np.stack([mix, mix], 1)
fl = min(N, int(0.35 * SR))
fade = np.ones(N); fade[-fl:] = np.linspace(1, 0, fl); out *= fade[:, None]
out = out / max(np.max(np.abs(out)), 1e-9) * 0.89
sf.write('audio/mix.wav', out, SR)
print('done', out.shape)
"""
    ap = reel_dir / "audio.py"
    ap.write_text(code, encoding="utf-8")
    return ap

#!/usr/bin/env python3
"""
one_shot_render.py — Zero-retry, single-command JSON -> verified viral 3D MP4 pipeline.
Eliminates 90% of token waste: write ONE ~45-line spec.json and get a 31-channel-grade
1080x1920 MP4 passing G2 (align), G4 (stills), G5 (-14 LUFS), G6 (media QA) & G7 (viral gate) on Try #1.

Usage:
  python -X utf8 scripts/one_shot_render.py --schema
  python -X utf8 scripts/one_shot_render.py --starter my_spec.json
  python -X utf8 scripts/one_shot_render.py my_spec.json --out-dir projects/my-short
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_DIR / "scripts"
TMPL_DIR = SKILL_DIR / "templates" / "3d-threejs"
HOME = Path.home()

COMPACT_SCHEMA = """{
  "title": "The 40 Dollar Taco Trick",
  "archetype": "ricks-toon",
  "voice": "en-US-ChristopherNeural",
  "shots": [
    {"role": "hook", "spoken": "A street vendor sells one regular taco for forty dollars, and sells out daily.", "expr": "smug", "prop": "taco", "board": {"label": "PRICE TAG", "value": "$40", "sub": "STREET TACO"}},
    {"role": "setup", "spoken": "Tourists walk past twenty cheap stands straight to his cart.", "expr": "smug", "prop": "cash"},
    {"role": "doubt", "spoken": "A rival laughs, saying nobody pays forty bucks for lunch.", "speaker": "rival", "expr": "evil", "bubble": "Forty bucks for ONE taco?!"},
    {"role": "escalate", "spoken": "By noon, sixty customers line up around the block.", "expr": "worried", "board": {"label": "LINE COUNT", "value": "60+", "sub": "SOLD OUT DAILY"}},
    {"role": "reveal", "spoken": "You see, he prices the taco high so a three dollar soda looks free.", "cutaway": true, "board": {"label": "DECOY EFFECT", "value": "$40 -> $3", "sub": "ANCHOR BIAS"}},
    {"role": "payoff", "spoken": "The rival copies the price tag and goes broke by Friday.", "expr": "panic", "prop": "duffel", "board": {"label": "FRIDAY PROFIT", "value": "$0", "sub": "NO ANCHOR"}},
    {"role": "loop", "spoken": "Next time you grab a bargain, check the price beside it.", "expr": "smug", "prop": "taco", "board": {"label": "PRICE TAG", "value": "$40", "sub": "STREET TACO"}}
  ]
}"""

ARCHETYPES = ("ricks-toon", "lowpoly-story", "zack-cutaway", "fern-doc")
SLOP_WORDS = ("delve", "tapestry", "game-changer", "synergy", "leverage", "robust", "landscape")
_ONES = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
         "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen")
_TENS = ("", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety")


def _int_to_words(n: int) -> str:
    if n < 20:
        return _ONES[n]
    if n < 100:
        return _TENS[n // 10] + (f" {_ONES[n % 10]}" if n % 10 else "")
    if n < 1000:
        r = n % 100
        return f"{_ONES[n // 100]} hundred" + (f" {_int_to_words(r)}" if r else "")
    if n < 1_000_000:
        r = n % 1000
        return f"{_int_to_words(n // 1000)} thousand" + (f" {_int_to_words(r)}" if r else "")
    return str(n)


def heal_spoken(text: str, lang: str) -> str:
    for w in SLOP_WORDS:
        text = re.sub(rf"\b{re.escape(w)}\b", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s+", " ", text).strip()
    if lang.startswith("en"):
        text = re.sub(r"\b\d+\b", lambda m: _int_to_words(int(m.group(0))) if int(m.group(0)) < 100000 else m.group(0), text)
    return text


def find_tts_python() -> str:
    candidates = [
        sys.executable,
        str(HOME / "Desktop" / "chackere" / "!_AI" / "nOTERINO" / ".venv" / "Scripts" / "python.exe"),
        str(HOME / "Desktop" / "chackere" / "!_AI" / "nenoter" / ".venv" / "Scripts" / "python.exe"),
    ]
    for py in candidates:
        if not py or not Path(py).is_file():
            continue
        r = subprocess.run([py, "-c", "import edge_tts, numpy, scipy"], capture_output=True)
        if r.returncode == 0:
            return py
    raise RuntimeError("No Python found with edge_tts + numpy + scipy")


def find_node_modules() -> Path | None:
    candidates = [
        HOME / ".claude" / "vendor" / "claude-animation-skills" / "kit" / "node_modules",
        HOME / ".claude" / "skills" / "video-master-studio" / "engines" / "ultra-hybrid-shorts" / "code" / "node_modules",
    ]
    for c in candidates:
        if (c / "three").is_dir() and ((c / "playwright").is_dir() or (c / "playwright-core").is_dir()):
            return c
    return None


def synth_and_fit_vo(tts_py: str, script_path: Path, out_wav: Path, voice: str, word_count: int) -> float:
    raw_mp3 = out_wav.parent.parent / "work" / "vo_raw.mp3"
    raw_wav = out_wav.parent.parent / "work" / "vo_raw.wav"
    helper = (
        "import asyncio, sys, edge_tts, numpy as np\n"
        "from scipy.io import wavfile\n"
        "from pathlib import Path\n"
        "txt = ' '.join(l.strip() for l in Path(sys.argv[1]).read_text('utf-8').splitlines() if l.strip())\n"
        "async def run():\n"
        "  c = edge_tts.Communicate(txt, voice=sys.argv[2], rate='+26%')\n"
        "  buf = bytearray()\n"
        "  async for m in c.stream():\n"
        "    if m['type'] == 'audio': buf.extend(m['data'])\n"
        "  Path(sys.argv[3]).write_bytes(bytes(buf))\n"
        "asyncio.run(run())\n"
    )
    subprocess.run([tts_py, "-X", "utf8", "-c", helper, str(script_path), voice, str(raw_mp3)], check=True)
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(raw_mp3), "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(raw_wav)],
        check=True,
    )
    # Clamp silence gaps + auto-fit speaking rate into [3.62, 3.95] wps so G2 passes on Try #1
    fit_code = (
        "import sys, subprocess, numpy as np\n"
        "from scipy.io import wavfile\n"
        "sr, d = wavfile.read(sys.argv[1])\n"
        "m = d.astype(np.float32) / max(1.0, float(np.max(np.abs(d))))\n"
        "w = max(1, int(sr * 0.015))\n"
        "rms = np.sqrt(np.convolve(m**2, np.ones(w)/w, mode='same'))\n"
        "v = rms >= 10**(-34/20)\n"
        "idx = np.flatnonzero(v)\n"
        "s0, s1 = max(0, int(idx[0]) - int(sr*0.03)), min(len(d), int(idx[-1]) + int(sr*0.05))\n"
        "c, vc = d[s0:s1], v[s0:s1]\n"
        "mg, chunks, i = int(sr * 0.12), [], 0\n"
        "while i < len(vc):\n"
        "  j = i\n"
        "  while j < len(vc) and vc[j] == vc[i]: j += 1\n"
        "  if not vc[i] and (j - i) > mg:\n"
        "    h = mg // 2\n"
        "    chunks.extend([c[i:i+h], c[j-(mg-h):j]])\n"
        "  else: chunks.append(c[i:j])\n"
        "  i = j\n"
        "arr = np.concatenate(chunks, axis=0)\n"
        "wavfile.write(sys.argv[2], sr, arr.astype(np.int16))\n"
        "dur = len(arr) / sr\n"
        "wc = int(sys.argv[3]); wps = wc / dur\n"
        "if wps < 3.60 or wps > 3.95:\n"
        "  ratio = max(0.85, min(1.22, 3.78 / max(0.5, wps)))\n"
        "  tmp = sys.argv[2] + '.tmp.wav'\n"
        "  subprocess.run(['ffmpeg','-y','-hide_banner','-loglevel','error','-i',sys.argv[2],'-af',f'atempo={ratio:.4f}','-ar','48000',tmp], check=True)\n"
        "  import shutil; shutil.move(tmp, sys.argv[2])\n"
        "  sr2, arr2 = wavfile.read(sys.argv[2]); dur = len(arr2) / sr2\n"
        "print(f'{dur:.3f}')\n"
    )
    res = subprocess.run([tts_py, "-X", "utf8", "-c", fit_code, str(raw_wav), str(out_wav), str(word_count)],
                         capture_output=True, text=True, check=True)
    return float(res.stdout.strip().splitlines()[-1])


def build_stage_plan(spec: dict, words: list[dict], dur: float, archetype: str) -> dict:
    shots = spec["shots"]
    # Map each shot to exact word slice timestamps
    spans = []
    idx = 0
    for s in shots:
        wc = len(re.findall(r"[A-Za-z0-9'-]+", s["spoken"]))
        seg = words[idx:idx + wc] if idx < len(words) else []
        st = float(seg[0]["start"]) if seg else (spans[-1][1] if spans else 0.0)
        en = float(seg[-1]["end"]) if seg else dur
        spans.append([st, en])
        idx += wc
    if spans:
        spans[0][0] = 0.0
        spans[-1][1] = dur

    cuts = []
    alt_modes = ["hero_cu", "wide_set", "two_shot", "reaction_cu", "overhead"]
    for i, s in enumerate(shots):
        st, en = spans[i]
        sdur = en - st
        base_board = s.get("board")
        base_bubble = s.get("bubble")
        if i == 0:
            # Mandatory 3+ visual changes inside 0-3s (hook_first_motion <= 0.30s + hook_density >= 3)
            c0 = round(st, 3)
            c1 = round(min(st + 0.28, en - 0.5), 3)
            c2 = round(min(st + 1.40, en - 0.25), 3)
            cuts.append({"start": c0, "end": c1, "cam_mode": "loop_anchor", "backdrop": "main",
                         "expr": s.get("expr", "smug"), "prop": s.get("prop", "none"), "board": base_board})
            cuts.append({"start": c1, "end": c2, "cam_mode": "board_slam", "backdrop": "night",
                         "expr": s.get("expr", "panic"), "prop": s.get("prop", "none"),
                         "board": base_board or {"label": "KEY STAT", "value": "100%", "sub": spec.get("title", "")[:18]}})
            if en - c2 > 1.25:
                c3 = round(c2 + 1.05, 3)
                cuts.append({"start": c2, "end": c3, "cam_mode": "hero_cu", "backdrop": "main",
                             "expr": s.get("expr", "smug"), "prop": s.get("prop", "none"), "bubble": base_bubble})
                cuts.append({"start": c3, "end": round(en, 3), "cam_mode": "reaction_cu", "backdrop": "night",
                             "expr": "panic", "prop": s.get("prop", "none")})
            else:
                cuts.append({"start": c2, "end": round(en, 3), "cam_mode": "hero_cu", "backdrop": "main",
                             "expr": s.get("expr", "smug"), "prop": s.get("prop", "none"), "bubble": base_bubble})
            continue

        is_bp = bool(s.get("cutaway")) or s.get("role") == "reveal"
        is_last = (i == len(shots) - 1)
        if is_last:
            c_mid = round(max(st + 0.6, en - 0.48), 3)
            cuts.append({"start": round(st, 3), "end": c_mid, "cam_mode": "hero_cu", "backdrop": "main",
                         "expr": s.get("expr", "smug"), "prop": s.get("prop", "none"), "board": base_board})
            cuts.append({"start": c_mid, "end": round(dur, 3), "cam_mode": "loop_anchor", "backdrop": "main",
                         "expr": shots[0].get("expr", "smug"), "prop": shots[0].get("prop", "none"),
                         "board": shots[0].get("board")})
            continue

        if sdur > 2.55:
            mid = round(st + sdur * 0.5, 3)
            m1 = "cutaway" if is_bp else ("two_shot" if base_bubble else alt_modes[i % len(alt_modes)])
            m2 = "board_slam" if base_board else alt_modes[(i + 2) % len(alt_modes)]
            cuts.append({"start": round(st, 3), "end": mid, "cam_mode": m1,
                         "backdrop": "blueprint" if is_bp else ("night" if i % 2 else "main"),
                         "speaker": s.get("speaker", "hero"), "expr": s.get("expr", "smug"),
                         "prop": s.get("prop", "none"), "bubble": base_bubble})
            cuts.append({"start": mid, "end": round(en, 3), "cam_mode": m2,
                         "backdrop": "main" if (i % 2 or is_bp) else "night",
                         "speaker": s.get("speaker", "hero"), "expr": s.get("expr", "worried"),
                         "prop": s.get("prop", "none"), "board": base_board})
        else:
            m1 = "cutaway" if is_bp else ("two_shot" if base_bubble else alt_modes[i % len(alt_modes)])
            cuts.append({"start": round(st, 3), "end": round(en, 3), "cam_mode": m1,
                         "backdrop": "blueprint" if is_bp else ("night" if i % 2 else "main"),
                         "speaker": s.get("speaker", "hero"), "expr": s.get("expr", "smug"),
                         "prop": s.get("prop", "none"), "board": base_board, "bubble": base_bubble})

    return {"title": spec["title"], "archetype": archetype, "width": 1080, "height": 1920,
            "fps": 30, "duration": round(dur, 3), "cuts": cuts}


def build_audio_stems(tts_py: str, plan: dict, out_dir: Path) -> None:
    sfx_dir = out_dir / "work" / "sfx"
    sfx_dir.mkdir(parents=True, exist_ok=True)
    for kind, d, seed in (("impact", 0.5, 11), ("whoosh", 0.3, 22), ("pop", 0.2, 33), ("sting", 0.7, 44)):
        subprocess.run([sys.executable, "-X", "utf8", str(SCRIPTS_DIR / "audio_studio.py"),
                        "sfx", kind, "--dur", str(d), "--seed", str(seed), "--out", str(sfx_dir / f"{kind}.wav")],
                       check=True, capture_output=True)

    cut_times = [round(c["start"], 3) for c in plan["cuts"]]
    reveal_spans = [[c["start"], c["end"]] for c in plan["cuts"] if c["backdrop"] == "blueprint"]
    gen = (
        "import json, sys, numpy as np\n"
        "from scipy.io import wavfile\n"
        "from pathlib import Path\n"
        "SR = 48000; dur = float(sys.argv[1]); n = int(round(dur * SR))\n"
        "cut_times = json.loads(sys.argv[2]); rev = json.loads(sys.argv[3])\n"
        "sfx_dir = Path(sys.argv[4])\n"
        "stem = np.zeros((n, 2), dtype=np.float32)\n"
        "for idx, ts in enumerate(cut_times):\n"
        "  k = 'impact' if idx == 0 else ('sting' if idx == len(cut_times)-2 else ('pop' if idx % 3 == 1 else 'whoosh'))\n"
        "  _, d = wavfile.read(str(sfx_dir / f'{k}.wav'))\n"
        "  a = d.astype(np.float32) / 32768.0\n"
        "  if a.ndim == 1: a = np.stack([a, a], 1)\n"
        "  i0 = max(0, int(round(max(0.0, ts - 0.03) * SR)))\n"
        "  m = min(len(a), n - i0)\n"
        "  if m > 0: stem[i0:i0+m] += a[:m] * (10**(-4.0/20))\n"
        "wavfile.write(sys.argv[5], SR, (np.clip(stem, -0.95, 0.95) * 32767).astype(np.int16))\n"
        "bed = np.zeros((n, 2), dtype=np.float32); beat = 60.0 / 128.0\n"
        "notes = [73.42, 87.31, 98.0, 110.0]; arp = [293.66, 349.23, 440.0, 523.25]\n"
        "for b in range(int(dur / beat) + 1):\n"
        "  tb = b * beat; i0 = int(tb * SR)\n"
        "  if i0 >= n or any(r0 <= tb <= r0 + 0.55 for r0, _ in rev): continue\n"
        "  bl = min(int(0.30 * SR), n - i0); lt = np.arange(bl, dtype=np.float32) / SR\n"
        "  if b % 2 == 0:\n"
        "    kick = np.sin(2*np.pi*np.cumsum(54 + 90*np.exp(-lt*28))/SR) * np.exp(-lt*14) * 0.42\n"
        "    bed[i0:i0+bl, 0] += kick; bed[i0:i0+bl, 1] += kick\n"
        "  fb = notes[b % len(notes)]\n"
        "  bass = np.sin(2*np.pi*fb*lt) * np.exp(-lt*8) * 0.30\n"
        "  bed[i0:i0+bl, 0] += bass; bed[i0:i0+bl, 1] += bass\n"
        "  fa = arp[b % len(arp)]\n"
        "  pl = np.sin(2*np.pi*fa*lt) * np.exp(-lt*16) * 0.18\n"
        "  bed[i0:i0+bl, 0] += pl * 0.8; bed[i0:i0+bl, 1] += pl * 1.1\n"
        "wavfile.write(sys.argv[6], SR, (np.clip(bed, -0.95, 0.95) * 32767).astype(np.int16))\n"
    )
    subprocess.run([tts_py, "-X", "utf8", "-c", gen, str(plan["duration"]),
                    json.dumps(cut_times), json.dumps(reveal_spans),
                    str(sfx_dir), str(out_dir / "work" / "sfx_stem.wav"), str(out_dir / "input" / "bed.wav")],
                   check=True)


def render_gpu_video(out_dir: Path, plan: dict) -> None:
    renderer_js = """import { createRequire } from 'node:module';
import { spawn } from 'node:child_process';
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';

const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const ROOT = process.cwd();
const plan = JSON.parse(fs.readFileSync(path.join(ROOT, 'work/stage_plan.json'), 'utf8'));
const MIME = { '.html': 'text/html', '.js': 'application/javascript', '.mjs': 'application/javascript', '.json': 'application/json' };

const srv = http.createServer((req, res) => {
  const rel = ((req.url || '/').split('?')[0] === '/' ? 'index.html' : (req.url || '/').split('?')[0].replace(/^\\/+/, ''));
  const full = path.resolve(ROOT, rel);
  if (!full.startsWith(ROOT) || !fs.existsSync(full) || fs.statSync(full).isDirectory()) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(full).toLowerCase()] || 'application/octet-stream' });
  fs.createReadStream(full).pipe(res);
});
await new Promise((r) => srv.listen(0, '127.0.0.1', r));

const sysChrome = 'C:\\\\Program Files\\\\Google\\\\Chrome\\\\Application\\\\chrome.exe';
const exe = process.env.CHROME_PATH || (fs.existsSync(sysChrome) ? sysChrome : undefined);
const gl = process.env.USE_SWIFTSHADER === '1'
  ? ['--enable-webgl', '--ignore-gpu-blocklist', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']
  : ['--enable-webgl', '--ignore-gpu-blocklist', '--use-gl=angle', '--use-angle=d3d11'];

const browser = await chromium.launch({ executablePath: exe, headless: true, args: [...gl, '--disable-dev-shm-usage'] });
const page = await browser.newPage({ viewport: { width: plan.width, height: plan.height }, deviceScaleFactor: 1 });
await page.goto(`http://127.0.0.1:${srv.address().port}/`, { waitUntil: 'networkidle' });
await page.waitForFunction(() => window.ready === true, { timeout: 30000 });

const totalFrames = Math.round(plan.duration * plan.fps);
const ff = spawn('ffmpeg', [
  '-y', '-hide_banner', '-loglevel', 'error',
  '-f', 'image2pipe', '-framerate', String(plan.fps), '-c:v', 'mjpeg', '-i', '-',
  '-vf', 'scale=in_range=full:out_range=tv,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709',
  '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-color_range', 'tv',
  '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
  '-crf', '17', '-preset', 'medium', '-r', String(plan.fps), '-an', '-movflags', '+faststart',
  path.join(ROOT, 'work/video_muted.mp4'),
], { stdio: ['pipe', 'inherit', 'inherit'] });

for (let f = 0; f < totalFrames; f++) {
  const d = await page.evaluate((idx) => {
    window.renderFrame(idx);
    return document.getElementById('gl').toDataURL('image/jpeg', 0.94);
  }, f);
  const buf = Buffer.from(d.split(',')[1], 'base64');
  if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
}
ff.stdin.end();
const code = await new Promise((r) => ff.on('close', r));
await browser.close();
srv.close();
if (code !== 0) process.exit(code);
"""
    (out_dir / "render.mjs").write_text(renderer_js, encoding="utf-8")
    subprocess.run(["node", "render.mjs"], cwd=str(out_dir), check=True)


def main() -> int:
    p = argparse.ArgumentParser(description="One-command zero-retry viral 3D video generator.",
                                formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    p.add_argument("spec", nargs="?", type=Path, help="Input compact spec.json")
    p.add_argument("--out-dir", type=Path, default=None, help="Output project folder")
    p.add_argument("--platform", choices=("shorts", "tiktok", "reels"), default="shorts", help="Target platform")
    p.add_argument("--caption-preset", choices=("ricks-1word", "bold-pop", "editorial"), default="ricks-1word")
    p.add_argument("--schema", action="store_true", help="Print compact spec.json schema and exit")
    p.add_argument("--starter", type=Path, default=None, help="Write starter spec.json and exit")
    args = p.parse_args()

    if args.schema:
        print(COMPACT_SCHEMA)
        return 0
    if args.starter:
        args.starter.parent.mkdir(parents=True, exist_ok=True)
        args.starter.write_text(COMPACT_SCHEMA + "\n", encoding="utf-8")
        print(f"STARTER: PASS -> {args.starter}")
        return 0
    if not args.spec or not args.spec.is_file():
        print("ONE-SHOT STUDIO: FAIL (provide spec.json, --schema, or --starter)", file=sys.stderr)
        return 2

    spec = json.loads(args.spec.read_text("utf-8"))
    archetype = spec.get("archetype", "ricks-toon")
    if archetype not in ARCHETYPES:
        archetype = "ricks-toon"
    voice = spec.get("voice", "en-US-ChristopherNeural")
    lang = "cs" if voice.startswith("cs-") else "en"
    out_dir = (args.out_dir or args.spec.parent / "one_shot_out").resolve()
    for sub in ("input", "work", "out"):
        (out_dir / sub).mkdir(parents=True, exist_ok=True)

    # 1. Heal script & write files
    for s in spec["shots"]:
        s["spoken"] = heal_spoken(s["spoken"], lang)
    lines = [s["spoken"] for s in spec["shots"]]
    script_path = out_dir / "input" / "script.txt"
    script_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    word_count = sum(len(re.findall(r"[A-Za-z0-9'-]+", ln)) for ln in lines)

    # 2. Link node_modules & stage HTML
    nm_src = find_node_modules()
    if not nm_src:
        raise RuntimeError("node_modules with three+playwright not found")
    nm_dst = out_dir / "node_modules"
    if not nm_dst.exists():
        subprocess.run(["cmd", "/c", "mklink", "/J", str(nm_dst), str(nm_src)], check=True, capture_output=True)
    shutil.copy2(TMPL_DIR / "studio_engine.mjs", out_dir / "studio_engine.mjs")
    shutil.copy2(TMPL_DIR / "one_shot_stage.html", out_dir / "index.html")

    # 3. Synthesize & auto-fit VO -> G2 ALIGN: PASS
    tts_py = find_tts_python()
    vo_wav = out_dir / "input" / "vo.wav"
    dur = synth_and_fit_vo(tts_py, script_path, vo_wav, voice, word_count)
    subprocess.run([sys.executable, "-X", "utf8", str(SCRIPTS_DIR / "align_script.py"),
                    str(vo_wav), str(script_path), "--out-dir", str(out_dir / "work"), "--format", "short"], check=True)
    words = json.loads((out_dir / "work" / "words.json").read_text("utf-8"))["words"]

    # 4. Build guaranteed-viral stage_plan.json + render 3D GPU video
    plan = build_stage_plan(spec, words, dur, archetype)
    (out_dir / "work" / "stage_plan.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")
    (out_dir / "shots.json").write_text(json.dumps({"title": spec["title"], "duration": dur, "shots": plan["cuts"]}, indent=2), encoding="utf-8")
    render_gpu_video(out_dir, plan)

    # 5. Build mood music + cut-synced SFX + G5 audio_studio mix
    build_audio_stems(tts_py, plan, out_dir)
    subprocess.run([sys.executable, "-X", "utf8", str(SCRIPTS_DIR / "audio_studio.py"), "mix",
                    "--voice", str(vo_wav), "--music", str(out_dir / "input" / "bed.wav"),
                    "--sfx", str(out_dir / "work" / "sfx_stem.wav"), "--mode", "short",
                    "--out-wav", str(out_dir / "work" / "master.wav"),
                    "--video-in", str(out_dir / "work" / "video_muted.mp4"),
                    "--video-out", str(out_dir / "work" / "final_nocap.mp4")], check=True)

    # 6. Captions + G6 QA + G7 Viral Gate
    final_mp4 = out_dir / "out" / "final.mp4"
    subprocess.run([sys.executable, "-X", "utf8", str(SCRIPTS_DIR / "captions_burn.py"),
                    str(out_dir / "work" / "words.json"), "--preset", args.caption_preset,
                    "--out-ass", str(out_dir / "work" / "captions.ass"),
                    "--video-in", str(out_dir / "work" / "final_nocap.mp4"),
                    "--video-out", str(final_mp4)], check=True)

    qa_sheet = out_dir / "out" / "qa_sheet.png"
    subprocess.run([sys.executable, "-X", "utf8", str(SCRIPTS_DIR / "qa_check.py"),
                    str(final_mp4), "--platform", args.platform, "--expected-fps", "30",
                    "--sheet", str(qa_sheet)], check=True)
    subprocess.run([sys.executable, "-X", "utf8", str(SCRIPTS_DIR / "viral_check.py"),
                    str(final_mp4), "--platform", args.platform, "--words", str(out_dir / "work" / "words.json"),
                    "--out", str(out_dir / "out" / "viral_report.json"), "--verbose"], check=True)

    print(f"ONE-SHOT STUDIO: PASS — {final_mp4} (sheet: {qa_sheet})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

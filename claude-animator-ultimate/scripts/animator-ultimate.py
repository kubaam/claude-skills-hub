"""claude-animator-ultimate: unified CLI & production studio over 226 kits and 15,512 docs.

Commands:
    animator-ultimate.py engines                                 list 3 profiles + 18 code engines
    animator-ultimate.py catalog                                 show kit/skill/style/prompt/recipe/rule counts
    animator-ultimate.py search <query> [--type T] [--limit 20]  search 226 kits & 15,512 docs + 549 catalog repos
    animator-ultimate.py read <target> [--max-lines 120]         read any matched skill, style, prompt, recipe, or rule
    animator-ultimate.py new <slug> [--profile P] [--engine E]   scaffold reel from profile (STICKMAN|TOON3D|MOTION)
    animator-ultimate.py lint-script <reel> <channel_key>        validate word limits, RULE-001 cadence & doctrine
    animator-ultimate.py voice <reel> <channel_key>              bot TTS -> audio/vo.wav + word timings
    animator-ultimate.py lint-code <reel>                        check determinism, shot pacing & word sync
    animator-ultimate.py stills <reel> [times|--auto]            render key stills + contact_sheet.jpg
    animator-ultimate.py mix <reel> [--music-db -14]             run audio.py or gated-RMS stem mix
    animator-ultimate.py render <reel> [--format short|long]     fast parallel render + -14 LUFS mux + qa
    animator-ultimate.py qa <reel> [<channel_key>]               ffprobe + black/freeze + ebur128 + qa_sheet.jpg
    animator-ultimate.py flicker-check <video_or_reel>           1-frame stride flicker check (inkbeat-shorts)
    animator-ultimate.py teardown <video_or_reel> [--workdir D]  shot/cut/palette/loudness teardown -> measures.json
    animator-ultimate.py audit <reel>                            full code + flicker + audio + viral/motion audit
    animator-ultimate.py sfx-drone <sec> [--out wav]             procedural dark drone pad (decide_sfx)
    animator-ultimate.py sfx-generate <kind> [--out wav]         procedural whoosh/thud/pop/chime/clang/riser
    animator-ultimate.py sfx-solve <music> <events.json>         per-band SFX gain solver (motion-video-kit)
    animator-ultimate.py ship <reel> <channel_key> --title ...   run audit/qa then ingest via production.ingest_external
    animator-ultimate.py run --topic T [--profile P] [--channel] orchestrate full pipeline from topic to QA/ship
    animator-ultimate.py bot <action_id> '<json>'                invoke any noter2 ActionRegistry verb

Standard library only (delegates numpy/scipy audio/flicker scripts to KIT .venv when present).
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import statistics
import struct
import subprocess
import sys
import tempfile
import unicodedata
import wave

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

HOME = Path.home()
BOT = Path(os.environ.get("NOTER2_HOME", HOME / "Desktop" / "chackere" / "!_AI" / "nenoter"))
LIB = Path(os.environ.get("ANIMATOR_LIB", HOME / ".claude" / "animator-lib"))
VENDOR = Path(os.environ.get("ANIMATOR_VENDOR", HOME / ".claude" / "vendor"))
WORK = Path(os.environ.get("ANIMATOR_WORK", HOME / ".claude" / "animator-work"))
KIT = Path(
    os.environ.get(
        "ANIMATOR_KIT",
        HOME / ".claude" / "skills" / "video-studio" / "modules" / "claude-animation-skills" / "kit",
    )
)
SKILL_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))
import ricks3d_autopilot as r3d

INDEX_JSON = SKILL_ROOT / "references" / "index.json"
PARALLEL_RENDER_JS = SCRIPTS_DIR / "parallel_render.mjs"
RICKS3D_RENDER_JS = SCRIPTS_DIR / "ricks3d_render.mjs"
FLICKER_PY = SCRIPTS_DIR / "qa" / "flicker.py"
SOLVE_SFX_PY = SCRIPTS_DIR / "audio" / "solve_sfx_gains.py"
FPS = 30
SKIP_COPY_NAMES = {".git", "node_modules", ".venv", "venv", "__pycache__", ".next"}


@dataclass(frozen=True)
class EngineSpec:
    id: str
    rel_kit: str
    template_subpath: str
    tech: str
    formats: tuple[str, ...]
    aspect: str
    best_for: str

    @property
    def kit_dir(self) -> Path:
        return LIB / self.rel_kit

    @property
    def template_dir(self) -> Path:
        if self.template_subpath in {"", "."}:
            return self.kit_dir
        return self.kit_dir / self.template_subpath


PROFILES: dict[str, tuple[str, str]] = {
    "STICKMAN": ("stick2d", "Stickman & 2D explainers (stick2d + stickman-director B1-B8 + 814 assets)"),
    "TOON3D": ("cartoon3d", "Toon 3D & cutaway shorts (cartoon3d bean-head + ink + DOF, riks3d, zach3d)"),
    "RICKS3D": ("riks3d", "RicksClips 3D studio (Xbot rigs, 28 PBR props, lip-sync, word captions, procedural SFX)"),
    "MOTION": ("onetake", "Motion graphics & promos (hyperframes, onetake continuous camera, claude-video-2, gta-hud)"),
}

ENGINES: dict[str, EngineSpec] = {
    "stick2d": EngineSpec(
        "stick2d",
        "claude-animation-skills/claude-animation-skills-main/skills/stick-figure/engine",
        "template",
        "HTML Canvas + Playwright",
        ("short",),
        "9:16",
        "Default house-style explainer Shorts (30-45 s), bright cartoon world, whip cuts",
    ),
    "stickman-director": EngineSpec(
        "stickman-director",
        "stickman-video-director",
        ".",
        "HTML/SVG/Remotion Code Engine B1-B8",
        ("short", "long"),
        "9:16 / 16:9",
        "16 battle-tested stickman styles (B1-B8 code + 814 runtime assets)",
    ),
    "whatif": EngineSpec(
        "whatif",
        "what-if-animation/what-if-animation-main",
        "studio",
        "Remotion + SVG 7-Beat",
        ("short",),
        "9:16 / 16:9",
        "Dusk-lit 15-25 s 'What If' episodes with 7-beat narrative formula",
    ),
    "stick3d": EngineSpec(
        "stick3d",
        "Stick3D-Pack-v4/Stick3D-Pack",
        "engine",
        "Remotion + Three.js",
        ("short",),
        "9:16",
        "2D stick figures in a toon 3D Remotion world with ACTION-LIBRARY & ledger",
    ),
    "aitrends2d": EngineSpec(
        "aitrends2d",
        "aitrends-2d-studio/skills/make-2d-video/kit",
        ".",
        "Canvas 2D + Three.js",
        ("short", "long"),
        "9:16 / 16:9",
        "Cinematic rim-lit stick figures in moody 2.5D sets with 5 colour styles",
    ),
    "cartoon3d": EngineSpec(
        "cartoon3d",
        "cartoon-short-kit/cartoon-short-kit",
        "engine",
        "Three.js + Bean-Head Canvas Cards + Ink Pass",
        ("short",),
        "9:16",
        "Flat 2D bean-head cards in painted 3D world with DOF & -6 dB gated RMS mix",
    ),
    "riks3d": EngineSpec(
        "riks3d",
        "claude-3d-animated-shorts/claude-3d-animated-shorts-main",
        "engine",
        "Three.js + 140 GLB Props",
        ("short",),
        "9:16",
        "RicksClips-style 3D deadpan characters with office/home/street sets",
    ),
    "zach3d": EngineSpec(
        "zach3d",
        "claude-animation-skills/claude-animation-skills-main/skills/zach-d-films/engine",
        ".",
        "Three.js + Playwright",
        ("short",),
        "9:16",
        "Zack D. Films-style procedural 3D cutaway & 'what if' explainer Shorts",
    ),
    "inkbeat3d": EngineSpec(
        "inkbeat3d",
        "inkbeat-shorts/inkbeat-shorts",
        "templates",
        "Remotion + React Three Fiber",
        ("short", "long"),
        "9:16 / 16:9",
        "Toon-shaded 3D Shorts and calm 16:9 films with flicker/determinism QA",
    ),
    "whatif3d": EngineSpec(
        "whatif3d",
        "WhatIf/WhatIf",
        "engine",
        "Three.js + Remotion",
        ("short", "long"),
        "16:9",
        "1-15 min Toon-3D 'What If' stories with black ball-head characters",
    ),
    "long2d": EngineSpec(
        "long2d",
        "reachmora-2d-longform/reachmora-2d-longform",
        "engine",
        "Python 2D Ink-on-Paper Renderer",
        ("long",),
        "16:9",
        "3-15 min flat ink-on-paper cartoon long-form videos (nightferry / learning_cz)",
    ),
    "robbi2d": EngineSpec(
        "robbi2d",
        "RobbiSkill/RobbiSkill",
        "engine",
        "HTML Canvas Paper Metaphors",
        ("long",),
        "16:9",
        "8-15 min hand-drawn paper explainer with animated visual metaphors",
    ),
    "p5brush": EngineSpec(
        "p5brush",
        "claude-animation-base",
        ".",
        "p5.js + p5.brush",
        ("short", "long"),
        "9:16 / 16:9",
        "Hand-painted watercolour/gouache cartoons with 31 acted emotion states",
    ),
    "gta-hud": EngineSpec(
        "gta-hud",
        "gta-components",
        ".",
        "HyperFrames + GSAP + Three.js",
        ("short", "long"),
        "9:16 / 16:9",
        "126 GTA 6 video components: HUDs, maps, weapon/radio wheels, counters, comparison splits",
    ),
    "explainer-board": EngineSpec(
        "explainer-board",
        "youtube-ai-motion-graphics",
        ".",
        "HTML Canvas + Chrome + FFmpeg",
        ("short", "long"),
        "16:9 / 9:16",
        "74 animated HTML explainer boards: charts, Venn diagrams, timelines, heatmaps",
    ),
    "onetake": EngineSpec(
        "onetake",
        "onetake",
        ".",
        "HTML/GSAP Continuous Camera",
        ("short", "long"),
        "16:9 / 9:16",
        "Continuous-camera motion films with zero slide cuts + continuity oracle",
    ),
    "anything2explainer": EngineSpec(
        "anything2explainer",
        "anything2explainer",
        ".",
        "Remotion Dark MG + Chapters",
        ("long", "short"),
        "16:9 / 9:16",
        "Black-canvas motion graphics explainer with progress bar, subtitles & chapter cards",
    ),
    "claude-video-2": EngineSpec(
        "claude-video-2",
        "claude-video-2",
        ".",
        "HyperFrames + GSAP (21 Looks)",
        ("short", "long"),
        "16:9 / 9:16",
        "21 curated studio looks (swiss-grid, editorial-paper, blueprint, risograph, etc.)",
    ),
}


@dataclass(frozen=True)
class ChannelPolicy:
    key: str
    language: str
    slots_long: int
    slots_short: int
    word_min: int
    word_max: int
    word_target_min: int
    word_target_max: int
    forbidden_terms: tuple[str, ...]
    brief: str


CHANNELS: dict[str, ChannelPolicy] = {
    "main": ChannelPolicy(
        "main", "en", 2, 8, 55, 110, 65, 105,
        ("leak", "spoiler", "story ending", "strip club", "adult club", "unverified"),
        "Zenyxium: GTA 6 mechanics, map and confirmed facts only",
    ),
    "redline": ChannelPolicy(
        "redline", "en", 0, 2, 55, 110, 65, 105,
        ("street racing", "illegal mod", "crash gore", "takeover", "delete kit"),
        "REDLINE: supercars, engineering, mechanics and speed science",
    ),
    "infamous": ChannelPolicy(
        "infamous", "en", 0, 3, 55, 110, 65, 105,
        ("nsfw", "hentai", "ecchi", "lewd", "sexual", "chapter leak", "raw scans"),
        "Asian Dossier: anime craft, tropes and animation history (SFW)",
    ),
    "social_cz": ChannelPolicy(
        "social_cz", "cs", 0, 3, 45, 90, 55, 85,
        ("manipulac", "gaslight", "pickup", "diagnoz", "zdravotni rad", "temna psycholog"),
        "Socialni Kod: Czech psychology of communication and influence",
    ),
    "nightferry": ChannelPolicy(
        "nightferry", "en", 1, 1, 55, 110, 65, 105,
        ("conspiracy", "hoax", "graphic remains", "partisan", "fake footage"),
        "The Night Ferry: deep sea, oceanography and maritime geography",
    ),
    "learning_cz": ChannelPolicy(
        "learning_cz", "cs", 10, 1, 45, 90, 55, 85,
        ("hotove odpovedi", "tahak", "podvadeni", "cheat", "clickbait", "ambis"),
        "Ambryho Projekt: Czech university (VS/Bc.) and Maturita exam prep",
    ),
}

AI_SLOP_PHRASES: tuple[str, ...] = (
    "in today's video",
    "welcome back to the channel",
    "without further ado",
    "let's delve",
    "delve into",
    "buckle up",
    "smash that like",
    "don't forget to subscribe",
    "in this video we will",
    "have you ever wondered",
    "v dnesnim videu",
    "vitejte zpet",
    "nezapomente dat odber",
)

DETERMINISM_BANS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("Math.random()", re.compile(r"\bMath\.random\s*\(")),
    ("Date.now()", re.compile(r"\bDate\.now\s*\(")),
    ("new Date()", re.compile(r"\bnew\s+Date\s*\(")),
    ("performance.now()", re.compile(r"\bperformance\.now\s*\(")),
    ("crypto.getRandomValues()", re.compile(r"\bcrypto\.getRandomValues\s*\(")),
)

THIRD_PARTY_SKIP_NAMES = {
    "three.min.js", "three.module.js", "three.js", "gsap.min.js",
    "p5.min.js", "p5.brush.js", "p5.brush.min.js", "words.js", "warp.js",
}


def kit_python() -> str:
    kp = KIT / ".venv" / "Scripts" / "python.exe"
    return str(kp) if kp.is_file() else sys.executable


def run(cmd: list[str], *, cwd: Path, timeout_s: float, env: dict[str, str] | None = None) -> str:
    done = subprocess.run(
        cmd, cwd=cwd, env=env, timeout=timeout_s, capture_output=True, text=True,
        encoding="utf-8", errors="replace", check=False,
    )
    if done.returncode != 0:
        tail = (done.stderr or done.stdout)[-1500:]
        raise SystemExit(f"FAILED ({done.returncode}): {' '.join(cmd[:5])} ...\n{tail}")
    return done.stdout


def run_capture(cmd: list[str], *, cwd: Path, timeout_s: float) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd, cwd=cwd, timeout=timeout_s, capture_output=True, text=True,
        encoding="utf-8", errors="replace", check=False,
    )


def bot(action_id: str, payload: dict[str, object], *, timeout_s: float = 1800.0) -> dict[str, object]:
    cmd = ["uv", "run", "noter2", "actions", "run", action_id, "--payload", json.dumps(payload)]
    if os.environ.get("NOTER2_DB"):
        cmd += ["--db", os.environ["NOTER2_DB"]]
    out = run(cmd, cwd=BOT, timeout_s=timeout_s)
    result: dict[str, object] = json.loads(out[out.index("{") :])
    return result


def reel_dir(arg: str) -> Path:
    path = Path(arg) if Path(arg).is_dir() else WORK / arg
    if not path.is_dir():
        raise SystemExit(f"reel folder not found: {path}")
    return path.resolve()


def resolve_media(target: str, fmt: str = "short") -> tuple[Path, Path]:
    """Return (work_dir, media_path) from either a reel slug/dir or direct .mp4 path."""
    p = Path(target)
    if p.is_file():
        return p.resolve().parent, p.resolve()
    reel = reel_dir(target)
    mp4 = reel / f"{reel.name}.mp4"
    if not mp4.is_file():
        cands = sorted(reel.glob("*.mp4"))
        if cands:
            mp4 = cands[0]
    if not mp4.is_file():
        raise SystemExit(f"media not found: {mp4}")
    return reel, mp4


def script_lines(reel: Path) -> list[str]:
    sp = reel / "script.json"
    if not sp.is_file():
        raise SystemExit(f"missing script.json in {reel}")
    lines = json.loads(sp.read_text("utf-8"))
    if not isinstance(lines, list) or not all(isinstance(x, str) and x.strip() for x in lines):
        raise SystemExit("script.json must be a JSON list of non-empty sentences")
    return lines


def fold_ascii(text: str) -> str:
    norm = unicodedata.normalize("NFKD", text).lower()
    return "".join(ch for ch in norm if not unicodedata.combining(ch))


def _find_chrome() -> str | None:
    if os.environ.get("CHROME"):
        return os.environ["CHROME"]
    candidates = [
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    ]
    ms_pw = Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright"
    if ms_pw.is_dir():
        for exe in sorted(ms_pw.glob("chromium*/chrome-win*/headless_shell.exe"), reverse=True):
            candidates.insert(0, exe)
        for exe in sorted(ms_pw.glob("chromium*/chrome-win*/chrome.exe"), reverse=True):
            candidates.insert(0, exe)
    for c in candidates:
        if c.is_file():
            return str(c)
    return None


def node_env() -> dict[str, str]:
    if not (KIT / "node_modules" / "playwright").is_dir():
        raise SystemExit(f"Playwright missing in {KIT}/node_modules: run `npm i playwright` there")
    env = {**os.environ, "NODE_PATH": str(KIT / "node_modules")}
    chrome = _find_chrome()
    if chrome:
        env["CHROME"] = chrome
    return env


def load_index() -> dict[str, object]:
    if not INDEX_JSON.is_file():
        raise SystemExit(f"index missing: {INDEX_JSON}. Run `python {SCRIPTS_DIR / 'harvest-ultimate.py'} --index-only`.")
    return json.loads(INDEX_JSON.read_text("utf-8"))


def resolve_engine(engine_arg: str | None, profile_arg: str | None) -> EngineSpec:
    if profile_arg:
        pk = profile_arg.upper()
        if pk not in PROFILES:
            raise SystemExit(f"unknown profile {profile_arg!r}; choose from: {', '.join(PROFILES)}")
        eid = PROFILES[pk][0] if not engine_arg else engine_arg
    else:
        eid = engine_arg or "stick2d"
    if eid not in ENGINES:
        raise SystemExit(f"unknown engine {eid!r}; run `animator-ultimate.py engines`")
    return ENGINES[eid]


def detect_engine(reel: Path, profile_arg: str | None = None) -> EngineSpec:
    if profile_arg:
        return resolve_engine(None, profile_arg)
    meta = reel / "engine.json"
    if meta.is_file():
        data = json.loads(meta.read_text("utf-8"))
        eid = str(data.get("engine", "stick2d"))
        if eid in ENGINES:
            return ENGINES[eid]
    return ENGINES["stick2d"]


def _copy_filtered(src: Path, dst: Path) -> None:
    def _ignore(_dir: str, names: list[str]) -> set[str]:
        return {n for n in names if n in SKIP_COPY_NAMES}
    shutil.copytree(src, dst, ignore=_ignore, dirs_exist_ok=True)


def parse_shots_js(shots_path: Path) -> list[dict[str, object]]:
    if not shots_path.is_file():
        return []
    text = shots_path.read_text("utf-8", errors="replace")
    pat = re.compile(
        r"SHOTS\.push\s*\(\s*\{\s*"
        r"(?=[^}]*\bstart\s*:\s*([0-9]+(?:\.[0-9]+)?))"
        r"(?=[^}]*\bend\s*:\s*([0-9]+(?:\.[0-9]+)?))"
        r"(?:(?=[^}]*\btr\s*:\s*['\"]([a-zA-Z0-9_-]+)['\"]))?",
        re.DOTALL,
    )
    out: list[dict[str, object]] = []
    for m in pat.finditer(text):
        start = float(m.group(1))
        end = float(m.group(2))
        tr = m.group(3) or "cut"
        line_no = text.count("\n", 0, m.start()) + 1
        out.append({"index": len(out), "start": start, "end": end, "tr": tr, "line": line_no})
    return out


# ---------------- Discovery & Catalog ----------------


def cmd_engines(_args: argparse.Namespace) -> None:
    print("UNIFIED PROFILES (--profile):")
    for pname, (eid, desc) in PROFILES.items():
        print(f"  {pname:10s} -> default `{eid}` | {desc}")
    print("\n18 REGISTERED ENGINES (--engine):")
    print(f"{'ENGINE':18s} {'ASPECT':11s} {'FORMATS':10s} {'READY':6s} TECH / BEST FOR")
    print("-" * 100)
    for eid, spec in ENGINES.items():
        ready = "yes" if spec.template_dir.exists() else "no"
        fmts = ",".join(spec.formats)
        print(f"{eid:18s} {spec.aspect:11s} {fmts:10s} {ready:6s} {spec.tech} — {spec.best_for}")


def cmd_catalog(_args: argparse.Namespace) -> None:
    idx = load_index()
    counts = idx.get("counts", {})
    print("claude-animator-ultimate catalog summary:")
    print(json.dumps(counts, indent=2))
    kits = idx.get("kits", [])
    by_cat: dict[str, int] = {}
    for k in kits:
        cat = str(k.get("category", "other"))
        by_cat[cat] = by_cat.get(cat, 0) + 1
    print("\nKits by category:")
    for cat, n in sorted(by_cat.items(), key=lambda kv: (-kv[1], kv[0])):
        print(f"  {cat:20s}: {n}")
    packs = [p for p in idx.get("prompts", []) if str(p.get("kit", "")) == "_prompts" or str(p.get("rel", "")).startswith("_prompts/")]
    if packs:
        print(f"\nPrompt packs (_prompts/, total prompts across all kits={len(idx.get('prompts', []))}):")
        for p in packs:
            print(f"  - {p['name']}: {p.get('rel')}")


def cmd_search(args: argparse.Namespace) -> None:
    idx = load_index()
    terms = [t.lower() for t in args.query.split() if t.strip()]
    if not terms:
        raise SystemExit("provide a non-empty search query")

    want = args.type
    matches: list[tuple[int, str, str, str]] = []

    if want in {"all", "engine"}:
        for eid, spec in ENGINES.items():
            blob = f"{eid} {spec.tech} {spec.best_for} {spec.aspect} {' '.join(spec.formats)}".lower()
            if all(t in blob for t in terms):
                matches.append((100, "ENGINE", eid, f"{spec.tech} | {spec.best_for} ({spec.kit_dir})"))

    if want in {"all", "kit"}:
        for k in idx.get("kits", []):
            blob = f"{k.get('name', '')} {k.get('category', '')} {k.get('repo', '')} {k.get('summary', '')}".lower()
            if all(t in blob for t in terms):
                score = 85 + (10 if str(k.get("name", "")).lower() in terms else 0)
                matches.append((score, "KIT", str(k["name"]), f"[{k.get('category')}] {k.get('summary')} -> {k.get('path')}"))

    doc_buckets: tuple[tuple[str, str, str, int], ...] = (
        ("skill", "skills", "SKILL", 75),
        ("style", "styles", "STYLE", 70),
        ("prompt", "prompts", "PROMPT", 65),
        ("recipe", "recipes", "RECIPE", 62),
        ("rule", "rules", "RULE", 55),
    )
    for filter_name, key, label, base_score in doc_buckets:
        if want not in {"all", filter_name}:
            continue
        for item in idx.get(key, []):
            desc = str(item.get("description") or item.get("summary") or "")
            blob = f"{item.get('kit', '')} {item.get('name', '')} {desc} {item.get('rel', '')}".lower()
            if all(t in blob for t in terms):
                sc = base_score + (8 if str(item.get("name", "")).lower() in terms else 0)
                matches.append((sc, label, f"{item.get('kit', '')}/{item.get('name', '')}", f"{desc} -> {item.get('path')}"))

    if want in {"all", "catalog"}:
        for c in idx.get("catalog_repos", []):
            blob = f"{c.get('name', '')} {c.get('repo', '')} {c.get('description', '')}".lower()
            if all(t in blob for t in terms):
                matches.append((40, "CATLOG", f"{c.get('repo')} ({c.get('stars', 0)}*)", f"[{c.get('security')}] {c.get('description')}"))

    matches.sort(key=lambda x: (-x[0], x[1], x[2]))
    shown = matches[: args.limit]
    print(f"Found {len(matches)} match(es) for {args.query!r} (type={want}, showing {len(shown)}):")
    for _sc, kind, name, detail in shown:
        print(f"[{kind:6s}] {name}: {detail}")


def cmd_read(args: argparse.Namespace) -> None:
    target = args.target.strip()
    direct_candidates = [Path(target), LIB / target, VENDOR / target]
    resolved: Path | None = next((p for p in direct_candidates if p.is_file()), None)

    if resolved is None:
        idx = load_index()
        terms = [t.lower() for t in target.replace("/", " ").split() if t.strip()]
        best_score = -1
        for key in ("skills", "styles", "prompts", "recipes", "rules"):
            for item in idx.get(key, []):
                rel = str(item.get("rel", "")).lower()
                name = str(item.get("name", "")).lower()
                kit = str(item.get("kit", "")).lower()
                desc = str(item.get("description", "")).lower()
                blob = f"{kit} {name} {rel} {desc}"
                if all(t in blob for t in terms):
                    sc = (100 if target.lower() in rel else 0) + (50 if target.lower() == name else 0) + (10 if key == "skills" else 0)
                    if sc > best_score:
                        p = Path(str(item.get("path", "")))
                        if p.is_file():
                            best_score = sc
                            resolved = p

    if resolved is None:
        raise SystemExit(f"no indexed file matched {target!r}")

    lines = resolved.read_text("utf-8", errors="replace").splitlines()
    shown = lines[: args.max_lines]
    print(f"# {resolved} (lines 1-{len(shown)} of {len(lines)})")
    print("\n".join(shown))


# ---------------- Scaffolding, Linting & Voice ----------------


def cmd_new(args: argparse.Namespace) -> None:
    spec = resolve_engine(args.engine, args.profile)
    if not spec.template_dir.exists():
        raise SystemExit(f"engine template missing on disk: {spec.template_dir}")

    reel = WORK / args.slug
    if reel.exists():
        raise SystemExit(f"reel already exists: {reel}")

    if spec.id == "stick2d":
        shutil.copytree(spec.template_dir, reel)
        shutil.rmtree(reel / "audio", ignore_errors=True)
        (reel / "audio").mkdir(parents=True, exist_ok=True)
    elif spec.id == "riks3d":
        (reel / "audio").mkdir(parents=True, exist_ok=True)
        if not (reel / "script.json").is_file():
            (reel / "script.json").write_text(
                json.dumps(["Hook sentence under twelve words.", "Payoff sentence."], indent=2) + "\n",
                encoding="utf-8",
            )
    else:
        reel.mkdir(parents=True, exist_ok=True)
        _copy_filtered(spec.template_dir, reel)
        (reel / "audio").mkdir(parents=True, exist_ok=True)
        if not (reel / "script.json").is_file():
            (reel / "script.json").write_text(
                json.dumps(["Hook sentence under twelve words.", "Payoff sentence."], indent=2) + "\n",
                encoding="utf-8",
            )

    (reel / "engine.json").write_text(
        json.dumps(
            {
                "engine": spec.id,
                "profile": args.profile or ("RICKS3D" if spec.id == "riks3d" else "STICKMAN" if "stick" in spec.id else "TOON3D" if "3d" in spec.id else "MOTION"),
                "kit_dir": str(spec.kit_dir),
                "tech": spec.tech,
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"{reel} (engine={spec.id})")


def cmd_lint_script(args: argparse.Namespace) -> None:
    reel = reel_dir(args.reel)
    ck = args.channel_key
    if ck not in CHANNELS:
        raise SystemExit(f"unknown channel_key {ck!r}; valid: {', '.join(CHANNELS)}")
    pol = CHANNELS[ck]
    fmt = args.format
    lines = script_lines(reel)
    full_text = " ".join(lines)
    words = full_text.split()
    wc = len(words)
    folded = fold_ascii(full_text)

    errors: list[str] = []
    warnings: list[str] = []

    if fmt == "short" and pol.slots_short == 0:
        errors.append(f"RULE-001: channel {ck!r} has 0 short slots/day")
    if fmt == "long" and pol.slots_long == 0:
        errors.append(f"RULE-001: channel {ck!r} has 0 long slots/day (Shorts-only)")

    if fmt == "short":
        if not (pol.word_min <= wc <= pol.word_max):
            errors.append(f"word count {wc} outside {ck} ({pol.language}) Short limit [{pol.word_min}..{pol.word_max}]")
        elif not (pol.word_target_min <= wc <= pol.word_target_max):
            warnings.append(f"word count {wc} outside ideal target [{pol.word_target_min}..{pol.word_target_max}]")
    else:
        if wc < 650:
            errors.append(f"long-form word count {wc} too short for >= 480s (aim >= 900 words)")

    for term in pol.forbidden_terms:
        if term in folded:
            errors.append(f"forbidden niche term for {ck!r}: {term!r}")

    for phrase in AI_SLOP_PHRASES:
        if phrase in folded:
            errors.append(f"AI-slop phrase detected: {phrase!r}")

    for i, line in enumerate(lines, 1):
        sw = len(line.split())
        if sw > 18:
            warnings.append(f"line {i} has {sw} words (>18; split for tighter cuts): {line!r}")
        if re.search(r"\b\d{2,}\b", line):
            warnings.append(f"line {i} contains multi-digit numerals (write numbers as spoken words): {line!r}")

    wps = 2.0 if pol.language == "cs" else 2.4
    est_sec = round(wc / wps, 1)
    report = {
        "channel_key": ck,
        "language": pol.language,
        "format": fmt,
        "sentences": len(lines),
        "words": wc,
        "estimated_tts_sec": est_sec,
        "errors": errors,
        "warnings": warnings,
        "status": "FAIL" if errors else "PASS",
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if errors:
        raise SystemExit(1)


def cmd_voice(args: argparse.Namespace) -> None:
    reel = reel_dir(args.reel)
    lines = script_lines(reel)
    text = " ".join(lines)
    voice = bot(
        "tts.synthesize",
        {
            "request_id": f"anim-{reel.name}-{hashlib.sha1(text.encode()).hexdigest()[:8]}",
            "channel_key": args.channel_key,
            "text": text,
            "language": "cs" if args.channel_key.endswith("_cz") else "en",
        },
    )
    timings = voice.get("word_timings")
    if not isinstance(timings, list) or not timings:
        captions = bot(
            "audio.compile_captions",
            {
                "text": str(voice.get("normalized_text") or text),
                "audio_path": str(voice["audio_path"]),
                "stem": f"anim-{reel.name}",
                "channel_key": args.channel_key,
            },
        )
        cues = captions.get("cues")
        timings = [
            {"word": w["word"], "start_s": w["start_ms"] / 1000, "end_s": w["end_ms"] / 1000}
            for cue in (cues if isinstance(cues, list) else [])
            for w in cue["words"]
        ]
        if not timings:
            raise SystemExit(f"no word timings from TTS ({voice.get('engine_used')}) or captions")
        voice["timing_source"] = "audio.compile_captions (interpolated)"
    audio = reel / "audio"
    audio.mkdir(parents=True, exist_ok=True)
    run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(voice["audio_path"]), "-ac", "1", "-ar", "44100",
         str(audio / "vo.wav")],
        cwd=reel, timeout_s=120.0,
    )
    ends: list[int] = []
    for line in lines:
        ends.append((ends[-1] if ends else 0) + len(line.split()))
    words = [
        {
            "w": str(w["word"]),
            "s": round(float(w["start_s"]), 3),
            "e": round(float(w["end_s"]), 3),
            "line": next((n for n, end in enumerate(ends) if i < end), len(lines) - 1),
        }
        for i, w in enumerate(timings)
    ]
    for name in ("words_new.json", "words_ref.json"):
        (audio / name).write_text(json.dumps(words), encoding="utf-8")
    (audio / "warp.json").unlink(missing_ok=True)
    web_dir = reel / "web"
    web_dir.mkdir(parents=True, exist_ok=True)
    (web_dir / "words.js").write_text("const WORDS=" + json.dumps(words) + ";", "utf-8")
    (web_dir / "warp.js").write_text("window.WARP=null;", "utf-8")
    voice.pop("word_timings", None)
    (audio / "voice.json").write_text(json.dumps(voice, indent=1), encoding="utf-8")
    print(f"voice {voice.get('engine_used')} {words[-1]['e']:.2f}s, {len(words)} words")
    for n, line in enumerate(lines):
        mine = [w for w in words if w["line"] == n]
        if mine:
            start, end = float(mine[0]["s"]), float(mine[-1]["e"])
            print(f"{start:6.2f}-{end:6.2f}s  ({end - start:4.2f}s)  f{round(start * FPS):4d}  {line}")


def _lint_code_dict(reel: Path) -> dict[str, object]:
    errors: list[str] = []
    warnings: list[str] = []
    code_dirs = [d for d in (reel / "web", reel / "src", reel / "film") if d.is_dir()]
    if not code_dirs:
        code_dirs = [reel]

    scanned = 0
    for root in code_dirs:
        for p in root.rglob("*"):
            if not p.is_file() or p.suffix.lower() not in {".js", ".mjs", ".ts", ".tsx", ".html"}:
                continue
            if any(part in SKIP_COPY_NAMES for part in p.parts) or p.name in THIRD_PARTY_SKIP_NAMES:
                continue
            scanned += 1
            text = p.read_text("utf-8", errors="replace")
            rel = p.relative_to(reel).as_posix()
            for label, pat in DETERMINISM_BANS:
                for m in pat.finditer(text):
                    ln = text.count("\n", 0, m.start()) + 1
                    errors.append(f"{rel}:{ln}: non-deterministic `{label}` forbidden in frame code")

    shots_path = reel / "web" / "shots.js"
    spec_path = reel / "spec.json"
    shots = parse_shots_js(shots_path)
    if shots_path.is_file():
        if not shots:
            errors.append("web/shots.js: zero SHOTS.push(...) blocks parsed")
        else:
            if len(shots) < 6:
                warnings.append(f"web/shots.js: only {len(shots)} shots (recommended 10-14 for 30-45s Short)")
            prev_end: float | None = None
            prev_tr: str | None = None
            for sh in shots:
                idx = sh["index"]
                st = float(sh["start"])
                en = float(sh["end"])
                dur = en - st
                tr = str(sh["tr"])
                if dur <= 0:
                    errors.append(f"shot {idx} (line {sh['line']}): non-positive duration {dur:.2f}s")
                elif dur < 0.8:
                    warnings.append(f"shot {idx}: very short {dur:.2f}s (<0.8s)")
                elif dur > 6.5:
                    warnings.append(f"shot {idx}: long hold {dur:.2f}s (>6.5s); check pacing")
                if prev_end is not None and abs(st - prev_end) > 0.05:
                    warnings.append(f"shot {idx}: start {st:.2f}s vs prev end {prev_end:.2f}s (gap/overlap)")
                if prev_tr == tr == "whip":
                    warnings.append(f"shot {idx}: back-to-back 'whip' transitions")
                prev_end = en
                prev_tr = tr

            words_file = reel / "audio" / "words_new.json"
            if words_file.is_file():
                words = json.loads(words_file.read_text("utf-8"))
                if words:
                    vo_end = float(words[-1]["e"])
                    shot_end = float(shots[-1]["end"])
                    if shot_end + 0.15 < vo_end:
                        errors.append(f"shots end at {shot_end:.2f}s before voiceover ends ({vo_end:.2f}s)")
    elif spec_path.is_file():
        spec_obj = json.loads(spec_path.read_text("utf-8"))
        spec_shots = spec_obj.get("shots", [])
        shots = spec_shots if isinstance(spec_shots, list) else []
        if not shots:
            errors.append("spec.json: empty shots list")
        else:
            if len(shots) < 6:
                warnings.append(f"spec.json: only {len(shots)} shots (recommended 7-11 for Shorts)")
            prev_cam = ""
            for idx, sh in enumerate(shots):
                st = float(sh.get("t0", 0.0))
                en = float(sh.get("t1", 0.0))
                dur = en - st
                cam = str(sh.get("camera", ""))
                if dur <= 0:
                    errors.append(f"spec.json shot {idx}: non-positive duration {dur:.2f}s")
                elif dur > 6.5:
                    warnings.append(f"spec.json shot {idx}: long hold {dur:.2f}s (>6.5s)")
                if prev_cam and cam == prev_cam:
                    warnings.append(f"spec.json shot {idx}: consecutive identical camera `{cam}`")
                prev_cam = cam
            words_file = reel / "audio" / "words_new.json"
            if words_file.is_file():
                words = json.loads(words_file.read_text("utf-8"))
                if words:
                    vo_end = float(words[-1]["e"])
                    shot_end = float(shots[-1].get("t1", 0.0))
                    if shot_end + 0.15 < vo_end:
                        errors.append(f"spec.json ends at {shot_end:.2f}s before voiceover ends ({vo_end:.2f}s)")

    return {
        "reel": str(reel),
        "files_scanned": scanned,
        "shots_parsed": len(shots),
        "errors": errors,
        "warnings": warnings,
        "status": "FAIL" if errors else "PASS",
    }


def cmd_lint_code(args: argparse.Namespace) -> None:
    report = _lint_code_dict(reel_dir(args.reel))
    print(json.dumps(report, indent=2))
    if report["status"] == "FAIL":
        raise SystemExit(1)


# ---------------- Stills & Rendering ----------------


def _auto_still_times(reel: Path) -> list[float]:
    shots = parse_shots_js(reel / "web" / "shots.js")
    if shots:
        pts: list[float] = []
        for sh in shots:
            s, e = float(sh["start"]), float(sh["end"])
            dur = e - s
            if dur >= 0.4:
                pts.extend([round(s + 0.15, 2), round((s + e) / 2.0, 2)])
            else:
                pts.append(round((s + e) / 2.0, 2))
        pts.append(round(max(0.0, float(shots[-1]["end"]) - 0.15), 2))
        return sorted(set(pts))

    spec_path = reel / "spec.json"
    if spec_path.is_file():
        spec = json.loads(spec_path.read_text("utf-8"))
        spec_shots = spec.get("shots", [])
        if isinstance(spec_shots, list) and spec_shots:
            pts = []
            for sh in spec_shots:
                s, e = float(sh.get("t0", 0.0)), float(sh.get("t1", 0.0))
                if e - s >= 0.7:
                    pts.extend([round(s + 0.18, 2), round((s + e) / 2.0, 2)])
                else:
                    pts.append(round((s + e) / 2.0, 2))
            pts.append(round(max(0.0, float(spec_shots[-1].get("t1", 1.0)) - 0.15), 2))
            return sorted(set(pts))

    words_file = reel / "audio" / "words_new.json"
    if words_file.is_file():
        words = json.loads(words_file.read_text("utf-8"))
        by_line: dict[int, list[dict[str, object]]] = {}
        for w in words:
            by_line.setdefault(int(w["line"]), []).append(w)
        pts = []
        for line_id in sorted(by_line):
            ws = by_line[line_id]
            pts.append(round((float(ws[0]["s"]) + float(ws[-1]["e"])) / 2.0, 2))
        if pts:
            return pts
    return [0.2, 1.5, 4.0, 7.0, 10.0]


def _make_contact_sheet(images: list[Path], out_jpg: Path, cols: int = 5) -> None:
    if not images:
        return
    rows = max(1, math.ceil(len(images) / cols))
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as tf:
        for img in images:
            safe_p = str(img.resolve()).replace("'", r"'\''")
            tf.write(f"file '{safe_p}'\n")
        list_path = Path(tf.name)
    try:
        vf = f"scale=270:-1,tile={cols}x{rows}:padding=6:color=black"
        res = run_capture(
            ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(list_path), "-vf", vf, str(out_jpg)],
            cwd=out_jpg.parent,
            timeout_s=120.0,
        )
        if res.returncode != 0:
            raise SystemExit(f"contact sheet ffmpeg failed: {res.stderr[-500:]}")
    finally:
        list_path.unlink(missing_ok=True)


def _is_riks3d(reel: Path) -> bool:
    return (reel / "spec.json").is_file() or detect_engine(reel).id == "riks3d"


def _select_render_js(reel: Path) -> Path:
    if (reel / "web" / "main.js").is_file() and PARALLEL_RENDER_JS.is_file():
        return PARALLEL_RENDER_JS
    spec = detect_engine(reel)
    render_js = spec.kit_dir / "tools" / "render.js"
    return render_js if render_js.is_file() else ENGINES["stick2d"].kit_dir / "tools" / "render.js"


def _render_node_cmd(reel: Path, mode: str, *extra: str) -> list[str]:
    if _is_riks3d(reel):
        return ["node", str(RICKS3D_RENDER_JS), str(ENGINES["riks3d"].template_dir), str(reel), mode, *extra]
    return ["node", str(_select_render_js(reel)), mode, *extra]


def cmd_stills(args: argparse.Namespace) -> None:
    reel = reel_dir(args.reel)
    times_arg = args.times
    if args.auto or not times_arg:
        pts = _auto_still_times(reel)
        times_arg = ",".join(f"{p:.2f}" for p in pts)

    run(_render_node_cmd(reel, "stills", times_arg), cwd=reel, timeout_s=600.0, env=node_env())
    stills_dir = reel / "stills"
    requested = [f"s_{float(x):.2f}.jpg" for x in times_arg.split(",") if x.strip()]
    jpgs = [stills_dir / name for name in requested if (stills_dir / name).is_file()]
    sheet = stills_dir / "contact_sheet.jpg"
    if jpgs:
        _make_contact_sheet(jpgs, sheet, cols=min(6, max(2, math.ceil(math.sqrt(len(jpgs))))))
    print(json.dumps({"stills_dir": str(stills_dir), "count": len(jpgs), "contact_sheet": str(sheet)}, indent=2))


# ---------------- Audio Tools (decide_sfx + solve-sfx-gains + mix) ----------------


def _wav_stats(path: Path) -> tuple[float, float]:
    with wave.open(str(path), "rb") as wf:
        nch = wf.getnchannels()
        sw = wf.getsampwidth()
        nframes = wf.getnframes()
        raw = wf.readframes(nframes)
    if sw != 2 or nframes == 0:
        return 0.0, 0.0
    total_samples = nframes * nch
    samples = struct.unpack(f"<{total_samples}h", raw)
    norm = 32768.0
    peak = max(abs(s) for s in samples) / norm
    if peak == 0.0:
        return 0.0, 0.0
    gate = peak * 0.02
    sq_sum = 0.0
    cnt = 0
    for s in samples:
        v = abs(s) / norm
        if v >= gate:
            sq_sum += v * v
            cnt += 1
    return (math.sqrt(sq_sum / cnt) if cnt else 0.0), peak


def _write_wav_float(out_path: Path, samples: list[float], sr: int = 44100) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    peak = max((abs(x) for x in samples), default=0.0)
    scale = 0.9 / peak if peak > 1e-9 else 1.0
    pcm = bytearray()
    for x in samples:
        v = max(-32767, min(32767, int(x * scale * 32767)))
        pcm.extend(struct.pack("<h", v))
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(bytes(pcm))


def cmd_sfx_drone(args: argparse.Namespace) -> None:
    out_path = Path(args.out).resolve()
    sr = 44100
    dur = float(args.seconds)
    code = f"""
import numpy as np, wave
from scipy.signal import butter, sosfilt
SR = {sr}; sec = {dur}; rng = np.random.default_rng(7)
x = np.arange(int(sec * SR)) / SR
pad = sum(((f * x) % 1.0 - 0.5) for f in (55.0, 55.4, 82.4, 54.6, 110.2))
pad = sosfilt(butter(4, 180, 'low', fs=SR, output='sos'), pad)
swell = 0.75 + 0.25 * np.sin(2 * np.pi * 0.07 * x)
pulse = 0.85 + 0.15 * np.sin(2 * np.pi * 0.5 * x) ** 8
air = sosfilt(butter(4, 400, 'low', fs=SR, output='sos'), rng.standard_normal(len(x))) * 0.15
y = (pad * swell * pulse + air) * np.minimum(1, np.minimum(x / 1.5, (sec - x) / 1.5))
y = y / (np.abs(y).max() + 1e-9) * 0.85
with wave.open({str(out_path)!r}, 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((y * 32767).astype(np.int16).tobytes())
"""
    kp = kit_python()
    proc = run_capture([kp, "-c", code], cwd=out_path.parent if out_path.parent.exists() else Path.cwd(), timeout_s=60.0)
    if proc.returncode != 0:
        n = int(dur * sr)
        buf = [
            (0.5 * math.sin(2 * math.pi * 55.0 * (i / sr)) + 0.3 * math.sin(2 * math.pi * 82.4 * (i / sr)))
            * min(1.0, (i / sr) / 1.5, (dur - i / sr) / 1.5)
            for i in range(n)
        ]
        _write_wav_float(out_path, buf, sr)
    print(out_path)


def cmd_sfx_generate(args: argparse.Namespace) -> None:
    kind = args.kind.lower()
    out_path = Path(args.out or f"sfx_{kind}.wav").resolve()
    sr = 44100
    dur = args.duration
    n = int(dur * sr)
    buf: list[float] = [0.0] * n
    seed = sum(ord(c) for c in kind)
    # Deterministic LCG for noise
    state = seed + 1337

    def nxt() -> float:
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xFFFFFFFF
        return (state / 0xFFFFFFFF) * 2.0 - 1.0

    ph = 0.0
    for i in range(n):
        t = i / sr
        u = t / max(dur, 1e-6)
        if kind in {"whoosh", "riser"}:
            freq = 180.0 + (1600.0 * u if kind == "riser" else 900.0 * math.sin(math.pi * u))
            ph += 2.0 * math.pi * freq / sr
            env = (u ** 1.8) if kind == "riser" else math.sin(math.pi * u) ** 1.5
            buf[i] = (0.4 * math.sin(ph) + 0.5 * nxt()) * env
        elif kind in {"thud", "impact", "sub_drop"}:
            f0 = 110.0 if kind == "impact" else 72.0
            freq = f0 * (0.45 + 1.4 * math.exp(-t * 28.0))
            ph += 2.0 * math.pi * freq / sr
            buf[i] = math.sin(ph) * math.exp(-t * 10.0) + 0.35 * nxt() * math.exp(-t * 45.0)
        elif kind in {"pop", "tick", "camera_shutter"}:
            freq = 2200.0 if kind == "tick" else 520.0 * (1.0 + 18.0 * t)
            ph += 2.0 * math.pi * freq / sr
            decay = 140.0 if kind == "tick" else 42.0
            buf[i] = math.sin(ph) * math.exp(-t * decay) + (0.4 * nxt() * math.exp(-t * 90.0) if kind == "camera_shutter" else 0.0)
        elif kind in {"chime", "clang"}:
            ratios = (1.0, 2.01, 3.0) if kind == "chime" else (1.0, 2.76, 5.4, 8.9)
            f0 = 1320.0 if kind == "chime" else 420.0
            s = sum((0.7 ** k) * math.sin(2.0 * math.pi * f0 * r * t) for k, r in enumerate(ratios))
            buf[i] = s * math.exp(-t * (6.0 if kind == "chime" else 8.0)) * min(1.0, t / 0.004)
        else:  # glitch
            freq = 240.0 + ((i // 400) % 7) * 310.0
            buf[i] = (1.0 if math.sin(2.0 * math.pi * freq * t) > 0 else -1.0) * 0.4 * math.exp(-t * 12.0)

    _write_wav_float(out_path, buf, sr)
    print(out_path)


def cmd_sfx_solve(args: argparse.Namespace) -> None:
    if not SOLVE_SFX_PY.is_file():
        raise SystemExit(f"missing {SOLVE_SFX_PY}")
    run([kit_python(), str(SOLVE_SFX_PY), args.music, args.events_json, str(args.target), str(args.cap)], cwd=Path.cwd(), timeout_s=120.0)


def cmd_mix(args: argparse.Namespace) -> None:
    reel = reel_dir(args.reel)
    audio_dir = reel / "audio"
    vo = audio_dir / "vo.wav"
    if not vo.is_file():
        raise SystemExit("no audio/vo.wav: run `voice` first")

    if (reel / "audio.py").is_file():
        run([kit_python(), "audio.py"], cwd=reel, timeout_s=900.0)

    mix_wav = audio_dir / "mix.wav"
    music = audio_dir / "music.wav"
    sfx = audio_dir / "sfx.wav"

    if not mix_wav.is_file():
        vo_rms, vo_peak = _wav_stats(vo)
        inputs = ["-i", str(vo)]
        filters = ["[0:a]aresample=48000,aformat=channel_layouts=mono[v]"]
        labels = ["[v]"]
        idx = 1
        if music.is_file() and vo_rms > 0:
            m_rms, _ = _wav_stats(music)
            target_m = vo_rms * (10.0 ** (args.music_db / 20.0))
            mgain = target_m / m_rms if m_rms > 0 else 0.1
            inputs += ["-i", str(music)]
            filters.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=mono,volume={mgain:.4f}[m]")
            labels.append("[m]")
            idx += 1
        if sfx.is_file() and vo_rms > 0:
            s_rms, s_peak = _wav_stats(sfx)
            target_s = vo_rms * (10.0 ** (args.sfx_db / 20.0))
            sgain = target_s / s_rms if s_rms > 0 else 0.25
            if s_peak * sgain > 0.7 * vo_peak and s_peak > 0:
                sgain = (0.7 * vo_peak) / s_peak
            inputs += ["-i", str(sfx)]
            filters.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=mono,volume={sgain:.4f}[s]")
            labels.append("[s]")
            idx += 1

        if len(labels) == 1:
            shutil.copy2(vo, mix_wav)
        else:
            fc = ";".join(filters) + f";{''.join(labels)}amix=inputs={len(labels)}:duration=first:normalize=0"
            run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", fc, str(mix_wav)], cwd=reel, timeout_s=300.0)

    vo_rms, _ = _wav_stats(vo)
    mix_rms, mix_peak = _wav_stats(mix_wav)
    print(
        json.dumps(
            {
                "mix_wav": str(mix_wav),
                "vo_gated_dbfs": round(20 * math.log10(max(vo_rms, 1e-6)), 2),
                "mix_gated_dbfs": round(20 * math.log10(max(mix_rms, 1e-6)), 2),
                "mix_peak_dbfs": round(20 * math.log10(max(mix_peak, 1e-6)), 2),
            },
            indent=2,
        )
    )


def cmd_render(args: argparse.Namespace) -> None:
    reel = reel_dir(args.reel)
    if not (reel / "audio" / "vo.wav").is_file():
        raise SystemExit("no audio/vo.wav: run `voice` first")

    if not args.skip_lint:
        rep = _lint_code_dict(reel)
        print(json.dumps(rep, indent=2))
        if rep["status"] == "FAIL":
            raise SystemExit(1)

    cmd_mix(argparse.Namespace(reel=str(reel), music_db=-14.0, sfx_db=-6.0))
    run(_render_node_cmd(reel, "video", "silent.mp4"), cwd=reel, timeout_s=7200.0, env=node_env())

    final = reel / f"{reel.name}.mp4"
    run(
        [
            "ffmpeg", "-y", "-v", "error", "-i", "silent.mp4", "-i", "audio/mix.wav",
            "-map", "0:v", "-map", "1:a",
            "-vf", "scale=out_range=tv,format=yuv420p",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
            "-color_range", "tv", "-bsf:v", "h264_metadata=video_full_range_flag=0",
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=9,alimiter=limit=0.708:level=0:attack=2:release=50",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest",
            "-movflags", "+faststart", str(final),
        ],
        cwd=reel, timeout_s=900.0,
    )
    cmd_qa(argparse.Namespace(reel=str(reel), channel_key=None, format=args.format, media=str(final)))
    print(final)


# ---------------- QA, Flicker, Teardown & Viral Audit ----------------


def _extract_intervals(text: str, start_re: re.Pattern[str], end_re: re.Pattern[str], dur: float) -> list[tuple[float, float]]:
    out: list[tuple[float, float]] = []
    open_s: float | None = None
    for line in text.splitlines():
        ms = start_re.search(line)
        if ms:
            val = max(0.0, float(ms.group(1)))
            if open_s is not None:
                out.append((round(open_s, 3), round(max(open_s, val), 3)))
            open_s = val
        me = end_re.search(line)
        if me:
            ev = max(0.0, float(me.group(1)))
            sv = open_s if open_s is not None else 0.0
            out.append((round(sv, 3), round(max(sv, ev), 3)))
            open_s = None
    if open_s is not None:
        out.append((round(open_s, 3), round(max(open_s, dur), 3)))
    return out


def _run_qa(reel: Path, media: Path, fmt: str) -> dict[str, object]:
    probe_raw = run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(media)], cwd=reel, timeout_s=30.0)
    probe = json.loads(probe_raw)
    streams = probe.get("streams", [])
    vstream = next((s for s in streams if s.get("codec_type") == "video"), None)
    astream = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if vstream is None:
        raise SystemExit(f"QA FAIL: no video stream in {media}")

    dur = float(probe.get("format", {}).get("duration") or vstream.get("duration") or 0.0)
    width = int(vstream.get("width", 0))
    height = int(vstream.get("height", 0))
    fps_raw = str(vstream.get("avg_frame_rate") or vstream.get("r_frame_rate") or "0/1")
    fps = float(Fraction(fps_raw)) if "/" in fps_raw and not fps_raw.endswith("/0") else float(fps_raw or 0)

    vf = "blackdetect=d=0.100:pix_th=0.100,freezedetect=n=-60.0dB:d=0.400"
    ff_cmd = ["ffmpeg", "-hide_banner", "-nostats", "-v", "info", "-i", str(media), "-vf", vf]
    if astream is not None:
        ff_cmd += ["-af", "ebur128=peak=true"]
    else:
        ff_cmd += ["-an"]
    ff_cmd += ["-f", "null", "-"]
    qc_proc = run_capture(ff_cmd, cwd=reel, timeout_s=300.0)
    stderr = qc_proc.stderr

    blacks = _extract_intervals(stderr, re.compile(r"black_start:\s*([0-9eE.+-]+)"), re.compile(r"black_end:\s*([0-9eE.+-]+)"), dur)
    freezes = _extract_intervals(
        stderr,
        re.compile(r"lavfi\.freezedetect\.freeze_start:\s*([0-9eE.+-]+)"),
        re.compile(r"lavfi\.freezedetect\.freeze_end:\s*([0-9eE.+-]+)"),
        dur,
    )
    i_matches = re.findall(r"Integrated loudness:\s*\r?\n\s*I:\s*(-?[0-9]+(?:\.[0-9]+)?|-inf)\s*LUFS", stderr)
    p_matches = re.findall(r"True peak:\s*\r?\n\s*Peak:\s*(-?[0-9]+(?:\.[0-9]+)?|-inf)\s*(?:dBFS|dBTP)", stderr)
    lufs = float(i_matches[-1]) if i_matches and i_matches[-1] != "-inf" else -70.0
    peak = float(p_matches[-1]) if p_matches and p_matches[-1] != "-inf" else -70.0

    qa_sheet = reel / "qa_sheet.jpg"
    cols = 6
    rows = max(1, math.ceil(max(1.0, dur) / cols))
    run_capture(
        ["ffmpeg", "-y", "-v", "error", "-i", str(media), "-vf", f"fps=1,scale=270:-1,tile={cols}x{rows}", str(qa_sheet)],
        cwd=reel, timeout_s=180.0,
    )

    failures: list[str] = []
    if fmt == "short":
        if (width, height) != (1080, 1920):
            failures.append(f"resolution {width}x{height} != 1080x1920")
        if dur > 60.0 or dur < 5.0:
            failures.append(f"short duration {dur:.2f}s outside [5.0, 60.0]s")
    else:
        if (width, height) != (1920, 1080):
            failures.append(f"resolution {width}x{height} != 1920x1080")
        if dur < 480.0:
            failures.append(f"long duration {dur:.2f}s < 480.0s")

    if fps < 24.0:
        failures.append(f"fps {fps:.2f} < 24")
    if astream is None:
        failures.append("missing audio stream")
    if blacks:
        failures.append(f"black frames detected: {blacks}")
    if freezes:
        failures.append(f"frozen spans >=0.4s detected: {freezes}")
    if astream is not None and not (-18.0 <= lufs <= -11.0):
        failures.append(f"loudness {lufs:.2f} LUFS outside [-18, -11] (target -14)")
    if astream is not None and peak > -1.0:
        failures.append(f"true peak {peak:.2f} dBTP > -1.0 dBTP")

    return {
        "media": str(media),
        "format": fmt,
        "resolution": f"{width}x{height}",
        "fps": round(fps, 2),
        "duration_sec": round(dur, 2),
        "integrated_lufs": round(lufs, 2),
        "true_peak_dbtp": round(peak, 2),
        "black_intervals": blacks,
        "freeze_intervals": freezes,
        "qa_sheet": str(qa_sheet),
        "failures": failures,
        "status": "FAIL" if failures else "PASS",
    }


def cmd_qa(args: argparse.Namespace) -> None:
    reel, media = resolve_media(args.media or args.reel, args.format)
    rep = _run_qa(reel, media, args.format)
    print(json.dumps(rep, indent=2))
    if rep["status"] == "FAIL":
        raise SystemExit(1)


def _run_flicker(media: Path, threshold: float = 4.0) -> dict[str, object]:
    if not FLICKER_PY.is_file():
        return {"passed": True, "skipped": "flicker.py missing"}
    proc = run_capture([kit_python(), str(FLICKER_PY), str(media), "--threshold", str(threshold)], cwd=media.parent, timeout_s=120.0)
    passed = proc.returncode == 0
    return {
        "passed": passed,
        "exit_code": proc.returncode,
        "output": (proc.stdout or proc.stderr).strip(),
    }


def cmd_flicker_check(args: argparse.Namespace) -> None:
    _, media = resolve_media(args.target)
    res = _run_flicker(media, args.threshold)
    print(json.dumps(res, indent=2))
    if not res["passed"]:
        raise SystemExit(3)


def _run_teardown(media: Path, workdir: Path) -> dict[str, object]:
    workdir.mkdir(parents=True, exist_ok=True)
    probe = json.loads(run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(media)], cwd=workdir, timeout_s=30.0))
    vstream = next((s for s in probe.get("streams", []) if s.get("codec_type") == "video"), {})
    dur = float(probe.get("format", {}).get("duration") or vstream.get("duration") or 0.0)
    w, h = int(vstream.get("width", 0)), int(vstream.get("height", 0))

    # Scene cuts + signalstats + ebur128
    proc = run_capture(
        [
            "ffmpeg", "-hide_banner", "-nostats", "-v", "info", "-i", str(media),
            "-vf", "select='gt(scene,0.30)',metadata=print:key=lavfi.scene_score",
            "-af", "ebur128=peak=true", "-f", "null", "-",
        ],
        cwd=workdir, timeout_s=180.0,
    )
    cuts = [round(float(x), 3) for x in re.findall(r"pts_time:([0-9.]+)", proc.stderr)]
    shot_bounds = [0.0, *cuts, round(dur, 3)]
    shot_durs = [round(b - a, 3) for a, b in zip(shot_bounds, shot_bounds[1:]) if b - a > 0.05]

    i_matches = re.findall(r"Integrated loudness:\s*\r?\n\s*I:\s*(-?[0-9]+(?:\.[0-9]+)?|-inf)\s*LUFS", proc.stderr)
    p_matches = re.findall(r"True peak:\s*\r?\n\s*Peak:\s*(-?[0-9]+(?:\.[0-9]+)?|-inf)\s*(?:dBFS|dBTP)", proc.stderr)
    lufs = float(i_matches[-1]) if i_matches and i_matches[-1] != "-inf" else -70.0
    peak = float(p_matches[-1]) if p_matches and p_matches[-1] != "-inf" else -70.0

    # Sample frame 0 + midpoints via rawvideo luma check
    raw_proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(media), "-vf", "fps=4,scale=64:64,format=gray", "-f", "rawvideo", "-"],
        cwd=workdir, capture_output=True, timeout=120.0, check=False,
    )
    raw = raw_proc.stdout
    frame_size = 64 * 64
    n_frames = len(raw) // frame_size
    frame0_std = 0.0
    frame_deltas: list[float] = []
    if n_frames >= 1:
        f0 = raw[:frame_size]
        mean0 = sum(f0) / frame_size
        frame0_std = math.sqrt(sum((b - mean0) ** 2 for b in f0) / frame_size)
        prev = f0
        for idx in range(1, n_frames):
            cur = raw[idx * frame_size : (idx + 1) * frame_size]
            delta = sum(abs(a - b) for a, b in zip(cur, prev)) / frame_size
            frame_deltas.append(delta)
            prev = cur

    sheet = workdir / "teardown_sheet.jpg"
    cols = 6
    rows = max(1, math.ceil(max(1.0, dur) / cols))
    run_capture(["ffmpeg", "-y", "-v", "error", "-i", str(media), "-vf", f"fps=1,scale=270:-1,tile={cols}x{rows}", str(sheet)], cwd=workdir, timeout_s=120.0)

    measures = {
        "media": str(media),
        "resolution": f"{w}x{h}",
        "duration_sec": round(dur, 2),
        "scene_cuts_sec": cuts,
        "shot_count": len(shot_durs),
        "median_shot_sec": round(statistics.median(shot_durs), 2) if shot_durs else 0.0,
        "min_shot_sec": min(shot_durs) if shot_durs else 0.0,
        "max_shot_sec": max(shot_durs) if shot_durs else 0.0,
        "integrated_lufs": round(lufs, 2),
        "true_peak_dbtp": round(peak, 2),
        "frame0_luma_std": round(frame0_std, 2),
        "mean_4fps_motion_delta": round(statistics.mean(frame_deltas), 2) if frame_deltas else 0.0,
        "zero_motion_steps_4fps": sum(1 for d in frame_deltas if d < 0.08),
        "teardown_sheet": str(sheet),
    }
    (workdir / "measures.json").write_text(json.dumps(measures, indent=2), encoding="utf-8")
    return measures


def cmd_teardown(args: argparse.Namespace) -> None:
    reel, media = resolve_media(args.target)
    wd = Path(args.workdir).resolve() if args.workdir else reel / "teardown"
    measures = _run_teardown(media, wd)
    print(json.dumps(measures, indent=2))


def cmd_audit(args: argparse.Namespace) -> None:
    reel, media = resolve_media(args.target, args.format)
    has_code = (reel / "web").is_dir() or (reel / "src").is_dir() or (reel / "spec.json").is_file()
    code_rep = _lint_code_dict(reel) if has_code else {"status": "SKIP", "errors": [], "warnings": []}
    qa_rep = _run_qa(reel, media, args.format)
    flicker_rep = _run_flicker(media)
    teardown_rep = _run_teardown(media, reel / "teardown")

    viral_issues: list[str] = []
    viral_warnings: list[str] = []

    if float(teardown_rep["frame0_luma_std"]) < 8.0:
        viral_issues.append(f"frame 0 looks blank/flat (luma std={teardown_rep['frame0_luma_std']})")
    if float(teardown_rep["mean_4fps_motion_delta"]) < 0.5:
        viral_issues.append(f"low overall motion (mean 4fps delta={teardown_rep['mean_4fps_motion_delta']} < 0.5)")
    if int(teardown_rep["zero_motion_steps_4fps"]) > 3:
        viral_warnings.append(f"{teardown_rep['zero_motion_steps_4fps']} dead static 0.25s steps detected")
    if args.format == "short" and float(teardown_rep["max_shot_sec"]) > 7.5:
        viral_warnings.append(f"longest continuous shot {teardown_rep['max_shot_sec']}s > 7.5s (risks retention drop)")

    words_file = reel / "audio" / "words_new.json"
    if words_file.is_file():
        words = json.loads(words_file.read_text("utf-8"))
        if words:
            first_s = float(words[0]["s"])
            last_e = float(words[-1]["e"])
            dur = float(qa_rep["duration_sec"])
            wps = len(words) / max(last_e - first_s, 0.1)
            if first_s > 0.40:
                viral_issues.append(f"slow hook voice onset ({first_s:.2f}s > 0.40s)")
            if dur - last_e > 1.2:
                viral_warnings.append(f"trailing dead air after last word: {dur - last_e:.2f}s")
            if wps < 1.8:
                viral_warnings.append(f"slow narration pacing: {wps:.2f} words/sec")

    passed = (
        code_rep.get("status") != "FAIL"
        and qa_rep["status"] == "PASS"
        and bool(flicker_rep["passed"])
        and not viral_issues
    )
    audit = {
        "reel": str(reel),
        "media": str(media),
        "code_lint": code_rep,
        "technical_qa": qa_rep,
        "flicker_qa": flicker_rep,
        "viral_teardown": teardown_rep,
        "viral_issues": viral_issues,
        "viral_warnings": viral_warnings,
        "status": "PASS" if passed else "FAIL",
    }
    print(json.dumps(audit, indent=2))
    if not passed:
        raise SystemExit(1)


# ---------------- Shipping & Run Orchestrator ----------------


def cmd_ship(args: argparse.Namespace) -> None:
    reel = reel_dir(args.reel)
    media = Path(args.media) if args.media else reel / f"{reel.name}.mp4"
    if not args.skip_qa:
        rep = _run_qa(reel, media, args.format)
        print(json.dumps(rep, indent=2))
        if rep["status"] == "FAIL":
            raise SystemExit(1)

    lines = script_lines(reel)
    payload: dict[str, object] = {
        "channel_key": args.channel_key,
        "media_path": str(media.resolve()),
        "title": args.title,
        "description": args.description,
        "spoken_text": " ".join(lines),
        "hook": lines[0],
        "content_format": args.format,
    }
    if args.channel_id:
        payload["channel_id"] = args.channel_id
    manifest = bot("production.ingest_external", payload)
    keep = (
        "job_id", "status", "queued", "final_mp4", "duration_sec", "integrated_lufs",
        "media_qc_failures", "preclearance_verdict_id", "contact_sheet_path",
    )
    print(json.dumps({k: manifest.get(k) for k in keep}, indent=1))
    if manifest.get("status") != "READY_FOR_REVIEW":
        raise SystemExit(2)


def cmd_run(args: argparse.Namespace) -> None:
    slug = args.slug or re.sub(r"[^a-z0-9]+", "-", args.topic.lower()).strip("-")[:32] or "reel"
    reel = WORK / slug
    if not reel.exists():
        cmd_new(argparse.Namespace(slug=slug, profile=args.profile, engine=args.engine))
    else:
        print(f"Using existing workspace: {reel}")
    cmd_lint_script(argparse.Namespace(reel=str(reel), channel_key=args.channel, format=args.format))
    if not (reel / "audio" / "vo.wav").is_file():
        cmd_voice(argparse.Namespace(reel=str(reel), channel_key=args.channel))
    cmd_stills(argparse.Namespace(reel=str(reel), times=None, auto=True))
    cmd_render(argparse.Namespace(reel=str(reel), format=args.format, skip_lint=False))
    cmd_audit(argparse.Namespace(target=str(reel), format=args.format))
    if args.auto_ship:
        lines = script_lines(reel)
        cmd_ship(
            argparse.Namespace(
                reel=str(reel),
                channel_key=args.channel,
                title=args.title or args.topic[:95],
                description=args.description or " ".join(lines[:2]),
                format=args.format,
                media=None,
                channel_id=None,
                skip_qa=True,
            )
        )


def _prepare_riks3d_workspace(
    reel: Path,
    raw_spec: dict[str, object],
    channel_key: str,
    *,
    render: bool = False,
    force_voice: bool = False,
) -> Path:
    if channel_key not in CHANNELS:
        raise SystemExit(f"unknown channel_key {channel_key!r}; valid: {', '.join(CHANNELS)}")
    spec, warns, errs = r3d.validate_and_heal_spec(raw_spec, channel_key)
    for w in warns:
        print(f"[ricks3d heal] {w}")
    if errs:
        raise SystemExit("spec validation failed:\n- " + "\n- ".join(errs))

    reel.mkdir(parents=True, exist_ok=True)
    (reel / "audio").mkdir(parents=True, exist_ok=True)
    lines = [str(sh["spoken"]) for sh in spec["shots"]]  # type: ignore[index]
    (reel / "script.json").write_text(json.dumps(lines, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (reel / "spec.json").write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (reel / "engine.json").write_text(
        json.dumps(
            {
                "engine": "riks3d",
                "profile": "RICKS3D",
                "kit_dir": str(ENGINES["riks3d"].kit_dir),
                "tech": ENGINES["riks3d"].tech,
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    cmd_lint_script(argparse.Namespace(reel=str(reel), channel_key=channel_key, format="short"))
    sha_file = reel / "audio" / ".script_sha1"
    cur_sha = hashlib.sha1(" ".join(lines).encode("utf-8")).hexdigest()
    has_voice = (
        not force_voice
        and (reel / "audio" / "vo.wav").is_file()
        and (reel / "audio" / "words_new.json").is_file()
        and sha_file.is_file()
        and sha_file.read_text("utf-8").strip() == cur_sha
    )
    if not has_voice:
        cmd_voice(argparse.Namespace(reel=str(reel), channel_key=channel_key))
        sha_file.write_text(cur_sha, encoding="utf-8")

    spec = r3d.sync_spec_to_words(spec, reel / "audio" / "words_new.json")
    (reel / "spec.json").write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    r3d.write_ricks3d_audio_py(reel, spec)
    cmd_mix(argparse.Namespace(reel=str(reel), music_db=-14.0, sfx_db=-6.0))
    cmd_stills(argparse.Namespace(reel=str(reel), times=None, auto=True))
    if render:
        cmd_render(argparse.Namespace(reel=str(reel), format="short", skip_lint=False))
        cmd_audit(argparse.Namespace(target=str(reel), format="short"))
    return reel


def cmd_build_3d(args: argparse.Namespace) -> None:
    reel = WORK / args.slug if not Path(args.slug).is_dir() else Path(args.slug).resolve()
    spec_file = Path(args.spec).resolve() if args.spec else (reel / "spec.json")
    if not spec_file.is_file():
        raise SystemExit(f"spec.json not found: {spec_file}")
    raw = json.loads(spec_file.read_text("utf-8"))
    out = _prepare_riks3d_workspace(reel, raw, args.channel, render=args.render, force_voice=args.force_voice)
    print(f"build-3d complete: {out}")


def cmd_auto_3d(args: argparse.Namespace) -> None:
    slug = args.slug or re.sub(r"[^a-z0-9]+", "-", args.topic.lower()).strip("-")[:32] or "ricks3d-reel"
    reel = WORK / slug
    raw = r3d.generate_spec_via_llm(args.topic, args.channel, args.llm, args.spec)
    out = _prepare_riks3d_workspace(reel, raw, args.channel, render=args.render, force_voice=args.force_voice)
    print(f"auto-3d complete: {out}")


def cmd_bot(args: argparse.Namespace) -> None:
    print(json.dumps(bot(args.action_id, json.loads(args.payload)), indent=1, default=str))


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n", 1)[0])
    sub = parser.add_subparsers(required=True)

    p = sub.add_parser("engines")
    p.set_defaults(fn=cmd_engines)

    p = sub.add_parser("catalog")
    p.set_defaults(fn=cmd_catalog)

    p = sub.add_parser("search")
    p.add_argument("query")
    p.add_argument("--type", choices=("all", "engine", "kit", "skill", "style", "prompt", "recipe", "rule", "catalog"), default="all")
    p.add_argument("--limit", type=int, default=20)
    p.set_defaults(fn=cmd_search)

    p = sub.add_parser("read")
    p.add_argument("target")
    p.add_argument("--max-lines", type=int, default=120)
    p.set_defaults(fn=cmd_read)

    p = sub.add_parser("new")
    p.add_argument("slug")
    p.add_argument("--profile", choices=("STICKMAN", "TOON3D", "RICKS3D", "MOTION"))
    p.add_argument("--engine")
    p.set_defaults(fn=cmd_new)

    p = sub.add_parser("lint-script")
    p.add_argument("reel")
    p.add_argument("channel_key")
    p.add_argument("--format", choices=("short", "long"), default="short")
    p.set_defaults(fn=cmd_lint_script)

    p = sub.add_parser("voice")
    p.add_argument("reel")
    p.add_argument("channel_key")
    p.set_defaults(fn=cmd_voice)

    p = sub.add_parser("lint-code")
    p.add_argument("reel")
    p.set_defaults(fn=cmd_lint_code)

    p = sub.add_parser("stills")
    p.add_argument("reel")
    p.add_argument("times", nargs="?", default=None)
    p.add_argument("--auto", action="store_true")
    p.set_defaults(fn=cmd_stills)

    p = sub.add_parser("mix")
    p.add_argument("reel")
    p.add_argument("--music-db", type=float, default=-14.0)
    p.add_argument("--sfx-db", type=float, default=-6.0)
    p.set_defaults(fn=cmd_mix)

    p = sub.add_parser("render")
    p.add_argument("reel")
    p.add_argument("--profile", choices=("STICKMAN", "TOON3D", "RICKS3D", "MOTION"))
    p.add_argument("--format", choices=("short", "long"), default="short")
    p.add_argument("--skip-lint", action="store_true")
    p.set_defaults(fn=cmd_render)

    p = sub.add_parser("qa")
    p.add_argument("reel")
    p.add_argument("channel_key", nargs="?")
    p.add_argument("--format", choices=("short", "long"), default="short")
    p.add_argument("--media")
    p.set_defaults(fn=cmd_qa)

    p = sub.add_parser("flicker-check")
    p.add_argument("target")
    p.add_argument("--threshold", type=float, default=4.0)
    p.set_defaults(fn=cmd_flicker_check)

    p = sub.add_parser("teardown")
    p.add_argument("target")
    p.add_argument("--workdir")
    p.set_defaults(fn=cmd_teardown)

    p = sub.add_parser("audit")
    p.add_argument("target")
    p.add_argument("--format", choices=("short", "long"), default="short")
    p.set_defaults(fn=cmd_audit)

    p = sub.add_parser("sfx-drone")
    p.add_argument("seconds", type=float)
    p.add_argument("--out", default="drone.wav")
    p.set_defaults(fn=cmd_sfx_drone)

    p = sub.add_parser("sfx-generate")
    p.add_argument("kind")
    p.add_argument("--duration", type=float, default=0.45)
    p.add_argument("--out")
    p.set_defaults(fn=cmd_sfx_generate)

    p = sub.add_parser("sfx-solve")
    p.add_argument("music")
    p.add_argument("events_json")
    p.add_argument("--target", type=float, default=3.5)
    p.add_argument("--cap", type=float, default=4.0)
    p.set_defaults(fn=cmd_sfx_solve)

    p = sub.add_parser("ship")
    p.add_argument("reel")
    p.add_argument("channel_key")
    p.add_argument("--title", required=True)
    p.add_argument("--description", required=True)
    p.add_argument("--format", choices=("short", "long"), default="short")
    p.add_argument("--media")
    p.add_argument("--channel-id")
    p.add_argument("--skip-qa", action="store_true")
    p.set_defaults(fn=cmd_ship)

    p = sub.add_parser("run")
    p.add_argument("--topic", required=True)
    p.add_argument("--slug")
    p.add_argument("--profile", choices=("STICKMAN", "TOON3D", "RICKS3D", "MOTION"), default="STICKMAN")
    p.add_argument("--engine")
    p.add_argument("--channel", default="redline")
    p.add_argument("--format", choices=("short", "long"), default="short")
    p.add_argument("--auto-ship", action="store_true")
    p.add_argument("--title")
    p.add_argument("--description")
    p.set_defaults(fn=cmd_run)

    p = sub.add_parser("build-3d")
    p.add_argument("slug")
    p.add_argument("--spec")
    p.add_argument("--channel", default="redline")
    p.add_argument("--render", action="store_true")
    p.add_argument("--force-voice", action="store_true")
    p.set_defaults(fn=cmd_build_3d)

    p = sub.add_parser("auto-3d")
    p.add_argument("--topic", required=True)
    p.add_argument("--slug")
    p.add_argument("--channel", default="redline")
    p.add_argument("--llm", choices=("cheap-llm", "openai", "gemini", "spec"), default="cheap-llm")
    p.add_argument("--spec")
    p.add_argument("--render", action="store_true")
    p.add_argument("--force-voice", action="store_true")
    p.set_defaults(fn=cmd_auto_3d)

    p = sub.add_parser("bot")
    p.add_argument("action_id")
    p.add_argument("payload")
    p.set_defaults(fn=cmd_bot)

    args = parser.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()

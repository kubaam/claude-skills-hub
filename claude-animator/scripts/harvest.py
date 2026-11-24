"""Harvest, repair, prune, and index animation/video skill kits for claude-animator.

Usage:
    python harvest.py                     # repair broken kits, clone missing repos, rebuild indexes
    python harvest.py --index-only        # only rebuild sources.md, index.json, and CATALOG.md
    python harvest.py --workers 8         # concurrent git clone workers (default: 8)
    python harvest.py --dry-run           # show pending repairs and clones without modifying disk

Standard library only. Safe for Windows UTF-8 paths and longpaths.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import random
import re
import shutil
import stat
import subprocess
import sys
import time

HOME = Path.home()
LIB = Path(os.environ.get("ANIMATOR_LIB", HOME / ".claude" / "animator-lib"))
VENDOR = Path(os.environ.get("ANIMATOR_VENDOR", HOME / ".claude" / "vendor"))
SKILL_ROOT = Path(__file__).resolve().parent.parent
REFS_DIR = SKILL_ROOT / "references"
FIND_MORE_DIR = Path(r"c:\Users\jakub\Desktop\FIND MORE")

MAX_MEDIA_BYTES = 30 * 1024 * 1024
MEDIA_SUFFIXES = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".wav", ".flv"}
SKIP_DIR_NAMES = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".next"}


@dataclass(frozen=True)
class RepoSpec:
    folder: str
    repo: str
    category: str
    summary: str
    repair: bool = False


# Truncated or partial downloads from FIND MORE to replace cleanly from GitHub
REPAIR_REPOS: tuple[RepoSpec, ...] = (
    RepoSpec(
        "stickman-video-director",
        "kaomei/stickman-video-director",
        "stickman",
        "20+ stickman video styles (A1-A8 & B1-B8) with voiceover, captions & SFX",
        repair=True,
    ),
    RepoSpec(
        "claude-video-2",
        "ItsssssJack/claude-video-2",
        "motion-graphics",
        "Claude Video 2.0: 21 studio motion-graphics looks, gallery, and HyperFrames rules",
        repair=True,
    ),
    RepoSpec(
        "anything2explainer",
        "Vincentwei1021/anything2explainer",
        "explainer",
        "Black-canvas Remotion explainer with TTS voiceover, subtitles, and chapter progress bar",
        repair=True,
    ),
)

HARVEST_REPOS: tuple[RepoSpec, ...] = (
    # 1. Stickman, 2D Hand-Drawn & Cartoon Story Engines
    RepoSpec("claude-animation-base", "JohnHeibel/ClaudeAnimationBase", "2d-cartoon", "p5.js + p5.brush hand-painted cartoons, 31 acted emotions"),
    RepoSpec("pdoom-video", "JohnHeibel/PDoomVideo", "2d-cartoon", "Opus 5.5 hand-painted code animation music video pipeline"),
    RepoSpec("huashu-art-motion", "alchaincyf/huashu-art-motion", "2d-cartoon", "35 art animation styles + 9 narration grammars in code"),
    RepoSpec("story-to-handdrawn-video", "gnipbao/story-to-handdrawn-video", "2d-cartoon", "Hand-drawn diary-comic story animation"),
    RepoSpec("reelmimic", "edenfunf/reelmimic", "2d-cartoon", "2D animation style & pacing cloning from reference video"),
    RepoSpec("line-art-animation", "JDhruv14/line-art-animation", "stickman", "Animated line-art SVG ink figures that walk and react + day/night cycle"),
    RepoSpec("buildwithhanif-animation", "buildwithhanif/claude-animation-skill", "2d-cartoon", "Hand-drawn 2D canvas animation, rig, watercolour pen, synthesized sound"),
    RepoSpec("doodle-anim", "feitangyuan/doodle-anim", "2d-cartoon", "Procedural hand-drawn character animation in 100% Canvas 2D & vanilla JS"),
    RepoSpec("story-animator", "deenukhan/story-animator", "2d-cartoon", "Narrated 2D animated story video in Remotion"),
    RepoSpec("krishnagoswami-stickman", "krishnagoswami52/stickman-skill", "stickman", "Cinematic stickman story videos in code with built-in AI voiceover"),
    RepoSpec("devassistant-stickman-shorts", "devassistant-io/claude-stickman-shorts", "stickman", "Stick figure history shorts in three.js + HyperFrames, 17 characters, 5 sets"),
    RepoSpec("stickman-story-reels", "sarthakrawool/stickman-story-reels", "stickman", "Animated stick-figure 1080x1920 reels with word-timed captions & SFX"),
    RepoSpec("rocketmandrey-stickman-director", "rocketmandrey/stickman-director", "stickman", "Stick-figure explainer video director"),
    RepoSpec("cartoon-shorts-skill", "Matteoikarieth96/cartoon-shorts-skill", "2d-cartoon", "9:16 animated cartoon shorts rendered with SVG + headless Chrome"),
    RepoSpec("skill-multik", "artemiimillier/skill-multik", "2d-cartoon", "Dense 9:16 cartoon explainer in Remotion, visual event on every word"),
    RepoSpec("artemiimillier-cartoon-skill", "artemiimillier/cartoon-skill", "2d-cartoon", "Word-driven vertical animated explainers with Remotion"),
    RepoSpec("cinecode", "zakariaf/cinecode", "2d-cartoon", "Animated short films made entirely by code: script, animation, score, render"),
    RepoSpec("claude-animation-studio", "i-afaqrashid/claude-animation-studio", "2d-cartoon", "Animated short films with code-drawn frames & code-synthesized music"),
    RepoSpec("story-handdrawn-remotion", "liangdabiao/story-handdrawn-remotion", "2d-cartoon", "3-stage text -> line-art -> color horizontal wipe reveal"),
    RepoSpec("hand-drawn-video-prompts", "kaomei/hand-drawn-video-prompts", "2d-cartoon", "Consistent 9:16 chibi storyboards, image prompts & animation prompts"),

    # 2. 3D Toon, Three.js, Voxel, Pixel & Stop-Motion Engines
    RepoSpec("pixelfx", "patch-gg/pixelfx", "pixel-stopmotion", "244 procedural pixel-art effects in code + Claude skill"),
    RepoSpec("pixel-studio", "MuhammadaliMS/pixel-studio", "pixel-stopmotion", "Dependency-free pixel-art video engine with physics & SFX in code"),
    RepoSpec("gary-pixel-diary", "garycaogan/gary-pixel-diary", "pixel-stopmotion", "Pixel character + dialogue box animation in HyperFrames"),
    RepoSpec("lemo-animi", "lemomo-ai/lemo-animi", "pixel-stopmotion", "Stop-motion shorts in 8 material styles moved frame-by-frame in code"),
    RepoSpec("lemo-wake", "lemomo-ai/lemo-wake", "pixel-stopmotion", "Seamless ~5s looping animation from still images"),
    RepoSpec("chrishkai-vinyl-3d", "ChrisHKAI/ChrisHKAI-Video", "3d-toon", "3D vinyl toy character short film made entirely in code"),
    RepoSpec("shorts-animados-3d", "luispablovillasenor-afk/shorts-animados-claude", "3d-toon", "2D cartoon characters in a 3D world with Three.js + Remotion"),
    RepoSpec("vuxxe-cartoon-3d-short", "VUXXE/cartoon-3d-short", "3d-toon", "2D characters in 3D world + Polyfork 3D assets"),
    RepoSpec("siddique-3d-video-studio", "codewithsiddique-04/3d-video-studio", "3d-toon", "3D animated cartoon Shorts in three.js with stage review gates"),
    RepoSpec("fahniazz-shorts-skills", "fahniazz/claude-shorts-skills", "3d-toon", "3D cartoon story shorts, word-synced captions & Minecraft short scripts"),
    RepoSpec("beta-toon-studio", "BetaVersionHQ/beta-version-toon-studio", "3d-toon", "9:16 animated cartoon shorts in Blender"),
    RepoSpec("beta-blox-studio", "BetaVersionHQ/beta-version-blox-studio", "3d-toon", "9:16 blocky 3D animated shorts in Blender"),
    RepoSpec("el4cteo-blender-skills", "EL4CTEO/blender-skills", "3d-toon", "Professional Blender 5.3 workflows: modeling, UVs, PBR, rigging, animation, QA"),
    RepoSpec("espaco-em-codigo", "paullabs/espaco-em-codigo", "3d-toon", "3D space & science studio in Three.js with cinema camera & frame QA"),

    # 3. GTA 6, Channel-Specific & Explainer / Diagram / Manim Engines
    RepoSpec("gta-components", "echris6/gta-components", "explainer", "126 GTA video components in code: HUDs, wheels, maps, counters, comparison splits"),
    RepoSpec("youtube-ai-motion-graphics", "sirioberati/YouTube-AI-Motion-Graphics", "explainer", "74 animated HTML explainer boards: charts, diagrams, Venn, timeline, heatmap"),
    RepoSpec("manim-skill", "adithya-s-k/manim_skill", "explainer", "3Blue1Brown style mathematical and science animations with Manim"),
    RepoSpec("3brown1blue", "AmitSubhash/3brown1blue", "explainer", "First-principles Manim skill with 21 rule files"),
    RepoSpec("iart-manim-skills", "iart-ai/manim-skills", "explainer", "Manim equation, plot, and 3Blue1Brown-style explainer skills"),
    RepoSpec("wallstreet-explainer", "HeyChengC/wallstreet-explainer", "explainer", "Wall Street finance/tech investigative explainer short design"),
    RepoSpec("cinematic-skill", "Moh4696/cinematic-skill", "explainer", "Narrated cinematic films with one continuous camera over photos, maps & cards"),
    RepoSpec("parallax-doc", "sanskarprajapati/parallax-doc", "explainer", "Cinematic one-camera history documentaries with layered 2.5D plates"),
    RepoSpec("nikola-hand-drawn-explainer", "hi-nikola/hand-drawn-explainer-video-nikola", "explainer", "Stroke-by-stroke hand-drawn knowledge explainer"),
    RepoSpec("blueprint-animation", "moguzbulbul/blueprint-animation", "explainer", "Step-by-step animated blueprint drawing explainer"),
    RepoSpec("dashi-animationstyle", "chuspeeism/dashi-animationstyle", "explainer", "7 visual styles of code-drawn HTML/Canvas explainer animation"),
    RepoSpec("khan-explainer", "haiderfarooq3/khan-explainer", "explainer", "Khan Academy style pen-drawing explainer timed to voice"),
    RepoSpec("paper-reel", "haiderfarooq3/paper-reel", "explainer", "Faceless 9:16 cut-paper explainer reels"),
    RepoSpec("papercut-explainer", "0xS4N4TG/papercut-explainer", "explainer", "9 agent skills + Remotion cut-paper explainer library"),
    RepoSpec("pasteup", "tmoody1973/pasteup", "explainer", "Halftone paper-collage stop-motion in code"),
    RepoSpec("busybee-animated-explainer", "BusyBee3333/animated-explainer-skills", "explainer", "Kurzgesagt-quality single-HTML GSAP explainer + overlap auditor"),
    RepoSpec("whiteboard-video-skill", "Matteoikarieth96/whiteboard-video-skill", "explainer", "Hand-drawn whiteboard explainer with voice-over and captions"),
    RepoSpec("paper2video-threejs", "SunandBean/paper2video", "explainer", "arXiv paper to fact-checked Three.js explainer video"),
    RepoSpec("lanshu-arch-diagram", "cclank/lanshu-animated-architecture-diagram", "explainer", "Hand-drawn animated architecture diagrams"),
    RepoSpec("live-panel-skill", "ythx-101/live-panel-skill", "explainer", "JSON/Excalidraw to animated architecture diagram"),

    # 4. Motion Graphics, Style Libraries, Camera Direction & Anti-Slop QA Engines
    RepoSpec("onetake", "feitangyuan/onetake", "motion-graphics", "Continuous-camera motion films that never cut to a slide + continuity oracle"),
    RepoSpec("mg-styles-15", "Vincentwei1021/mg-styles-15", "motion-graphics", "15 Opus 5.5 motion design styles with full code and prompts"),
    RepoSpec("reanimate", "NiazMorshed2007/reanimate", "qa-direction", "Frame-by-frame animation reverse-engineering & motion verification"),
    RepoSpec("iart-motion-skills", "iart-ai/motion-skills", "motion-graphics", "56 open-source skills in 19 packs: kinetic type, data-viz, explainers, WebGL, Reels"),
    RepoSpec("iart-js-animation", "iart-ai/javascript-animation-skills", "motion-graphics", "Opus 5.5-style frame-by-frame JS canvas animation + synthesized soundtrack"),
    RepoSpec("iart-motion-design", "iart-ai/motion-design-skills", "motion-graphics", "Motion timing, typography, color, composition, Remotion skills"),
    RepoSpec("iart-data-animation", "iart-ai/data-animation-skills", "motion-graphics", "CSV to animated charts with exact numbers on every frame"),
    RepoSpec("iart-map-animation", "iart-ai/map-animation-skills", "motion-graphics", "Animated routes, zoom-to-location, and data maps"),
    RepoSpec("iart-kinetic-typography", "iart-ai/kinetic-typography-skills", "motion-graphics", "Beat-synced animated typography for social, titles, and lyrics"),
    RepoSpec("iart-tiktok-video", "iart-ai/tiktok-video-skills", "motion-graphics", "Short-form retention & swipe-proof hook engineering"),
    RepoSpec("iart-text-message-video", "iart-ai/text-message-video-skills", "motion-graphics", "Scroll-stopping iMessage/WhatsApp/SMS conversation videos"),
    RepoSpec("motionmaxxing", "Tejashmakwana/motionmaxxing", "qa-direction", "Anti-slop motion graphics QA and designer polish"),
    RepoSpec("vibe-motion-skills", "vibe-motion/skills", "motion-graphics", "Tested end-to-end 4/4 motion skills with sound"),
    RepoSpec("code-animation-prompts", "XiaoyeCodes/code-animation-prompts", "styles-catalog", "341 code animation style prompts + 196 stills + HTML video renderer"),
    RepoSpec("barty-motion-graphics", "Barty-Bart/motion-graphics", "motion-graphics", "Tested end-to-end 4/4 motion-graphics skill"),
    RepoSpec("motion-video-kit", "echris6/motion-video-kit", "qa-direction", "Independent critic loop, 28 launch film principles, sound design, Three.js"),
    RepoSpec("opus-video-prompts", "joeseesun/opus-video-prompts", "styles-catalog", "54 cases & copy-ready prompts of Opus 5.5 code-rendered videos"),
    RepoSpec("rossark-motion-skill", "rossark0/rossark-motion-skill", "motion-graphics", "SVG into 60fps animation: live faces, full-body acting, whole scenes"),
    RepoSpec("claude-motion-design", "howseen-ai/claude-motion-design", "motion-graphics", "Pure code HTML + Playwright + FFmpeg motion design"),
    RepoSpec("genjutsu", "AThevon/genjutsu", "qa-direction", "Creative coding motion & anti-AI-slop interaction thesis"),
    RepoSpec("charlie-motion-graphics", "charlie947/motion-graphics-skills", "motion-graphics", "13 Claude Code skills for launch-grade code-only motion graphics"),
    RepoSpec("opus-video-skills", "tuzhechen2005/opus-video-skills", "styles-catalog", "Every frame & note generated in code, one skill per style"),
    RepoSpec("code-video-showcase", "Moessif/code-video-showcase", "motion-graphics", "HTML/Canvas/SVG/Three.js + Python numpy/scipy score + FFmpeg"),
    RepoSpec("kinetograph", "0xS4N4TG/kinetograph", "motion-graphics", "Fast programmatic video engine made for agents"),
    RepoSpec("product-launch-motion", "AbubakrChan/product-launch-motion", "motion-graphics", "Word-locked camera motion, springs, 60fps motion blur, broadcast loudness"),
    RepoSpec("riso-windowseat", "sevenevesai/riso-windowseat", "styles-catalog", "Procedural risograph films in single HTML files"),
    RepoSpec("opus-86-styles", "GODGOD126/opus-5-5-86-styles-in-motion", "styles-catalog", "86 visual styles for code-driven explainer animations"),
    RepoSpec("brief2mp4", "qualixar/brief2mp4", "styles-catalog", "Brief to checked MP4 across 82 art forms, talking characters, 3D & explainers"),
    RepoSpec("hugh-motion-kit", "hughminhphan/motion-kit", "qa-direction", "Curves per move, timing from distance, reactions not staggers"),
    RepoSpec("rajaska-motion-craft", "RajaskaJanuardani/motion-craft", "styles-catalog", "43 styles, C1 spline camera, seamless transitions, 48kHz procedural audio"),
    RepoSpec("reverse-video", "kelano86/reverse-video", "qa-direction", "Local video deconstruction: script, pacing, cuts, captions, animation, colour, sound"),
)


def _handle_remove_readonly(func, path: str, _exc: object) -> None:
    os.chmod(path, stat.S_IWRITE)
    func(path)


def safe_rmtree(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path, onexc=_handle_remove_readonly)


def prune_repo(target: Path) -> tuple[int, int]:
    """Strip .git metadata and oversized demo videos (>30 MB) to keep library lean."""
    safe_rmtree(target / ".git")
    removed_files = 0
    saved_bytes = 0
    for p in target.rglob("*"):
        if not p.is_file():
            continue
        if p.suffix.lower() in MEDIA_SUFFIXES:
            try:
                sz = p.stat().st_size
                if sz > MAX_MEDIA_BYTES:
                    p.unlink()
                    removed_files += 1
                    saved_bytes += sz
            except OSError:
                pass
    return removed_files, saved_bytes


def clone_one(spec: RepoSpec, *, force_repair: bool = False) -> dict[str, object]:
    target = LIB / spec.folder
    if target.exists() and not (spec.repair and force_repair):
        return {"folder": spec.folder, "repo": spec.repo, "status": "exists"}

    staging = LIB / f"._tmp_{spec.folder}"
    safe_rmtree(staging)
    url = f"https://github.com/{spec.repo}.git"
    env = {
        **os.environ,
        "GIT_TERMINAL_PROMPT": "0",
        "GCM_INTERACTIVE": "never",
    }
    last_err = ""
    for attempt in range(3):
        if attempt > 0:
            time.sleep(1.5 * attempt + random.uniform(0.2, 0.8))
        safe_rmtree(staging)
        cmd = [
            "git",
            "-c",
            "core.longpaths=true",
            "clone",
            "--depth",
            "1",
            "--single-branch",
            "--filter=blob:none",
            "--no-checkout",
            url,
            str(staging),
        ]
        try:
            proc = subprocess.run(
                cmd,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=180,
                check=False,
            )
            if proc.returncode == 0 and staging.exists():
                sp = subprocess.run(
                    [
                        "git", "-C", str(staging), "sparse-checkout", "set", "--no-cone",
                        "/*",
                        "!*.mp4", "!*.mov", "!*.webm", "!*.mkv", "!*.avi",
                        "!*.gif", "!*.png", "!*.jpg", "!*.jpeg", "!*.webp",
                        "!*.wav", "!*.mp3", "!*.flac", "!*.ogg",
                        "!*.ttf", "!*.otf", "!*.woff", "!*.woff2",
                        "!*.zip", "!*.tar", "!*.gz", "!*.pdf", "!*.blend",
                        "!/vendor/",
                    ],
                    env=env, capture_output=True, text=True, encoding="utf-8", errors="replace",
                    timeout=30, check=False,
                )
                co = subprocess.run(
                    ["git", "-C", str(staging), "-c", "core.longpaths=true", "checkout"],
                    env=env, capture_output=True, text=True, encoding="utf-8", errors="replace",
                    timeout=180, check=False,
                )
                if sp.returncode == 0 and co.returncode == 0:
                    removed, saved = prune_repo(staging)
                    if target.exists():
                        safe_rmtree(target)
                    staging.rename(target)
                    return {
                        "folder": spec.folder,
                        "repo": spec.repo,
                        "status": "repaired" if spec.repair else "cloned",
                        "pruned_media": removed,
                        "saved_mb": round(saved / (1024 * 1024), 1),
                    }
                proc = co if co.returncode != 0 else sp
            last_err = (proc.stderr or proc.stdout).strip().splitlines()[-1] if (proc.stderr or proc.stdout) else f"rc={proc.returncode}"
            if "Repository not found" in last_err or "not found" in last_err.lower():
                break
        except subprocess.TimeoutExpired:
            last_err = "timeout after 180s"
        except OSError as exc:
            last_err = str(exc)

    safe_rmtree(staging)
    return {"folder": spec.folder, "repo": spec.repo, "status": "failed", "error": last_err}


def parse_markdown_summary(path: Path) -> tuple[str | None, str]:
    """Extract frontmatter name/description or first heading + lead paragraph."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None, ""

    name: str | None = None
    desc = ""
    fm_match = re.match(r"\A\ufeff?---\r?\n(.*?)\r?\n---", text, re.DOTALL)
    if fm_match:
        fm = fm_match.group(1)
        nm = re.search(r'(?m)^name:\s*"?([^"\r\n]+?)"?\s*$', fm)
        if nm:
            name = nm.group(1).strip()
        folded = re.search(r"(?ms)^description:\s*>-?\s*\r?\n((?:[ \t]+.*?(?:\r?\n|\Z))+)", fm)
        if folded:
            desc = " ".join(line.strip() for line in folded.group(1).splitlines() if line.strip())
        else:
            dm = re.search(r"(?m)^description:\s*(.+)$", fm)
            if dm:
                desc = dm.group(1).strip().strip('"').strip("'")

    if not desc:
        body = text[fm_match.end() :] if fm_match else text
        for line in body.splitlines():
            clean = line.strip()
            if not clean or clean.startswith("#") or clean.startswith("<") or clean.startswith("---") or clean.startswith("!["):
                continue
            desc = re.sub(r"\s+", " ", clean)
            break

    return name, desc[:260]


def iter_kit_docs(root: Path) -> list[Path]:
    """Walk kit directory while skipping node_modules, .git, and venvs."""
    hits: list[Path] = []
    for cur_root, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIR_NAMES and not d.startswith("._"))
        for fname in sorted(files):
            lower = fname.lower()
            if lower in {"skill.md", "style.md", "claude.md", "agents.md", "master-prompt.md"}:
                hits.append(Path(cur_root) / fname)
    return hits


def build_indexes() -> dict[str, object]:
    """Scan LIB and VENDOR and write references/sources.md, references/index.json, and FIND MORE/CATALOG.md."""
    REFS_DIR.mkdir(parents=True, exist_ok=True)

    spec_by_folder: dict[str, RepoSpec] = {s.folder: s for s in (*REPAIR_REPOS, *HARVEST_REPOS)}
    kits: list[dict[str, object]] = []
    skills: list[dict[str, object]] = []
    styles: list[dict[str, object]] = []
    prompts: list[dict[str, object]] = []

    sources_lines: list[str] = [
        "# Complete `animator-lib` & `vendor` Knowledge Index (generated)",
        "",
        "Run `python ~/.claude/skills/claude-animator/scripts/animator.py search <query>` to query this catalog.",
        "",
    ]

    scan_roots: list[tuple[str, Path]] = [("lib", LIB), ("vendor", VENDOR)]
    for source_kind, base_dir in scan_roots:
        if not base_dir.is_dir():
            continue
        for entry in sorted(base_dir.iterdir(), key=lambda p: p.name.lower()):
            if not entry.is_dir() or entry.name.startswith("."):
                continue
            if entry.name == "_prompts":
                sources_lines.append("## Prompt Packs (`_prompts/*.md`)")
                for pf in sorted(entry.glob("*.md")):
                    _, summary = parse_markdown_summary(pf)
                    rel = f"_prompts/{pf.name}"
                    prompts.append({"name": pf.stem, "path": str(pf), "rel": rel, "summary": summary})
                    sources_lines.append(f"- `{rel}` [{pf.stat().st_size}B] {summary}")
                sources_lines.append("")
                continue
            if source_kind == "vendor" and entry.name.endswith("-venv"):
                continue

            docs = iter_kit_docs(entry)
            skill_docs = [d for d in docs if d.name.lower() == "skill.md"]
            style_docs = [d for d in docs if d.name.lower() == "style.md"]
            meta_docs = [d for d in docs if d.name.lower() in {"claude.md", "agents.md", "master-prompt.md"}]

            readme_path = next((p for p in (entry / "README.md", entry / "README.en.md") if p.is_file()), None)
            if not readme_path:
                for p in entry.rglob("README.md"):
                    if not any(part in SKIP_DIR_NAMES for part in p.parts):
                        readme_path = p
                        break

            spec = spec_by_folder.get(entry.name)
            kit_summary = spec.summary if spec else ""
            if not kit_summary and readme_path:
                _, kit_summary = parse_markdown_summary(readme_path)

            kit_rec: dict[str, object] = {
                "name": entry.name,
                "source": source_kind,
                "category": spec.category if spec else ("vendor" if source_kind == "vendor" else "core-kit"),
                "repo": spec.repo if spec else "",
                "path": str(entry),
                "summary": kit_summary,
                "skill_count": len(skill_docs),
                "style_count": len(style_docs),
            }
            kits.append(kit_rec)

            sources_lines.append(f"## {entry.name} ({source_kind}, {len(skill_docs)} SKILL / {len(style_docs)} STYLE)")
            if kit_summary:
                sources_lines.append(f"_{kit_summary}_")

            for sd in skill_docs:
                sname, sdesc = parse_markdown_summary(sd)
                rel = sd.relative_to(base_dir).as_posix()
                skills.append({
                    "kit": entry.name,
                    "source": source_kind,
                    "name": sname or sd.parent.name,
                    "description": sdesc,
                    "path": str(sd),
                    "rel": rel,
                    "bytes": sd.stat().st_size,
                })
                sources_lines.append(f"- `{rel}` [{sd.stat().st_size}B] {sdesc}")

            for st in style_docs:
                stname, stdesc = parse_markdown_summary(st)
                rel = st.relative_to(base_dir).as_posix()
                styles.append({
                    "kit": entry.name,
                    "source": source_kind,
                    "name": stname or st.parent.name,
                    "description": stdesc,
                    "path": str(st),
                    "rel": rel,
                })
                sources_lines.append(f"- `{rel}` [STYLE] {stdesc}")

            if not skill_docs:
                for md in meta_docs:
                    _, mdesc = parse_markdown_summary(md)
                    rel = md.relative_to(base_dir).as_posix()
                    sources_lines.append(f"- `{rel}` [{md.stat().st_size}B] {mdesc}")
                if not meta_docs and readme_path:
                    rel = readme_path.relative_to(base_dir).as_posix()
                    sources_lines.append(f"- `{rel}` [README] {kit_summary}")

            sources_lines.append("")

    # Also detect prompt collections or named style JSON catalogs inside code-animation-prompts / opus-86-styles / animation-styles
    style_files = 0
    for special in ("animation-styles", "code-animation-prompts", "opus-86-styles", "mg-styles-15", "stickman-video-director", "claude-video-2"):
        sp = LIB / special
        if sp.is_dir():
            style_files += sum(1 for _ in sp.rglob("*.md"))

    index_payload: dict[str, object] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "counts": {
            "kits": len(kits),
            "lib_kits": sum(1 for k in kits if k["source"] == "lib"),
            "vendor_kits": sum(1 for k in kits if k["source"] == "vendor"),
            "skills": len(skills),
            "styles": len(styles),
            "prompts": len(prompts),
            "style_reference_docs": style_files,
        },
        "kits": kits,
        "skills": skills,
        "styles": styles,
        "prompts": prompts,
    }

    (REFS_DIR / "sources.md").write_text("\n".join(sources_lines), encoding="utf-8")
    (REFS_DIR / "index.json").write_text(json.dumps(index_payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # Write human-readable workspace catalog
    if FIND_MORE_DIR.is_dir():
        cat_lines = [
            "# Animation & Video Skills Mega-Catalog",
            "",
            f"- **Total Kits (`animator-lib` + `vendor`)**: {len(kits)} ({index_payload['counts']['lib_kits']} in `~/.claude/animator-lib`, {index_payload['counts']['vendor_kits']} in `~/.claude/vendor`)",
            f"- **Total `SKILL.md` Files**: {len(skills)}",
            f"- **Total `STYLE.md` Files**: {len(styles)}",
            f"- **Total Prompt Packs (`_prompts/`)**: {len(prompts)}",
            "",
            "| Kit | Source | Category | Repo | SKILLs | Summary |",
            "|---|---|---|---|---:|---|",
        ]
        for k in kits:
            repo_col = f"[{k['repo']}](https://github.com/{k['repo']})" if k["repo"] else "-"
            summary_col = str(k["summary"]).replace("|", "/").replace("\n", " ")[:120]
            cat_lines.append(
                f"| `{k['name']}` | {k['source']} | {k['category']} | {repo_col} | {k['skill_count']} | {summary_col} |"
            )
        (FIND_MORE_DIR / "CATALOG.md").write_text("\n".join(cat_lines) + "\n", encoding="utf-8")

    return index_payload["counts"]  # type: ignore[return-value]


def main() -> None:
    parser = argparse.ArgumentParser(description="Harvest animation skill kits and build claude-animator indexes.")
    parser.add_argument("--index-only", action="store_true", help="Skip cloning; rebuild sources.md, index.json, and CATALOG.md")
    parser.add_argument("--workers", type=int, default=8, help="Concurrent git clone workers (default: 8)")
    parser.add_argument("--no-repair", action="store_true", help="Do not replace existing repair target directories")
    parser.add_argument("--dry-run", action="store_true", help="List pending repairs and clones without touching disk")
    args = parser.parse_args()

    LIB.mkdir(parents=True, exist_ok=True)
    all_specs = list(REPAIR_REPOS) + list(HARVEST_REPOS)

    if args.dry_run:
        for s in all_specs:
            exists = (LIB / s.folder).exists()
            action = "REPAIR" if (s.repair and not args.no_repair) else ("SKIP" if exists else "CLONE")
            print(f"{action:6s} {s.folder:32s} <- {s.repo}")
        return

    if not args.index_only:
        pending = [s for s in all_specs if (s.repair and not args.no_repair) or not (LIB / s.folder).exists()]
        print(f"Harvesting {len(pending)} repo(s) into {LIB} with {args.workers} workers...")
        results: list[dict[str, object]] = []
        with ThreadPoolExecutor(max_workers=max(1, min(args.workers, 12))) as pool:
            futs = {pool.submit(clone_one, s, force_repair=not args.no_repair): s for s in pending}
            for fut in as_completed(futs):
                res = fut.result()
                results.append(res)
                status = str(res["status"])
                extra = f" ({res.get('error', '')})" if status == "failed" else ""
                print(f"  [{status.upper()}] {res['folder']} <- {res['repo']}{extra}", flush=True)

        cloned = sum(1 for r in results if r["status"] in {"cloned", "repaired"})
        failed = [r for r in results if r["status"] == "failed"]
        print(f"Harvest complete: {cloned} cloned/repaired, {len(failed)} failed.")
        if failed:
            for f in failed:
                print(f"  FAIL: {f['folder']} ({f['repo']}): {f.get('error')}", file=sys.stderr)

    counts = build_indexes()
    print("Indexes built:", json.dumps(counts))


if __name__ == "__main__":
    main()

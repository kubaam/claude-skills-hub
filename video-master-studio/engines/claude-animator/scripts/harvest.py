"""Harvest, repair, prune, and deep-index animation/video skill kits for claude-animator.

Usage:
    python harvest.py                     # repair/update runtime kits, clone missing repos, rebuild indexes
    python harvest.py --index-only        # only rebuild sources.md, index.json, and CATALOG.md
    python harvest.py --workers 6         # concurrent git clone workers (default: 6)
    python harvest.py --dry-run           # show pending repairs and clones without modifying disk

Standard library only. Safe for Windows UTF-8 paths and longpaths.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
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
SKIP_DIR_NAMES = {
    ".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".next",
    ".github", "ISSUE_TEMPLATE",
}
BOILERPLATE_MD_NAMES = {
    "changelog.md", "changelog.zh-cn.md", "contributing.md", "code_of_conduct.md",
    "security.md", "third_party_notices.md", "license.md", "notice.md",
    "pull_request_template.md", "readme.zh-cn.md", "readme.ja.md", "readme.ko.md",
    "readme.fr.md", "readme.pt-br.md", "readme.tr.md", "readme.id.md",
}


@dataclass(frozen=True)
class RepoSpec:
    folder: str
    repo: str
    category: str
    summary: str
    repair: bool = False
    keep_runtime_assets: bool = False


REPAIR_REPOS: tuple[RepoSpec, ...] = (
    RepoSpec(
        "stickman-video-director",
        "kaomei/stickman-video-director",
        "stickman",
        "20+ stickman video styles (A1-A8 & B1-B8) with voiceover, captions & SFX",
        repair=True,
        keep_runtime_assets=True,
    ),
    RepoSpec(
        "claude-video-2",
        "ItsssssJack/claude-video-2",
        "motion-graphics",
        "Claude Video 2.0: 21 studio motion-graphics looks, gallery, and HyperFrames rules",
        repair=False,
    ),
    RepoSpec(
        "anything2explainer",
        "Vincentwei1021/anything2explainer",
        "explainer",
        "Black-canvas Remotion explainer with TTS voiceover, subtitles, and chapter progress bar",
        repair=False,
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

    # 5. Extended Catalog Harvest (awesome-claude-video-skills + awesome-video-skills)
    RepoSpec("hyperframes-official", "heygen-com/hyperframes", "motion-graphics", "Official HyperFrames HTML-to-MP4 engine and 20 agent skills"),
    RepoSpec("openmontage", "OpenMontageInc/OpenMontage", "motion-graphics", "12 agentic production pipelines, 100+ tools, 700+ skill and production-knowledge files"),
    RepoSpec("hypit", "hypit-ai/hypit", "editing", "Clone viral video structure, swap B-roll, words & ship variants"),
    RepoSpec("openmotion", "nexu-io/openmotion", "motion-graphics", "Turn reference videos into editable motion graphics with brand kits"),
    RepoSpec("lottie-skill", "diffusionstudio/lottie", "motion-graphics", "Generate production-ready Lottie animations with coding agents"),
    RepoSpec("firered-openstoryline", "FireRedTeam/FireRed-OpenStoryline", "editing", "Intention-driven AI video editing agent"),
    RepoSpec("narrator-ai-skill", "NarratorAI-Studio/narrator-ai-cli-skill", "explainer", "Narrator AI explainer skill wrapping narrator-ai-cli"),
    RepoSpec("chengfeng-videocut", "Agentchengfeng/chengfeng-videocut-skills", "editing", "Claude Code Skills video editing agent"),
    RepoSpec("lanshu-presenter", "cclank/lanshu-create-ai-presenter-video", "avatar", "Verified AI presenter videos from script + authorized image"),
    RepoSpec("pixel2motion", "nolangz/pixel2motion", "motion-graphics", "Turn raster logos into smooth SVG animation & MP4 previews"),
    RepoSpec("screenwriting-skills", "jtydhr88/screenwriting-skills", "qa-direction", "Screenwriting, dramaturgy and episodic script skills"),
    RepoSpec("gif-factory", "WoYun520/gif-factory", "pixel-stopmotion", "Pixel, mascot, clay and lenticular animated GIF skill"),
    RepoSpec("anidoodle", "alexgreensh/anidoodle", "2d-cartoon", "Code-drawn illustrations, loops, launch videos & scored films"),
    RepoSpec("gbro-collage-broll", "pyang5166/gbro-collage-broll", "explainer", "Editorial halftone paper-collage B-roll with 3-gate QA"),
    RepoSpec("baocut", "JimLiu/baocut", "editing", "AI video agent with editable timeline, subtitles & cuts"),
    RepoSpec("pireel", "pireel/pireel", "editing", "Open-source video editor MCP with captions, cuts, B-roll & NLE export"),
    RepoSpec("reelbench-skills", "eternityspring/reelbench-skills", "qa-direction", "AI video benchmarks, learning notes & tooling skills"),
    RepoSpec("claude-video-effects-51", "Vibha-Ramprakash/claude-video-effects", "editing", "51 talking-head video effects, face tracking & behind-head layers"),
    RepoSpec("adu-motion-video", "adunext/adu-motion-video", "motion-graphics", "Code-level motion templates in .motion format for explainers"),
    RepoSpec("guizang-product-video", "op7418/guizang-product-video-skill", "motion-graphics", "Product update promos reusing real UI components + SFX"),
    RepoSpec("cartcut", "cartesiancs/cartcut", "editing", "Open-source AI agent video editor"),
    RepoSpec("mortiflix-oss", "GTKottman/mortiflix-oss", "motion-graphics", "Step-by-step local motion design studio"),
    RepoSpec("ghost-editor", "kurbaitaev/ghost-editor", "editing", "Raw talking-head clip to finished reel across 19 styles"),
    RepoSpec("video-recap-skills", "zenstory-ai/video-recap-skills", "editing", "Narrated video recap cutting, commentary & mix"),
    RepoSpec("vvv-templates", "actionow-ai/vvv", "motion-graphics", "Reusable editable video templates for 25+ coding agents"),
    RepoSpec("heygen-skills", "heygen-com/skills", "avatar", "HeyGen avatar & video production skills"),
    RepoSpec("chaojifeng-video-design", "mileson/chaojifeng-video-design", "qa-direction", "Storyline, storyboard, audio-visual pacing & delivery QA skill"),
    RepoSpec("viralforge", "fendouai/ViralForge", "qa-direction", "Deconstruct viral scripts, replicate structures & export variants"),
    RepoSpec("ai-video-marker", "Lanqiao-Luca/ai-video-marker", "2d-cartoon", "Pixel animation, comic shorts, storyboards & Python examples"),
    RepoSpec("hyperframes-motion-director", "geekjourneyx/hyperframes-motion-director", "motion-graphics", "HyperFrames motion-video director from articles, products & sites"),
    RepoSpec("seecut", "YeJe-cpu/SeeCut", "editing", "Self-watching talking-head/avatar auto-editor"),
    RepoSpec("wshuyi-remotion-skill", "wshuyi/remotion-video-skill", "motion-graphics", "Tested 4/4 Remotion programmatic video skill"),
    RepoSpec("take-one", "talsiach/take-one", "motion-graphics", "One-line launch videos, ads & music videos"),
    RepoSpec("mixamo-llm-mocap", "squall01337/mixamo-llm-mocap", "3d-toon", "Video to Mixamo-rig 3D character animation in Blender"),
    RepoSpec("motlab", "staryone/motlab", "motion-graphics", "Canvas scenes rendered with WebCodecs in headless Chrome + review viewer"),
    RepoSpec("xilo-opus-video", "Kianzzz/xilo-opus-video", "styles-catalog", "3-concept preview + frame-by-frame Canvas/WebGL/Three.js/Remotion render"),
    RepoSpec("paper-collage-ad", "Jane-xiaoer/paper-collage-ad-codex", "explainer", "Paper-cut collage ad production workflow"),
    RepoSpec("aaitor-video-studio", "aaitor/skill-video-studio", "motion-graphics", "Real browser capture, branded composition & local render"),
    RepoSpec("agent-storyboard", "Yuuhann1999/agent-storyboard", "qa-direction", "Local-first MCP storyboard workbench for agents"),
    RepoSpec("claude-youtube-editor", "hassancs91/claude-youtube-editor", "editing", "Talking-head cuts, visuals, voice, SFX & thumbnails"),
    RepoSpec("claude-faceless-shorts-creator", "hassancs91/claude-faceless-shorts-creator", "stickman", "Faceless YouTube Shorts factory with TSX Remotion visuals & SFX"),
    RepoSpec("archscribe", "lazypay/Archscribe", "explainer", "Hand-drawn dark-background animated architecture & process diagrams"),
    RepoSpec("eian-riso-broll", "YIAN6557/eian-riso-broll", "explainer", "Two-tone risograph 1080x1920 info-animation B-roll"),
    RepoSpec("vox-ai-motion-graphics", "Anil-matcha/vox-ai-motion-graphics-generator", "explainer", "Vox-style paper-collage explainer / motion graphics workflow"),
    RepoSpec("mathlens-manim", "shuyicc/MathLens", "explainer", "Math problem analysis to Manim narrated explainer"),
    RepoSpec("creator-generalist", "codepawl/creator-generalist", "3d-toon", "2D and 3D creative production skills for AI agents"),
    RepoSpec("showtime-studio", "FavioVazquez/showtime", "motion-graphics", "Local video studio directed from one-sentence briefs"),
    RepoSpec("capsule-cinema", "JuneYaooo/capsule-cinema", "motion-graphics", "Turn video recipes into reusable templates"),
    RepoSpec("vox-collage-broll", "MegaTroll222/VOX-COLLAGE-BROLL", "explainer", "English paper-collage explainer B-roll workflow"),
    RepoSpec("editor-pro-max", "Hainrixz/editor-pro-max", "editing", "Remotion natural-language editor with 25 components"),
    RepoSpec("director-skills", "kangarooking/director-skills", "qa-direction", "AI video director skills suite"),
    RepoSpec("vocaloid-mv-pipeline", "EGSECDA/vocaloid-style-mv-pipeline", "2d-cartoon", "Deterministic Canvas2D/WebGL2 hand-drawn lyric music videos"),
    RepoSpec("hyperframes-community-skills", "heygen-com/hyperframes-community-skills", "motion-graphics", "Community skills for specialized HyperFrames workflows"),
    RepoSpec("xianxia-director", "liyue-aigc/xianxia-cinematic-video-director", "qa-direction", "Xianxia storyboard, camera movement & continuity rules"),
    RepoSpec("claude-mv-skill", "Joker-chichi/claude-mv-skill", "2d-cartoon", "Hand-painted animation & lyric music videos"),
    RepoSpec("erduo-broll-loop", "erduo1998-cell/erduo-broll-loop-engineering", "explainer", "SRT-driven dual HyperFrames/Remotion B-roll router + 152 Shotcraft cards"),
    RepoSpec("remotion-cuongit", "Cuongyd196/remotion-cuongit-template", "explainer", "9:16 Remotion templates for explainers, GitHub promos & A/B comparisons"),
    RepoSpec("ruic-motion-reel", "HRuiCcc/RuiC-motion-reel", "motion-graphics", "BPM-synced 1080p promos with 3D point clouds & screen-print shaders"),
    RepoSpec("liam-remotion-mg", "Liamrjohnston/remotion-motion-graphics-skill", "motion-graphics", "Production Remotion motion graphics skills"),
    RepoSpec("music-mv-code", "Win-Hao/music-mv", "2d-cartoon", "Code-drawn music videos: song analysis -> character -> storyboard -> render"),
    RepoSpec("hype-claude-motion-47", "Hype-yolo/claude-motion-skill", "motion-graphics", "47 open-source motion cases, editable scenes & MP4 export"),
    RepoSpec("unclejobs-motion-video", "unclejobs-ai/motion-video-skill", "motion-graphics", "7 stage gates for 15-90s Remotion/HyperFrames promo & character videos"),
    RepoSpec("derek-motion-96", "derek-zhuolin/motion-skill", "motion-graphics", "Script/voice-driven motion graphics with 96 motion studies"),
    RepoSpec("subtle-captions-26", "0xpratzyy/subtle", "editing", "26 local animated caption and beat-synced lyric video styles"),
    RepoSpec("runesleo-video-kit", "runesleo/claude-video-kit", "explainer", "Brief/script -> review receipt -> narrated 9:16 Remotion explainer"),
    RepoSpec("remotion-kickstart", "jhartquist/claude-remotion-kickstart", "motion-graphics", "Programmatic Remotion video kickstart"),
    RepoSpec("map-motion-12", "SpaceZephyr/map-motion", "explainer", "12 animated map & route flight video styles"),
    RepoSpec("kalem-multi-engine", "leodavincs/kalem", "motion-graphics", "Multi-engine router per scene (Paper.js, PixiJS, HyperFrames, Three.js)"),
    RepoSpec("heditor", "pycodebr/heditor", "editing", "Creative vertical 9:16 editing with named HyperFrames styles"),
    RepoSpec("mattypark-mg", "mattypark/Motion-graphics-skill", "motion-graphics", "Plan, animate, edit, caption & sound-design locally"),
    RepoSpec("iart-web-animation", "iart-ai/web-animation-skills", "motion-graphics", "GSAP, SVG, Lottie, micro-interactions & 60fps web motion"),
    RepoSpec("opus-parity-motion", "8533502-dev/deepseek-opus-motion-skill", "motion-graphics", "Opus-parity Remotion motion design prompt rules"),
    RepoSpec("viprasol-95-editing-skills", "Viprasol-Tech/claude-video-editing-skills", "editing", "95 local video editing skills for Reels, Shorts & YouTube"),
    RepoSpec("clipskills-12", "appergb/ClipSkills", "editing", "Professional editing router + 12 tool-agnostic craft modules"),
    RepoSpec("montaj", "theSamPadilla/montaj", "editing", "CLI-first agent-native editor with planning & timeline contracts"),
    RepoSpec("faceless-channel-factory", "TomGranot/faceless-channel-factory", "qa-direction", "Source-led faceless channels, rights evidence, QA & repair"),
    RepoSpec("ffmpeg-video-editor", "bryanwhl/ffmpeg-video-editor", "editing", "Trimming, transcoding, subtitles, overlays, grading & loudnorm in FFmpeg"),
    RepoSpec("drama-skills-10", "zenstory-ai/drama-skills", "qa-direction", "10-skill suite for scripts, assets, storyboards & independent review"),
    RepoSpec("super-video-maker", "Bomx/super-video-maker-skill", "editing", "Full pipeline covering Remotion, captions, music & technical QC"),
    RepoSpec("remotion-video-director", "BayramAnnakov/remotion-video-director", "qa-direction", "Strategy, scenario design, production, audio & review for Remotion"),
    RepoSpec("notebook-video", "hyt315/notebook-video", "explainer", "Warm notebook-style educational code-drawn scenes + automated QA"),
    RepoSpec("design-motion-principles", "kylezantos/design-motion-principles", "qa-direction", "Purposeful UI motion design & over-animation audit rules"),
    RepoSpec("mengto-gsap-skills", "MengTo/Skills", "motion-graphics", "GSAP timelines, ScrollTrigger, easing & stagger patterns"),
    RepoSpec("scroll-craft", "nateherkai/scroll-craft", "motion-graphics", "Scroll-driven 3D/web captures for product demos"),
    RepoSpec("minimal-zine-poster", "LiamGvchi/gc-minimal-zine-poster", "styles-catalog", "Quiet editorial poster language for keyframes & titles"),
    RepoSpec("paint-mv-p5brush", "lintsinghua/paint-mv-skills", "2d-cartoon", "Hand-painted watercolour music videos (p5.brush + Chrome + ffmpeg)"),
    RepoSpec("functional-emotions-gpu-brush", "ledbetterljoshua/functional-emotions-video", "2d-cartoon", "Custom GPU brushstroke renderer, storyboard & parallel chapter pipeline"),
    # 2026-11-29 internet sweep for anim-hybrid (MIT/Apache only; GPL/AGPL repos stay external tools)
    RepoSpec("arjun-blender-skills", "arjun988/blender-skills", "3d-blender", "94 specialist Blender skills: modeling, rigging, animation, render, Grease Pencil"),
    RepoSpec("make-blender-education-video", "sunxiayi/make-blender-education-video-skill", "3d-blender", "Fact-checked cinematic educational videos rendered in Blender"),
    RepoSpec("cc-blender-skill", "RobLe3/cc-blender-skill", "3d-blender", "Drive Blender 5.x like a senior 3D artist from Claude Code"),
    RepoSpec("3dviz-pro-max", "viettranx/3dviz-pro-max", "3d-threejs", "Idea to Three.js 3D visualization with camera moves"),
    RepoSpec("open-3d-skills", "Moh4696/open-3d-skills", "3d-threejs", "Eight skills for three.js scenes, models and animated 3D"),
    RepoSpec("sprite-gen", "aldegad/sprite-gen", "2d-cartoon", "Clean 2D sprites and animation atlases, component-row pipeline"),
    RepoSpec("genart-skill", "camilleroux/genart-skill", "2d-generative", "Deterministic hash-seeded generative art and loops"),
    RepoSpec("every-frame-is-code", "kiselas/every-frame-is-code", "motion-graphics", "Every frame is code: agent skill for code-rendered video"),
    RepoSpec("mografy", "mografy/mografy", "motion-graphics", "Canvas motion graphics: create, preview, export"),
    RepoSpec("rudywizz-motion", "Rudywizz/rudywizz-motion", "motion-graphics", "Cinematic kinetic type and 3D titles rendered from code"),
    RepoSpec("awesome-showreels", "awesomejun/awesome-showreels", "motion-graphics", "Premium 2D motion-graphics showreels skill"),
    RepoSpec("papermorph", "DozenTwelve/Papermorph", "explainer", "Books into animated narrated interactive web explainers"),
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
    if spec.keep_runtime_assets:
        sparse_patterns = [
            "/*", "!*.mp4", "!*.mov", "!*.webm", "!*.mkv", "!*.avi", "!*.gif",
            "!*.zip", "!*.tar", "!*.gz", "!*.blend", "!/vendor/", "!/assets/readme/",
        ]
    else:
        sparse_patterns = [
            "/*", "!*.mp4", "!*.mov", "!*.webm", "!*.mkv", "!*.avi",
            "!*.gif", "!*.png", "!*.jpg", "!*.jpeg", "!*.webp",
            "!*.wav", "!*.mp3", "!*.flac", "!*.ogg",
            "!*.ttf", "!*.otf", "!*.woff", "!*.woff2",
            "!*.zip", "!*.tar", "!*.gz", "!*.pdf", "!*.blend",
            "!/vendor/",
        ]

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
                    ["git", "-C", str(staging), "sparse-checkout", "set", "--no-cone", *sparse_patterns],
                    env=env, capture_output=True, text=True, encoding="utf-8", errors="replace",
                    timeout=30, check=False,
                )
                co = subprocess.run(
                    ["git", "-C", str(staging), "-c", "core.longpaths=true", "checkout"],
                    env=env, capture_output=True, text=True, encoding="utf-8", errors="replace",
                    timeout=240, check=False,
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
            last_err = "timeout"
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
        heading = ""
        for line in body.splitlines():
            clean = line.strip()
            if not clean or clean.startswith("<") or clean.startswith("---") or clean.startswith("!["):
                continue
            if clean.startswith("#"):
                if not heading:
                    heading = clean.lstrip("#").strip()
                continue
            desc = re.sub(r"\s+", " ", clean)
            break
        if not desc and heading:
            desc = heading

    return name, desc[:260]


def classify_doc(path: Path, rel_parts: tuple[str, ...]) -> str:
    """Classify markdown file into skill, style, prompt, recipe, or rule."""
    fname = path.name.lower()
    dirs_lower = {p.lower() for p in rel_parts[:-1]}

    if fname == "skill.md":
        return "skill"
    if fname == "style.md" or dirs_lower & {"styles", "style-library", "style-templates", "looks", "style"}:
        return "style"
    if dirs_lower & {"_prompts", "prompts", "prompt"} or "prompt" in fname:
        return "prompt"
    if dirs_lower & {"cards", "recipes", "components", "shot-cards", "motion-cards", "shotbook", "templates"}:
        return "recipe"
    return "rule"


def iter_kit_docs(root: Path) -> list[Path]:
    """Walk kit directory returning all knowledge .md files while skipping boilerplate & vendor deps."""
    hits: list[Path] = []
    for cur_root, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIR_NAMES and not d.startswith("._"))
        for fname in sorted(files):
            lower = fname.lower()
            if not lower.endswith(".md") or lower in BOILERPLATE_MD_NAMES:
                continue
            hits.append(Path(cur_root) / fname)
    return hits


def parse_awesome_catalogs() -> list[dict[str, object]]:
    """Parse external awesome-claude-video-skills & awesome-video-skills repo tables."""
    entries: dict[str, dict[str, object]] = {}
    acvs = LIB / "awesome-claude-video-skills" / "awesome-claude-video-skills-main" / "README.md"
    if acvs.is_file():
        text = acvs.read_text(encoding="utf-8", errors="replace")
        pat = re.compile(
            r"\|\s*\[([^\]]+)\]\(https://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)\)\s*\|\s*([0-9.,k]+)\s*\|\s*([^|]+)\|\s*\[?(SAFE|CAUTION)",
        )
        for m in pat.finditer(text):
            label, repo, stars_str, desc, sec = m.groups()
            s = float(stars_str.replace(",", "").replace("k", "")) * (1000 if "k" in stars_str else 1)
            entries[repo.lower()] = {
                "name": label.strip(),
                "repo": repo,
                "stars": int(s),
                "security": sec,
                "description": re.sub(r"\s+", " ", desc).strip()[:240],
                "catalog": "awesome-claude-video-skills",
            }
    avs = LIB / "awesome-video-skills" / "awesome-video-skills-main" / "README.md"
    if avs.is_file():
        text = avs.read_text(encoding="utf-8", errors="replace")
        pat2 = re.compile(
            r"\[\*\*([^\*]+?)\s*↗?\*\*\]\(https://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)\)\s*\|\s*`?([^`|]+)`?\s*\|[^|]+\|\s*([^|]+)\|",
        )
        for m in pat2.finditer(text):
            label, repo, focus, desc = m.groups()
            key = repo.lower()
            if key not in entries:
                entries[key] = {
                    "name": label.strip(),
                    "repo": repo,
                    "stars": 0,
                    "security": "CURATED",
                    "description": f"[{focus.strip()}] {re.sub(r'\\s+', ' ', desc).strip()[:220]}",
                    "catalog": "awesome-video-skills",
                }
    return sorted(entries.values(), key=lambda x: (-int(x["stars"]), str(x["repo"])))


def build_indexes() -> dict[str, object]:
    """Scan LIB and VENDOR and write references/sources.md, references/index.json, and FIND MORE/CATALOG.md."""
    REFS_DIR.mkdir(parents=True, exist_ok=True)

    spec_by_folder: dict[str, RepoSpec] = {s.folder: s for s in (*REPAIR_REPOS, *HARVEST_REPOS)}
    kits: list[dict[str, object]] = []
    skills: list[dict[str, object]] = []
    styles: list[dict[str, object]] = []
    prompts: list[dict[str, object]] = []
    recipes: list[dict[str, object]] = []
    rules: list[dict[str, object]] = []

    sources_lines: list[str] = [
        "# Complete `animator-lib` & `vendor` Knowledge Index (generated)",
        "",
        "Run `python ~/.claude/skills/video-master-studio/engines/claude-animator/scripts/animator.py search <query>` to query every skill, style, prompt, recipe, and rule.",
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
                    prompts.append({
                        "kit": "_prompts",
                        "source": source_kind,
                        "name": pf.stem,
                        "description": summary,
                        "path": str(pf),
                        "rel": rel,
                        "bytes": pf.stat().st_size,
                    })
                    sources_lines.append(f"- `{rel}` [{pf.stat().st_size}B] {summary}")
                sources_lines.append("")
                continue
            if source_kind == "vendor" and entry.name.endswith("-venv"):
                continue

            docs = iter_kit_docs(entry)
            kit_skills = 0
            kit_styles = 0
            kit_prompts = 0
            kit_recipes = 0
            kit_rules = 0

            readme_path = next((p for p in (entry / "README.md", entry / "README.en.md") if p.is_file()), None)
            if not readme_path:
                for d in docs:
                    if d.name.lower() == "readme.md":
                        readme_path = d
                        break

            spec = spec_by_folder.get(entry.name)
            kit_summary = spec.summary if spec else ""
            if not kit_summary and readme_path:
                _, kit_summary = parse_markdown_summary(readme_path)

            kit_lines: list[str] = []
            for d in docs:
                rel_path = d.relative_to(base_dir)
                doc_kind = classify_doc(d, d.relative_to(entry).parts)
                dname, ddesc = parse_markdown_summary(d)
                rec: dict[str, object] = {
                    "kit": entry.name,
                    "source": source_kind,
                    "name": dname or (d.parent.name if d.name.lower() in {"skill.md", "style.md"} else d.stem),
                    "description": ddesc,
                    "path": str(d),
                    "rel": rel_path.as_posix(),
                    "bytes": d.stat().st_size,
                }
                if doc_kind == "skill":
                    skills.append(rec)
                    kit_skills += 1
                    kit_lines.append(f"- `{rec['rel']}` [SKILL] {ddesc}")
                elif doc_kind == "style":
                    styles.append(rec)
                    kit_styles += 1
                    kit_lines.append(f"- `{rec['rel']}` [STYLE] {ddesc}")
                elif doc_kind == "prompt":
                    prompts.append(rec)
                    kit_prompts += 1
                    if kit_prompts <= 25:
                        kit_lines.append(f"- `{rec['rel']}` [PROMPT] {ddesc}")
                elif doc_kind == "recipe":
                    recipes.append(rec)
                    kit_recipes += 1
                    if kit_recipes <= 25:
                        kit_lines.append(f"- `{rec['rel']}` [RECIPE] {ddesc}")
                else:
                    rules.append(rec)
                    kit_rules += 1
                    if d.name.lower() in {"claude.md", "agents.md", "master-prompt.md", "readme.md", "readme.en.md"} or kit_rules <= 15:
                        kit_lines.append(f"- `{rec['rel']}` [RULE] {ddesc}")

            kits.append({
                "name": entry.name,
                "source": source_kind,
                "category": spec.category if spec else ("vendor" if source_kind == "vendor" else "core-kit"),
                "repo": spec.repo if spec else "",
                "path": str(entry),
                "summary": kit_summary,
                "skill_count": kit_skills,
                "style_count": kit_styles,
                "prompt_count": kit_prompts,
                "recipe_count": kit_recipes,
                "rule_count": kit_rules,
                "doc_count": len(docs),
            })

            sources_lines.append(
                f"## {entry.name} ({source_kind}: {kit_skills} skills, {kit_styles} styles, {kit_prompts} prompts, {kit_recipes} recipes, {kit_rules} rules)"
            )
            if kit_summary:
                sources_lines.append(f"_{kit_summary}_")
            sources_lines.extend(kit_lines)
            if kit_prompts > 25 or kit_recipes > 25 or kit_rules > 15:
                sources_lines.append(
                    f"- _...plus {max(0, kit_prompts - 25)} more prompts, {max(0, kit_recipes - 25)} more recipes, {max(0, kit_rules - 15)} more rules indexed in `index.json`._"
                )
            sources_lines.append("")

    catalog_repos = parse_awesome_catalogs()
    total_docs = len(skills) + len(styles) + len(prompts) + len(recipes) + len(rules)

    index_payload: dict[str, object] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "counts": {
            "kits": len(kits),
            "lib_kits": sum(1 for k in kits if k["source"] == "lib"),
            "vendor_kits": sum(1 for k in kits if k["source"] == "vendor"),
            "skills": len(skills),
            "styles": len(styles),
            "prompts": len(prompts),
            "recipes": len(recipes),
            "rules": len(rules),
            "total_docs": total_docs,
            "catalog_repos": len(catalog_repos),
        },
        "kits": kits,
        "skills": skills,
        "styles": styles,
        "prompts": prompts,
        "recipes": recipes,
        "rules": rules,
        "catalog_repos": catalog_repos,
    }

    (REFS_DIR / "sources.md").write_text("\n".join(sources_lines), encoding="utf-8")
    (REFS_DIR / "index.json").write_text(json.dumps(index_payload, indent=2, ensure_ascii=False), encoding="utf-8")

    if FIND_MORE_DIR.is_dir():
        cat_lines = [
            "# Animation & Video Skills Mega-Catalog",
            "",
            f"- **Total Kits (`animator-lib` + `vendor`)**: {len(kits)} ({index_payload['counts']['lib_kits']} in `~/.claude/animator-lib`, {index_payload['counts']['vendor_kits']} in `~/.claude/vendor`)",
            f"- **Total Indexed Markdown Knowledge Docs**: {total_docs} (`{len(skills)}` skills, `{len(styles)}` styles, `{len(prompts)}` prompts, `{len(recipes)}` recipes/cards, `{len(rules)}` rules/docs)",
            f"- **Indexed External Awesome-Catalog Entries**: {len(catalog_repos)}",
            "",
            "| Kit | Source | Category | Repo | Docs | Summary |",
            "|---|---|---|---|---:|---|",
        ]
        for k in kits:
            repo_col = f"[{k['repo']}](https://github.com/{k['repo']})" if k["repo"] else "-"
            summary_col = str(k["summary"]).replace("|", "/").replace("\n", " ")[:120]
            cat_lines.append(
                f"| `{k['name']}` | {k['source']} | {k['category']} | {repo_col} | {k['doc_count']} | {summary_col} |"
            )
        (FIND_MORE_DIR / "CATALOG.md").write_text("\n".join(cat_lines) + "\n", encoding="utf-8")

    return index_payload["counts"]  # type: ignore[return-value]


def main() -> None:
    parser = argparse.ArgumentParser(description="Harvest animation skill kits and build claude-animator indexes.")
    parser.add_argument("--index-only", action="store_true", help="Skip cloning; rebuild sources.md, index.json, and CATALOG.md")
    parser.add_argument("--workers", type=int, default=6, help="Concurrent git clone workers (default: 6)")
    parser.add_argument("--no-repair", action="store_true", help="Do not replace existing repair target directories")
    parser.add_argument("--dry-run", action="store_true", help="List pending repairs and clones without touching disk")
    args = parser.parse_args()

    LIB.mkdir(parents=True, exist_ok=True)
    all_specs = list(REPAIR_REPOS) + list(HARVEST_REPOS)

    if args.dry_run:
        for s in all_specs:
            exists = (LIB / s.folder).exists()
            action = "REPAIR" if (s.repair and not args.no_repair) else ("SKIP" if exists else "CLONE")
            print(f"{action:6s} {s.folder:34s} <- {s.repo}")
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

#!/usr/bin/env python3
"""Zero-dependency progressive-disclosure query router for video-master-studio.
Searches MANIFEST.json, agents/, modules/*/PLAYBOOK.md, recipes/, templates/, and scripts/
so any AI agent (Claude Code, Antigravity, Codex, Cursor, Gemini CLI) can retrieve
the exact files and snippets it needs in one call."""

import argparse
import json
import re
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
MANIFEST_PATH = SKILL_DIR / "MANIFEST.json"

DOMAIN_HINTS = {
    "2d-animation": ["2d", "stickman", "stick-figure", "cartoon", "doodle", "p5", "canvas", "pixel", "clay", "stop-motion", "sprite", "hand-drawn", "chibi"],
    "3d-blender": ["blender", "bpy", "grease", "cycles", "eevee", "geonodes", "mixamo", "rig", "claymation"],
    "3d-threejs": ["three", "threejs", "r3f", "webgl", "glsl", "wgsl", "shader", "toon", "3d"],
    "motion-graphics": ["remotion", "hyperframes", "gsap", "lottie", "kinetic", "motion", "showreel", "typography", "launch"],
    "explainers": ["explainer", "manim", "3blue1brown", "vox", "papercut", "collage", "whiteboard", "blueprint", "map", "diagram", "chart"],
    "editing-ffmpeg": ["ffmpeg", "cut", "edit", "caption", "subtitle", "srt", "whisper", "trim", "concat", "broll", "loudnorm"],
    "audio-sound": ["audio", "tts", "voice", "sfx", "foley", "lufs", "loudnorm", "music", "beat", "mix"],
    "direction-qa": ["director", "storyboard", "script", "hook", "pacing", "qa", "critic", "anti-slop", "retention", "camera"],
    "ai-video-prompts": ["seedance", "veo", "flow", "runway", "kling", "sora", "prompt", "opus", "diorama"],
    "claude-animator": ["stickstudio", "studio.py", "animator", "ricks3d", "chapter", "long-form", "edge-tts", "kit_props", "closed-world", "brief-form"],
    "ultra-hybrid-shorts": ["ultra-hybrid", "inkbeat", "2d-in-3d", "rendershort", "ball-head", "critic-loop"],
    "writing-video": ["copywriting", "humanizer", "anti-slop", "pas", "aida", "seam-craft", "cut-the-curve", "motion-doctrine", "oversized-cursor", "gsap", "lottie", "framer-motion", "sales-motion", "changelog-video", "marketing", "ads", "cro"],
    "video-studio": ["3d-stack", "audio-export", "herk", "explainroo", "kokoro", "windows-czech"],
    "anim-hybrid": ["gp-hybrid", "grease-pencil", "hybrid.py", "hero_box", "noterino"],
    "creator-pipeline": ["yt-viral", "yt-script", "yt-package", "yt-seo", "yt-retention", "yt-audit", "yt-chapters", "hookscore"],
}


def score_text(terms: list[str], text: str) -> int:
    low = text.lower()
    score = 0
    for t in terms:
        if t in low:
            score += 3 + min(low.count(t), 5)
    return score


INDEX_EXT = {".md", ".py", ".ts", ".tsx", ".js", ".mjs", ".html", ".glsl", ".json"}
SKIP_PARTS = {"_out", ".git", "node_modules", "__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache"}
PREVIEW_CHARS = 2000
AGENT_DOMAINS = {"01": "direction-qa", "02": "direction-qa", "03": "2d-animation", "04": "3d-blender",
                 "05": "3d-threejs", "06": "motion-graphics", "07": "explainers", "08": "audio-sound",
                 "09": "editing-ffmpeg", "10": "direction-qa", "11": "claude-animator", "12": "claude-animator",
                 "13": "claude-animator"}


def classify(rel: str) -> tuple:
    """Infer (kind, domain) from a path relative to the skill root."""
    parts = rel.split("/")
    name = parts[-1]
    if parts[0] == "agents":
        kind = "agent"
    elif parts[0] == "engines":
        if name in ("SKILL.md", "PLAYBOOK.md", "CODE_README.md"):
            kind = "engine"
        elif name.endswith((".py", ".mjs")):
            kind = "script"
        elif name.endswith(".md"):
            kind = "guide"
        else:
            kind = "template"
    elif name == "PLAYBOOK.md":
        kind = "playbook"
    elif parts[0] == "modules":
        kind = "guide"
    elif parts[0] == "templates":
        kind = "template"
    elif parts[0] == "scripts":
        kind = "script"
    elif len(parts) == 1:
        kind = "core"
    else:
        kind = "file"
    domain = parts[1] if parts[0] in ("modules", "templates", "engines") and len(parts) > 2 else "general"
    if kind == "playbook" and domain == "viral":
        kind = "guide"
    if kind == "agent":
        domain = AGENT_DOMAINS.get(name[:2], "general")
    elif kind == "guide" and len(parts) > 1 and parts[1] == "viral":
        domain = "viral"
    return kind, domain


def title_of(text: str, fallback: str) -> str:
    for line in text.splitlines()[:15]:
        m = re.match(r"#+\s+(.+)", line.strip())
        if m:
            return m.group(1).strip()[:120]
    return fallback


def scan_files() -> list:
    items = []
    for p in sorted(SKILL_DIR.rglob("*")):
        rel_parts = p.relative_to(SKILL_DIR).parts
        if not p.is_file() or p.suffix.lower() not in INDEX_EXT or SKIP_PARTS.intersection(rel_parts):
            continue
        rel = p.relative_to(SKILL_DIR).as_posix()
        if rel == "MANIFEST.json":
            continue
        size = p.stat().st_size
        if size > 1_000_000:
            with p.open("r", encoding="utf-8", errors="replace") as fh:
                txt = fh.read(4096)
        else:
            txt = p.read_text(encoding="utf-8", errors="replace")
        kind, domain = classify(rel)
        items.append({"path": rel, "kind": kind, "domain": domain, "title": title_of(txt, p.name),
                      "preview": txt[:PREVIEW_CHARS], "bytes": size})
    return items


def load_entries() -> list:
    """MANIFEST.json when present and complete; otherwise a live scan (path + title + first 2000 chars)."""
    if MANIFEST_PATH.exists():
        try:
            items = json.loads(MANIFEST_PATH.read_text(encoding="utf-8")).get("items", [])
            if items and all((SKILL_DIR / i.get("path", "")).exists() for i in items):
                return items
            print("WARNING: MANIFEST.json stale — using live scan (rebuild with --build-manifest)", file=sys.stderr)
        except (json.JSONDecodeError, AttributeError):
            print("WARNING: MANIFEST.json unreadable — using live scan", file=sys.stderr)
    return scan_files()


def build_manifest() -> int:
    items = scan_files()
    for i in items:
        i["preview"] = i["preview"][:600]
    counts = {}
    for i in items:
        counts[i["kind"]] = counts.get(i["kind"], 0) + 1
    MANIFEST_PATH.write_text(json.dumps({"skill": "video-master-studio", "file_count": len(items), "counts": counts,
                                         "items": items}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"MANIFEST: PASS — {len(items)} files indexed {counts} -> {MANIFEST_PATH.name}")
    return 0


def search_entries(query: str, domain_filter: str | None, limit: int, show_snippet: bool) -> dict:
    terms = [t for t in re.findall(r"[a-z0-9_.-]+", query.lower()) if len(t) >= 2]
    results = []

    entries = load_entries()

    # Infer boosted domains
    boosted = set()
    for dom, kws in DOMAIN_HINTS.items():
        if any(t in kws or any(t in k for k in kws) for t in terms):
            boosted.add(dom)

    for item in entries:
        dom = item.get("domain", "")
        if domain_filter and dom != domain_filter:
            continue
        blob = f"{item.get('path','')} {item.get('title','')} {dom} {item.get('kind','')} {item.get('preview','')}"
        sc = score_text(terms, blob)
        if sc == 0:
            continue
        if dom in boosted:
            sc += 4
        kind = item.get("kind", "")
        if kind == "engine":
            sc += 6
        elif kind == "agent":
            sc += 5
        elif kind == "playbook":
            sc += 6
        elif kind == "guide":
            sc += 5
        elif kind == "template":
            sc += 3
        elif kind == "script":
            sc += 4
        elif kind == "core":
            sc += 5
        results.append((sc, item))

    results.sort(key=lambda x: (-x[0], x[1].get("path", "")))
    top = []
    for sc, item in results[:limit]:
        out = {
            "score": sc,
            "kind": item.get("kind"),
            "domain": item.get("domain"),
            "path": item.get("path"),
            "title": item.get("title"),
        }
        if show_snippet:
            fpath = SKILL_DIR / item["path"]
            if fpath.exists():
                txt = fpath.read_text(encoding="utf-8", errors="replace")
                out["snippet"] = txt[:600].strip()
        top.append(out)

    return {
        "query": query,
        "boosted_domains": sorted(boosted),
        "match_count": len(results),
        "results": top,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Query video-master-studio knowledge base (agents, playbooks, guides, "
                                                 "templates, scripts, core docs). Exit 0 = results, 1 = no match, 2 = bad args.")
    parser.add_argument("query", nargs="*", help="Search keywords (e.g. '2d stickman', 'ffmpeg lufs', 'quality gate')")
    parser.add_argument("--domain", default=None, choices=sorted(DOMAIN_HINTS) + ["general", "viral"],
                        help="Filter to a domain (e.g. 2d-animation, 3d-blender, viral)")
    parser.add_argument("--limit", type=int, default=10, help="Max results, >= 1 (default 10)")
    parser.add_argument("--snippet", action="store_true", help="Include 600-char file preview")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    parser.add_argument("--build-manifest", action="store_true", help="(Re)write MANIFEST.json from a full scan and exit")
    args = parser.parse_args()

    if args.build_manifest:
        return build_manifest()
    if not args.query:
        parser.error("query is required (or use --build-manifest)")
    if args.limit < 1:
        parser.error("--limit must be >= 1")
    q = " ".join(args.query)
    res = search_entries(q, args.domain, args.limit, args.snippet)
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"Query: {res['query']} | Matches: {res['match_count']} | Domains: {', '.join(res['boosted_domains']) or '-'}")
        for idx, r in enumerate(res["results"], 1):
            print(f"  {idx:2d}. [{r['kind']} | {r['domain']}] {r['path']} (score={r['score']})")
            if args.snippet and r.get("snippet"):
                preview_line = " ".join(r["snippet"].splitlines()[:3])[:180]
                print(f"      {preview_line}")
        print(f"QUERY: {'PASS' if res['results'] else 'FAIL'} — {len(res['results'])} result(s) shown of {res['match_count']}")
    return 0 if res["results"] else 1


if __name__ == "__main__":
    sys.exit(main())

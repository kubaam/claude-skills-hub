"""Generate .claude-plugin/marketplace.json: one plugin per hub, plus a bundle.

Each hub folder becomes its own plugin (source = the hub folder, the hub's
SKILL.md is the plugin's only skill), so installing one hub copies only that
hub. The `skills-hub-all` bundle installs every hub from the repo root.
Run after adding or removing a hub; `--check` fails if the file is stale.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / ".claude-plugin" / "marketplace.json"
REPO_URL = "https://github.com/kubaam/claude-skills-hub"
OWNER = {"name": "kubaam", "url": "https://github.com/kubaam"}

CATEGORIES: dict[str, str] = {
    "agy-toolkit": "productivity", "auto-router": "productivity", "block-pipeline": "productivity",
    "delegate": "productivity", "task-observer": "productivity", "token-stack": "productivity",
    "cli-tools": "productivity", "big-projects": "productivity",
    "engineering-discipline": "development", "dev-workflows": "development", "ship-it": "development",
    "research-understanding": "development", "graphify": "development", "gemini": "development",
    "systems-engineering": "development", "unity-csharp-scripting": "development",
    "game-modding-engine": "development", "noter": "development",
    "secure-release": "security", "game-security": "security",
    "design-visuals": "design", "video-master-studio": "design",
    "seo": "marketing", "instagram": "marketing", "humanizer": "marketing",
    "trading": "finance",
}

FRONTMATTER = re.compile(r"^---\s*\n(.*?)\n---", re.DOTALL)


def description_of(skill_md: Path) -> str:
    match = FRONTMATTER.match(skill_md.read_text(encoding="utf-8"))
    if match is None:
        raise ValueError(f"no frontmatter in {skill_md}")
    for line in match.group(1).splitlines():
        if line.startswith("description:"):
            return line.split(":", 1)[1].strip().strip("'\"")
    raise ValueError(f"no description in {skill_md}")


def hubs() -> list[Path]:
    return sorted(p for p in ROOT.iterdir() if p.is_dir() and (p / "SKILL.md").is_file())


def build() -> dict[str, object]:
    found = hubs()
    missing = [h.name for h in found if h.name not in CATEGORIES]
    if missing:
        raise ValueError(f"add a category for: {', '.join(missing)}")
    plugins: list[dict[str, object]] = [{
        "name": "skills-hub-all",
        "description": f"All {len(found)} hubs (800+ modules) with the auto-router. One install for everything.",
        "source": "./",
        "strict": False,
        "skills": [f"./{h.name}" for h in found],
        "category": "productivity",
        "homepage": REPO_URL,
    }]
    for hub in found:
        plugins.append({
            "name": hub.name,
            "description": description_of(hub / "SKILL.md"),
            "source": f"./{hub.name}",
            "strict": False,
            "skills": ["./"],
            "category": CATEGORIES[hub.name],
            "homepage": f"{REPO_URL}/tree/master/{hub.name}",
        })
    return {
        "$schema": "https://anthropic.com/claude-code/marketplace.schema.json",
        "name": "claude-skills-hub",
        "description": f"800+ agent skills behind {len(found)} hubs. Install one hub or all of them.",
        "owner": OWNER,
        "plugins": plugins,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="exit 1 if marketplace.json is stale")
    args = parser.parse_args()
    text = json.dumps(build(), indent=2, ensure_ascii=False) + "\n"
    if args.check:
        current = OUT.read_text(encoding="utf-8") if OUT.is_file() else ""
        print("OK" if current == text else "stale: run build_marketplace.py")
        return 0 if current == text else 1
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {OUT} ({len(json.loads(text)['plugins'])} plugins)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

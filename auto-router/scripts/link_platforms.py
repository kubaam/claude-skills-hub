"""Point every agent platform at the one skills tree (~/.claude/skills).

Targets:
  ~/.gemini/config/skills  Antigravity   (whole-dir link)
  ~/.gemini/skills         Gemini CLI    (whole-dir link)
  ~/.agents/skills/<name>  Codex & other AGENTS.md tools (per-skill links;
                           the folder also holds tool-managed skills, so it
                           is never replaced as a whole)

Windows uses directory junctions (no admin needed); macOS/Linux use symlinks.
Idempotent: correct links are kept, broken links into the tree are removed,
real folders are never overwritten. Run with --check to only report.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

HOME = Path.home()
SOURCE = HOME / ".claude" / "skills"
WHOLE_DIR_TARGETS = [HOME / ".gemini" / "config" / "skills", HOME / ".gemini" / "skills"]
PER_SKILL_DIR = HOME / ".agents" / "skills"


def resolved(path: Path) -> Path | None:
    try:
        return path.resolve(strict=True)
    except (FileNotFoundError, OSError, RuntimeError):
        return None


def is_link(path: Path) -> bool:
    # Path.is_junction exists from Python 3.12; islink covers symlinks everywhere.
    return path.is_symlink() or bool(getattr(path, "is_junction", lambda: False)())


def make_link(link: Path, target: Path) -> None:
    link.parent.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(target)],
            check=True, capture_output=True, timeout=30,
        )
    else:
        link.symlink_to(target, target_is_directory=True)


def remove_link(link: Path) -> None:
    # A junction/symlink is removed as a link; the target is untouched.
    if os.name == "nt" and not link.is_symlink():
        os.rmdir(link)
    else:
        link.unlink()


def ensure(link: Path, target: Path, check: bool, problems: list[str]) -> None:
    want = target.resolve()
    if link.exists() or is_link(link):
        if resolved(link) == want:
            return
        if not is_link(link):
            problems.append(f"real folder, left alone: {link}")
            return
        problems.append(f"wrong/broken link: {link}")
        if check:
            return
        remove_link(link)
    else:
        problems.append(f"missing: {link}")
        if check:
            return
    make_link(link, target)
    print(f"linked {link} -> {target}")


def skill_names() -> list[str]:
    return sorted(p.name for p in SOURCE.iterdir() if (p / "SKILL.md").is_file())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="report only, change nothing")
    args = parser.parse_args()
    if not SOURCE.is_dir():
        print(f"skills tree not found: {SOURCE}", file=sys.stderr)
        return 2

    problems: list[str] = []
    for link in WHOLE_DIR_TARGETS:
        ensure(link, SOURCE, args.check, problems)

    names = skill_names()
    for name in names:
        ensure(PER_SKILL_DIR / name, SOURCE / name, args.check, problems)

    # Drop links that point into the tree at skills that no longer exist (merged/moved).
    if PER_SKILL_DIR.is_dir():
        for entry in PER_SKILL_DIR.iterdir():
            if is_link(entry) and entry.name not in names and resolved(entry) is None:
                problems.append(f"stale link: {entry}")
                if not args.check:
                    remove_link(entry)
                    print(f"removed stale {entry}")

    if args.check:
        for p in problems:
            print(p)
        print("OK" if not problems else f"{len(problems)} problem(s)")
        return 1 if problems else 0
    print(f"done: {len(names)} skills, {len(problems)} fix(es)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

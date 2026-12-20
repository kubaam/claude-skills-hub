"""Gate against skill bloat: fail when the tree grows past its budget or gains a duplicate.

Run from any checkout: python auto-router/scripts/check_budget.py [--base origin/master]
Limits live in auto-router/budget.json. Raising one is the owner's decision.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

SIMILARITY_LIMIT = 0.55
SHINGLE = 6


def git(root: Path, *args: str) -> list[str]:
    done = subprocess.run(["git", "-C", str(root), *args, "-z"], capture_output=True, check=True, timeout=120)
    return [item for item in done.stdout.decode("utf-8", "replace").split("\0") if item]


def split_skill(path: Path) -> tuple[str, str]:
    """Return (description, body) of a SKILL.md file."""
    text = path.read_text(encoding="utf-8-sig", errors="replace").replace("\r\n", "\n")
    match = re.match(r"---\n(.*?)\n---\n?(.*)\Z", text, re.S)
    if not match:
        return "", text
    front, body = match.groups()
    field = re.search(r"(?ms)^description:[ \t]*(.*?)(?=^\S+:|\Z)", front)
    description = " ".join(field.group(1).split()).lstrip(">|-").strip().strip("\"'") if field else ""
    return description, body


def shingles(body: str) -> set[tuple[str, ...]]:
    words = re.findall(r"\w+", body.lower())
    return {tuple(words[i:i + SHINGLE]) for i in range(len(words) - SHINGLE + 1)}


def check(root: Path, base: str) -> list[str]:
    limits = json.loads((root / "auto-router" / "budget.json").read_text(encoding="utf-8"))
    tracked = [f for f in git(root, "ls-files") if (root / f).is_file()]
    skills = [f for f in tracked if f.rsplit("/", 1)[-1] in ("SKILL.md", "GUIDE.md")]
    hubs = [f for f in skills if f.count("/") == 1 and f.endswith("/SKILL.md")]
    listed = sum(f.endswith("SKILL.md") for f in skills)
    added = [f for f in git(root, "diff", "--name-only", "--diff-filter=A", "--find-renames", base)
             if (root / f).is_file()]
    errors: list[str] = []

    if len(skills) > limits["max_skills"]:
        errors.append(f"{len(skills)} skill and guide files, budget {limits['max_skills']}: merge or remove before adding")
    if listed > limits["max_listed"]:
        errors.append(f"{listed} SKILL.md files, budget {limits['max_listed']}: add a GUIDE.md to a family instead")
    if len(hubs) > limits["max_hubs"]:
        errors.append(f"{len(hubs)} hubs, budget {limits['max_hubs']}: put the new skill in a hub's modules/")
    for rel in hubs:
        length = len(split_skill(root / rel)[0])
        if length > limits["max_hub_description"]:
            errors.append(f"{rel}: description {length} chars > {limits['max_hub_description']} (paid every session)")

    added_kb = sum((root / f).stat().st_size for f in added) / 1024
    if added_kb > limits["max_added_kb"]:
        errors.append(f"{len(added)} added files weigh {added_kb:.0f} KB > {limits['max_added_kb']} KB")

    new_skills = [f for f in added if f in skills]
    if new_skills:
        corpus = {f: shingles(split_skill(root / f)[1]) for f in skills}
        for rel in new_skills:
            body = split_skill(root / rel)[1]
            if re.search(r"(?m)^Moved:", body):
                errors.append(f"{rel}: pointer stub, delete it instead")
            mine = corpus[rel]
            if not mine:
                continue
            for other, theirs in corpus.items():
                if other == rel or not theirs:
                    continue
                overlap = len(mine & theirs) / min(len(mine), len(theirs))
                if overlap >= SIMILARITY_LIMIT:
                    errors.append(f"{rel}: {overlap:.0%} same as {other}, merge into it")
                    break
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="origin/master", help="ref that additions are measured against")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    errors = check(args.root, args.base)
    for error in errors:
        print("FAIL", error)
    print(f"budget: {len(errors)} problem(s)" if errors else "budget: OK")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

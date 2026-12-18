"""Self-check for check_budget.py: python auto-router/scripts/test_check_budget.py"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

from check_budget import check


def write(root: Path, rel: str, description: str, body: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\nname: x\ndescription: \"{description}\"\n---\n{body}\n", encoding="utf-8")


def git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                   check=True, capture_output=True, timeout=60)


def words(prefix: str) -> str:
    return " ".join(f"{prefix}{i}" for i in range(80))


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        limits = {"max_skills": 3, "max_listed": 3, "max_hubs": 1, "max_hub_description": 50, "max_added_kb": 8}
        (root / "auto-router").mkdir()
        (root / "auto-router" / "budget.json").write_text(json.dumps(limits), encoding="utf-8")
        write(root, "hub/SKILL.md", "Use for hub.", words("hub"))
        write(root, "hub/modules/a/SKILL.md", "Use for a.", words("alpha"))
        git(root, "init", "-q")
        git(root, "add", "-A")
        git(root, "commit", "-qm", "base")
        assert check(root, "HEAD") == []

        write(root, "hub/modules/b/SKILL.md", "Use for b.", words("beta"))
        git(root, "add", "-A")
        assert check(root, "HEAD") == [], "a distinct module within budget passes"

        write(root, "hub/modules/c/SKILL.md", "Use for c.", words("alpha"))
        git(root, "add", "-A")
        errors = check(root, "HEAD")
        assert any("same as hub/modules/a/SKILL.md" in e for e in errors), errors
        assert any("budget 3" in e for e in errors), errors

        write(root, "second/SKILL.md", "d" * 60, "Moved: elsewhere")
        (root / "second" / "big.bin").write_bytes(b"x" * 9000)
        git(root, "add", "-A")
        errors = check(root, "HEAD")
        for expected in ("2 hubs", "description 60 chars", "pointer stub", "KB >"):
            assert any(expected in e for e in errors), (expected, errors)
        guide = root / "hub" / "modules" / "d" / "GUIDE.md"
        guide.parent.mkdir(parents=True)
        guide.write_text("---\nname: d\n---\n" + words("beta"), encoding="utf-8")
        git(root, "add", "-A")
        errors = check(root, "HEAD")
        assert any("d/GUIDE.md" in e and "same as" in e for e in errors), errors
    print("check_budget: all assertions passed")


if __name__ == "__main__":
    main()

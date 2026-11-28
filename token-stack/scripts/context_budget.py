"""Estimate the fixed context every Claude Code session pays before the first prompt.

Counts the text that is listed in every session: top-level skill descriptions, agent
descriptions, enabled plugins' skills/agents/commands, CLAUDE.md and MEMORY.md.
Token estimate = characters / 4 (good enough to rank sources; not billing-exact).

Usage: python context_budget.py [--top N] [--json]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

HOME = Path.home()
CLAUDE = HOME / ".claude"
FRONTMATTER = re.compile(r"\A---\s*\n(.*?)\n---", re.S)


@dataclass
class Entry:
    source: str
    name: str
    chars: int


@dataclass
class Budget:
    entries: list[Entry] = field(default_factory=list)

    def add(self, source: str, name: str, chars: int) -> None:
        self.entries.append(Entry(source, name, chars))

    def by_source(self) -> dict[str, int]:
        totals: dict[str, int] = {}
        for e in self.entries:
            totals[e.source] = totals.get(e.source, 0) + e.chars
        return dict(sorted(totals.items(), key=lambda kv: -kv[1]))


def listed_text(md: Path) -> str | None:
    """Return 'name: description' as the harness lists it, or None if not listable."""
    try:
        head = md.read_text(encoding="utf-8", errors="replace")[:6000]
    except OSError as exc:
        print(f"skip {md}: {exc}", file=sys.stderr)
        return None
    m = FRONTMATTER.match(head)
    if not m:
        return None
    fm = m.group(1)
    if re.search(r"^disable-model-invocation:\s*true", fm, re.M):
        return None
    name = re.search(r"^name:\s*\"?(.+?)\"?\s*$", fm, re.M)
    desc = re.search(r"^description:\s*(.*)$", fm, re.M)
    if not desc:
        return None
    text = desc.group(1).strip()
    if text in (">", "|", ">-", "|-"):  # folded/literal block: take the indented lines that follow
        tail = fm[desc.end():]
        text = " ".join(line.strip() for line in tail.splitlines() if line.startswith((" ", "\t")))
    return f"{name.group(1) if name else md.parent.name}: {text.strip(chr(34))}"


def scan_skills(budget: Budget, root: Path, source: str) -> None:
    if not root.is_dir():
        return
    for skill_md in sorted(root.glob("*/SKILL.md")):
        text = listed_text(skill_md)
        if text:
            budget.add(source, skill_md.parent.name, len(text))


def scan_agents(budget: Budget, root: Path, source: str) -> None:
    if not root.is_dir():
        return
    for md in sorted(root.glob("*.md")):
        text = listed_text(md)
        if text:
            budget.add(source, md.stem, len(text))


def scan_commands(budget: Budget, root: Path, source: str) -> None:
    if not root.is_dir():
        return
    for md in sorted(root.rglob("*.md")):
        text = listed_text(md)
        budget.add(source, md.stem, len(text) if text else len(md.stem) + 20)


def enabled_plugin_dirs() -> list[tuple[str, Path]]:
    settings = json.loads((CLAUDE / "settings.json").read_text(encoding="utf-8"))
    enabled = {k for k, v in settings.get("enabledPlugins", {}).items() if v}
    installed = json.loads((CLAUDE / "plugins" / "installed_plugins.json").read_text(encoding="utf-8"))
    out: list[tuple[str, Path]] = []
    for plugin_id, records in installed.get("plugins", {}).items():
        if plugin_id not in enabled:
            continue
        record = records[0] if isinstance(records, list) and records else records
        path = Path(record.get("installPath", "")) if isinstance(record, dict) else Path()
        if path.is_dir():
            out.append((plugin_id.split("@")[0], path))
    return out


def scan_file(budget: Budget, path: Path, source: str) -> None:
    if path.is_file():
        budget.add(source, path.name, len(path.read_text(encoding="utf-8", errors="replace")))


def collect(memory_project: str) -> Budget:
    budget = Budget()
    scan_skills(budget, CLAUDE / "skills", "skills (local)")
    scan_agents(budget, CLAUDE / "agents", "agents (local)")
    for name, path in enabled_plugin_dirs():
        scan_skills(budget, path / "skills", f"plugin {name}")
        scan_agents(budget, path / "agents", f"plugin {name}")
        scan_commands(budget, path / "commands", f"plugin {name}")
    scan_file(budget, CLAUDE / "CLAUDE.md", "CLAUDE.md + memory")
    # A session loads only its own project's MEMORY.md (project dir = cwd with separators as '-').
    scan_file(budget, CLAUDE / "projects" / memory_project / "memory" / "MEMORY.md", "CLAUDE.md + memory")
    return budget


def self_check() -> None:
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        md = Path(tmp) / "x" / "SKILL.md"
        md.parent.mkdir()
        md.write_text('---\nname: x\ndescription: "Use for y."\n---\nbody', encoding="utf-8")
        assert listed_text(md) == "x: Use for y.", listed_text(md)
        md.write_text("---\nname: x\ndescription: d\ndisable-model-invocation: true\n---\n", encoding="utf-8")
        assert listed_text(md) is None
        md.write_text("no frontmatter", encoding="utf-8")
        assert listed_text(md) is None
        md.write_text("---\nname: x\ndescription: >\n  folded one\n  two\n---\n", encoding="utf-8")
        assert listed_text(md) == "x: folded one two", listed_text(md)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", type=int, default=12, help="largest single entries to show")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--memory-project", default="C--", help="folder under ~/.claude/projects whose MEMORY.md loads")
    args = ap.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9._-]+", args.memory_project):
        ap.error("--memory-project must be a plain folder name")
    self_check()
    budget = collect(args.memory_project)
    totals = budget.by_source()
    total = sum(totals.values())
    if args.json:
        print(json.dumps({"total_chars": total, "by_source": totals}, indent=2))
        return 0
    print(f"{'source':38} {'items':>5} {'chars':>8} {'~tokens':>8}")
    counts: dict[str, int] = {}
    for e in budget.entries:
        counts[e.source] = counts.get(e.source, 0) + 1
    for src, chars in totals.items():
        print(f"{src:38} {counts[src]:5} {chars:8} {chars // 4:8}")
    print(f"{'TOTAL':38} {len(budget.entries):5} {total:8} {total // 4:8}")
    print(f"\nlargest {args.top} entries:")
    for e in sorted(budget.entries, key=lambda e: -e.chars)[: args.top]:
        print(f"  {e.chars:6}  {e.source} / {e.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

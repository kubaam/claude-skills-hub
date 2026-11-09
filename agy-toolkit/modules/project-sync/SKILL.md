---
name: project-sync
description: "Bidirectional project and instruction sync between Claude Code, Claude Desktop, and Antigravity via ~/.claude/tools/project_sync.py and @dallay/agentsync."
---

# project-sync

Bidirectional synchronization keeping all workspaces and AI projects available for both Claude Code and Antigravity.

## Architecture

1. **Layer 1 — Project Registries (Union, Never Deletes)**
   - **Claude Code**: `~/.claude.json` (`projects` object with trusted flags) + `~/.claude/projects/` transcripts.
   - **Antigravity**: `~/.gemini/config/projects/*.json` (`folderUri` / `gitFolder.folderUri`).
   - **Claude Desktop Hub**: `~/Claude/Projects` (NTFS directory junctions; sub-folders of junctions become multi-folder Antigravity projects).
   - Any project created or opened in Claude Code is instantly registered in Antigravity, and vice versa.

2. **Layer 2 — Per-Project Agent Files via `agentsync`**
   - Source of truth: `<project>/.agents/` (`AGENTS.md`, `skills/`, `commands/`, `agentsync.toml`).
   - Claude Code targets: `CLAUDE.md`, `.claude/skills`, `.claude/commands`.
   - Antigravity targets: `AGENTS.md` (root symlink) and native reading from `.agents/skills`.
   - Managed automatically via `@dallay/agentsync`.

3. **Automation & Execution**
   - **Task Scheduler**: Windows Scheduled Task `AgentProjectSync` runs `pythonw.exe ~/.claude/tools/project_sync.py --apply --quiet` at user logon and repeats every 10 minutes.
   - **Claude Hooks**: `SessionStart` and `Stop` hooks trigger `~/.claude/hooks/sync_projects.sh` in the background.
   - **Manual CLI**:
     - Dry run: `python ~/.claude/tools/project_sync.py`
     - Apply: `python ~/.claude/tools/project_sync.py --apply`
     - Status log: `~/.claude/state/project-sync.log`
     - Backups: `~/.claude/backups/project-sync/`

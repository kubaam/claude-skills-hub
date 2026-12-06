---
name: cli-tools
description: Use for picking the right installed CLI program for a job (video/audio, downloads, docs conversion, images/metadata, structural code search/rewrite, diffs, data/SQL, YAML/JSON, HTTP, benchmarks, lint, secret scan, archives) instead of writing ad-hoc scripts. Claude Code and Antigravity.
---

# CLI tools: one program per job

`uv` missing or not on PATH: `cli-tools/modules/uv/SKILL.md`.
ffmpeg encode presets, NVENC, 9:16 scale/pad/blur-fill, cuts, concat/xfade, captions, GIF, thumbnails, probing: `C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/editing/modules/ffmpeg-recipes.md` (YT factory editing hub, canonical).
ffmpeg audio: two-pass loudnorm (linear rule), true-peak limiter, exact music ducking, voice chains, atempo, silence: `C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/editing/modules/mix-master.md` (YT factory editing hub, canonical).
ffmpeg pitfalls: colour/HDR tone-map, FFmpeg 7.1+ BT.709 tagging, VFR, fonts/emoji, Windows quoting (Git Bash, PowerShell), version bugs, devices: `C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/editing/modules/ffmpeg-recipes.md` (pitfalls sections).

Prefer these over hand-written Python/Node one-offs. All on PATH, upgraded daily by `~/.claude/hooks/maintenance.sh` (winget/uv). Pipe big output through RTK/context-mode as usual.

| Job | Tool | Typical call |
|---|---|---|
| Video/audio convert, cut, probe | `ffmpeg`, `ffprobe` | `ffprobe -v error -show_format -of json in.mp4` |
| Download video/audio/subs (YT, IG, TikTok) | `yt-dlp` | `yt-dlp --write-auto-subs --skip-download URL` |
| Any doc to Markdown | `markitdown` | `markitdown file.pdf` |
| Markdown/HTML/DOCX conversion | `pandoc` | `pandoc in.md -o out.docx` |
| Images resize/convert/thumbnail | `magick` | `magick in.png -resize 1280x720 out.jpg` |
| Image/video metadata | `exiftool` | `exiftool -json file` |
| Text search / file find | `rg`, `fd` | `rg -n pattern`, `fd -e lua` |
| Structural code search/rewrite | `ast-grep` (`sg`) | `ast-grep -p 'foo($A)' -r 'bar($A)' -l ts` |
| Readable diffs | `difft`, `delta` | `difft a b`, `git -c core.pager=delta diff` |
| JSON / YAML / TOML | `jq`, `yq` | `yq '.key' f.yaml` |
| SQL over CSV/Parquet/JSON | `duckdb` | `duckdb -c "select count(*) from 'f.csv'"` |
| SQLite DBs | `sqlite3` | `sqlite3 db.sqlite ".tables"` |
| HTTP API calls | `curl` | `curl -s localhost:3001/health` |
| Benchmark commands | `hyperfine` | `hyperfine 'cmd a' 'cmd b'` |
| Code size by language | `tokei` | `tokei -o json` |
| Shell lint | `shellcheck` | `shellcheck x.sh` |
| Python lint/format | `ruff` | `ruff check --fix` |
| Typos in code | `typos` | `typos` |
| Security patterns | `semgrep` | `semgrep --config auto` |
| Secret scan before commit | `gitleaks` | `gitleaks detect --no-banner` |
| Archives | `7z` | `7z x a.zip -oout` |
| Task runner | `just` | `just --list` |
| GitHub | `gh` | `gh pr view` |

Rules: verify a tool exists (`command -v`) before relying on it; on missing, reinstall with winget id from `maintenance.sh`. Never feed secrets or `.env` to network tools.

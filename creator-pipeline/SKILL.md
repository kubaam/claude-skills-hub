---
name: creator-pipeline
description: "Content production playbook chaining yt-*, instagram and writing-video skills: niche research -> idea -> script -> title/thumbnail -> description/SEO -> chapters -> shorts/reels -> captions -> comment replies -> retention review. Auto-use when the user wants a video or post taken from idea to publish-ready, a week of content, or one asset repurposed across YouTube and Instagram."
---

# creator-pipeline

Chains the creator skills so one idea becomes a publish-ready package. Read each named skill only when its step runs. Paths relative to `~/.claude/skills/`.

## Inputs to collect once

Niche, channel/profile handle, language, target length, recording capacity per week. Reuse from earlier turns or project files; ask only for what is missing.

## Chain

| # | Step | Skill / module | Output |
|---|---|---|---|
| 1 | What works now in the niche | `yt-viral` (YouTube), `instagram/modules/ig-viral` (IG) | ranked outliers + formula |
| 2 | Plan (if more than one piece) | `yt-plan`, `instagram/modules/ig-plan` | calendar sized to capacity |
| 3 | Script with hook | `yt-script`; reel: `instagram/modules/ig-reel` | scored hooks + full script |
| 4 | Title + thumbnail | `yt-package` | linted pairing |
| 5 | Description, tags | `yt-seo` | search-facing text |
| 6 | After recording: cut list | `yt-edit` (from transcript) | EDL with timecodes |
| 7 | Chapters | `yt-chapters` | validated timestamps |
| 8 | Short-form cuts | `yt-shorts`, `instagram/modules/ig-repurpose` | clip list + scripts |
| 9 | Captions / carousel / stories | `instagram/modules/ig-caption`, `ig-carousel`, `ig-story` | IG assets |
| 10 | Humanize every text asset | `writing-video/modules/humanizer`, IG drafts via `instagram/modules/ig-human` | final copy |
| 11 | Post-publish | `yt-comment`, `instagram/modules/ig-reply` | replies |
| 12 | Review after 48h+ | `yt-retention`, `yt-audit`, `instagram/modules/ig-audit` | fixes for next piece |

Video generation or motion graphics instead of filming -> `writing-video` hub (HyperFrames, Omni, ffmpeg). Role SOPs -> `yt-dream-team`.

## Rules

- Skip steps whose inputs do not exist yet (no transcript -> no steps 6-8); say which are pending.
- Never publish, post or reply on the user's behalf without explicit confirmation.
- Deliver as one markdown package per piece: `content/<slug>.md` in the current project, sections in chain order.

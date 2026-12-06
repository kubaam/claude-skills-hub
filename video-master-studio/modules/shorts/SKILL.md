---
name: shorts
description: >
  Interactive longform-to-shortform video creator. Extracts viral-ready short clips
  from long videos using Claude as the orchestrator. Transcribes with faster-whisper
  (GPU), Claude scores and presents candidate segments interactively, user picks and
  adjusts, Remotion renders premium animated captions (Bold/Bounce/Clean styles),
  FFmpeg exports platform-optimized files (YouTube Shorts, TikTok, Instagram Reels).
  Use when user says "shorts", "short clips", "shortform", "extract clips",
  "tiktok from video", "reels from video", "vertical clips", or "create shorts".
allowed-tools:
  - Bash
  - Read
  - Write
  - Edit
  - AskUserQuestion
  - Task
---

# shorts

Moved: canonical content is in C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/tools/editing/clipper/claude-shorts/SKILL.md (same upstream claude-shorts; factory contract in C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/editing/modules/long-to-short.md). `references/`, `scripts/` and `remotion/` here stay for VMS use; `scripts/transcribe.py` (faster-whisper, a local AI model) is not used by the YT factory.

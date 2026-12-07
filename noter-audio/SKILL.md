---
name: noter-audio
description: "Use for noter audio jobs: high-performance word-level timing, SRT subtitle generation, and UVR audio vocal/instrumental stem separation using native local tools and free Gemini Web Proxy."
---

# Noter Audio Acceleration Skill

YT factory use: see C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/cz-en-style/modules/voice-direction.md (edge-tts word timings -> captions/SRT; the factory uses no Whisper).

Accelerate subtitle generation (`wordtimes.py`, `captions.py`) and vocal/BGM stem separation (`clipper/video_processor.py`) using local CTranslate2/faster-whisper, ffmpeg, and Kokoro TTS.

## Scope & Prohibitions
- Audio, speech, subtitles, and vocal/instrumental separation ONLY.
- Zero local heavy models, zero Pinokio apps, zero Ollama.
- Always enforce CPU/CUDA threading bounds via `hwprofile.whisper_threads()`.

## Tools (`noter_toolkit.py`)
- `deep_research` (`topic="dev"`, `query="faster-whisper ctranslate2 subtitles"`): research current CTranslate2/FFmpeg subtitle best practices before modifying audio/caption pipelines.
- `yt_batch_optimize` (`channel`, `op="captions"`, `limit`, `apply`): runs `captions.py` across channel videos to generate and attach captions (ALWAYS run `apply=false` dry-run first, verify subtitle quality, then `apply=true` to upload).
- Before assuming subtitle outputs succeeded, verify returned SRT/stem files are non-empty and properly timestamped.

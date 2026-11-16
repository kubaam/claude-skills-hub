---
name: noter-audio
description: "Use for noter audio jobs: GPU Whisper word-level timing, SRT subtitle generation, and UVR audio vocal/instrumental stem separation through Pinokio whisper-webui and pinokio_bridge without image generation or upscaling."
---

# Noter Audio & Whisper Acceleration Skill

Accelerate subtitle generation (`wordtimes.py`, `captions.py`) and vocal/BGM stem separation (`clipper/video_processor.py`) using local CUDA CTranslate2/faster-whisper and Pinokio's `whisper-webui` backend.

## Scope & Prohibitions
- Audio, speech, subtitles, and vocal/instrumental separation ONLY.
- Never invoke image generation, diffusion, or video/image upscaling tools.
- Always honor Pinokio's opt-in toggle (`pinokio_bridge.disabled("whisper_webui")`): when disabled, `wordtimes.py` and `captions.py` must cleanly fall back to CPU `faster-whisper` (`hwprofile.whisper_threads()`).

## Tools (`noter_toolkit.py`)
- `deep_research` (`topic="dev"`, `query="faster-whisper ctranslate2 cuda UVR subtitles"`): always research current CUDA/CTranslate2/FFmpeg subtitle best practices before modifying audio/caption pipelines.
- `audio_whisper` (`action="transcribe"`, `media_path`, `language="Automatic Detection"`, `file_format="SRT"`): submits audio/video to Pinokio `whisper-webui` Gradio API and returns clean transcript/SRT text.
- `audio_whisper` (`action="separate"`, `media_path`, `out_dir`): runs `whisper-webui` UVR separation and saves instrumental/vocal stems to `out_dir` (defaults to `.tmp/stems`).
- `pinokio_control` (`action="health"`): verifies CUDA DLL readiness (`whisper_cuda`), `pterm` discovery, and whether `whisper-webui` is currently online.
- `yt_batch_optimize` (`channel`, `op="captions"`, `limit`, `apply`): runs `captions.py` across channel videos to generate and attach captions (ALWAYS run `apply=false` dry-run first, verify subtitle quality, then `apply=true` to upload).
- Before assuming Whisper-WebUI outputs succeeded, verify returned SRT/stem files are non-empty and properly timestamped.

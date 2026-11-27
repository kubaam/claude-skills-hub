# Module: editing and repurposing

Sources: `claude-shorts-main` (MIT; long video -> vertical clips with faster-whisper + Remotion), `OpenChatCut-main`
(AGPL-3.0; local agent-native video editor), `video-talkcraft-main` (PolyForm Noncommercial; talking-head motion
system, written in Chinese).

## Licences decide how these are used
- claude-shorts (MIT): free to use and adapt.
- OpenChatCut (AGPL-3.0): use it as a separate app only. Copying its code into this kit would put the whole kit under
  the AGPL. Not copied.
- video-talkcraft (PolyForm Noncommercial): commercial use of the toolkit needs the author's permission. A monetised
  channel is commercial use. Not copied; only general ideas noted below, in our own words.

## Rules worth keeping
- Long -> short (claude-shorts): transcribe with word timestamps, score 8-12 candidate segments, the user picks, snap
  cut points to silences, reframe by content type (talking head = face-tracked centre crop; screen = letterboxed;
  podcast = speaker tracking), never auto-render without approval, stream-copy when cutting.
- Platform encodes (claude-shorts): YouTube Shorts H.264 High ~12 Mbps AAC 192k; TikTok CRF 18 slow AAC 128k;
  Reels H.264 ~4.5 Mbps (5 Mbps max) AAC 128k. finish.py's defaults upload fine to all three.
- Talking-head motion (general idea): lock every graphic to word-level timestamps of the final voice, plan each
  semantic beat in a shot book before rendering, and avoid slide-like layouts.

## Running it
| Want | Run |
|---|---|
| clips from a long video | `claude-shorts-main/` (Python venv + Remotion) |
| edit a real project with an agent | OpenChatCut as its own app (AGPL) |
| talking-head explainer motion | video-talkcraft only for non-commercial work, or with the author's permission |

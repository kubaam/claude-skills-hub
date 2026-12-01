# Audio sync and export

## Beats with librosa (installed in system Python)
```python
import librosa
y, sr = librosa.load("music.mp3")
tempo, frames = librosa.beat.beat_track(y=y, sr=sr)
beats = librosa.frames_to_time(frames, sr=sr).tolist()   # seconds; put into the spec and key animations on them
```

## Export with ffmpeg (installed)
```bash
ffmpeg -i in.mov -c:v libx264 -crf 20 -pix_fmt yuv420p -movflags +faststart out.mp4      # plays everywhere
ffmpeg -ss 00:00:05 -to 00:00:12 -i in.mp4 -c copy cut.mp4                                 # cut without re-encode (keyframe-aligned)
ffmpeg -i in.mp4 -vf "fps=15,scale=540:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse" out.gif
```
LosslessCut is the GUI for `-c copy` cuts; OBS for screen recording (both GPL, user-run apps).

## Captions
Word-level timing: use the pipeline that already exists (noter's own subtitle path) or `claude-animation-skills/kit/words.py` (Parakeet, needs `setup.sh --voice`). WhisperX is excluded (no local Whisper).

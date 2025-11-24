# yt-dub-local

Create a dubbed version of a video using `yt-dlp`, Groq APIs (whisper v3 and playai-tts) and `ffmpeg`.

Features
- Download video and subtitles via `yt-dlp`.
- If subtitles are not available, optionally transcribe using Groq Whisper v3.
- Translate subtitle cues and synthesize target-language audio using Groq PlayAI TTS.
- Mux video with original & translated audio tracks and subtitle tracks. Sets translated tracks as default.

Environment
- `GROQ_API_KEY` (or use `.env` with `GROQ_API_KEY`)

Quick start
1. Install dependencies:
```
python -m pip install -e .
```
2. Run:
```
yt-dub-local "<url>" --src-lang en --tgt-lang ja
```

Notes
- This project provides wrapper functions for Groq APIs so you can replace implementations later.
- `ffmpeg` must be installed and available on PATH.

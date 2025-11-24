import os
import requests
from pathlib import Path
import subprocess


def synthesize_groq_tts(text: str, lang: str, api_key: str, out_path: Path):
    """Call Groq PlayAI TTS (placeholder) and save WAV to out_path.

    This implementation expects the endpoint to accept JSON {text,lang}
    and return binary audio data (wav).
    """
    endpoint = os.environ.get("GROQ_TTS_ENDPOINT", "https://api.groq.com/v1/playai/tts")
    headers = {"Authorization": f"Bearer {api_key}"}
    payload = {"text": text, "lang": lang}
    r = requests.post(endpoint, headers=headers, json=payload)
    r.raise_for_status()
    # If API returns base64 or JSON, user can adapt; assume raw wav bytes
    with open(out_path, "wb") as f:
        f.write(r.content)


def concat_cues_with_timing(audio_files_with_times, out_path: Path):
    """Concatenate per-cue WAVs into a single audio track, inserting silence to match cue timings.

    `audio_files_with_times` is list of tuples (wav_path, start, end) where start/end are VTT timestamps like 00:00:01.000
    """
    # Convert VTT timestamp to seconds
    def ts_to_s(ts: str) -> float:
        parts = ts.split(":")
        h, m = int(parts[0]), int(parts[1])
        s = float(parts[2])
        return h * 3600 + m * 60 + s

    tmpdir = out_path.parent
    segments = []
    prev_end = 0.0
    listfile = tmpdir / "concat_list.txt"
    with open(listfile, "w", encoding="utf-8") as lf:
        for wav, start_ts, end_ts in audio_files_with_times:
            start = ts_to_s(start_ts)
            end = ts_to_s(end_ts)
            # If there's a gap between prev_end and start, make silence file
            gap = max(0.0, start - prev_end)
            if gap > 0.02:
                silence_path = tmpdir / f"silence_{int(prev_end*1000)}.wav"
                # create silence via ffmpeg
                subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", f"anullsrc=r=48000:cl=mono", "-t", f"{gap}", str(silence_path)])
                lf.write(f"file '{silence_path.as_posix()}'\n")
            lf.write(f"file '{wav.as_posix()}'\n")
            prev_end = end

    # Finally concat into out_path
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(listfile), "-c", "copy", str(out_path)])

from pathlib import Path
import subprocess


def mux_tracks(video_path: Path, original_audio: Path, translated_audio: Path, original_vtt: Path, translated_vtt: Path, output: Path, set_default_lang: str = None):
    """Mux video with original and translated audio/subtitle tracks using ffmpeg.

    - If `original_audio` is None, ffmpeg will copy audio from `video_path`.
    - Sets translated audio and subtitle as default if possible.
    """
    # Build ffmpeg inputs
    cmd = ["ffmpeg", "-y", "-i", str(video_path)]

    if translated_audio:
        cmd += ["-i", str(translated_audio)]
    if original_audio:
        cmd += ["-i", str(original_audio)]
    if original_vtt:
        cmd += ["-i", str(original_vtt)]
    if translated_vtt:
        cmd += ["-i", str(translated_vtt)]

    # mapping: keep video stream 0:v:0
    map_args = ["-map", "0:v:0"]
    # audio: prefer original audio in video (0:a:0) and translated_audio as additional
    map_args += ["-map", "0:a:0"] if has_stream(video_path, "a") else []
    if translated_audio:
        # translated audio is next input index depending on what was present
        idx = 1
        map_args += ["-map", f"{idx}:a:0"]

    # subtitles mapping
    if original_vtt:
        idx = 2 if translated_audio and not original_audio else 3
        map_args += ["-map", f"{idx}:0"]
    if translated_vtt:
        idx = 3 if translated_audio and original_vtt else 2
        map_args += ["-map", f"{idx}:0"]

    cmd += map_args

    # codec copy for streams where possible, and set metadata for language/default
    cmd += ["-c:v", "copy"]
    # audio streams: copy
    cmd += ["-c:a", "aac"]

    # subtitle: copy
    cmd += ["-c:s", "mov_text"]

    # set default dispositions: ffmpeg uses -disposition:a:N and -disposition:s:N
    # we want to make translated audio/subtitle default (first audio track is original)
    # This mapping is approximate and may need adjustment per input details
    if set_default_lang:
        # Mark all audio/subs not default, then mark translated ones default
        cmd += ["-disposition:a:0", "0"]
        if translated_audio:
            cmd += ["-disposition:a:1", "default"]
        if original_vtt:
            cmd += ["-disposition:s:0", "0"]
        if translated_vtt:
            cmd += ["-disposition:s:1", "default"]

    cmd += [str(output)]

    subprocess.run(cmd)


def has_stream(file: Path, kind: str) -> bool:
    # quick probe via ffprobe
    import json, subprocess

    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        f"{kind}",
        "-show_entries",
        "stream=index",
        "-of",
        "json",
        str(file),
    ]
    p = subprocess.run(cmd, capture_output=True)
    try:
        j = json.loads(p.stdout)
        return bool(j.get("streams"))
    except Exception:
        return False

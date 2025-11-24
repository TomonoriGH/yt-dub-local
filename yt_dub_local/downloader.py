from pathlib import Path
import yt_dlp


def download_media(url: str, out_dir: Path):
    """Download video, extract audio, and attempt to download subtitles.

    Returns (video_path, audio_path, vtt_path_or_None)
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    ydl_opts = {
        "outtmpl": str(out_dir / "%(id)s.%(ext)s"),
        "writesubtitles": True,
        "writeautomaticsub": True,
        "subtitlesformat": "vtt",
        "skip_download": False,
        "format": "best",
    }

    video_path = None
    vtt_path = None
    audio_path = out_dir / "extracted_audio.wav"

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        # find the downloaded file
        filename = ydl.prepare_filename(info)
        video_path = Path(filename)

    # find any .vtt files in out_dir
    vtts = list(out_dir.glob("*.vtt"))
    if vtts:
        # pick first
        vtt_path = vtts[0]

    # extract audio to WAV using ffmpeg via yt-dlp postprocessor or external call
    # We'll try yt-dlp's postprocessor
    ydl_opts2 = {"format": "bestaudio/best", "outtmpl": str(out_dir / "_audio.%(ext)s")}
    with yt_dlp.YoutubeDL(ydl_opts2) as ydl:
        info = ydl.extract_info(url, download=False)
        try:
            ydl.process_info(info)
        except Exception:
            pass

    # Look for audio file (m4a, webm, mp3)
    for ext in ("m4a", "webm", "mp3", "mka", "wav"):
        f = out_dir / f"_audio.{ext}"
        if f.exists():
            # convert to WAV using ffmpeg
            from subprocess import run

            run(["ffmpeg", "-y", "-i", str(f), str(audio_path)])
            break

    return video_path, audio_path, vtt_path

import argparse
import os
import sys
import tempfile
from pathlib import Path
from dotenv import load_dotenv

from . import downloader, transcriber, tts, muxer


def parse_args():
    p = argparse.ArgumentParser(description="Create dubbed video from URL")
    p.add_argument("url", help="URL to download (video page or direct media URL)")
    p.add_argument("--src-lang", default="auto", help="source language (or 'auto')")
    p.add_argument("--tgt-lang", required=True, help="target language for dubbing")
    p.add_argument("--output", default="dubbed_output.mp4", help="output filename")
    group = p.add_mutually_exclusive_group()
    group.add_argument("--force-whisper", action="store_true", help="always use Groq Whisper for transcription")
    group.add_argument("--no-whisper", action="store_true", help="do not use Whisper; fail if yt-dlp has no subtitles")
    p.add_argument("--keep-temp", action="store_true", help="keep temporary files")
    return p.parse_args()


def main():
    args = parse_args()
    load_dotenv()
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        print("GROQ_API_KEY not set in env or .env", file=sys.stderr)
        sys.exit(1)

    tmpdir = Path(tempfile.mkdtemp(prefix="ytdub_"))

    try:
        print("Downloading video and subtitles...")
        video_path, audio_path, vtt_path = downloader.download_media(args.url, tmpdir)

        if (vtt_path is None) or args.force_whisper:
            if args.no_whisper:
                print("No subtitles available and --no-whisper set. Exiting.")
                sys.exit(1)
            print("Transcribing audio via Groq Whisper...")
            vtt_content = transcriber.transcribe_with_groq(audio_path, api_key, args.src_lang)
            vtt_path = tmpdir / "transcript.vtt"
            vtt_path.write_text(vtt_content, encoding="utf-8")

        print("Parsing cues and translating...")
        cues = transcriber.parse_vtt(vtt_path)

        translated_cues = []
        audio_files = []
        for i, cue in enumerate(cues):
            text = cue[2]
            translated = transcriber.translate_text_groq(text, args.src_lang, args.tgt_lang, api_key)
            translated_cues.append((cue[0], cue[1], translated))
            wav_out = tmpdir / f"tts_{i:04d}.wav"
            tts.synthesize_groq_tts(translated, args.tgt_lang, api_key, wav_out)
            audio_files.append((wav_out, cue[0], cue[1]))

        translated_vtt = transcriber.cues_to_vtt(translated_cues)
        translated_vtt_path = tmpdir / "translated.vtt"
        translated_vtt_path.write_text(translated_vtt, encoding="utf-8")

        print("Assembling translated audio track...")
        translated_audio = tmpdir / "translated_audio.wav"
        tts.concat_cues_with_timing(audio_files, translated_audio)

        print("Muxing into final file...")
        muxer.mux_tracks(
            video_path,
            original_audio=None,
            translated_audio=translated_audio,
            original_vtt=vtt_path,
            translated_vtt=translated_vtt_path,
            output=Path(args.output),
            set_default_lang=args.tgt_lang,
        )

        print(f"Done. Output: {args.output}")

    finally:
        if args.keep_temp:
            print(f"Temp files kept at {tmpdir}")
        else:
            try:
                import shutil

                shutil.rmtree(tmpdir)
            except Exception:
                pass


if __name__ == "__main__":
    main()

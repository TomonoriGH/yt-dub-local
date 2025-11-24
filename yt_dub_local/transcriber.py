import os
import re
from typing import List, Tuple
import requests


def transcribe_with_groq(audio_path, api_key, language="auto"):
    """Placeholder implementation for calling Groq Whisper v3.

    Returns VTT string. You can replace endpoint/behaviour as needed.
    """
    endpoint = os.environ.get("GROQ_WHISPER_ENDPOINT", "https://api.groq.com/v1/whisper/transcriptions")
    headers = {"Authorization": f"Bearer {api_key}"}
    files = {"file": open(audio_path, "rb")}
    data = {"model": "whisper-1", "language": language}
    r = requests.post(endpoint, headers=headers, files=files, data=data)
    r.raise_for_status()
    # Expect VTT text in response body
    return r.text


_VTT_CUE_RE = re.compile(r"(\d{2}:\d{2}:\d{2}\.\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}\.\d{3})\s*\n(.*?)\n\n", re.S)


def parse_vtt(vtt_path) -> List[Tuple[str, str, str]]:
    """Parse a VTT file into list of (start, end, text) cues.
    Returns cues in order.
    """
    text = open(vtt_path, encoding="utf-8").read()
    # If file starts with WEBVTT, strip header
    if text.startswith("WEBVTT"):
        text = text.split("\n", 1)[1]
    cues = []
    # Simple parse: find timestamp lines then texts
    # This is permissive; for more robust parsing use a proper VTT parser
    parts = re.split(r"\n\n+", text.strip())
    for part in parts:
        lines = part.strip().splitlines()
        if not lines:
            continue
        # if first line is an index, skip
        if re.match(r"^\d+$", lines[0].strip()):
            lines = lines[1:]
            if not lines:
                continue
        if "-->" not in lines[0]:
            # sometimes cues have no timestamps; skip
            continue
        times = lines[0]
        start, _, end = times.partition("-->")
        text = "\n".join(lines[1:]).strip()
        cues.append((start.strip(), end.strip(), text))
    return cues


def cues_to_vtt(cues) -> str:
    out = ["WEBVTT\n"]
    for i, (start, end, text) in enumerate(cues, start=1):
        out.append(str(i))
        out.append(f"{start} --> {end}")
        out.append(text)
        out.append("")
    return "\n".join(out)


def translate_text_groq(text: str, src_lang: str, tgt_lang: str, api_key: str) -> str:
    """Placeholder for translation via Groq (or other) API.

    This function calls an HTTP endpoint and returns translated text.
    Replace endpoint as needed.
    """
    endpoint = os.environ.get("GROQ_TRANSLATE_ENDPOINT", "https://api.groq.com/v1/translate")
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {"source": text, "source_language": src_lang, "target_language": tgt_lang}
    r = requests.post(endpoint, headers=headers, json=payload)
    r.raise_for_status()
    data = r.json()
    # Expect {"translation": "..."}
    return data.get("translation") or data.get("text") or text

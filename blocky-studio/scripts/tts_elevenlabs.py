#!/usr/bin/env python3
"""Generate narration.wav from a script using the ElevenLabs text-to-speech API.

No third-party packages: uses the standard library plus ffmpeg for conversion.

Usage:
    ELEVENLABS_API_KEY=sk_... python scripts/tts_elevenlabs.py \
        projects/<name>/script.txt projects/<name>/audio/narration.wav

Environment variables:
    ELEVENLABS_API_KEY     required, your ElevenLabs key (never commit it)
    ELEVENLABS_VOICE_ID    optional, an exact voice id
    ELEVENLABS_VOICE_NAME  optional, a voice name to look up (e.g. "Charlie")
    ELEVENLABS_MODEL       optional, default "eleven_multilingual_v2"

The output is mono 48 kHz WAV, the format the alignment scripts expect.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request

API = "https://api.elevenlabs.io/v1"
PREFERRED = ["Charlie", "Will", "Liam", "Josh", "Adam"]
SETTINGS = {
    "stability": 0.35,
    "similarity_boost": 0.8,
    "style": 0.45,
    "use_speaker_boost": True,
}


def request(url, key, data=None, accept="application/json"):
    headers = {"xi-api-key": key, "Accept": accept}
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=headers, method="POST" if data is not None else "GET")
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:500]
        sys.exit(f"ElevenLabs HTTP {e.code}: {detail}")


def pick_voice(key):
    voice_id = os.environ.get("ELEVENLABS_VOICE_ID")
    if voice_id:
        return voice_id, voice_id
    voices = json.loads(request(f"{API}/voices", key)).get("voices", [])
    if not voices:
        sys.exit("No voices on this account.")
    want = os.environ.get("ELEVENLABS_VOICE_NAME")
    if want:
        for v in voices:
            if v.get("name", "").lower() == want.lower():
                return v["voice_id"], v["name"]
        sys.exit(f"Voice '{want}' not found. Available: " + ", ".join(v.get("name", "?") for v in voices))
    for name in PREFERRED:
        for v in voices:
            if v.get("name") == name:
                return v["voice_id"], v["name"]
    v = voices[0]
    return v["voice_id"], v.get("name", v["voice_id"])


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        sys.exit("Set ELEVENLABS_API_KEY first (do not paste it in chat).")
    src, out = sys.argv[1], sys.argv[2]
    text = open(src, encoding="utf-8").read().strip()
    if not text:
        sys.exit(f"{src} is empty")
    model = os.environ.get("ELEVENLABS_MODEL", "eleven_multilingual_v2")
    voice_id, voice_name = pick_voice(key)
    print(f"voice: {voice_name} ({voice_id})  model: {model}  chars: {len(text)} (~{len(text)} credits)")
    audio = request(
        f"{API}/text-to-speech/{voice_id}?output_format=mp3_44100_128",
        key,
        {"text": text, "model_id": model, "voice_settings": SETTINGS},
        accept="audio/mpeg",
    )
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
        tmp.write(audio)
        tmp_path = tmp.name
    try:
        subprocess.run(
            [shutil.which("ffmpeg") or "ffmpeg", "-y", "-loglevel", "error",
             "-i", tmp_path, "-ac", "1", "-ar", "48000", out],
            check=True,
        )
    finally:
        os.unlink(tmp_path)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()

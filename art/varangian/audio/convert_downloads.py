"""Convert the author's named Varangian ElevenLabs files without touching the source MP3s.

Run: py -3.13 -B art/varangian/audio/convert_downloads.py
Requires ffmpeg on PATH, or ``pip install imageio-ffmpeg==0.6.0``.
Adapted from art/hoplite/audio/convert_downloads.py. Names follow art/voices/VARANGIAN.md:
the 19 native Sword speech families plus the custom Recruit1 line, which is optional
and reported as missing until it is recorded. There is no victory voice line.
"""

from __future__ import annotations

import argparse
import array
import hashlib
import json
import shutil
import subprocess
import sys
import wave
from pathlib import Path

REQUIRED = (
    *(f"Varangian_s{i}" for i in range(1, 7)),
    *(f"Varangian_m{i}" for i in range(1, 6)),
    *(f"Varangian_ATKW{i}" for i in range(1, 5)),
    "Varangian_Disband1",
    *(f"Varangian_Moat{i}" for i in range(1, 4)),
)
OPTIONAL = ("Varangian_Recruit1",)
NAMES = (*REQUIRED, *OPTIONAL)


def ffmpeg_executable() -> str:
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError as exc:
        raise SystemExit("ffmpeg not found; install imageio-ffmpeg==0.6.0") from exc


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path.home() / "Downloads")
    parser.add_argument("--dest", type=Path, default=Path(__file__).parent)
    args = parser.parse_args()
    missing = [name for name in REQUIRED if not (args.source / f"{name}.mp3").is_file()]
    if missing:
        raise SystemExit("Missing named MP3s: " + ", ".join(missing))
    absent = [name for name in OPTIONAL if not (args.source / f"{name}.mp3").is_file()]
    exe = ffmpeg_executable()
    args.dest.mkdir(parents=True, exist_ok=True)
    converted = 0
    sources = []
    for name in NAMES:
        if name in absent:
            continue
        source = args.source / f"{name}.mp3"
        destination = args.dest / f"{name}.wav"
        temp = args.dest / f"{name}.wav.tmp"
        before = sha256(source)
        command = [exe, "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
                   "-i", str(source), "-map", "0:a:0", "-ac", "1", "-ar", "44100",
                   "-c:a", "pcm_s16le", "-f", "wav", str(temp)]
        try:
            subprocess.run(command, check=True)
            with wave.open(str(temp), "rb") as wav:
                if (wav.getnchannels() != 1 or wav.getframerate() != 44100 or
                        wav.getsampwidth() != 2 or wav.getnframes() == 0 or
                        wav.getcomptype() != "NONE"):
                    raise RuntimeError(f"Invalid converted PCM WAV: {name}")
                frames = wav.getnframes()
                pcm = wav.readframes(frames)
            if sha256(source) != before:
                raise RuntimeError(f"Source MP3 changed during conversion: {source}")
            temp.replace(destination)
            samples = array.array("h", pcm)
            if sys.byteorder != "little":
                samples.byteswap()
            sources.append({"name": source.name, "sha256": before,
                            "master": destination.name, "masterSHA256": sha256(destination),
                            "seconds": round(frames / 44100, 3),
                            "peak": max(map(abs, samples)),
                            "clippedSamples": sum(abs(v) >= 32767 for v in samples)})
            converted += 1
            print(f"{name}.wav")
        finally:
            temp.unlink(missing_ok=True)
    print(f"Converted {converted} named clips. Source MP3s untouched; no victory clip.")
    (args.dest / "VarangianVoiceSources.json").write_text(json.dumps(
        {"sourceDirectory": str(args.source), "sourceMP3sUnchanged": True,
         "processing": "straight decode to mono 44.1 kHz signed16 PCM; no trim or gain change",
         "entries": sources}, indent=2) + "\n", encoding="utf-8")
    if absent:
        print("Not recorded yet (optional): " + ", ".join(f"{name}.mp3" for name in absent))


if __name__ == "__main__":
    main()

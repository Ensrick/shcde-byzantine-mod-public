"""Convert the author's named ElevenLabs files without touching the source MP3s.

Run: py -3.13 art/hoplite/audio/convert_downloads.py
Requires ffmpeg on PATH, or ``pip install imageio-ffmpeg==0.6.0``.
The 26 native speech families and one custom recruitment line are deliberate;
there is no victory voice line.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import wave
from pathlib import Path

NAMES = (
    *(f"Hoplite_S{i}" for i in range(1, 7)),
    *(f"Hoplite_M{i}" for i in range(1, 6)),
    *(f"Hoplite_ATKS{i}" for i in range(1, 5)),
    *(f"Hoplite_ATKW{i}" for i in range(1, 5)),
    "Hoplite_Disband1",
    *(f"Hoplite_Ladder{i}" for i in range(1, 4)),
    *(f"Hoplite_Moat{i}" for i in range(1, 4)),
    "Hoplite_Recruit1",
)


def ffmpeg_executable() -> str:
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError as exc:
        raise SystemExit("ffmpeg not found; install imageio-ffmpeg==0.6.0") from exc


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path.home() / "Downloads")
    parser.add_argument("--dest", type=Path, default=Path(__file__).parent)
    parser.add_argument("--alias", action="append", default=[], metavar="DEST=SOURCE",
                        help="Use another named recording for this required slot (stems without extensions)")
    args = parser.parse_args()
    aliases = {}
    for value in args.alias:
        pair = value.split("=")
        if len(pair) != 2 or any(name not in NAMES for name in pair) or pair[0] in aliases:
            parser.error("Alias must be a unique required DEST=SOURCE name: " + value)
        aliases[pair[0]] = pair[1]
    missing = [name for name in NAMES
               if not (args.source / f"{aliases.get(name, name)}.mp3").is_file()]
    if missing:
        raise SystemExit("Missing named MP3s: " + ", ".join(missing))
    exe = ffmpeg_executable()
    args.dest.mkdir(parents=True, exist_ok=True)
    sources = []
    for name in NAMES:
        source_name = aliases.get(name, name)
        source = args.source / f"{source_name}.mp3"
        destination = args.dest / f"{name}.wav"
        temp = args.dest / f"{name}.wav.tmp"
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
            temp.replace(destination)
            sources.append({"slot": destination.name, "source": str(source.resolve()),
                            "sourceName": source.name, "aliased": source_name != name,
                            "sourceSha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                            "wavSha256": hashlib.sha256(destination.read_bytes()).hexdigest()})
            print(f"{name}.wav")
        finally:
            temp.unlink(missing_ok=True)
    (args.dest / "HopliteVoiceSources.json").write_text(
        json.dumps({"schema": "hoplite_voice_sources/1", "entries": sources}, indent=2) + "\n",
        encoding="utf-8")
    print(f"Converted {len(NAMES)} slots from {len(set(row['source'] for row in sources))} recordings. "
          "Source MP3s untouched; no victory clip.")


if __name__ == "__main__":
    main()

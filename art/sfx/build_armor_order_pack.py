"""Pack the author's five ElevenLabs armor SFX for local order-feedback QA.

Source WAVs stay in Downloads. The deterministic PCM pack is an ignored local
build output, and its manifest records the exact files used.
"""

from __future__ import annotations

import hashlib
import json
import struct
import wave
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DOWNLOADS = Path.home() / "Downloads"
OUTPUT = ROOT / "runtime/preview/out/audio/ArmorOrders.dat"
SOURCES = (
    ("clanking_of_armor_wh_#1-1790544769780.wav", "5cb4ca9bd193df3145d45161ec1a5255d7f59f2b02cd432b72c957bf4a6bbaac"),
    ("clanking_of_armor_wh_#2-1790544778297.wav", "ee5488f7411b4ef8da00231d1259a72939dbcdb1c3d52f816bba18462fecacf9"),
    ("clanking_of_armor_wh_#3-1790544783661.wav", "961bc8c09d327785211c8443c285fffc442cbb351f4767b2721c6c2f2c1e33f1"),
    ("armor_clanking_while_#1-1790545027398.wav", "5a57c83fddea269efa4b81441f606f77d57d487be1b4e68d48aecff43b684710"),
    ("armor_clanking_while_#2-1790545037581.wav", "01732ff252cf366054bbac7af5163ed0128401a6c9f633f7b0d64be42932b136"),
)


def main() -> None:
    pack = bytearray(b"ARMRORD1" + struct.pack("<I", len(SOURCES)))
    entries = []
    for name, expected_sha in SOURCES:
        path = DOWNLOADS / name
        raw = path.read_bytes()
        sha = hashlib.sha256(raw).hexdigest()
        if sha != expected_sha:
            raise ValueError(f"Changed armor source {name}: {sha}")
        with wave.open(str(path), "rb") as source:
            rate, channels, width, frames = (
                source.getframerate(), source.getnchannels(), source.getsampwidth(), source.getnframes()
            )
            if (rate, channels, width) != (48000, 2, 2) or frames not in (96000, 153600):
                raise ValueError(f"Unexpected armor WAV format or length: {name}")
            pcm = source.readframes(frames)
        if len(pcm) != frames * channels * width:
            raise ValueError(f"Truncated armor WAV: {name}")
        pack.extend(struct.pack("<IIII", rate, channels, frames, len(pcm)))
        pack.extend(pcm)
        entries.append({"name": name, "sourceSHA256": sha, "seconds": frames / rate})
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_bytes(pack)
    manifest = {
        "schema": "byzantine-armor-orders/1",
        "source": "ElevenLabs Sound Effects; commercial rights require paid-plan generation",
        "clips": len(entries),
        "containerSHA256": hashlib.sha256(pack).hexdigest(),
        "entries": entries,
    }
    OUTPUT.with_suffix(".json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"{OUTPUT}: {len(entries)} clips, {len(pack)} bytes, SHA-256 {manifest['containerSHA256']}")


if __name__ == "__main__":
    main()

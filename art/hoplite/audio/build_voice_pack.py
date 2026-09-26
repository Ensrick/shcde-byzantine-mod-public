"""Build the Hoplite runtime DAT from the 27 converted mono PCM WAV masters.

The container is an obfuscated, reproducible copy of the author's recordings,
not encryption/security. Runtime decodes a selected clip into memory only.
Run after convert_downloads.py: py -3.13 art/hoplite/audio/build_voice_pack.py
"""

from __future__ import annotations

import hashlib
import io
import json
import struct
import wave
from pathlib import Path

from convert_downloads import NAMES

MAGIC = b"HPLTVOX1"
KEY = hashlib.sha256(b"ByzantineMod/HopliteVoices/v1").digest()
ROOT = Path(__file__).parent
DEST = ROOT.parents[2] / "runtime" / "preview" / "out" / "audio" / "HopliteVoices.dat"


def encode(pcm: bytes, nonce: bytes) -> bytes:
    payload = bytearray(pcm)
    for offset in range(0, len(payload), 32):
        block = hashlib.sha256(KEY + nonce + (offset // 32).to_bytes(4, "little")).digest()
        for i in range(min(32, len(payload) - offset)):
            payload[offset + i] ^= block[i]
    return bytes(payload)


def main() -> None:
    parts = io.BytesIO()
    manifest = []
    for name in NAMES:
        path = ROOT / f"{name}.wav"
        if not path.is_file():
            raise SystemExit(f"Missing converted voice master: {path}")
        with wave.open(str(path), "rb") as wav:
            channels, width, rate, frames = (
                wav.getnchannels(), wav.getsampwidth(), wav.getframerate(), wav.getnframes()
            )
            pcm = wav.readframes(frames)
        if (channels, width, rate) != (1, 2, 44100) or frames <= 0 or len(pcm) != frames * 2:
            raise SystemExit(f"Unexpected WAV format: {path}")
        nonce = hashlib.sha256(path.name.encode("ascii") + pcm).digest()[:16]
        encoded = encode(pcm, nonce)
        label = path.name.encode("ascii")
        parts.write(struct.pack("<H", len(label)) + label)
        parts.write(struct.pack("<IHI", rate, channels, frames))
        parts.write(nonce)
        parts.write(struct.pack("<I", len(encoded)) + encoded)
        manifest.append({"name": path.name, "seconds": round(frames / rate, 3),
                         "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    DEST.parent.mkdir(parents=True, exist_ok=True)
    DEST.write_bytes(MAGIC + struct.pack("<I", len(NAMES)) + parts.getvalue())
    report = {"container": DEST.name, "clips": len(NAMES),
              "containerSHA256": hashlib.sha256(DEST.read_bytes()).hexdigest(),
              "entries": manifest, "victoryVoice": False}
    DEST.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Packed {len(NAMES)} clips, {sum(x['seconds'] for x in manifest):.1f}s -> {DEST}")


if __name__ == "__main__":
    main()

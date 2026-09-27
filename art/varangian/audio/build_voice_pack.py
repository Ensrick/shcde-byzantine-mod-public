"""Build the Varangian runtime DAT from the converted mono PCM WAV masters.

Same container layout as art/hoplite/audio/build_voice_pack.py (HopliteVoices.dat), with its own
magic and key, so neither plugin can load the other's pack. It is an obfuscated, reproducible copy
of the author's recordings, not encryption/security; ByzantineUnits decodes a clip into memory only.
The 19 native Sword_* lines are required; Varangian_Recruit1 is packed only once it is recorded.
Run after convert_downloads.py: py -3.13 -B art/varangian/audio/build_voice_pack.py
"""

from __future__ import annotations

import hashlib
import io
import json
import struct
import wave
from pathlib import Path

from convert_downloads import OPTIONAL, REQUIRED

MAGIC = b"VRNGVOX1"
KEY = hashlib.sha256(b"ByzantineMod/VarangianVoices/v1").digest()
ROOT = Path(__file__).parent
DEST = ROOT.parents[2] / "runtime" / "preview" / "out" / "audio" / "VarangianVoices.dat"


def encode(pcm: bytes, nonce: bytes) -> bytes:
    payload = bytearray(pcm)
    for offset in range(0, len(payload), 32):
        block = hashlib.sha256(KEY + nonce + (offset // 32).to_bytes(4, "little")).digest()
        for i in range(min(32, len(payload) - offset)):
            payload[offset + i] ^= block[i]
    return bytes(payload)


def main() -> None:
    names = [*REQUIRED, *(name for name in OPTIONAL if (ROOT / f"{name}.wav").is_file())]
    parts = io.BytesIO()
    manifest = []
    for name in names:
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
        native = "Sword_" + name[len("Varangian_"):] + ".wav" if name in REQUIRED else None
        manifest.append({"name": path.name, "native": native, "seconds": round(frames / rate, 3),
                         "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    DEST.parent.mkdir(parents=True, exist_ok=True)
    DEST.write_bytes(MAGIC + struct.pack("<I", len(names)) + parts.getvalue())
    report = {"container": DEST.name, "clips": len(names),
              "containerSHA256": hashlib.sha256(DEST.read_bytes()).hexdigest(),
              "entries": manifest, "recruit": "Varangian_Recruit1" in names, "victoryVoice": False}
    DEST.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Packed {len(names)} clips, {sum(x['seconds'] for x in manifest):.1f}s -> {DEST}")
    missing = [name for name in OPTIONAL if name not in names]
    if missing:
        print("Not packed (not recorded yet): " + ", ".join(missing))


if __name__ == "__main__":
    main()

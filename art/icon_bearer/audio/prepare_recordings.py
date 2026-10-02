"""Convert and pack 24 approved IconBearer MP3s, preserving originals.
Run: py -3.13 -B art/icon_bearer/audio/prepare_recordings.py
Uses the established mono 44.1 kHz signed-16 PCM voice-pack layout.
"""
from __future__ import annotations
import argparse
import array
import hashlib
import io
import json
import shutil
import struct
import subprocess
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEST = ROOT.parents[2] / "runtime" / "preview" / "out" / "audio" / "IconBearerVoices.dat"
MAGIC = b"ICONVOX1"
KEY = hashlib.sha256(b"ByzantineMod/IconBearerVoices/v1").digest()
NAMES = (
    *(f"IconBearer_S{i}" for i in range(1, 7)),
    *(f"IconBearer_M{i}" for i in range(1, 6)),
    *(f"IconBearer_ATKS{i}" for i in range(1, 5)),
    *(f"IconBearer_Heal{i}" for i in range(1, 5)),
    "IconBearer_Disband1", *(f"IconBearer_Moat{i}" for i in range(1, 4)),
    "IconBearer_Recruit1",
)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def encode(pcm, nonce):
    payload = bytearray(pcm)
    for offset in range(0, len(payload), 32):
        block = hashlib.sha256(KEY + nonce + struct.pack("<I", offset // 32)).digest()
        for i in range(min(32, len(payload) - offset)):
            payload[offset + i] ^= block[i]
    return bytes(payload)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path.home() / "Downloads")
    args = parser.parse_args()
    missing = [n for n in NAMES if not (args.source / (n + ".mp3")).is_file()]
    if missing:
        raise SystemExit("Missing MP3s: " + ", ".join(missing))
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        import imageio_ffmpeg
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    entries, sources = [], []
    parts = io.BytesIO()
    for name in NAMES:
        source, target = args.source / (name + ".mp3"), ROOT / (name + ".wav")
        temp = target.with_suffix(".wav.tmp")
        original_hash = sha(source)
        try:
            subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
                            "-i", str(source), "-map", "0:a:0", "-ac", "1", "-ar", "44100",
                            "-c:a", "pcm_s16le", "-f", "wav", str(temp)], check=True)
            with wave.open(str(temp), "rb") as wav:
                if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (1, 2, 44100):
                    raise ValueError("Unexpected WAV format: " + name)
                frames = wav.getnframes()
                pcm = wav.readframes(frames)
            if frames <= 0 or len(pcm) != frames * 2:
                raise ValueError("Empty/truncated master: " + name)
            if sha(source) != original_hash:
                raise ValueError("Source MP3 changed: " + name)
            samples = array.array("h", pcm)
            if sys.byteorder != "little":
                samples.byteswap()
            peak = max(abs(v) for v in samples)
            clipped = sum(abs(v) >= 32767 for v in samples)
            if peak == 0:
                raise ValueError("Silent recording: " + name)
            temp.replace(target)
        finally:
            temp.unlink(missing_ok=True)
        label = target.name.encode("ascii")
        nonce = hashlib.sha256(label + pcm).digest()[:16]
        payload = encode(pcm, nonce)
        parts.write(struct.pack("<H", len(label)) + label)
        parts.write(struct.pack("<IHI", 44100, 1, frames) + nonce)
        parts.write(struct.pack("<I", len(payload)) + payload)
        sources.append({"name": source.name, "sha256": original_hash, "master": target.name,
                        "masterSHA256": sha(target), "seconds": round(frames / 44100, 3),
                        "peak": peak, "clippedSamples": clipped})
        entries.append({"name": target.name,
                        "native": None if name.endswith("_Recruit1") else "Healer_" + name[11:] + ".wav",
                        "seconds": round(frames / 44100, 3), "sha256": sha(target)})
    DEST.parent.mkdir(parents=True, exist_ok=True)
    DEST.write_bytes(MAGIC + struct.pack("<I", len(NAMES)) + parts.getvalue())
    manifest = {"container": DEST.name, "clips": len(entries), "containerSHA256": sha(DEST),
                "entries": entries, "recruit": True, "victoryVoice": False}
    DEST.with_suffix(".json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (ROOT / "IconBearerVoiceSources.json").write_text(json.dumps(
        {"sourceDirectory": str(args.source), "sourceMP3sUnchanged": True, "entries": sources},
        indent=2) + "\n", encoding="utf-8")
    print(f"Prepared {len(entries)} IconBearer clips, {sum(e['seconds'] for e in entries):.1f}s")
    print("Clipped PCM samples:", sum(e["clippedSamples"] for e in sources))
    print("Pack SHA-256:", manifest["containerSHA256"])

if __name__ == "__main__":
    main()





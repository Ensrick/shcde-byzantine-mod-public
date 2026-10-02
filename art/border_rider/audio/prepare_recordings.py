"""Convert and pack 20 approved BorderRider MP3s, preserving originals.
Run: py -3.13 -B art/border_rider/audio/prepare_recordings.py
Uses the established mono 44.1 kHz signed-16 PCM voice-pack layout.
"""
from __future__ import annotations
import argparse
import array
import hashlib
import io
import json
import math
import shutil
import struct
import subprocess
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEST = ROOT.parents[2] / "runtime" / "preview" / "out" / "audio" / "BorderRiderVoices.dat"
MAGIC = b"BRDRVOX1"
KEY = hashlib.sha256(b"ByzantineMod/BorderRiderVoices/v1").digest()
GAIN_DB = 5.1
PEAK_CEILING_DBFS = -1.0
NAMES = (
    *(f"BorderRider_S{i}" for i in range(1, 7)),
    *(f"BorderRider_M{i}" for i in range(1, 6)),
    "BorderRider_ATKA1", "BorderRider_ATKH1",
    *(f"BorderRider_ATKM{i}" for i in range(1, 5)),
    "BorderRider_Disband1", "BorderRider_Moat1", "BorderRider_Recruit1",
)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def levels(pcm):
    samples = array.array("h", pcm)
    if sys.byteorder != "little":
        samples.byteswap()
    windows = [samples[i:i + 882] for i in range(0, len(samples), 882)]
    active = [w for w in windows if max(map(abs, w), default=0) >= 328]
    rms = math.sqrt(sum(v * v for w in active for v in w) /
                    max(1, sum(len(w) for w in active)))
    peak = max(map(abs, samples), default=0)
    return {"activeRmsDBFS": round(20 * math.log10(max(rms, 1) / 32768), 2),
            "peakDBFS": round(20 * math.log10(max(peak, 1) / 32768), 2),
            "peak": peak, "clippedSamples": sum(abs(v) >= 32767 for v in samples)}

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
    parser.add_argument("--gain-db", type=float, default=GAIN_DB)
    args = parser.parse_args()
    if not math.isfinite(args.gain_db) or not 0 <= args.gain_db <= 12:
        raise SystemExit("Gain must be finite and between 0 and 12 dB.")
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
        processed = target.with_suffix(".processed.wav.tmp")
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
            before = levels(pcm)
            ceiling = 10 ** (PEAK_CEILING_DBFS / 20)
            filters = (f"volume={args.gain_db}dB,alimiter=limit={ceiling:.9f}:"
                       "attack=5:release=50:level=false:latency=true")
            subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
                            "-i", str(temp), "-af", filters, "-c:a", "pcm_s16le",
                            "-f", "wav", str(processed)], check=True)
            with wave.open(str(processed), "rb") as wav:
                if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate(), wav.getnframes()) != (1, 2, 44100, frames):
                    raise ValueError("Level correction changed format or duration: " + name)
                pcm = wav.readframes(frames)
            after = levels(pcm)
            if after["clippedSamples"] or after["peakDBFS"] > PEAK_CEILING_DBFS + 0.01:
                raise ValueError("Level correction exceeds sample-peak ceiling: " + name)
            processed.replace(temp)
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
            processed.unlink(missing_ok=True)
        label = target.name.encode("ascii")
        nonce = hashlib.sha256(label + pcm).digest()[:16]
        payload = encode(pcm, nonce)
        parts.write(struct.pack("<H", len(label)) + label)
        parts.write(struct.pack("<IHI", 44100, 1, frames) + nonce)
        parts.write(struct.pack("<I", len(payload)) + payload)
        sources.append({"name": source.name, "sha256": original_hash, "master": target.name,
                        "masterSHA256": sha(target), "seconds": round(frames / 44100, 3),
                        "peak": peak, "clippedSamples": clipped,
                        "gainDB": args.gain_db, "sourceLevels": before, "masterLevels": after,
                        "durationUnchanged": True})
        entries.append({"name": target.name,
                        "native": None if name.endswith("_Recruit1") else "Ahorse_" + name[12:] + ".wav",
                        "seconds": round(frames / 44100, 3), "sha256": sha(target)})
    DEST.parent.mkdir(parents=True, exist_ok=True)
    DEST.write_bytes(MAGIC + struct.pack("<I", len(NAMES)) + parts.getvalue())
    manifest = {"container": DEST.name, "clips": len(entries), "containerSHA256": sha(DEST),
                "entries": entries, "recruit": True, "victoryVoice": False,
                "gainDB": args.gain_db, "samplePeakCeilingDBFS": PEAK_CEILING_DBFS}
    DEST.with_suffix(".json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (ROOT / "BorderRiderVoiceSources.json").write_text(json.dumps(
        {"sourceDirectory": str(args.source), "sourceMP3sUnchanged": True,
         "gainDB": args.gain_db, "samplePeakCeilingDBFS": PEAK_CEILING_DBFS,
         "processing": "uniform gain plus 5 ms lookahead peak limiter; latency compensated; no trim or timing change",
         "entries": sources},
        indent=2) + "\n", encoding="utf-8")
    print(f"Prepared {len(entries)} BorderRider clips, {sum(e['seconds'] for e in entries):.1f}s")
    print("Clipped PCM samples:", sum(e["clippedSamples"] for e in sources))
    print("Pack SHA-256:", manifest["containerSHA256"])

if __name__ == "__main__":
    main()

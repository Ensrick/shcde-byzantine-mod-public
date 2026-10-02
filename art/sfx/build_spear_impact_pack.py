"""Build distinct spear-hit cues from all six of the author's downloaded WAVs.

Run locally; source WAVs and the resulting DAT are intentionally not committed.
The source list and crop points are exact, so the local QA build is repeatable.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
import wave
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DOWNLOADS = Path.home() / "Downloads"
DEFAULT_OUTPUT = ROOT / "runtime" / "preview" / "out" / "audio" / "SpearImpacts.dat"
MAGIC = b"SPRSFX01"
RATE = 48000
# Quiet-separated impacts only. Multi-burst endings and closely spaced doublets
# are excluded. Boundaries preserve the principal impact and its natural decay.
SOURCES = (
    ("wooden_spears_in_com_#1-1790480798212.wav", .285, .545),
    ("wooden_spears_in_com_#1-1790480798212.wav", .595, .870),
    ("wooden_spears_in_com_#1-1790480798212.wav", 1.215, 1.515),
    ("wooden_spears_in_com_#2-1790480803208.wav", .025, .390),
    ("wooden_spears_in_com_#2-1790481257191.wav", .075, .310),
    ("wooden_spears_in_com_#2-1790481257191.wav", .335, .650),
    ("wooden_spears_in_com_#2-1790481257191.wav", .995, 1.180),
    ("wooden_spears_in_com_#2-1790481257191.wav", 1.490, 1.800),
    ("wooden_spears_in_com_#2-1790481257191.wav", 2.120, 2.415),
    ("wooden_spears_in_com_#2-1790481257191.wav", 2.605, 2.930),
    ("wooden_spears_in_com_#3-1790480806764.wav", .025, .370),
    ("wooden_spears_in_com_#4-1790480808981.wav", .165, .410),
    ("wooden_spears_in_com_#4-1790480808981.wav", .755, 1.030),
    ("wooden_spears_in_com_#4-1790481267810.wav", .365, .665),
    ("wooden_spears_in_com_#4-1790481267810.wav", .975, 1.270),
    ("wooden_spears_in_com_#4-1790481267810.wav", 1.580, 1.915),
)


def make_clip(path: Path, start: float, end: float) -> tuple[bytes, dict]:
    with wave.open(str(path), "rb") as source:
        if (source.getframerate(), source.getnchannels(), source.getsampwidth(), source.getcomptype()) != (
            RATE, 2, 2, "NONE"
        ):
            raise ValueError(f"Unsupported source WAV format: {path}")
        source.setpos(round(start * RATE))
        frames = source.readframes(round((end - start) * RATE))
    if len(frames) != round((end - start) * RATE) * 4:
        raise ValueError(f"Truncated source WAV: {path}")
    # Downmix, peak-normalise to a conservative -4 dBFS ceiling, and fade the
    # first/last 10 ms. Runtime SFX volume is also lower than the native death cue.
    stereo = list(struct.iter_unpack("<hh", frames))
    mono = [(left + right) * 0.5 for left, right in stereo]
    # Align the first sustained transient to contact, keeping 3 ms of pre-roll.
    # Use a 2 ms energy window; individual waveform oscillations are not hits.
    window = round(.002 * RATE)
    energies = [(sum(v*v for v in mono[i:i+window]) / window)**.5
                for i in range(0, len(mono)-window+1, window)]
    threshold = max(energies) * .10
    onset = next(i*window for i,v in enumerate(energies) if v >= threshold)
    trim = max(0, onset-round(.003*RATE));mono = mono[trim:]
    actual_start = start + trim/RATE
    peak = max(abs(value) for value in mono)
    if peak < 1000:
        raise ValueError(f"No spear transient in crop: {path}")
    gain = min(1.0, 20675.0 / peak)
    fade_in, fade_out = round(.002*RATE), round(.012*RATE)
    pcm = bytearray()
    for index, value in enumerate(mono):
        edge = min(1.0, index / fade_in, (len(mono) - 1 - index) / fade_out)
        sample = round(value * gain * max(0.0, edge))
        pcm.extend(struct.pack("<h", max(-32768, min(32767, sample))))
    return bytes(pcm), {
        "source": path.name,
        "source_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "crop_seconds": [actual_start, end],
        "selection_seconds": [start, end],
        "onset_trim_ms": round(trim/RATE*1000,3),
        "rate": RATE,
        "channels": 1,
        "samples": len(mono),
        "pcm_sha256": hashlib.sha256(pcm).hexdigest(),
        "peak_before": round(peak / 32768, 5),
        "gain": round(gain, 5),
    }


def build(downloads: Path, output: Path) -> None:
    clips = [make_clip(downloads / name, start, end) for name, start, end in SOURCES]
    data = bytearray(MAGIC + struct.pack("<I", len(clips)))
    for pcm, _ in clips:
        data.extend(struct.pack("<III", RATE, len(pcm) // 2, len(pcm)))
        data.extend(pcm)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(data)
    with wave.open(str(output.with_name("SpearImpacts_review.wav")), "wb") as review:
        review.setnchannels(1)
        review.setsampwidth(2)
        review.setframerate(RATE)
        for pcm, _ in clips:
            review.writeframes(pcm)
            review.writeframes(b"\0\0" * round(0.25 * RATE))
    manifest = {
        "pack_sha256": hashlib.sha256(data).hexdigest(),
        "pack_size": len(data),
        "source_note": "Author-supplied Downloads WAVs; redistribution rights unverified. Local QA only.",
        "clips": [meta for _, meta in clips],
    }
    output.with_suffix(".json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Built {output} ({len(clips)} clips, {len(data)} bytes)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--downloads", type=Path, default=DEFAULT_DOWNLOADS)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    build(args.downloads, args.output)

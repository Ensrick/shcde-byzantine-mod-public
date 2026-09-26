"""Report format, level and silence checks for the converted Hoplite WAV masters."""

from __future__ import annotations

import json
import math
import struct
import wave
from pathlib import Path

from convert_downloads import NAMES

ROOT = Path(__file__).parent
REPORT = ROOT.parents[2] / "runtime" / "preview" / "out" / "audio" / "HopliteVoiceQA.json"
QUIET = 328  # About -40 dBFS; used for silence checks, not audio processing.


def seconds_quiet(samples: list[int], start: bool) -> float:
    count = 0
    iterator = samples if start else reversed(samples)
    for sample in iterator:
        if abs(sample) >= QUIET:
            break
        count += 1
    return count / 44100


def max_internal_quiet(samples: list[int]) -> float:
    # A 20 ms window suppresses zero-crossings from counting as silence.
    windows = [max(abs(v) for v in samples[i:i + 882]) < QUIET
               for i in range(0, len(samples), 882)]
    longest = current = 0
    for quiet in windows:
        current = current + 1 if quiet else 0
        longest = max(longest, current)
    return longest * 0.02


def main() -> None:
    rows = []
    for name in NAMES:
        path = ROOT / f"{name}.wav"
        with wave.open(str(path), "rb") as wav:
            rate, channels, width, frames = (
                wav.getframerate(), wav.getnchannels(), wav.getsampwidth(), wav.getnframes()
            )
            raw = wav.readframes(frames)
        if (rate, channels, width) != (44100, 1, 2) or frames <= 0:
            raise SystemExit(f"Invalid recording format: {path}")
        samples = [value for (value,) in struct.iter_unpack("<h", raw)]
        peak = max(abs(value) for value in samples)
        clipped = sum(abs(value) >= 32760 for value in samples)
        leading = seconds_quiet(samples, True)
        trailing = seconds_quiet(samples, False)
        middle = max_internal_quiet(samples)
        notes = []
        if peak < 2068:
            notes.append("very quiet peak")
        if clipped > len(samples) / 1000:
            notes.append("possible clipping")
        if leading > 0.6:
            notes.append("long leading silence")
        if trailing > 0.6:
            notes.append("long trailing silence")
        if middle > 0.7:
            notes.append("long quiet interval; audition")
        rows.append({"name": path.name, "seconds": round(frames / rate, 3),
                     "peakDBFS": round(20 * math.log10(max(peak, 1) / 32768), 1),
                     "clippedSamples": clipped, "leadingQuietSeconds": round(leading, 2),
                     "trailingQuietSeconds": round(trailing, 2),
                     "longestQuietSeconds": round(middle, 2), "notes": notes})
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps({"format": "mono 44100 Hz 16-bit PCM", "clips": len(rows),
                                  "victoryLine": False, "rows": rows}, indent=2) + "\n", encoding="utf-8")
    for row in rows:
        print(f"{row['name']}: {row['seconds']:.2f}s {row['peakDBFS']:.1f}dBFS "
              f"peak, {row['clippedSamples']} clipped, {','.join(row['notes']) or 'OK'}")
    print(f"Audit: {REPORT}")


if __name__ == "__main__":
    main()

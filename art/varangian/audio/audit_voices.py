"""Report format, level, silence and length checks for the converted Varangian WAV masters.

Run: py -3.13 -B art/varangian/audio/audit_voices.py [--json PATH]
Adapted from art/hoplite/audio/audit_voices.py. It only reads: the Varangian masters, the Hoplite
masters (reference set), the game's native Sword_*.wav clips (length reference) and each clip's
expected Greek line from the current art/voices/VARANGIAN.md (so a pause between two phrases of one
line is not flagged). Nothing is changed or trimmed; flagged clips are for the author to audition.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import statistics
import struct
import sys
import wave
from pathlib import Path

from convert_downloads import NAMES

ROOT = Path(__file__).parent
HOPLITE = ROOT.parents[1] / "hoplite" / "audio"
SHEET = ROOT.parents[1] / "voices" / "VARANGIAN.md"
PUNCTUATION = ".,;!?·;·"  # Latin marks plus the Greek question mark and ano teleia.
TROOPS = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition"
              r"\Stronghold Crusader Definitive Edition_Data\StreamingAssets\EnglishSpeech\Troops")
QUIET = 328  # About -40 dBFS; used for silence checks, not audio processing.
WINDOW = 882  # 20 ms at 44,100 Hz.


def dbfs(value: float) -> float:
    return round(20 * math.log10(max(value, 1) / 32768), 1)


def read_pcm(path: Path) -> tuple[list[int], int]:
    with wave.open(str(path), "rb") as wav:
        rate, channels, width = wav.getframerate(), wav.getnchannels(), wav.getsampwidth()
        raw = wav.readframes(wav.getnframes())
    if (channels, width) != (1, 2) or wav.getcomptype() != "NONE" or not raw:
        raise SystemExit(f"Not mono 16-bit PCM: {path}")
    return [value for (value,) in struct.iter_unpack("<h", raw)], rate


def seconds_quiet(samples: list[int], rate: int, start: bool) -> float:
    count = 0
    for sample in samples if start else reversed(samples):
        if abs(sample) >= QUIET:
            break
        count += 1
    return count / rate


def measure(path: Path) -> dict:
    samples, rate = read_pcm(path)
    windows = [samples[i:i + WINDOW] for i in range(0, len(samples), WINDOW)]
    loud = [w for w in windows if max(abs(v) for v in w) >= QUIET]
    # RMS over the non-silent 20 ms windows only: a loudness figure that ignores lead, tail and pauses.
    active = math.sqrt(sum(v * v for w in loud for v in w) / max(sum(len(w) for w in loud), 1))
    quiet = [max(abs(v) for v in w) < QUIET for w in windows]
    longest = current = 0
    for q in quiet:
        current = current + 1 if q else 0
        longest = max(longest, current)
    # Longest pause between the first and last sound, ignoring the lead and tail silence.
    first, last = quiet.index(False), len(quiet) - quiet[::-1].index(False)
    pause = current = 0
    for q in quiet[first:last]:
        current = current + 1 if q else 0
        pause = max(pause, current)
    return {"seconds": round(len(samples) / rate, 3), "rate": rate,
            "peakDBFS": dbfs(max(abs(v) for v in samples)), "activeRmsDBFS": dbfs(active),
            "clippedSamples": sum(abs(v) >= 32760 for v in samples),
            "leadingQuietSeconds": round(seconds_quiet(samples, rate, True), 3),
            "trailingQuietSeconds": round(seconds_quiet(samples, rate, False), 3),
            "longestQuietSeconds": round(longest * WINDOW / rate, 2),
            "longestPauseSeconds": round(pause * WINDOW / rate, 2),
            "tailRmsDBFS": dbfs(math.sqrt(sum(v * v for v in windows[-1]) / len(windows[-1])))}


def expected_lines(sheet: Path) -> dict[str, str]:
    """Map each clip's filename to its current Greek line, without the [cue], from the voice sheet."""
    lines = {}
    for line in sheet.read_text(encoding="utf-8").splitlines():
        if line.startswith("| Varangian_") and line.endswith(" |"):
            cells = line[2:-2].split(" | ")
            lines[cells[0]] = re.sub(r"^\[[^\]]*\]\s*", "", cells[-1]).strip()
    return lines


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # the expected lines are Greek
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", type=Path, help="also write the full report to this path")
    parser.add_argument("--troops", type=Path, default=TROOPS, help="game EnglishSpeech/Troops folder")
    parser.add_argument("--sheet", type=Path, default=SHEET, help="voice sheet with the expected lines")
    args = parser.parse_args()
    expected = expected_lines(args.sheet)
    unknown = sorted(set(expected) - {f"{name}.wav" for name in NAMES})
    if unknown:
        raise SystemExit(f"{args.sheet} has rows the converter does not know: {', '.join(unknown)}")

    hoplite = [measure(p) for p in sorted(HOPLITE.glob("Hoplite_*.wav"))]
    ref = {key: statistics.median(row[key] for row in hoplite)
           for key in ("seconds", "peakDBFS", "activeRmsDBFS", "leadingQuietSeconds", "trailingQuietSeconds")}
    hoplite_max = max(row["seconds"] for row in hoplite)

    rows, absent = [], []
    for name in NAMES:
        path = ROOT / f"{name}.wav"
        if not path.is_file():
            absent.append(path.name)
            continue
        row = {"name": path.name, **measure(path)}
        native = args.troops / path.name.replace("Varangian_", "Sword_")
        row["nativeSeconds"] = measure(native)["seconds"] if native.is_file() else None
        if row["rate"] != 44100:
            raise SystemExit(f"Invalid recording format: {path}")
        if path.name not in expected:
            raise SystemExit(f"{path.name} has no row in {args.sheet}")
        text = row["expectedGreek"] = expected[path.name]
        body = text.rstrip(PUNCTUATION + " ")
        row["phraseBreaks"] = sum(ch in PUNCTUATION for ch in body)
        notes = row["notes"] = []
        if row["clippedSamples"]:
            notes.append(f"{row['clippedSamples']} clipped samples")
        if row["peakDBFS"] < -24:
            notes.append("very quiet peak")
        if row["leadingQuietSeconds"] < 0.005:
            notes.append("speech at the first sample; audition for a clipped start")
        if row["tailRmsDBFS"] > -35:
            notes.append(f"still sounding at the end of {body.split()[-1]} (last 20 ms at {row['tailRmsDBFS']} "
                         "dBFS RMS); audition for a cut-off")
        if row["longestPauseSeconds"] > 0.4 and not row["phraseBreaks"]:
            notes.append(f"{row['longestPauseSeconds']:.2f} s pause in a one-phrase line; audition for extra speech")
        elif row["longestPauseSeconds"] > 1.0:
            notes.append(f"{row['longestPauseSeconds']:.2f} s pause between phrases; audition")
        if row["leadingQuietSeconds"] > 0.6:
            notes.append("long leading silence")
        if row["trailingQuietSeconds"] > 0.6:
            notes.append("long trailing silence")
        if row["longestQuietSeconds"] > 0.7:
            notes.append("long quiet interval; audition")
        if row["seconds"] > hoplite_max:
            notes.append(f"longer than the longest Hoplite master ({hoplite_max:.2f} s)")
        if row["nativeSeconds"] and row["seconds"] > 1.5 * row["nativeSeconds"]:
            notes.append(f"{row['seconds'] / row['nativeSeconds']:.1f}x the native Sword clip")
        if abs(row["activeRmsDBFS"] - ref["activeRmsDBFS"]) > 3:
            notes.append(f"speech level {row['activeRmsDBFS'] - ref['activeRmsDBFS']:+.1f} dB vs Hoplite median")
        rows.append(row)

    print(f"Hoplite reference ({len(hoplite)} masters): median {ref['seconds']:.2f} s (max {hoplite_max:.2f} s), "
          f"peak {ref['peakDBFS']:.1f} dBFS, speech RMS {ref['activeRmsDBFS']:.1f} dBFS, "
          f"lead {ref['leadingQuietSeconds']:.2f} s, tail {ref['trailingQuietSeconds']:.2f} s")
    print(f"Expected lines: {args.sheet}")
    print(f"{'clip':<24}{'sec':>6}{'native':>8}{'peak':>7}{'rms':>7}{'lead':>6}{'tail':>6}{'pause':>6}{'clip#':>6}  notes")
    for r in rows:
        native = f"{r['nativeSeconds']:.2f}" if r["nativeSeconds"] else "-"
        print(f"{r['name']:<24}{r['seconds']:>6.2f}{native:>8}{r['peakDBFS']:>7.1f}{r['activeRmsDBFS']:>7.1f}"
              f"{r['leadingQuietSeconds']:>6.2f}{r['trailingQuietSeconds']:>6.2f}{r['longestPauseSeconds']:>6.2f}"
              f"{r['clippedSamples']:>6}  {'; '.join(r['notes']) or 'OK'}  | {r['expectedGreek']}")
    if absent:
        print("Not recorded yet: " + ", ".join(absent))
    if args.json:
        args.json.write_text(json.dumps({"format": "mono 44100 Hz 16-bit PCM", "clips": len(rows),
                                         "missing": absent, "hopliteReference": ref, "rows": rows},
                                        indent=2) + "\n", encoding="utf-8")
        print(f"Report: {args.json}")


if __name__ == "__main__":
    main()

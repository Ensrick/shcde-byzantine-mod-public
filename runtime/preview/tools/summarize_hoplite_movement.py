"""Summarize a read-only HopliteMovementTrace TSV without starting the game.

Usage: py -3 runtime/preview/tools/summarize_hoplite_movement.py TRACE.tsv
       py -3 runtime/preview/tools/summarize_hoplite_movement.py TRACE.tsv --ticks 400:1200

The tick window lets a tester compare a solo order with a mixed-speed group
order in the same trace. It is a label supplied by the tester, not an inferred
group-membership claim.
"""

from __future__ import annotations

import argparse
import collections
import csv
from pathlib import Path


def parse_window(value: str) -> tuple[int, int]:
    start, end = map(int, value.split(":", 1))
    if start < 0 or end <= start:
        raise argparse.ArgumentTypeError("--ticks must be START:END with END > START")
    return start, end


def summarize(path: Path, window: tuple[int, int] | None) -> None:
    intervals: dict[str, collections.Counter[int]] = collections.defaultdict(collections.Counter)
    steps: dict[str, int] = collections.Counter()
    ticks: dict[str, int] = collections.Counter()
    pauses: dict[str, int] = collections.Counter()
    bonus: dict[str, collections.Counter[int]] = collections.defaultdict(collections.Counter)
    prior: dict[int, dict[str, int | str]] = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            record = {key: (value if key == "role" else int(value)) for key, value in row.items()}
            tick = record["tick"]
            if window and not (window[0] <= tick < window[1]):
                continue
            global_id = record["globalId"]
            earlier = prior.get(global_id)
            prior[global_id] = record
            if earlier is None or record["role"] != earlier["role"]:
                continue
            elapsed = tick - earlier["tick"]
            if elapsed <= 0 or elapsed > 4:
                continue
            # Count only consecutive movement samples. A marker may change on a
            # blocked attempt, so world displacement is reported separately.
            moving = record["pathState"] in (2, 4) and earlier["pathState"] in (2, 4)
            if not moving:
                continue
            key = str(record["role"])
            ticks[key] += elapsed
            bonus[key][record["speedBonus"]] += 1
            steps[key] += max(abs(record["worldX"] - earlier["worldX"]),
                              abs(record["worldY"] - earlier["worldY"]))
            if record["lastAttemptMarker"] != earlier["lastAttemptMarker"]:
                marker_interval = record["lastAttemptMarker"] - earlier["lastAttemptMarker"]
                if 0 < marker_interval < 100:
                    intervals[key][marker_interval] += 1
            elif record["speedBonus"] < 0:
                pauses[key] += 1
    for key in ("Hoplite", "Pikeman", "Crossbowman", "Archer"):
        if ticks[key] == 0:
            print(f"{key}: no consecutive moving samples")
            continue
        print(f"{key}: {steps[key] / ticks[key]:.3f} observed substeps/update "
              f"({steps[key]} steps / {ticks[key]} updates), "
              f"attempt-marker intervals {dict(sorted(intervals[key].items()))}, "
              f"speed bonuses {dict(sorted(bonus[key].items()))}, "
              f"negative-bonus pauses {pauses[key]}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    parser.add_argument("--ticks", type=parse_window,
                        help="optional tester-identified START:END tick window")
    args = parser.parse_args()
    summarize(args.trace, args.ticks)

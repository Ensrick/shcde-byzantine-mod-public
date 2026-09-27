"""Validate the Border Rider's authored clips against the Horse Archer carrier.

This is an art-only plan. It never reads or writes game files. Run from the repo
root with ``py -3 art/border_rider/slot_plan.py``. ``--json PATH`` writes every
planned slot for a future private two-layer atlas renderer.
"""

import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Block:
    layer: str
    name: str
    first: int
    phases: int
    clip: str
    first_phase: int
    primary_content: str
    alternate: bool = False


BLOCKS = (
    Block("horse", "ride", 0, 16, "mounted_gallop", 0, "horse_saddle_and_rider_legs", True),
    Block("horse", "melee", 128, 18, "melee", 1, "horse_saddle_and_rider_legs"),
    Block("horse", "moving_shot", 272, 16, "mounted_gallop", 0, "horse_saddle_and_rider_legs", True),
    Block("horse", "death", 560, 24, "death", 1, "horse_saddle_and_rider_legs"),
    Block("horse", "arrow_death", 752, 24, "death_arrow", 1, "horse_saddle_and_rider_legs"),
    Block("horse", "standing_shot", 944, 32, "idle", 1, "horse_saddle_and_rider_legs"),
    Block("horse", "idle", 1200, 32, "idle", 1, "horse_saddle_and_rider_legs"),
    Block("rider", "ride", 0, 16, "mounted_gallop", 0, "upper_body_and_kit", True),
    Block("rider", "melee", 128, 18, "melee", 1, "upper_body_and_kit"),
    Block("rider", "shot", 272, 32, "shot", 1, "upper_body_and_kit"),
    Block("rider", "death", 560, 24, "death", 1, "upper_body_and_kit"),
    Block("rider", "arrow_death", 752, 24, "death_arrow", 1, "upper_body_and_kit"),
    Block("rider", "idle", 1200, 32, "idle", 1, "upper_body_and_kit"),
)


def entries():
    for block in BLOCKS:
        for phase_index in range(block.phases):
            phase = block.first_phase + phase_index
            for facing in range(8):
                slot = block.first + phase_index * 8 + facing
                base = dict(layer=block.layer, block=block.name, slot=slot,
                            facing=facing, phase=phase, clip=block.clip,
                            content=block.primary_content)
                if block.name in ("ride", "moving_shot"):
                    sample = phase_index * 2
                else:
                    sample = phase
                yield {**base, "alternate": False, "source_sample": sample}
                if block.alternate:
                    yield {**base, "alternate": True, "source_sample": sample + 1}


def validate():
    seen = set()
    groups = {}
    for e in entries():
        key = (e["layer"], e["slot"], e["alternate"])
        assert key not in seen, key
        seen.add(key)
        groups[(e["layer"], e["block"], e["alternate"])] = groups.get(
            (e["layer"], e["block"], e["alternate"]), 0) + 1
        assert 0 <= e["facing"] < 8
        assert e["source_sample"] <= (31 if e["clip"] == "mounted_gallop" else 32)
    assert sum(layer == "horse" and not alt for layer, _slot, alt in seen) == 1296
    assert sum(layer == "horse" and alt for layer, _slot, alt in seen) == 256
    assert sum(layer == "rider" and not alt for layer, _slot, alt in seen) == 1168
    assert sum(layer == "rider" and alt for layer, _slot, alt in seen) == 128
    reviews = ("mounted_gallop", "idle", "shot", "shot_riding", "melee", "death", "death_arrow")
    for state in reviews:
        assert (HERE / "review" / (state + "_sheet.png")).is_file(), state
        assert (HERE / "review" / (state + "_game_timing_40fps.mp4")).is_file(), state
    for name, section, key in (("mounted.json", "gaits", "gallop"),
                               ("actions.json", "states", "shot"),
                               ("actions.json", "states", "shot_riding"),
                               ("actions.json", "states", "melee"),
                               ("idle_death.json", "states", "idle"),
                               ("idle_death.json", "states", "death"),
                               ("idle_death.json", "states", "death_arrow")):
        data = json.loads((HERE / "data" / name).read_text(encoding="utf-8"))
        assert key in data[section], (name, key)
    return groups


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", type=Path, help="write explicit future atlas slot plan")
    args = ap.parse_args()
    groups = validate()
    for (layer, block, alt), count in sorted(groups.items()):
        print(f"{layer:5} {block:13} {'x' if alt else 'primary':7} {count:3} slots")
    print("PASS: all seven required motion groups authored; 1,552 horse + 1,296 rider slots planned")
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps({"blocks": [asdict(b) for b in BLOCKS],
                                         "slots": list(entries())}, indent=1), encoding="utf-8")
        print(args.json)


if __name__ == "__main__":
    main()

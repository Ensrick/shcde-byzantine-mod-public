"""Check that the smaller-arrow candidate changes no B3 animation or prop drop."""

import json
from pathlib import Path

ACTIONS = Path(__file__).resolve().parents[1]


def load(path):
    return json.loads((ACTIONS / path).read_text(encoding="utf-8"))


candidate = load("b4_arrow/death_back_arrow.json")
b3 = load("b3/death_back_arrow.json")
b2 = load("b2/death_back_arrow.json")

assert candidate["meta"]["arrow"] == b2["meta"]["arrow"]
assert candidate["actions"] == b3["actions"]
assert candidate["digit_pose_wxyz"] == b3["digit_pose_wxyz"]
for key in ("release", "props_armature_space_4x4_row_major", "blood", "phase_source_frames"):
    assert candidate["meta"][key] == b3["meta"][key], key
for key, value in b3["meta"]["checks"].items():
    if key != "arrow":
        assert candidate["meta"]["checks"][key] == value, key
assert all("arrow_props" not in pair for pair in candidate["meta"]["checks"]["overlap_pairs"].values())
action = next(iter(candidate["actions"].values()))
assert len(action["frames"]) == 24

geometry = ACTIONS / "_work" / "b4_arrow" / "sprite_geometry" / "death_back_arrow" / "geometry.json"
if geometry.is_file():
    data = json.loads(geometry.read_text(encoding="utf-8"))
    assert data["frames"] == 192
    assert not data["clipped"]
    print("192 sprite geometry frames: no clipping")

print("PASS: exact B2 arrow; B3 motion, hand grip, blood, and equipment unchanged")

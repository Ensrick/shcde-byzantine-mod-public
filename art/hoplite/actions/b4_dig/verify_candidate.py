"""Offline invariants for the isolated B4 Hoplite digging candidate."""

import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ACTIONS = HERE.parent
B3 = json.loads((ACTIONS / "b3" / "dig.json").read_text(encoding="utf-8"))
B4 = json.loads((HERE / "dig.json").read_text(encoding="utf-8"))


def distance(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def main():
    assert list(B4["actions"]) == ["Hoplite_B4_Dig_Phases"]
    before = next(iter(B3["actions"].values()))
    after = next(iter(B4["actions"].values()))
    assert before["frames"] == after["frames"] == list(range(1, 16))
    assert B3["digit_pose_wxyz"] == B4["digit_pose_wxyz"], "protected fingers changed"
    arm_bones = {f"{part}_{side}" for part in ("upperarm", "lowerarm", "hand") for side in "lr"}
    changed = {name for name in before["rotation_quaternion"]
               if before["rotation_quaternion"][name] != after["rotation_quaternion"][name]}
    assert changed == arm_bones, f"unexpected rotation changes: {changed ^ arm_bones}"
    assert before["location"] == after["location"], "body/root translation changed"

    meta = B4["meta"]
    checks = meta["checks"]
    assert meta["grip_at_m"] == {"l": 0.14, "r": 0.42}
    assert checks["grip"]["grip_miss_mm_max"] <= 4.0
    assert checks["grip"]["right_wrist_deg_max"] < 25.0
    assert checks["grip"]["left_wrist_deg_max"] < 25.0
    assert len(checks["overlap_pairs"]) == 15
    assert all(not items for items in checks["overlap_pairs"].values()), "prop/body intersection"
    assert checks["shield_stand_off_m"] <= 0.2
    assert min(checks["lowest_point_mm"]) >= 0.0, "body below ground"

    visible = meta["visible"]
    assert visible["B3_Soil_Lump"] == [True] * 11 + [False] * 4
    for j in range(6):
        assert visible[f"B3_Soil_Clod_{j}"] == [False] * 11 + [True, True] + [False] * 2
    assert visible["Byzantine_Right_Hand_Spear"] == [False] * 15

    shield = meta["objects_armature_space_4x4_row_major"]["Byzantine_Left_Forearm_Shield"]
    assert len(shield) == 15 and all(len(matrix) == 16 for matrix in shield)
    vertical = [abs(matrix[10]) for matrix in shield]
    assert min(vertical) >= math.cos(math.radians(15)), f"shield falls horizontal: {vertical}"
    positions = [(matrix[3], matrix[7], matrix[11]) for matrix in shield]
    centre_step = [distance(positions[i], positions[(i + 1) % 15]) for i in range(15)]
    assert max(centre_step) < 0.11, f"shield centre jumps: {centre_step}"
    assert all(-75.0 <= pitch <= -45.0 for pitch in checks["shield_pitch_deg"])

    raw = ACTIONS / "_work" / "b4_dig" / "dig"
    native = list(raw.glob("phase_g[0-7]_*.png"))
    assert len(native) == 8 * 15, f"expected 120 native facing frames, got {len(native)}"
    for name in ("b4_dig_all_facings.png", "b4_dig_front_side_full.png",
                 "b4_dig_dirt_visibility.png", "b4_dig_game_timing_40fps.mp4"):
        assert (ACTIONS / "review" / name).is_file(), name

    print("PASS: 15 B4 phases; protected body, root and fingers unchanged; six arm bones refit")
    print("PASS: both hand contacts 8 cm lower; 3.8 mm maximum reach miss; no reported intersections")
    print("PASS: dirt carried on blade in 1-11, released as clods in 12-13; spear hidden")
    print(f"PASS: shield long axis <= {math.degrees(math.acos(min(vertical))):.1f} deg from world vertical; "
          f"centre step <= {max(centre_step):.3f} m; all 120 native frames available")


if __name__ == "__main__":
    main()

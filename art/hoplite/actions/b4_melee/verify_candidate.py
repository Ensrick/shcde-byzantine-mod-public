"""Offline checks for the isolated B4 melee reach candidate."""

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PITCHES = ("melee", "melee_up", "melee_down")


def load(version, pitch):
    return json.loads((ROOT / version / f"{pitch}.json").read_text(encoding="utf-8"))


def strict_other_phases(base, candidate):
    original, = base["actions"].values()
    revised, = candidate["actions"].values()
    assert original["frames"] == revised["frames"] == list(range(1, 9))
    for field in ("rotation_quaternion", "location"):
        assert original[field].keys() == revised[field].keys()
        for bone, rows in original[field].items():
            for index in (0, 1, 2, 4, 5, 6, 7):
                assert all(math.isclose(a, b, abs_tol=1e-5) for a, b in
                           zip(rows[index], revised[field][bone][index])), (field, bone, index + 1)


def main():
    for pitch in PITCHES:
        base, candidate = load("b3", pitch), load("b4_melee", pitch)
        strict_other_phases(base, candidate)
        assert base["digit_pose_wxyz"] == candidate["digit_pose_wxyz"]
        assert len(candidate["actions"]) == 1
        assert "B4" in next(iter(candidate["actions"]))
        ac, bc = base["meta"]["checks"], candidate["meta"]["checks"]
        assert bc["grip"]["wrist_bend_deg_max"] < 8
        assert bc["grip"]["knuckle_deg_max"] == 0
        for phase in range(1, 9):
            key = str(phase)
            assert bc["face_to_shield"][key]["face_mm"] >= ac["face_to_shield"][key]["face_mm"] - 0.1
            assert bc["face_to_shield"][key]["face_cuts"] == 0
            assert bc["face_to_shield"][key]["helmet_cuts"] == 0
            assert bc["overlap_pairs"][key] == ac["overlap_pairs"][key]
        a = base["meta"]["targets"]["4"]
        b = candidate["meta"]["targets"]["4"]
        travel = [b["grip"][i] - a["grip"][i] for i in range(3)]
        reach_mm = 1000 * sum(travel[i] * a["axis"][i] for i in range(3))
        assert 52 <= reach_mm <= 56, reach_mm
        assert a["axis"] == b["axis"]
        for metric in range(2):
            before = ac["table_steps_px"]
            after = bc["table_steps_px"]
            old_imbalance = abs(before["2-3"][metric] - before["3-4"][metric])
            new_imbalance = abs(after["2-3"][metric] - after["3-4"][metric])
            assert new_imbalance < old_imbalance, (pitch, metric, old_imbalance, new_imbalance)
            assert after["3-4"][metric] <= 21, (pitch, metric, after["3-4"])
        for facing in range(8):
            for phase in range(8):
                assert (ROOT / "_work" / "b4_melee" / f"b4_melee_{pitch.removeprefix('melee_') if pitch != 'melee' else 'level'}"
                        / f"phase_g{facing}_{phase:02d}.png").is_file()
        print(f"PASS {pitch}: +{reach_mm:.1f} mm reach, phase 3->4 {bc['table_steps_px']['3-4']} px")
    assert (ROOT / "review" / "b4_melee_reach_game_timing_40fps.mp4").is_file()
    print("PASS: three pitches, eight facings, unchanged B3, native-timing review movie")


if __name__ == "__main__":
    main()

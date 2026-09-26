"""Numerically audit the offline B5 pose plan and its native-table coverage."""

import json
import math

from generate import BUILDING_VARIANT, HERE, MELEE_VARIANTS, STATES, build, dot, source


def angle_deg(a, b):
    la, lb = math.sqrt(dot(a, a)), math.sqrt(dot(b, b))
    assert 0.999 < la < 1.001 and 0.999 < lb < 1.001
    cosine = min(1.0, abs(dot(a, b) / (la * lb)))
    return math.degrees(2 * math.acos(cosine))


def length_mm(a, b):
    return math.dist(a, b) * 1000


def check_route(poses, route, expected, updates):
    assert [entry["phase"] for entry in route["entries"]] == list(expected)
    assert route["updates_per_entry"] == updates
    peak_raw_deg = peak_sub_deg = peak_raw_mm = peak_sub_mm = 0.0
    regrip = None
    for counter, entry in enumerate(route["entries"]):
        assert entry["counter"] == counter
        assert len(entry["samples"]) == updates
        assert entry["samples"][0] == str(entry["phase"])
        following = expected[counter + 1] if counter + 1 < len(expected) else None
        assert entry["next_phase"] == following
        if following is None or following == entry["phase"]:
            assert entry["samples"] == [str(entry["phase"])] * updates
            continue
        chain = [poses[key] for key in entry["samples"]] + [poses[str(following)]]
        first, last = chain[0], chain[-1]
        edge_raw_deg = edge_sub_deg = edge_raw_mm = edge_sub_mm = 0.0
        for bone in first["rotation_quaternion"]:
            raw = angle_deg(first["rotation_quaternion"][bone], last["rotation_quaternion"][bone])
            steps = [angle_deg(chain[i]["rotation_quaternion"][bone],
                               chain[i + 1]["rotation_quaternion"][bone]) for i in range(updates)]
            assert max(steps) <= raw / updates + 0.02, (counter, bone, raw, steps)
            assert abs(sum(steps) - raw) < 0.05, (counter, bone, raw, steps)
            edge_raw_deg = max(edge_raw_deg, raw)
            edge_sub_deg = max(edge_sub_deg, *steps)
        for bone in first["location"]:
            raw = length_mm(first["location"][bone], last["location"][bone])
            steps = [length_mm(chain[i]["location"][bone], chain[i + 1]["location"][bone])
                     for i in range(updates)]
            assert max(steps) <= raw / updates + 0.001, (counter, bone, raw, steps)
            assert abs(sum(steps) - raw) < 0.001, (counter, bone, raw, steps)
            edge_raw_mm = max(edge_raw_mm, raw)
            edge_sub_mm = max(edge_sub_mm, *steps)
        peak_raw_deg, peak_sub_deg = max(peak_raw_deg, edge_raw_deg), max(peak_sub_deg, edge_sub_deg)
        peak_raw_mm, peak_sub_mm = max(peak_raw_mm, edge_raw_mm), max(peak_sub_mm, edge_sub_mm)
        if (entry["phase"], following) == (8, 3):
            assert route["state"] == 106 and route["variant"] == 3
            assert all("8_to_3" in key for key in entry["samples"][1:])
            regrip = (edge_raw_deg, edge_sub_deg, edge_raw_mm, edge_sub_mm)
    return peak_raw_deg, peak_sub_deg, peak_raw_mm, peak_sub_mm, regrip


def check_sources(pitch, saved):
    state = STATES[pitch]
    _, _, b3 = source("b3", state)
    _, _, b4 = source("b4_melee", state)
    for field in ("rotation_quaternion", "location"):
        assert b3[field].keys() == b4[field].keys()
        for bone in b3[field]:
            for index in (0, 1, 2, 4, 5, 6, 7):
                assert all(abs(a - b) < 1e-5 for a, b in
                           zip(b3[field][bone][index], b4[field][bone][index]))
    assert len(saved["poses"]) >= 8
    for phase in range(1, 9):
        anchor = saved["poses"][str(phase)]
        for bone, rows in b4["rotation_quaternion"].items():
            assert anchor["rotation_quaternion"][bone] == rows[phase - 1]
        for bone, rows in b4["location"].items():
            assert anchor["location"][bone] == rows[phase - 1]


def main():
    file = HERE / "candidate.json"
    saved = json.loads(file.read_text(encoding="utf-8"))
    assert saved == build(), "candidate.json is stale; rerun generate.py"
    assert set(saved["pitches"]) == set(STATES)
    for pitch, candidate in saved["pitches"].items():
        check_sources(pitch, candidate)
        poses = candidate["poses"]
        variants = candidate["state_106_variants"]
        assert len(variants) == 4 and sum(len(r["entries"]) for r in variants) == 44
        assert all(variants[i]["variant"] == i and variants[i]["state"] == 106 for i in range(4))
        results = [check_route(poses, route, expected, 3)
                   for route, expected in zip(variants, MELEE_VARIANTS)]
        assert all(variants[i]["entries"][3]["phase"] == 4 for i in range(3))
        assert variants[3]["entries"][3]["phase"] == 7
        assert all(variants[i]["entries"][3]["samples"][0] == "4" for i in range(3))
        assert variants[3]["entries"][3]["samples"][0] == "7"
        assert sum(result[4] is not None for result in results) == 1
        worst = tuple(max(result[j] for result in results) for j in range(4))
        regrip = results[3][4]
        assert worst[1] < worst[0] / 2.9 and worst[3] < worst[2] / 2.9
        assert regrip[1] < regrip[0] / 2.9 and regrip[3] < regrip[2] / 2.9
        if pitch == "level":
            building = candidate["state_107_building"]
            assert building["state"] == 107
            check_route(poses, building, BUILDING_VARIANT, 4)
        else:
            assert "state_107_building" not in candidate
        print(f"PASS {pitch}: 106 worst bone {worst[0]:.2f} -> {worst[1]:.2f} deg/update, "
              f"root/pelvis {worst[2]:.1f} -> {worst[3]:.1f} mm/update; "
              f"8-to-3 {regrip[0]:.2f} -> {regrip[1]:.2f} deg, "
              f"{regrip[2]:.1f} -> {regrip[3]:.1f} mm")
    print("PASS: 44 native melee entries per pitch; level building route; exact hit-sound anchor phases")


if __name__ == "__main__":
    main()

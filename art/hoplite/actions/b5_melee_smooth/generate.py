"""Build an offline, full-body in-between plan for the native Pikeman melee tables.

No Blender, preview installation, game state, audio, or damage code is touched.
The inputs are the saved B4 reach poses; B3 is used only as a provenance check.
"""

import hashlib
import json
import math
from pathlib import Path


HERE = Path(__file__).resolve().parent
ACTIONS = HERE.parent
STATES = {"level": "melee", "up": "melee_up", "down": "melee_down"}
MELEE_VARIANTS = (
    (2, 3, 4, 4, 3, 2, 1),
    (1, 2, 3, 4, 4, 4, 4, 3, 3, 2, 2, 1, 1, 1, 1),
    (2, 3, 4, 4, 3, 2, 1),
    (5, 6, 6, 7, 7, 8, 8, 8, 8, 8, 8, 3, 2, 1, 1),
)
BUILDING_VARIANT = (2, 3, 4, 4, 3, 2, 1)


def source(stage, state):
    path = ACTIONS / stage / f"{state}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["state"] == state and len(data["actions"]) == 1
    action = next(iter(data["actions"].values()))
    assert action["frames"] == list(range(1, 9))
    return path, data, action


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def normalized(q):
    length = math.sqrt(dot(q, q))
    assert length > 0.999 and length < 1.001, (q, length)
    return [x / length for x in q]


def slerp(a, b, t):
    """Shortest-arc unit quaternion interpolation, including antipodal signs."""
    a, b = normalized(a), normalized(b)
    cosine = dot(a, b)
    if cosine < 0:
        b = [-v for v in b]
        cosine = -cosine
    cosine = min(1.0, max(-1.0, cosine))
    if cosine > 0.9995:
        return normalized([(1 - t) * x + t * y for x, y in zip(a, b)])
    angle = math.acos(cosine)
    scale = math.sin(angle)
    left, right = math.sin((1 - t) * angle) / scale, math.sin(t * angle) / scale
    return normalized([left * x + right * y for x, y in zip(a, b)])


def anchors_from(action):
    rotation, location = action["rotation_quaternion"], action["location"]
    assert set(location) == {"root", "pelvis"}
    assert len(rotation) == 25
    assert all(len(rows) == 8 and all(len(q) == 4 for q in rows) for rows in rotation.values())
    assert all(len(rows) == 8 and all(len(v) == 3 for v in rows) for rows in location.values())
    return {
        str(phase): {
            "rotation_quaternion": {bone: rows[phase - 1] for bone, rows in rotation.items()},
            "location": {bone: rows[phase - 1] for bone, rows in location.items()},
        }
        for phase in range(1, 9)
    }


def between(a, b, numerator, denominator):
    t = numerator / denominator
    return {
        "rotation_quaternion": {
            bone: [round(v, 9) for v in slerp(a["rotation_quaternion"][bone],
                                               b["rotation_quaternion"][bone], t)]
            for bone in a["rotation_quaternion"]
        },
        "location": {
            bone: [round((1 - t) * x + t * y, 9) for x, y in
                   zip(a["location"][bone], b["location"][bone])]
            for bone in a["location"]
        },
    }


def edge_id(a, b, numerator, denominator):
    return f"{a}_to_{b}_t{numerator}_of_{denominator}"


def add_route(poses, entries, updates, state, variant):
    """Each counter starts on its exact key pose; terminal entries hold safely."""
    route = []
    for counter, phase in enumerate(entries):
        following = entries[counter + 1] if counter + 1 < len(entries) else None
        samples = [str(phase)]
        for sub_update in range(1, updates):
            if following is None or following == phase:
                samples.append(str(phase))
            else:
                key = edge_id(phase, following, sub_update, updates)
                if key not in poses:
                    poses[key] = between(poses[str(phase)], poses[str(following)], sub_update, updates)
                samples.append(key)
        route.append({"counter": counter, "phase": phase, "next_phase": following,
                      "samples": samples})
    return {"state": state, "variant": variant, "updates_per_entry": updates,
            "entries": route}


def build():
    pitches = {}
    static_digits = None
    for pitch, state in STATES.items():
        b3_path, b3, b3_action = source("b3", state)
        b4_path, b4, b4_action = source("b4_melee", state)
        assert b3["rig"] == b4["rig"] and b3["base"] == b4["base"]
        assert b3["digit_pose_wxyz"] == b4["digit_pose_wxyz"]
        assert b3_action["rotation_quaternion"].keys() == b4_action["rotation_quaternion"].keys()
        assert b3_action["location"].keys() == b4_action["location"].keys()
        if static_digits is None:
            static_digits = b4["digit_pose_wxyz"]
        else:
            assert static_digits == b4["digit_pose_wxyz"]
        poses = anchors_from(b4_action)
        # Phase 5 is the copied guard after a second Blender solve. Its tiny
        # floating-point drift (up to 2.5e-5 in one ball joint) is retained.
        for field in ("rotation_quaternion", "location"):
            for bone in poses["1"][field]:
                assert max(abs(a - b) for a, b in zip(poses["1"][field][bone],
                                                       poses["5"][field][bone])) < 3e-5
        variants = [add_route(poses, entries, 3, 106, index)
                    for index, entries in enumerate(MELEE_VARIANTS)]
        building = add_route(poses, BUILDING_VARIANT, 4, 107, 0) if pitch == "level" else None
        pitches[pitch] = {
            "state": state,
            "b3_reference": {"path": b3_path.relative_to(ACTIONS).as_posix(),
                             "sha256": hashlib.sha256(b3_path.read_bytes()).hexdigest()},
            "b4_source": {"path": b4_path.relative_to(ACTIONS).as_posix(),
                          "sha256": hashlib.sha256(b4_path.read_bytes()).hexdigest(),
                          "action": next(iter(b4["actions"]))},
            "poses": poses,
            "state_106_variants": variants,
            **({"state_107_building": building} if building else {}),
        }
    return {
        "schema": "hoplite_b5_melee_smooth_plan/1",
        "source": "B4 reach candidate, with B3 provenance; no rendered sprites or runtime changes",
        "unit": "exact-tagged Hoplite only",
        "native_update_rate_reference_hz": 40,
        "sample_rule": "entry sample 0 is the key pose; later samples are shortest-arc slerp/linear location toward the next table entry; terminal entries hold",
        "sound": "native state 106 counter 3 remains untouched (phase 4 for variants 0-2, phase 7 for variant 3)",
        "damage": "native melee damage and state 107 building damage remain untouched",
        "digit_pose_wxyz": static_digits,
        "pitches": pitches,
    }


def main():
    output = HERE / "candidate.json"
    output.write_text(json.dumps(build(), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()

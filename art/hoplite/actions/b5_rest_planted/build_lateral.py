"""Save C: phase-1 alert stance, then a 6 cm lateral settling over phases 2–8.

Only leg placement changes from B5 A.  Soles stay on the ground, each ankle
keeps its fore-aft coordinate, and all 32 shield/arm/spear tracks are copied.
"""

import json
import sys
from pathlib import Path

from mathutils import Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import b1_common as b1
import b2_common as b2
import b3_common  # noqa: F401  -- selects the approved B3 power-grip digit pose

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "rest.json"
OUT = HERE / "lateral"
NAME = "Hoplite_B5_Rest_Lateral_Phases"


def main():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    action = data["actions"]["Hoplite_B5_Rest_Planted_Phases"]
    source_poses = [{n: (Quaternion(action["rotation_quaternion"][n][i]),
                         Vector(action["location"][n][i]) if n in action["location"] else Vector())
                     for n in b1.BODY} for i in range(32)]
    ctx = b1.Ctx()
    b2.attach_spear_to_palm(ctx)
    b1.apply_pose(ctx, source_poses[0])
    start = {s: ctx.rig.matrix_world @ ctx.rig.pose.bones[f"foot_{s}"].head for s in "lr"}
    full = {"l": start["l"] + Vector((-0.06, 0, 0)),
            "r": start["r"] + Vector((0.06, 0, 0))}
    new = []
    report = []
    for i, pose in enumerate(source_poses, 1):
        t = min(max((i - 1) / 7.0, 0.0), 1.0)
        t = t * t * (3.0 - 2.0 * t)
        target = {s: start[s].lerp(full[s], t) for s in "lr"}
        solved = b1.place_feet(ctx, pose, target) if t else pose
        new.append(solved)
        b1.apply_pose(ctx, solved)
        feet = {s: ctx.rig.matrix_world @ ctx.rig.pose.bones[f"foot_{s}"].head for s in "lr"}
        report.append({"phase": i, "l_x": round(feet["l"].x, 6), "r_x": round(feet["r"].x, 6),
                       "l_y": round(feet["l"].y, 6), "r_y": round(feet["r"].y, 6),
                       "l_sole_mm": round((b1.sole_min(ctx, "l") - b1.GROUND_Z) * 1000, 2),
                       "r_sole_mm": round((b1.sole_min(ctx, "r") - b1.GROUND_Z) * 1000, 2)})
    assert all(abs(r[f"{s}_y"] - report[0][f"{s}_y"]) <= 0.0001
               for r in report for s in "lr"), "unexpected forward travel"
    assert all(abs(r[f"{s}_sole_mm"] - 1.0) <= 0.25 for r in report for s in "lr"), "foot lifted"
    assert max(abs(report[i][f"{s}_x"] - report[i - 1][f"{s}_x"])
               for i in range(1, 32) for s in "lr") < 0.015

    b1.DATA = b2.DATA = OUT
    b1.WORK = b2.WORK = OUT / "work"
    meta = {**data["meta"], "source": SOURCE.relative_to(b1.ART.parent).as_posix(),
            "lateral_ease": {"each_foot_m": 0.06, "phases": [2, 8],
                             "no_forward_travel": True, "no_foot_lift": True, "report": report}}
    path = b2.save_state("rest", {NAME: (list(range(1, 33)), new)}, meta)
    saved = json.loads(path.read_text(encoding="utf-8"))
    # Keep the whole upper body, pelvis and prop-carrying arms byte-identical
    # to A; solve_limb intentionally changes only thigh/calf/foot bones.
    legs = {f"{part}_{side}" for part in ("thigh", "calf", "foot") for side in "lr"}
    for key in ("rotation_quaternion", "location"):
        for bone, rows in action[key].items():
            if bone not in legs:
                saved["actions"][NAME][key][bone] = rows
            else:
                saved["actions"][NAME][key][bone][0] = rows[0]
    path.write_text(json.dumps(saved, indent=1), encoding="utf-8")
    print("## C ACTION", path, flush=True)
    print("## MAX X STEP M", max(abs(report[i][f"{s}_x"] - report[i - 1][f"{s}_x"])
                               for i in range(1, 32) for s in "lr"), flush=True)


if __name__ == "__main__":
    main()

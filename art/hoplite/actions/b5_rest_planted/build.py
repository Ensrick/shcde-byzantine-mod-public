"""Rebuild relaxed idle with the shield grounded beside the left boot.

The approved B3/B4 sources and the installed atlas are never written.  The
lower body is inherited exactly from B3; the only new animated geometry is
the shield path and its left arm IK.  All feet, knees and pelvis stay planted.
Run in headless Blender with ``-- quick``.
"""

import json
import sys
from pathlib import Path

from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import b1_common as b1
import b2_common as b2
import b3_rest as b3
import b4_rest_shield as b4

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "raw"
WORK_RAW = ROOT / "work_raw"
WORK = ROOT / "work"
ACTION = "Hoplite_B5_Rest_Planted_Phases"


def unpack(data, name):
    action = data["actions"][name]
    return [{bone: (Quaternion(action["rotation_quaternion"][bone][i]),
                    Vector(action["location"][bone][i]) if bone in action["location"] else Vector())
             for bone in b1.BODY} for i in range(32)]


def main():
    # B3 is a deterministic builder. Only redirect its output and the grounded
    # shield target; the alert source it reads remains the approved B3 one.
    b3.SHIELD_REST = {**b3.SHIELD_REST, "centre": (0.23, -0.33)}
    b1.DATA = b2.DATA = RAW
    b1.WORK = b2.WORK = WORK_RAW
    sys.argv.append("quick")
    b3.main()

    ctx = b1.Ctx()
    b2.attach_spear_to_palm(ctx)
    raw = json.loads((RAW / "rest.json").read_text(encoding="utf-8"))
    poses = unpack(raw, "Hoplite_B3_Rest_Phases")
    original = [Matrix([flat[j:j + 4] for j in range(0, 16, 4)]) for flat in
                raw["meta"]["objects_armature_space_4x4_row_major"][b2.SHIELD]]
    b4.PITCH_DEG = -8.0
    adjusted, angles = b4.adjusted_shield_frames(ctx, original)
    checks = b4.geometry_checks(ctx, poses, adjusted)
    print("## B5 hand/shield", checks["hand_shield_triangle_pairs"], flush=True)
    print("## B5 nearest mm", checks["nearest_hand_shield_mm"], flush=True)
    print("## B5 shield low mm", checks["shield_low_mm"], flush=True)
    print("## B5 shield/body", checks["shield_body_triangle_pairs"], flush=True)
    assert max(checks["hand_shield_triangle_pairs"]) == 0, "hand enters shield"
    assert max(checks["shield_body_triangle_pairs"][1:]) == 0, "shield enters body"
    assert all(abs(v - 1.0) <= 0.2 for v in checks["shield_low_mm"][11:])
    assert b1.check_feet(ctx, poses, plants={"l": [(0, 31)], "r": [(0, 31)]})["planted_drift_mm"] <= 0.2

    meta = {**raw["meta"]}
    meta["source"] = "B3 rest body/props with grounded shield target beside left boot, B4 contact pivot"
    meta["shield_rest"] = b3.SHIELD_REST
    meta["angles"] = angles
    meta["checks"] = {**meta["checks"], "contact": checks,
                      "feet": b1.check_feet(ctx, poses, plants={"l": [(0, 31)], "r": [(0, 31)]})}
    meta["objects_armature_space_4x4_row_major"] = {
        b2.SHIELD: [[round(v, 6) for row in mat for v in row] for mat in adjusted]}
    data = {**raw, "actions": {ACTION: raw["actions"]["Hoplite_B3_Rest_Phases"]}, "meta": meta}
    ROOT.mkdir(parents=True, exist_ok=True)
    (ROOT / "rest.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
    print("## WROTE", ROOT / "rest.json", flush=True)


if __name__ == "__main__":
    main()

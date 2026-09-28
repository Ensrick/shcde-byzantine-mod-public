"""Validate the exact serialized C action against shield, body and ground."""

import json
import hashlib
import sys
from pathlib import Path

from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import b1_common as b1
import b2_common as b2
import b3_common  # noqa: F401 -- approved digit pose
import b4_rest_shield as b4

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "lateral" / "rest.json"


def main():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    action = data["actions"]["Hoplite_B5_Rest_Lateral_Phases"]
    poses = [{n: (Quaternion(action["rotation_quaternion"][n][i]),
                 Vector(action["location"][n][i]) if n in action["location"] else Vector())
              for n in b1.BODY} for i in range(32)]
    mats = [Matrix([flat[j:j + 4] for j in range(0, 16, 4)]) for flat in
            data["meta"]["objects_armature_space_4x4_row_major"][b2.SHIELD]]
    ctx = b1.Ctx()
    b2.attach_spear_to_palm(ctx)
    check = b4.geometry_checks(ctx, poses, mats)
    assert max(check["hand_shield_triangle_pairs"]) == 0
    assert max(check["shield_body_triangle_pairs"][1:]) == 0
    assert min(check["nearest_hand_shield_mm"][7:]) > 3.0
    assert all(abs(v - 1.0) <= 0.2 for v in check["shield_low_mm"][11:])
    output = HERE / "lateral" / "geometry_validation.json"
    output.write_text(json.dumps({"action_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest().upper(),
                                  "checks": check}, indent=1), encoding="utf-8")
    print("## validated", output)
    print("## hand/shield max", max(check["hand_shield_triangle_pairs"]))
    print("## min hand clearance phase8+ mm", min(check["nearest_hand_shield_mm"][7:]))
    print("## shield/body max phase2+", max(check["shield_body_triangle_pairs"][1:]))


if __name__ == "__main__":
    main()

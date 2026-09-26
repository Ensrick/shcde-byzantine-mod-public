"""Stage B3, item 1: curl the pinky round the shaft in the power grip.

Author (2026-09-26): "The spear grip is much better. For some reason the pinky finger is extended a bit.
That's not correct." In grip-wrap's digit pose the pinky's knuckle stays nearly straight (9.7 deg from
straight): its proximal phalanx lands on the shaft first, because the rig has no metacarpals to cup the
palm. The middle phalanx then stands 21.5 mm off the shaft (the ring finger's: 8.2 mm).

The fix curls the pinky like the ring finger: knuckle 32 deg, middle 80 deg, end 60 deg from straight,
the knuckle also turned 15 deg (spread about the pad direction, -15, and roll about the bone, +15) so the
finger wraps round the shaft's side instead of into it. Only the pinky changes: the palm socket, the
knuckle row (the *_01 bone heads) and the wrist are untouched. Checked with grip_enclosure's gate at
three held poses (the B2 idle carry, the thrust guard and the overhead strike).

Writes grip/power_grip_hand_local_b3.json (grip-wrap's file with the pinky replaced; load it with
attachment_sockets.load_manifest) and review/b3_pinky_hands.png via _work/b3/pinky/hands.json.

Run from the repository root:
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/hoplite/actions/b3_grip_pinky.py
then:  py -3 art/hoplite/actions/b1_sheet.py pinky b3 hands
"""

import json
import math
import sys
from pathlib import Path

from mathutils import Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402

sys.path.insert(0, str(b1.ART / "tools"))
import grip_enclosure as ge  # noqa: E402

OUT = b1.ACTIONS / "grip" / "power_grip_hand_local_b3.json"
PINKY = {"pinky_01_r": 32.0, "pinky_02_r": 80.0, "pinky_03_r": 60.0}    # deg from straight
KNUCKLE_TURN = {"spread_deg": -15.0, "roll_deg": 15.0}                 # pinky_01: about its pad direction, its own axis
POSES = {"idle carry": ("idle", "Hoplite_B2_Idle_Phases", 0),
         "thrust guard": ("melee", "Hoplite_B2_Melee_Level_Phases", 0),
         "overhead strike": ("melee", "Hoplite_B2_Melee_Level_Phases", 7)}


def saved_pose(state, action, index):
    data = json.loads((b2.DATA / f"{state}.json").read_text(encoding="utf-8"))["actions"][action]
    return {n: (Quaternion(data["rotation_quaternion"][n][index]),
                Vector(data["location"][n][index]) if n in data["location"] else Vector()) for n in b1.BODY}


def main():
    ctx = b1.Ctx()
    assert ctx.uniform, "open the uniform-scale base"
    b2.attach_spear_to_palm(ctx)
    rig, spear = ctx.rig, ctx.props[b2.SPEAR]
    arms = next(o for o in ctx.skinned if o.name == b2.ARMS_MESH)
    axes = ge.flexion_axes(rig, arms, "r")
    rest = ge.rest_curl_deg(rig, axes, "r")
    pinky = {}
    for n, theta in PINKY.items():
        q = Quaternion(axes[n], math.radians(theta - rest[n]))
        if n == "pinky_01_r":
            q = (q @ Quaternion(ge.pad_direction_local(axes[n]), math.radians(KNUCKLE_TURN["spread_deg"]))
                 @ Quaternion((0.0, 1.0, 0.0), math.radians(KNUCKLE_TURN["roll_deg"])))
        pinky[n] = q.normalized()
    poses = {k: saved_pose(*v) for k, v in POSES.items()}
    before = dict(b2.DIGITS)
    after = {**before, **pinky}

    def audit(digits):
        out = {}
        for label, pose in poses.items():
            ctx.finger_pose.update({n: q.copy() for n, q in digits.items()})
            b1.apply_pose(ctx, pose)
            rep = ge.check_enclosure(rig, arms, spear, grip_center_local_m=(0.0, 0.0, ctx.grip_height))
            p = rep["digits"]["pinky"]
            out[label] = {"pass": rep["passes_enclosure_gate"], "failed": [k for k, v in rep["criteria"].items() if not v],
                          "pinky_overlap_mm": round(p["overlap_m"] * 1000, 2),
                          "pinky_pad_gap_mm": [round(p[f"{s}_pad_gap_m"] * 1000, 2) for s in ("proximal", "middle", "distal")],
                          "pinky_sweep_deg": round(p["sweep_deg"], 1),
                          "ring_pad_gap_mm": [round(rep["digits"]["ring"][f"{s}_pad_gap_m"] * 1000, 2)
                                              for s in ("proximal", "middle", "distal")],
                          "coverage_deg": round(rep["coverage"]["palm_and_fingers_deg"], 1),
                          "knuckle_row_deg": round(rep["knuckle_axis_error_deg"], 2),
                          "wrist_bend_deg": round(b2.wrist_bend(ctx, "r"), 2)}
        return out

    report = {"before": audit(before), "after": audit(after)}
    grip = json.loads(b2.GRIP_FILE.read_text(encoding="utf-8"))
    for n, q in pinky.items():
        grip["digit_pose"]["rotation_wxyz"][n] = [round(v, 9) for v in q]
        grip["digit_pose"]["flexion_from_straight_deg"][n] = PINKY[n]
    grip["status"] = ("grip-wrap's isolated static power grip with the pinky curled round the shaft (Hoplite B3, "
                      "2026-09-26); not approved for production")
    grip["b3_pinky"] = {
        "why": "the author: the pinky was extended a bit; its knuckle sat 9.7 deg from straight, the middle phalanx "
               "21.5 mm off the shaft",
        "change": {"flexion_from_straight_deg": PINKY, "pinky_01_turn_deg": KNUCKLE_TURN,
                   "unchanged": "every other digit, the palm socket, the knuckle row (*_01 heads) and the wrist"},
        "source": b2.GRIP_FILE.relative_to(b1.ART.parent).as_posix(),
        "made_by": "art/hoplite/actions/b3_grip_pinky.py",
        "enclosure_gate": report}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(grip, indent=2), encoding="utf-8")
    print("## wrote", OUT)

    b2.DATA, b2.WORK = b1.ACTIONS / "b3", b1.ACTIONS / "_work" / "b3"
    b1.DATA, b1.WORK = b2.DATA, b2.WORK
    blocks = []
    for label, digits in (("grip-wrap's pinky (B2)", before), ("pinky curled (B3)", after)):
        ctx.finger_pose.update({n: q.copy() for n, q in digits.items()})
        tag = "before" if digits is before else "after"
        block = b2.render_hand_closeups(ctx, "pinky", list(poses.values()), list(poses), views=("finger", "front"),
                                        size=300, ortho=0.22, tag=tag, heading=label)
        blocks.append(block)
    b2.write_hands_manifest("pinky", blocks, "Hoplite B3 grip: the pinky curled round the shaft (before / after)",
                            ["Before: grip-wrap's digit pose, pinky knuckle 9.7 deg from straight. After: pinky 32 / 80 / 60 "
                             "deg from straight (knuckle, middle, end), the knuckle turned 15 deg so it wraps round the "
                             "shaft's side. Every other digit, the palm socket, the knuckle row and the wrist unchanged.",
                             "Enclosure gate (after): " + "; ".join(
                                 f"{k} {'PASS' if v['pass'] else 'FAIL ' + ','.join(v['failed'])}, pinky overlap "
                                 f"{v['pinky_overlap_mm']} mm, middle pad {v['pinky_pad_gap_mm'][1]} mm (ring "
                                 f"{v['ring_pad_gap_mm'][1]})" for k, v in report["after"].items())],
                            per_row=3)
    for when in ("before", "after"):
        for label, v in report[when].items():
            print(f"## {when} {label}: {v}")


if __name__ == "__main__":
    main()

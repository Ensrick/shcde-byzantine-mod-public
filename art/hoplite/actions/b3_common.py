"""Stage B3 shared settings: the Hoplite revised from the author's review of B2 (art/NIGHT_SHIFT.md).

Import it right after b2_common. A B3 process then writes its actions and renders under b3/ and
_work/b3/ (B2's files stay as they are), and the right hand takes its digit pose from
grip/power_grip_hand_local_b3.json: grip-wrap's power grip with the pinky curled round the shaft
(item 1, b3_grip_pinky.py). The palm socket, the knuckle row and the straight-wrist channel are the
same as in B2, so every B2 grip check still applies unchanged.
"""

import math
import sys
from pathlib import Path

import numpy as np
from mathutils import Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402

GRIP_FILE = b1.ACTIONS / "grip" / "power_grip_hand_local_b3.json"
DATA = b1.ACTIONS / "b3"
WORK = b1.ACTIONS / "_work" / "b3"

b2.GRIP_FILE = GRIP_FILE
b2.POWER = b2.sockets.load_manifest(GRIP_FILE)
b2.DIGITS.clear()
b2.DIGITS.update({n: Quaternion(q) for n, q in b2.POWER["digit_pose"]["rotation_wxyz"].items()})
b2.DATA, b2.WORK = DATA, WORK
b1.DATA, b1.WORK = DATA, WORK


# --------------------------------------------------------------------------- a smooth spear arm

def place_spear_fixed(ctx, pose, grip_world, axis, pole, roll, swivel, twist_max=90.0, twist_range=(-70.0, 70.0)):
    """b2.place_spear_line with the hand's roll about the shaft and the elbow swivel given (deg, same
    conventions) instead of searched. The forearm twist is still the exact best one and the wrist takes
    what is left. Applies the arm. Returns (pose, report) like place_spear_line."""
    rig = ctx.rig
    b1.apply_pose(ctx, pose)
    a0 = Vector(axis).normalized()
    ref = np.array(b2.UP if abs(a0.z) < 0.9 else b2.FRONT)
    rots = b2.shaft_frames(np.array([list(a0)]), [roll], ref[None, :]).reshape(-1, 3, 3)
    _n, val = b2.shaft_search(ctx, "r", grip_world, rots, pole, [swivel], twist_max=twist_max,
                              twist_range=twist_range)
    b2.apply_arm(ctx, "r", val)
    frame = b2.spear_world(ctx)
    socket = rig.matrix_world @ rig.pose.bones["hand_r"].matrix @ b2.L(b2.PALM)
    return b1.capture(rig), {
        "wrist_bend_deg": round(b2.wrist_bend(ctx, "r"), 2), "knuckle_deg": round(b2.knuckle_angle(ctx, frame), 2),
        "axis_off_deg": round(math.degrees(socket.to_3x3().col[2].normalized().angle(a0)), 2),
        "roll_deg": round(float(roll), 2), "swivel_deg": round(float(swivel), 2),
        "forearm_twist_deg": round(float(val["twist"]), 1), "elbow_bend_deg": round(float(val["bend"]), 1),
        "body_pen": round(float(val["pen"]), 3),
        "grip_miss_mm": round((socket.translation - Vector(grip_world)).length * 1000, 1), "spear": frame}


def cyclic_smooth(values, harmonics=2, angle=True):
    """A loop's evenly spaced samples fitted by their mean and first `harmonics` Fourier terms (exact
    least squares); angles (deg) are unwrapped first."""
    x = np.asarray(values, dtype=float)
    if angle:
        x = np.degrees(np.unwrap(np.radians(x)))
    f = np.fft.rfft(x)
    f[harmonics + 1:] = 0.0
    return np.fft.irfft(f, len(x))


def smooth_spear_arm(ctx, poses, grips, poles, axis, harmonics=2, **line):
    """The weapon-led right arm over a loop without the solve hopping between equally good arms.
    place_spear_line picks the hand's roll about the shaft and the elbow swivel afresh on every sample
    from a nearly flat valley of equally straight wrists, so neighbouring samples can land on different
    arms: the elbow jumps 2-3 cm and back (the B2 walk's wiggle). Here the first pass's rolls and swivels
    are fitted by a smooth loop (cyclic_smooth) and every sample is solved again at exactly those values
    (place_spear_fixed). Returns (poses, reports, first-pass poses, first-pass reports)."""
    first = [b2.place_spear_line(ctx, p, g, axis, pole, **line) for p, g, pole in zip(poses, grips, poles)]
    rolls = cyclic_smooth([r["roll_deg"] for _p, r in first], harmonics)
    swivels = cyclic_smooth([r["swivel_deg"] for _p, r in first], harmonics)
    out, reports = [], []
    for p, g, pole, roll, swivel in zip(poses, grips, poles, rolls, swivels):
        pose, rep = place_spear_fixed(ctx, p, g, axis, pole, roll, swivel)
        out.append(pose)
        reports.append(rep)
    return out, reports, [p for p, _r in first], [r for _p, r in first]


def elbow_path(ctx, poses, side="r", cyclic=True):
    """The elbow (lowerarm head) in the chest's frame (spine_03) over the poses: the largest step between
    neighbouring poses and the largest second difference (a kink: how far a pose sits off the straight
    line between its neighbours), mm; and the forearm's largest turn between neighbours (deg)."""
    rig, mw = ctx.rig, ctx.rig.matrix_world
    pts, fore = [], []
    for pose in poses:
        b1.apply_pose(ctx, pose)
        chest = (mw @ rig.pose.bones["spine_03"].matrix).inverted()
        pts.append(list(chest @ (mw @ rig.pose.bones[f"lowerarm_{side}"].head)))
        fore.append((chest @ mw @ rig.pose.bones[f"lowerarm_{side}"].matrix).to_quaternion())
    p = np.array(pts)
    nxt = np.roll(p, -1, axis=0) if cyclic else p[1:]
    step = np.linalg.norm(nxt - (p if cyclic else p[:-1]), axis=1) * 1000
    if cyclic:
        kink = np.linalg.norm(np.roll(p, -1, axis=0) - 2 * p + np.roll(p, 1, axis=0), axis=1) * 1000
    else:
        kink = np.linalg.norm(p[2:] - 2 * p[1:-1] + p[:-2], axis=1) * 1000
    pairs = range(len(fore)) if cyclic else range(len(fore) - 1)
    turn = [math.degrees(fore[i].rotation_difference(fore[(i + 1) % len(fore)]).angle) for i in pairs]
    turn = [min(t, 360.0 - t) for t in turn]
    i = int(step.argmax())
    return {"step_mm_max": round(float(step.max()), 1), "step_at": [i, (i + 1) % len(poses)],
            "step_mm_median": round(float(np.median(step)), 1), "kink_mm_max": round(float(kink.max()), 1),
            "forearm_turn_step_deg_max": round(max(turn), 2), "step_mm": [round(float(v), 1) for v in step]}

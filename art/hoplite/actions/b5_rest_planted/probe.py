"""Measure the installed B4 rest's foot and shield paths, headless Blender only."""

import sys
from pathlib import Path

import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import b1_common as b1
import b2_common as b2
import b4_rest_shield as b4


def main():
    ctx = b1.Ctx()
    b2.attach_spear_to_palm(ctx)
    poses, mats = b4.load_b3()
    mats, _ = b4.adjusted_shield_frames(ctx, mats)
    shield = ctx.props[b2.SHIELD]
    verts = b2.local_verts(shield)
    refs = b1.references(ctx)
    print("CANONICAL_ANKLES", refs["canonical_ankles"], flush=True)
    for i in (0, 1, 2, 3, 5, 7, 9, 11, 21, 31):
        b1.apply_pose(ctx, poses[i])
        a = {s: ctx.rig.matrix_world @ ctx.rig.pose.bones[f"foot_{s}"].head for s in "lr"}
        feet = {s: tuple(round(float(v), 4) for v in a[s]) for s in "lr"}
        hand = ctx.rig.matrix_world @ ctx.rig.pose.bones["hand_l"].head
        pelvis = ctx.rig.matrix_world @ ctx.rig.pose.bones["pelvis"].head
        knees = {s: ctx.rig.matrix_world @ ctx.rig.pose.bones[f"calf_{s}"].head for s in "lr"}
        m = ctx.rig.matrix_world @ mats[i]
        co = verts @ np.array(m.to_3x3()).T + np.array(m.translation)
        idx = int(np.argmin(co[:, 2]))
        low = Vector(co[idx])
        print("PHASE", i + 1, "FEET", feet, "SEPARATION", round((a["l"] - a["r"]).length, 4),
              "SOLE", round(b1.sole_min(ctx, "l"), 4), round(b1.sole_min(ctx, "r"), 4),
              "SHIELD_LOW", tuple(round(float(v), 4) for v in low),
              "PELVIS", tuple(round(float(v), 4) for v in pelvis),
              "KNEES", {s: tuple(round(float(v), 4) for v in knees[s]) for s in "lr"},
              "HAND_L", tuple(round(float(v), 4) for v in hand), flush=True)


if __name__ == "__main__":
    main()

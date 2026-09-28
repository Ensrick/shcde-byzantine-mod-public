"""Probe B4-style grounded shield rotations against the new left-hand pose."""

import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import b1_common as b1
import b2_common as b2
import b4_rest_shield as b4

raw = json.loads((Path(__file__).resolve().parent / "raw" / "rest.json").read_text())
act = raw["actions"]["Hoplite_B3_Rest_Phases"]
poses = [{n: (Quaternion(act["rotation_quaternion"][n][i]),
             Vector(act["location"][n][i]) if n in act["location"] else Vector())
          for n in b1.BODY} for i in range(32)]
original = [Matrix([flat[j:j + 4] for j in range(0, 16, 4)]) for flat in
            raw["meta"]["objects_armature_space_4x4_row_major"][b2.SHIELD]]
ctx = b1.Ctx()
b2.attach_spear_to_palm(ctx)
shield = ctx.props[b2.SHIELD]
arms = next(o for o in ctx.skinned if o.name == b2.ARMS_MESH)
hand = b4.left_hand_mask(arms)
for pitch in (-5, -8, -11, -14, 5, 8):
    for yaw in (-10, -15, -20, -25, 10, 20):
        b4.PITCH_DEG = pitch
        b4.YAW_DEG = yaw
        mats, _ = b4.adjusted_shield_frames(ctx, original)
        pairs = []
        for i in (8, 9, 11, 21):
            b1.apply_pose(ctx, poses[i])
            shield.matrix_world = ctx.rig.matrix_world @ mats[i]
            bpy.context.view_layer.update()
            pairs.append(b2.overlap_count(shield, arms, hand))
        if max(pairs) <= 15:
            print("PIVOT", pitch, yaw, pairs, flush=True)

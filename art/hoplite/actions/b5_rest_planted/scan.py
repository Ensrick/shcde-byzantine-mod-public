"""Find a collision-free shield resting position near the planted left boot."""

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import b1_common as b1
import b2_common as b2
import b4_rest_shield as b4


ctx = b1.Ctx()
b2.attach_spear_to_palm(ctx)
poses, mats = b4.load_b3()
mats, _ = b4.adjusted_shield_frames(ctx, mats)
b1.apply_pose(ctx, poses[11])
shield = ctx.props[b2.SHIELD]
body = [o for o in ctx.skinned if o.name not in (b2.ARMS_MESH, b2.SLEEVE["l"], b2.SLEEVE["r"]) + b2.INSIDE_HEAD]
body.append(ctx.props[b1.HELMET])
base = ctx.rig.matrix_world @ mats[11]
verts = b2.local_verts(shield)
for dx in (0.0, 0.05, 0.10, 0.15, 0.20, 0.25):
    for dy in (0.05, 0.10, 0.15, 0.20, 0.25, 0.30):
        shield.matrix_world = Matrix.Translation((dx, dy, 0.0)) @ base
        bpy.context.view_layer.update()
        collisions = sum(b2.overlap_count(shield, obj) for obj in body)
        if collisions < 50:
            co, _ = b1.ac.world_mesh(shield)
            low = Vector(co[np.argmin(co[:, 2])])
            print("PLACE", dx, dy, "COLLISIONS", collisions,
                  "BOTTOM", tuple(round(float(x), 3) for x in low), flush=True)

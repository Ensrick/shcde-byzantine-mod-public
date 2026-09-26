"""Other ways to drive the same skirt bones, kept for the evidence in README.md (Blender 4.4).

Each entry of SOLVERS takes the rig and returns a solve(rig) function, like skirt_rig.solve.
- thigh_follow: the brief's option 1 as written: each section follows its own thigh at a fixed
  partial influence (front 0.75, front-side 0.6, side 0.45, back 0.25) with a 75 deg rotation limit,
  no gravity and no thigh collision; a tip that would go below the ground is turned up until it rests
  on it, and the same Shrinkwrap safety nets run after it.
"""

import math

import bpy
from mathutils import Matrix, Quaternion, Vector

import skirt_rig as sr

FOLLOW = {"front": 0.75, "fside": 0.6, "sidef": 0.45, "sideb": 0.35, "back": 0.25}
LIMIT_DEG = 75.0


def _thigh_follow(rig):
    su = sr._setup(rig)
    thigh_rest = {t: rig.data.bones[t].matrix_local.to_3x3() for t in ("thigh_l", "thigh_r")}

    def solve(r):
        pbs = r.pose.bones
        Mp = pbs["pelvis"].matrix.copy()
        R_rel = Mp.to_3x3() @ su.pelvis_rest.to_3x3().inverted()
        W = r.matrix_world
        up = (W.to_3x3().inverted() @ Vector((0.0, 0.0, 1.0))).normalized()
        floor = sr.GROUND_Z + sr.FLOOR_CLEAR
        for (section, _theta, thigh), chain in zip(sr.SECTIONS, su.segs):
            w = FOLLOW[section.split("_")[0]]
            R_thigh = pbs[thigh].matrix.to_3x3() @ thigh_rest[thigh].inverted()
            R_follow = R_rel
            head = Mp @ (su.pelvis_rest.inverted() @ chain[0]["head"])
            for seg in chain:
                d_rig = (R_follow @ seg["dir"]).normalized()
                d_thigh = (R_thigh @ seg["dir"]).normalized()
                d = d_rig.slerp(d_thigh, w) if d_rig.dot(d_thigh) > -0.999 else d_rig
                ang = d_rig.angle(d)
                if ang > math.radians(LIMIT_DEG):
                    d = d_rig.slerp(d, math.radians(LIMIT_DEG) / ang)
                d.normalize()
                # tip above the ground: turn up (keeping length) until the tip rests on it
                tip_z = (W @ (head + d * seg["len"])).z
                if tip_z < floor:
                    h = d - up * d.dot(up)
                    h = (h if h.length > 1e-6 else up.orthogonal()).normalized()
                    head_z = (W @ head).z
                    s = max(-1.0, min(1.0, (floor - head_z) / seg["len"]))
                    d = (h * math.sqrt(max(0.0, 1.0 - s * s)) + up * s).normalized()
                rot = d_rig.rotation_difference(d).to_matrix() @ R_follow
                M = Matrix.Translation(head) @ (rot @ seg["rest"].to_3x3()).to_4x4()
                loc, quat, sc = ((Mp @ (su.pelvis_rest.inverted() @ seg["rest"])).inverted() @ M).decompose()
                pb = pbs[seg["name"]]
                pb.location, pb.rotation_quaternion, pb.scale = loc, quat, sc
                R_follow = rot
                head = head + d * seg["len"]
        bpy.context.view_layer.update()
        return {}
    return solve


SOLVERS = {"thigh_follow": _thigh_follow}

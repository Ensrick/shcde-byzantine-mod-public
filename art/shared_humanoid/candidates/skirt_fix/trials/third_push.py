"""Trial (not adopted): push once more after the final relax, so the thigh wins over the cloth.

  blender --background -t 2 --factory-startup --python-exit-code 1 <BASE .blend> \
      --python <this folder>/trials/third_push.py -- --tag third_push --install

Replaces skirt_rig.solve with a copy that adds one _push pass after the second _relax of each level,
then runs evaluate.py unchanged (writes out/eval_third_push.json). Result in README.md.
"""

import runpy
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import bpy  # noqa: E402
from mathutils import Matrix, Quaternion, Vector  # noqa: E402

import skirt_rig as sr  # noqa: E402
from skirt_rig import FOLLOW_POW, SECTIONS, _hang, _lift, _Pose, _push, _relax, _setup, _shrink, math  # noqa: E402


def _push_all(su, P, state, level):
    for section, _theta, _thigh in SECTIONS:
        S = state[(section, level)]
        S["d"], again = _push(su, P, S["seg"], S["d"], S["d_rig"], S["R_follow"], S["head"])
        S["push"] = max(S["push"], again)


def solve(rig, ground_z=sr.GROUND_Z):
    su = _setup(rig)
    P = _Pose(rig, su, ground_z)
    diag = {"pelvis_tilt_deg": P.tilt}
    state, follow = {}, {}
    for section, theta, thigh in SECTIONS:
        q_sw, m = P.swing[thigh]
        w = 0.0
        if m is not None:
            t = math.radians(theta)
            facing = (P.R_rel @ Vector((math.sin(t), -math.cos(t), 0.0))).normalized()
            w = max(0.0, min(1.0, m.dot(facing))) ** FOLLOW_POW
        follow[section] = Quaternion().slerp(q_sw, w).to_matrix() @ P.R_rel
    for level in (1, 2):
        for (section, _theta, _thigh), chain in zip(SECTIONS, su.segs):
            seg = chain[level - 1]
            if level == 1:
                R_follow, head = follow[section], P.Mp @ (su.pelvis_rest.inverted() @ seg["head"])
            else:
                R_follow, head = state[(section, 1)]["rot"], state[(section, 1)]["tip"]
            d_rig = (R_follow @ seg["dir"]).normalized()
            d, push = _push(su, P, seg, _hang(P, seg, d_rig), d_rig, R_follow, head)
            state[(section, level)] = {"seg": seg, "head": head, "d": d, "d_rig": d_rig, "R_follow": R_follow,
                                       "len": seg["len"], "push": push}
        _relax(state, level, su)
        _push_all(su, P, state, level)
        _relax(state, level, su)
        _push_all(su, P, state, level)          # the trial: the thigh has the last word
        for section, _theta, _thigh in SECTIONS:
            S = state[(section, level)]
            seg = S["seg"]
            S["d"], S["lift"] = _lift(P, seg, S["d"], S["d_rig"], S["R_follow"], S["head"])
            S["rot"] = S["d_rig"].rotation_difference(S["d"]).to_matrix() @ S["R_follow"]
            S["R_bone"] = S["rot"] @ seg["rest"].to_3x3()
            S["scale"] = _shrink(P, seg, S["R_bone"], S["head"])
            S["tip"] = S["head"] + S["d"] * (seg["len"] * S["scale"])
    pbs = rig.pose.bones
    for (section, level), S in state.items():
        seg = S["seg"]
        M = Matrix.Translation(S["head"]) @ S["R_bone"].to_4x4() @ Matrix.Diagonal((1.0, S["scale"], 1.0, 1.0))
        loc, quat, sc = ((P.Mp @ (su.pelvis_rest.inverted() @ seg["rest"])).inverted() @ M).decompose()
        pb = pbs[seg["name"]]
        pb.location, pb.rotation_quaternion, pb.scale = loc, quat, sc
        diag[seg["name"]] = {"pushed": S["push"], "lifted": S["lift"], "scale": S["scale"]}
    bpy.context.view_layer.update()
    return diag


sr.solve = solve
runpy.run_path(str(HERE / "evaluate.py"), run_name="__main__")

"""Workbench frames for the round-2 Hoplite rest review: Sol's candidate C against candidate D (options A and B).

Renders every version on one fitted canvas per view so they compare frame for frame:
  g2, g5          the game camera (30 degree orthographic) at native facings 2 and 5, 2x the native scale,
                  all 32 phases (the ground hidden, as the sprite renders)
  3q              a close three-quarter from his front-left (the shield side), all 32 phases
  arm_front/side/3q     the left arm chain, level cameras, phases 5-12 and 22
  armx_front/side/3q    the same with the shield hidden (the diagnostic view)
  n_g0..n_g7      the game camera at native scale (57.37 px/m), the strip phases, for the 1x/4x strips
Writes <out>/<version>/<view>_<phase>.png and <out>/metrics.json (arm chain, ankles, shield, screen marks).
Read-only on every input.

  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/hoplite/review/rest_round2_2026-09-29/render_review.py -- --out <dir>
"""

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
ACTIONS = HERE.parents[1] / "actions"
sys.path.insert(0, str(ACTIONS))
sys.dont_write_bytecode = True

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402
from mathutils import Matrix, Quaternion, Vector  # noqa: E402

import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402
import b3_common  # noqa: F401,E402
import gear_kit as gk  # noqa: E402

VERSIONS = {
    "C": (ACTIONS / "b5_rest_planted" / "lateral" / "rest.json", "Hoplite_B5_Rest_Lateral_Phases"),
    "A": (ACTIONS / "b6_rest_relaxed" / "A" / "rest.json", "Hoplite_B6_Rest_Relaxed_A_Phases"),
    # the approved dig (in the game since 2026-09-27): the same rig's skinning under a big left-arm move, as a
    # reference for the arm's deformation; rendered only in the shield-hidden figure and arm views, at its
    # own phases (it has 15 and carries the shield on the back, so no shield matrices apply)
    "DIG": (ACTIONS / "b4_dig" / "dig.json", "Hoplite_B4_Dig_Phases"),
}
REFERENCE = {"DIG": {"views": ("figx_front", "figx_side", "figx_3q", "figx_back", "armx_front", "armx_side", "armx_3q"),
                     "phases": (4, 8, 12)}}
NATIVE_PPM = 57.37                  # the sprite renders' scale (b4_rest_shield README, Sol's review sheets)
ALL = tuple(range(1, 33))
STRIP_PHASES = (1, 6, 8, 12, 22, 32)
ARM_PHASES = (5, 6, 7, 8, 9, 10, 11, 12, 22)
MARGIN = 0.08
# look directions in armature space: the unit faces -Y, +X is his left
VIEWS = {
    "g2": dict(facing=2, ppm=2 * NATIVE_PPM, phases=ALL, ground=False, shield=True, fit="body"),
    "g5": dict(facing=5, ppm=2 * NATIVE_PPM, phases=ALL, ground=False, shield=True, fit="body"),
    "3q": dict(direction=(-2.7, 5.0, -0.85), ppm=200.0, phases=ALL, ground=True, shield=True, fit="body"),
}
for name, direction in (("front", (0.0, 1.0, 0.0)), ("side", (-1.0, 0.0, 0.0)), ("3q", (-1.0, 1.0, -0.35))):
    VIEWS[f"arm_{name}"] = dict(direction=direction, ppm=320.0, phases=ARM_PHASES, ground=True, shield=True, fit="arm")
    VIEWS[f"armx_{name}"] = dict(direction=direction, ppm=320.0, phases=ARM_PHASES, ground=True, shield=False, fit="arm")
for f in range(8):
    VIEWS[f"n_g{f}"] = dict(facing=f, ppm=NATIVE_PPM, phases=STRIP_PHASES, ground=False, shield=True, fit="body")
# the left hand on the rim, close: the thumb, the knuckle row and the palm side must be plain to see
for name, direction in (("front", (0.0, 1.0, 0.0)), ("side", (-1.0, 0.0, 0.0)), ("3q", (-1.0, 1.0, -0.35))):
    VIEWS[f"hand_{name}"] = dict(direction=direction, ppm=900.0, phases=(22,), ground=False, shield=True, fit="hand")
# the whole figure, level and three-quarter, for the pose as a whole; once with the shield, once without
for name, direction in (("front", (0.0, 1.0, 0.0)), ("side", (-1.0, 0.0, 0.0)), ("3q", (-2.7, 5.0, -0.85)), ("back", (0.0, -1.0, 0.0))):
    VIEWS[f"fig_{name}"] = dict(direction=direction, ppm=220.0, phases=(12, 22), ground=True, shield=True, fit="body")
    VIEWS[f"figx_{name}"] = dict(direction=direction, ppm=220.0, phases=(22,), ground=True, shield=False, fit="body")


def load(version):
    path, name = VERSIONS[version]
    raw = path.read_bytes()
    act = json.loads(raw.decode("utf-8"))
    action = act["actions"][name]
    rq, loc = action["rotation_quaternion"], action["location"]
    n = len(action["frames"])
    poses = [{b: (Quaternion(rq[b][i]), Vector(loc[b][i]) if b in loc else Vector()) for b in b1.BODY} for i in range(n)]
    rows = act["meta"].get("objects_armature_space_4x4_row_major", {}).get(b2.SHIELD)
    mats = [Matrix([flat[j:j + 4] for j in range(0, 16, 4)]) for flat in rows] if rows else None
    return poses, mats, {"file": path.relative_to(REPO).as_posix(), "action": name, "sha256": hashlib.sha256(raw).hexdigest().upper(), "phases": n}


def phases_for(version, view, spec):
    """The phases a version renders in a view: a reference action only its own views and phases."""
    ref = REFERENCE.get(version)
    if ref is None:
        return list(spec["phases"])
    return list(ref["phases"]) if view in ref["views"] else []


class NoShield:
    """Stands in for PhaseObjects when an action carries no shield matrices."""

    def __call__(self, i):
        pass

    def restore(self):
        pass


def r3(v):
    return [round(float(x), 4) for x in v]


def measure(ctx):
    """Armature-space numbers of the current pose: the left arm chain, both feet, the shield."""
    pb = ctx.rig.pose.bones
    sh, el, wr, tail = pb["upperarm_l"].head, pb["lowerarm_l"].head, pb["hand_l"].head, pb["hand_l"].tail
    out = {"shoulder": r3(sh), "elbow": r3(el), "wrist": r3(wr), "hand_tail": r3(tail),
           "elbow_below_shoulder_mm": round((sh.z - el.z) * 1000, 1), "elbow_outside_shoulder_mm": round((el.x - sh.x) * 1000, 1),
           "wrist_bend_l_deg": round(b2.wrist_bend(ctx, "l"), 2), "elbow_bend_l_deg": round(b1.ac.joint_angle(ctx.rig, "upperarm_l", "lowerarm_l", "hand_l"), 1)}
    for s in "lr":
        ankle, ball = pb[f"foot_{s}"].head, pb[f"ball_{s}"].head
        d = (ball - ankle).normalized()
        heel = Vector((ankle.x - d.x * 0.06, ankle.y - d.y * 0.06, b1.GROUND_Z))
        out[f"ankle_{s}"], out[f"ball_{s}"], out[f"heel_{s}"] = r3(ankle), r3(ball), r3(heel)
        knee = pb[f"calf_{s}"].head
        u = (ankle - pb[f"thigh_{s}"].head).normalized()
        off = (knee - pb[f"thigh_{s}"].head) - u * (knee - pb[f"thigh_{s}"].head).dot(u)
        h = Vector((d.x, d.y, 0.0)).normalized()
        out[f"knee_{s}"], out[f"knee_forward_{s}_mm"] = r3(knee), round(off.dot(h) * 1000, 1)
    thumb, thumb_tip, index, pinky = pb["thumb_01_l"].head, pb["thumb_03_l"].tail, pb["index_01_l"].head, pb["pinky_01_l"].head
    # in a closed fist the first finger bone folds 90 deg at the knuckle, so it points the way the palm faces
    palm_normal = (pb["middle_01_l"].tail - pb["middle_01_l"].head).normalized()
    to_body = pb["spine_03"].head - pb["middle_01_l"].head
    to_body.z = 0.0
    out["thumb"], out["thumb_tip"], out["index"], out["pinky"] = r3(thumb), r3(thumb_tip), r3(index), r3(pinky)
    out["thumb_base_above_pinky_mm"] = round((thumb.z - pinky.z) * 1000, 1)
    out["index_above_pinky_mm"] = round((index.z - pinky.z) * 1000, 1)
    out["palm_toward_body"] = round(float(palm_normal.dot(to_body.normalized())), 3)
    out["palm_faces"] = "the body" if out["palm_toward_body"] > 0.0 else "away from the body"
    co, _ = b1.ac.world_mesh(ctx.props[b2.SHIELD])
    inv = np.array(ctx.rig.matrix_world.inverted(), dtype=float)
    arm = (np.c_[co, np.ones(len(co))] @ inv.T)[:, :3]
    out["shield_top"], out["shield_low"] = r3(arm[int(arm[:, 2].argmax())]), r3(arm[int(arm[:, 2].argmin())])
    return out


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--only", nargs="*", default=None, help="view names to render (default: all)")
    args = parser.parse_args(argv)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    views = {k: v for k, v in VIEWS.items() if not args.only or k in args.only}

    ctx = b1.Ctx()
    b2.attach_spear_to_palm(ctx)
    b1.setup_render(ctx, transparent=False)
    world = ctx.scene.world or bpy.data.worlds.new("Preview_World")
    ctx.scene.world = world
    world.color = (0.30, 0.31, 0.33)
    shield = ctx.props[b2.SHIELD]
    loaded = {v: load(v) for v in VERSIONS}
    report = {"blend": bpy.data.filepath, "blender": bpy.app.version_string, "native_ppm": NATIVE_PPM,
              "sources": {v: loaded[v][2] for v in loaded}, "views": {}, "versions": {}}

    # the armature-space numbers, once per version and phase (turntable at 0)
    ctx.turntable.rotation_euler.z = 0.0

    def hook_for(mats):
        return b2.PhaseObjects(ctx, {shield: mats}) if mats else NoShield()

    for version, (poses, mats, _src) in loaded.items():
        hook = hook_for(mats)
        rows = []
        for i, pose in enumerate(poses):
            b1.apply_pose(ctx, pose)
            hook(i)
            rows.append(measure(ctx))
        hook.restore()
        report["versions"][version] = {"phases": rows, "screen": {}}

    for view, spec in views.items():
        cam = gk.ensure_camera(f"Review_{view}")
        if "facing" in spec:
            direction, turn = b1.GAME_DIR, b1.facing_turn(spec["facing"])
        else:
            direction, turn = spec["direction"], 0.0
        ctx.turntable.rotation_euler.z = turn
        if ctx.ground:
            ctx.ground.hide_render = not spec["ground"]
        for obj in (shield, *shield.children_recursive):        # the strap band is the shield's child: it hides with it
            obj.hide_render = not spec["shield"]
        gk.aim_camera(cam, (0.0, 0.0, 1.0), direction, 3.0)
        bpy.context.view_layer.update()
        right, up = b1._axes(cam)
        # fit one canvas over every version and phase of this view
        b = [math.inf, -math.inf, math.inf, -math.inf]
        for version, (poses, mats, _src) in loaded.items():
            hook = hook_for(mats)
            for k in phases_for(version, view, spec):
                b1.apply_pose(ctx, poses[k - 1])
                hook(k - 1)
                if spec["fit"] == "arm":
                    pb = ctx.rig.pose.bones
                    mw = ctx.rig.matrix_world
                    pts = np.array([list(mw @ p) for p in (pb["upperarm_l"].head, pb["lowerarm_l"].head, pb["hand_l"].head,
                                                            pb["hand_l"].tail, pb["clavicle_l"].head, pb["neck_01"].head)])
                    if spec["shield"]:
                        co, _ = b1.ac.world_mesh(shield)
                        pts = np.vstack([pts, co[co[:, 2] > 0.85]])
                elif spec["fit"] == "hand":
                    pb = ctx.rig.pose.bones
                    mw = ctx.rig.matrix_world
                    pts = np.array([list(mw @ p) for p in (pb["hand_l"].head, pb["hand_l"].tail, pb["thumb_03_l"].tail, pb["index_01_l"].head,
                                                            pb["pinky_01_l"].head, pb["middle_03_l"].tail, pb["lowerarm_l"].head)])
                else:
                    pts = b1._body_points(ctx)
                u, w_ = pts @ right, pts @ up
                b = [min(b[0], u.min()), max(b[1], u.max()), min(b[2], w_.min()), max(b[3], w_.max())]
            hook.restore()
        margin = {"body": MARGIN, "arm": 0.12, "hand": 0.05}[spec["fit"]]
        w = int(math.ceil((b[1] - b[0] + 2 * margin) * spec["ppm"] / 2) * 2)
        h = int(math.ceil((b[3] - b[2] + 2 * margin) * spec["ppm"] / 2) * 2)
        target = Vector(right * 0.5 * (b[0] + b[1]) + up * 0.5 * (b[2] + b[3]))
        gk.aim_camera(cam, target, direction, max(w, h) / spec["ppm"])
        bpy.context.view_layer.update()
        report["views"][view] = {"size": [w, h], "ppm": spec["ppm"], "phases": list(spec["phases"]),
                                 "facing": spec.get("facing"), "direction": list(direction) if "direction" in spec else None}

        def px(p):
            x, y, _z = world_to_camera_view(ctx.scene, cam, ctx.rig.matrix_world @ Vector(p))
            return [round(x * w, 1), round((1 - y) * h, 1)]

        for version, (poses, mats, _src) in loaded.items():
            (out / version).mkdir(exist_ok=True)
            hook = hook_for(mats)
            marks = {}
            for k in phases_for(version, view, spec):
                b1.apply_pose(ctx, poses[k - 1])
                hook(k - 1)
                m = report["versions"][version]["phases"][k - 1]
                marks[str(k)] = {key: px(m[key]) for key in ("shoulder", "elbow", "wrist", "ankle_l", "ankle_r", "heel_l", "heel_r", "ball_l", "ball_r",
                                                             "knee_l", "knee_r", "shield_top", "shield_low", "thumb", "thumb_tip", "index", "pinky", "hand_tail")}
                marks[str(k)]["ground"] = px((0.0, 0.0, b1.GROUND_Z))
                gk.render_png(cam, out / version / f"{view}_{k:02d}.png", (w, h))
            hook.restore()
            report["versions"][version]["screen"][view] = marks
        print(f"## view {view} {w}x{h} done", flush=True)

    for obj in (shield, *shield.children_recursive):
        obj.hide_render = False
    ctx.turntable.rotation_euler.z = 0.0
    if ctx.ground:
        ctx.ground.hide_render = False
    bpy.context.view_layer.update()
    (out / "metrics.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## done", out, flush=True)


if __name__ == "__main__":
    main()

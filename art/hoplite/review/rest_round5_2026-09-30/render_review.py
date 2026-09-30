"""Workbench frames for the round-5 Hoplite rest review: Sol's candidate C against candidate D2 (the shield on the
ground in front of the left leg, the open hand on the rim).

Renders every version on one fitted canvas per view so they compare frame for frame:
  g2, g5          the game camera (30 degree orthographic) at native facings 2 and 5, 2x the native scale,
                  all 32 phases (the ground hidden, as the sprite renders)
  3q, 3qr         a close three-quarter from his front-left (the shield side) and from his front-right (the
                  author's reference angle, b1.THREE_Q_DIR), all 32 phases
  arm_front/side/3q     the left arm chain, level cameras, phases 2-12 (the move) and 22
  armx_front/side/3q    the same with the shield hidden (the diagnostic view)
  hand_front/side/3q/top    the open hand on the rim, close, phase 22
  fig_front/side/3q/ref/back    the whole figure, phases 12 and 22; figx_*: the same with the shield hidden, 22
  n_g0..n_g7      the game camera at native scale (57.37 px/m), the strip phases, for the 1x/4x strips
D3's left fingers are posed per phase from its rest.json (left_digit_pose_wxyz_per_phase); C keeps the base's fist.
Writes <out>/<version>/<view>_<phase>.png and <out>/metrics.json (arm chain, wrist, palm, feet, shield, screen marks).
Read-only on every input.

  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/hoplite/review/rest_round5_2026-09-30/render_review.py -- --out <dir>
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

from mathutils.bvhtree import BVHTree  # noqa: E402

import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402
import b3_common  # noqa: F401,E402
import b4_rest_shield as b4  # noqa: E402
import gear_kit as gk  # noqa: E402

VERSIONS = {
    "C": (ACTIONS / "b5_rest_planted" / "lateral" / "rest.json", "Hoplite_B5_Rest_Lateral_Phases"),
    "D3": (ACTIONS / "b6_rest_relaxed" / "D3" / "rest.json", "Hoplite_B6_Rest_Relaxed_D3_Phases"),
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
ARM_PHASES = (2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 22)
MARGIN = 0.08
FRONT_LEFT = (-2.7, 5.0, -0.85)     # look direction (armature space, the unit faces -Y, +X is his left): from his front-left
FRONT_RIGHT = tuple(b1.THREE_Q_DIR)  # from his front-right: the author's reference photo's angle (the lead, 2026-09-29)
VIEWS = {
    "g2": dict(facing=2, ppm=2 * NATIVE_PPM, phases=ALL, ground=False, shield=True, fit="body"),
    "g5": dict(facing=5, ppm=2 * NATIVE_PPM, phases=ALL, ground=False, shield=True, fit="body"),
    "3q": dict(direction=FRONT_LEFT, ppm=200.0, phases=ALL, ground=True, shield=True, fit="body"),
    "3qr": dict(direction=FRONT_RIGHT, ppm=200.0, phases=ALL, ground=True, shield=True, fit="body"),
}
for name, direction in (("front", (0.0, 1.0, 0.0)), ("side", (-1.0, 0.0, 0.0)), ("3q", (-1.0, 1.0, -0.35))):
    VIEWS[f"arm_{name}"] = dict(direction=direction, ppm=320.0, phases=ARM_PHASES, ground=True, shield=True, fit="arm")
    VIEWS[f"armx_{name}"] = dict(direction=direction, ppm=320.0, phases=ARM_PHASES, ground=True, shield=False, fit="arm")
for f in range(8):
    VIEWS[f"n_g{f}"] = dict(facing=f, ppm=NATIVE_PPM, phases=STRIP_PHASES, ground=False, shield=True, fit="body")
# the open hand on the rim, close: the palm down, the fingers over the front edge, the thumb along the rim
for name, direction in (("front", (0.0, 1.0, 0.0)), ("side", (-1.0, 0.0, 0.0)), ("3q", (-1.0, 1.0, -0.35)), ("top", (0.0, 0.35, -1.0))):
    VIEWS[f"hand_{name}"] = dict(direction=direction, ppm=900.0, phases=(22,), ground=False, shield=True, fit="hand")
# the whole figure, level and three-quarter, for the pose as a whole; once with the shield, once without
for name, direction in (("front", (0.0, 1.0, 0.0)), ("side", (-1.0, 0.0, 0.0)), ("3q", FRONT_LEFT), ("ref", FRONT_RIGHT), ("back", (0.0, -1.0, 0.0))):
    VIEWS[f"fig_{name}"] = dict(direction=direction, ppm=220.0, phases=(12, 22), ground=True, shield=True, fit="body")
    VIEWS[f"figx_{name}"] = dict(direction=direction, ppm=220.0, phases=(22,), ground=True, shield=False, fit="body")
FINGERS_L = sorted(n for n in b1.FINGERS if n.endswith("_l"))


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
    digits = act["meta"].get("left_digit_pose_wxyz_per_phase")
    fingers = [{b: Quaternion(digits[b][i]) for b in digits} for i in range(n)] if digits else None
    return poses, mats, fingers, {"file": path.relative_to(REPO).as_posix(), "action": name,
                                  "sha256": hashlib.sha256(raw).hexdigest().upper(), "phases": n, "left_fingers_keyed": bool(digits)}


def phases_for(version, view, spec):
    """The phases a version renders in a view: a reference action only its own views and phases."""
    ref = REFERENCE.get(version)
    if ref is None:
        return list(spec["phases"])
    return list(ref["phases"]) if view in ref["views"] else []


class Hook:
    """Per-phase shield matrices (when the action carries them) and the left hand's finger pose (when keyed);
    restore() puts the shield back on its bone and the fingers back to the base's fist."""

    def __init__(self, ctx, mats, fingers):
        self.ctx = ctx
        self.objects = b2.PhaseObjects(ctx, {ctx.props[b2.SHIELD]: mats}) if mats else None
        self.fingers = fingers
        self.base = {n: ctx.finger_pose[n].copy() for n in FINGERS_L}

    def digits(self, i):
        """Set the fingers for phase index i BEFORE the pose is applied (apply_pose keys them from ctx.finger_pose)."""
        src = self.fingers[i] if self.fingers else self.base
        for n in FINGERS_L:
            self.ctx.finger_pose[n] = src[n].copy()

    def __call__(self, i):
        if self.objects:
            self.objects(i)

    def restore(self):
        if self.objects:
            self.objects.restore()
        for n in FINGERS_L:
            self.ctx.finger_pose[n] = self.base[n].copy()


def r3(v):
    return [round(float(x), 4) for x in v]


def measure(ctx):
    """Armature-space numbers of the current pose: the left arm chain, the wrist and palm, both feet, the shield."""
    pb = ctx.rig.pose.bones
    sh, el, wr, tail = pb["upperarm_l"].head, pb["lowerarm_l"].head, pb["hand_l"].head, pb["hand_l"].tail
    fore = (wr - el).normalized()
    knuckle = (pb["middle_01_l"].head - wr).normalized()
    out = {"shoulder": r3(sh), "elbow": r3(el), "wrist": r3(wr), "hand_tail": r3(tail),
           "elbow_below_shoulder_mm": round((sh.z - el.z) * 1000, 1), "elbow_outside_shoulder_mm": round((el.x - sh.x) * 1000, 1),
           "elbow_behind_shoulder_mm": round((el.y - sh.y) * 1000, 1),
           # the hand's line (wrist to middle knuckle) against the forearm's: 0 is straight. This rig's left hand
           # rests 118 deg off in its own skeleton, so the rotation from the rest relation is also given, apart
           "wrist_anatomical_deg": round(math.degrees(fore.angle(knuckle)), 1),
           "wrist_from_rest_relation_deg": round(b2.wrist_bend(ctx, "l"), 2),
           "elbow_bend_l_deg": round(b1.ac.joint_angle(ctx.rig, "upperarm_l", "lowerarm_l", "hand_l"), 1)}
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
    middle_tip = pb["middle_03_l"].tail
    # the palm's normal: the back-of-hand plane (pinky knuckle, index knuckle, wrist), signed toward the way the
    # fingers curl (into the palm for the fist, down over the rim for the open hand)
    n = ((index - pinky).cross(pb["middle_01_l"].head - wr)).normalized()
    if n.dot(middle_tip - pb["middle_01_l"].head) < 0:
        n = -n
    to_body = pb["spine_03"].head - pb["middle_01_l"].head
    to_body.z = 0.0
    out["thumb"], out["thumb_tip"], out["index"], out["pinky"], out["middle_tip"] = r3(thumb), r3(thumb_tip), r3(index), r3(pinky), r3(middle_tip)
    out["thumb_base_above_pinky_mm"] = round((thumb.z - pinky.z) * 1000, 1)
    out["index_above_pinky_mm"] = round((index.z - pinky.z) * 1000, 1)
    out["palm_normal"] = r3(n)
    out["palm_down"] = round(float(-n.z), 3)                       # 1 = the palm faces straight down
    out["palm_toward_body"] = round(float(n.dot(to_body.normalized())), 3)
    out["palm_faces"] = ("down" if out["palm_down"] > 0.7 else "the body" if out["palm_toward_body"] > 0.3
                         else "away from the body" if out["palm_toward_body"] < -0.3 else "forward/back")
    out["middle_tip_below_wrist_mm"] = round((wr.z - middle_tip.z) * 1000, 1)
    co, _ = b1.ac.world_mesh(ctx.props[b2.SHIELD])
    inv = np.array(ctx.rig.matrix_world.inverted(), dtype=float)
    arm = (np.c_[co, np.ones(len(co))] @ inv.T)[:, :3]
    top = arm[int(arm[:, 2].argmax())]
    out["shield_top"], out["shield_low"] = r3(top), r3(arm[int(arm[:, 2].argmin())])
    out["wrist_above_shield_top_mm"] = round((wr.z - top[2]) * 1000, 1)
    out["wrist_behind_shield_top_mm"] = round((wr.y - top[1]) * 1000, 1)                   # + = behind the top point (toward him)
    out["middle_tip_ahead_of_shield_top_mm"] = round((top[1] - middle_tip.y) * 1000, 1)     # + = over the front (the unit faces -Y)
    low = arm[int(arm[:, 2].argmin())]
    out["shield_lean_back_deg"] = round(math.degrees(math.atan2(top[1] - low[1], top[2] - low[2])), 1)   # top behind its foot = leaning back
    # the hand against the board: its nearest distance and how much of it touches (within 3 mm)
    arms = next(o for o in ctx.skinned if o.name == b2.ARMS_MESH)
    mask = MASKS.setdefault("hand", b4.left_hand_mask(arms))
    names = {g.index: g.name for g in arms.vertex_groups}
    palm = MASKS.setdefault("palm", np.array([mask[v.index] and bool(v.groups) and names[max(v.groups, key=lambda e: e.weight).group] == "hand_l"
                                              for v in arms.data.vertices]))
    co_s, tri_s = b1.ac.world_mesh(ctx.props[b2.SHIELD])
    tree = BVHTree.FromPolygons(co_s.tolist(), tri_s.tolist(), all_triangles=True)
    co_h, _ = b1.ac.world_mesh(arms)
    dist = np.full(len(co_h), np.inf)
    for j in np.where(mask)[0]:
        hit = tree.find_nearest(Vector(co_h[j]))
        if hit[3] is not None:
            dist[j] = hit[3]
    out["hand_board_nearest_mm"] = round(float(dist[mask].min()) * 1000, 1)
    out["palm_board_nearest_mm"] = round(float(dist[palm].min()) * 1000, 1)
    out["fingers_board_nearest_mm"] = round(float(dist[mask & ~palm].min()) * 1000, 1)
    out["hand_vertices_touching"] = int((dist[mask] < 0.003).sum())
    return out


MASKS = {}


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
    report = {"blend": bpy.data.filepath, "blend_sha256": hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest().upper(),
              "rig": ctx.rig.name, "blender": bpy.app.version_string, "native_ppm": NATIVE_PPM,
              "sources": {v: loaded[v][3] for v in loaded}, "views": {}, "versions": {}}

    # the armature-space numbers, once per version and phase (turntable at 0)
    ctx.turntable.rotation_euler.z = 0.0

    def hook_for(version):
        _poses, mats, fingers, _src = loaded[version]
        return Hook(ctx, mats, fingers)

    for version, (poses, _mats, _fingers, _src) in loaded.items():
        hook = hook_for(version)
        rows = []
        for i, pose in enumerate(poses):
            hook.digits(i)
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
        for version, (poses, _mats, _fingers, _src) in loaded.items():
            hook = hook_for(version)
            for k in phases_for(version, view, spec):
                hook.digits(k - 1)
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

        for version, (poses, _mats, _fingers, _src) in loaded.items():
            (out / version).mkdir(exist_ok=True)
            hook = hook_for(version)
            marks = {}
            for k in phases_for(version, view, spec):
                hook.digits(k - 1)
                b1.apply_pose(ctx, poses[k - 1])
                hook(k - 1)
                m = report["versions"][version]["phases"][k - 1]
                marks[str(k)] = {key: px(m[key]) for key in ("shoulder", "elbow", "wrist", "ankle_l", "ankle_r", "heel_l", "heel_r", "ball_l", "ball_r",
                                                             "knee_l", "knee_r", "shield_top", "shield_low", "thumb", "thumb_tip", "index", "pinky",
                                                             "middle_tip", "hand_tail")}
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

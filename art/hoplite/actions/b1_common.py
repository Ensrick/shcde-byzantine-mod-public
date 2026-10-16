"""Shared helpers for the Stage B1 Hoplite body-motion builders (headless Blender 4.4).

Every builder (build_<state>.py) opens a base body .blend, retargets its UAL donors onto the base's
rig with anim_cookbook.retarget_action, and then applies the playbook method:
  - an upright posture layer with layered_rotation and per-region keep values (playbook 5.3);
  - one pelvis-height calibration for all states, so the soles meet the ground;
  - foot locking with a two-bone solve (playbook 5.5 step 4), and the canonical staggered stance
    pinned at the start of idle, melee, death and sit;
  - phase frames chosen by motion, not time (playbook 5.9), except the walk, whose phases advance
    once per movement step and so must be evenly spaced in time.
It saves the result as JSON under b1/ (per-frame local transforms of the 25 non-finger bones), which
assemble_b1.py turns into named actions, and renders the review frames that b1_sheet.py lays out.

Finger bones are never keyed (anatomy_map.json protection_policy): they hold the base's source pose.
"""

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Quaternion, Vector

ACTIONS = Path(__file__).resolve().parent
ART = ACTIONS.parents[1]
sys.path.insert(0, str(ART / "tools"))
import anim_cookbook as ac  # noqa: E402
import gear_kit as gk  # noqa: E402
from review_storage_guard import check_review_frames  # noqa: E402

ASSETS = ART / "shared_humanoid" / "assets"
ANATOMY = ART / "hoplite" / "shared_spearman" / "anatomy_map.json"
SPEARMAN = ART / "hoplite" / "shared_spearman" / "shared_spearman.blend"
DATA = ACTIONS / "b1"
REVIEW = ACTIONS / "review"
WORK = ACTIONS / "_work" / "b1"
RIG = "Shared_Humanoid_CC0_Rig"
TURNTABLE = "Shared_Humanoid_Height"
FEET = "Male_Peasant_Feet"
SKIRT_MESH = "Male_Peasant_Body"   # torso and tunic; its vertices below the belt (rest, armature m) are the skirt
BELT_Z = 1.0                       # plain base; the uniform base uses its buckle's rest height
BUCKLE_MESH = "Shared_Humanoid_Rectangular_Buckle"
HELMET = "Byzantine_Fitted_Helmet"
GUARD_IDLE = "Byzantine_Spear_Guard_Idle"
FPS = 30
GROUND_Z = -0.004
CONTACT_Z = GROUND_Z + 0.001      # a planted sole rests 1 mm above the review ground
LAT = Vector((1.0, 0.0, 0.0))     # the unit's side-to-side axis in armature space (it faces -Y)
UP = Vector((0.0, 0.0, 1.0))
MOVE = ("root", "pelvis")
LEGS = {"l": ("thigh_l", "calf_l", "foot_l"), "r": ("thigh_r", "calf_r", "foot_r")}
PPM = {"3q": 180.0, "mp4": 300.0, **{f"g{n}": 60.0 for n in range(8)}}   # g<n>: game camera, native facing n
GAME_DIR = (0.0, math.cos(math.radians(30)), -math.sin(math.radians(30)))
THREE_Q_DIR = (2.7, 5.0, -0.85)


def facing_turn(native):
    """Turntable angle that shows native facing `native` (0 right-back ... 3 front ... 7 back)."""
    return math.radians((3 - native) * 45)


# --------------------------------------------------------------------------- rig regions

def _regions():
    roles = json.loads(ANATOMY.read_text(encoding="utf-8"))["roles"]
    region = {}
    for spec in roles.values():
        bone, group = spec["bone"], spec["group"]
        if group == "Core/Pelvis":
            region[bone] = "core"
        elif group == "Spine/Head":
            region[bone] = "neck" if bone in ("neck_01", "Head") else "spine"
        elif group == "Right Weapon Arm":
            region[bone] = "arm_r"
        elif group == "Left Shield Arm":
            region[bone] = "arm_l"
        elif group == "Legs/Feet":
            region[bone] = "legs"
        else:
            region[bone] = "fingers"
    return region


REGION = _regions()
FINGERS = {b for b, r in REGION.items() if r == "fingers"}
BODY = sorted(b for b, r in REGION.items() if r != "fingers")


# --------------------------------------------------------------------------- scene and donors

def _under(obj, root):
    while obj.parent is not None:
        if obj.parent == root:
            return True
        obj = obj.parent
    return False


class Ctx:
    """Everything a builder needs from the open base file."""

    def __init__(self):
        scene = bpy.context.scene
        scene.render.fps, scene.render.fps_base = FPS, 1.0
        self.scene = scene
        self.base_path = bpy.data.filepath
        height = bpy.data.objects.get(TURNTABLE)
        self.uniform = bool(height and "baked_height_scale" in height)   # the uniform-scale base
        self.rig = bpy.data.objects[RIG]
        self.turntable = bpy.data.objects[TURNTABLE]
        self.feet = bpy.data.objects[FEET]
        # everything under the rig renders and frames the camera: skinned body and garments, plus rigid
        # props bone-parented to it (spear, shield and its band, helmet) on the equipped base
        self.meshes = [o for o in bpy.data.objects if o.type == "MESH" and _under(o, self.rig)]
        self.skinned = [o for o in self.meshes if any(m.type == "ARMATURE" for m in o.modifiers)]
        self.props = {o.name: o for o in self.meshes if o.parent == self.rig and o.parent_type == "BONE"}
        self.ground = bpy.data.objects.get("Ground")
        # The base opens on its saved source pose; its finger rotations are the protected hand pose.
        scene.frame_set(scene.frame_current)
        self.finger_pose = {n: self.rig.pose.bones[n].rotation_quaternion.copy() for n in FINGERS}
        for pb in self.rig.pose.bones:
            if pb.rotation_mode != "QUATERNION":
                q = pb.matrix_basis.to_quaternion()
                pb.rotation_mode = "QUATERNION"
                pb.rotation_quaternion = q
        rest = [v.co.copy() for v in self.feet.data.vertices]
        self.sole_side = {"l": np.array([c.x > 0.015 for c in rest]), "r": np.array([c.x < -0.015 for c in rest])}
        # Solid body for ground checks: skinned meshes and the helmet. The tunic skirt (body-mesh vertices
        # below the belt) is cloth skinned to the pelvis and thighs; it cannot fold on the ground, so it
        # is checked separately. The belt height is the buckle's rest height where the base has one.
        buckle = bpy.data.objects.get(BUCKLE_MESH)
        self.belt_z = (sum(v.co.z for v in buckle.data.vertices) / len(buckle.data.vertices)
                       if buckle and self.uniform else BELT_Z)
        self.solid_objects = self.skinned + [o for n, o in self.props.items() if n == HELMET]
        self.solid = {}
        for obj in self.skinned:
            if obj.name == SKIRT_MESH:
                self.solid[obj.name] = np.array([v.co.z > self.belt_z for v in obj.data.vertices])
        self.donors = {}

    def donor(self, lib):
        if lib not in self.donors:
            glb = {"UAL1": "UAL1_Standard.glb", "UAL2": "UAL2_Standard.glb"}[lib]
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=str(ASSETS / glb))
            new = [o for o in bpy.data.objects if o not in before]
            for obj in new:
                obj.hide_render = True
            rig = next(o for o in new if o.type == "ARMATURE")
            rig.name = f"B1_{lib}_Donor"
            self.donors[lib] = rig
        return self.donors[lib]

    def retarget(self, lib, clip):
        """Retarget a whole UAL clip onto the base rig; returns (action, first, last)."""
        src = self.donor(lib)
        action = bpy.data.actions[clip]
        ac.play(src, action)
        first, last = (int(round(v)) for v in action.frame_range)
        out = ac.retarget_action(src, self.rig, range(first, last + 1), f"B1_RAW_{lib}_{clip}")
        return out, first, last

    def detach(self):
        ad = self.rig.animation_data_create()
        ad.action = None
        for track in ad.nla_tracks:
            track.mute = True


# --------------------------------------------------------------------------- poses

def capture(rig):
    return {n: (rig.pose.bones[n].rotation_quaternion.copy(), rig.pose.bones[n].location.copy()) for n in BODY}


def apply_pose(ctx, pose):
    """Pose the base rig by hand (no action), fingers held at the source pose."""
    rig = ctx.rig
    if rig.animation_data and rig.animation_data.action:
        rig.animation_data.action = None
    for n, (q, loc) in pose.items():
        pb = rig.pose.bones[n]
        pb.rotation_quaternion = q
        pb.location = loc
    for n, q in ctx.finger_pose.items():
        rig.pose.bones[n].rotation_quaternion = q
    bpy.context.view_layer.update()


def sample(ctx, action, times):
    """Local transforms of the body bones at (possibly fractional) frames of `action`."""
    ac.play(ctx.rig, action)
    out = []
    for t in times:
        f = math.floor(t)
        ctx.scene.frame_set(f, subframe=t - f)
        out.append(capture(ctx.rig))
    return out


def interp(poses, t):
    """Pose at fractional index t of a list of poses (slerp rotations, lerp locations)."""
    i = min(max(int(math.floor(t)), 0), len(poses) - 1)
    j = min(i + 1, len(poses) - 1)
    a = t - i
    if a <= 1e-9 or i == j:
        return {n: (q.copy(), l.copy()) for n, (q, l) in poses[i].items()}
    out = {}
    for n, (qa, la) in poses[i].items():
        qb, lb = poses[j][n]
        out[n] = (qa.slerp(qb, a), la.lerp(lb, a))
    return out


def pose_angle(p, q, bones=None):
    """Largest local-rotation difference between two poses (degrees)."""
    worst = 0.0
    for n in bones or p:
        d = math.degrees(p[n][0].rotation_difference(q[n][0]).angle)
        worst = max(worst, min(d, 360.0 - d))
    return worst


def closest_to_mean(poses):
    """Index of the pose nearest the per-bone mean rotation (the loop reference in playbook 5.3)."""
    mean = {}
    for n in BODY:
        qs = np.array([list(p[n][0]) for p in poses])
        qs *= np.sign(qs @ qs[0])[:, None]
        m = Quaternion(qs.mean(axis=0))
        m.normalize()
        mean[n] = m
    scores = [sum(p[n][0].rotation_difference(mean[n]).angle for n in BODY) for p in poses]
    return int(np.argmin(scores))


def layer(donor, ref, posture, keep, posture_loc=None):
    """playbook 5.3: our posture plus `keep` of the donor's motion around its reference pose.
    posture_loc (optional, root/pelvis) layers the location the same way; otherwise it is the donor's."""
    out = {}
    for n, (q, loc) in donor.items():
        k = keep.get(n, keep.get(REGION[n], 1.0))
        q_post = posture.get(n, ref[n][0])
        if posture_loc and n in posture_loc:
            loc = ac.layered_location(posture_loc[n], ref[n][1], loc, k)
        out[n] = (ac.layered_rotation(q_post, ref[n][0], q, k), Vector(loc))
    return out


# --------------------------------------------------------------------------- measures

def rest_rel(rig, name):
    b = rig.data.bones[name]
    return b.parent.matrix_local.inverted() @ b.matrix_local if b.parent else b.matrix_local.copy()


def parent_frame(rig, name):
    pb = rig.pose.bones[name]
    return (pb.parent.matrix @ rest_rel(rig, name)) if pb.parent else rest_rel(rig, name)


def lean_deg(rig):
    """Neck against pelvis, from vertical, in armature space; + leans forward (the unit faces -Y)."""
    v = rig.pose.bones["neck_01"].head - rig.pose.bones["pelvis"].head
    return math.degrees(math.atan2(-v.y, v.z))


def gaze(rig):
    return rig.pose.bones["Head"].matrix.col[2].xyz.normalized()   # the Head bone's +Z faces forward


def gaze_pitch_deg(rig):
    g = gaze(rig)
    return math.degrees(math.atan2(g.z, math.hypot(g.x, g.y)))


def secant(fn, x0, x1, tol=0.01, steps=12):
    f0, f1 = fn(x0), fn(x1)
    for _ in range(steps):
        if abs(f1) < tol or abs(f1 - f0) < 1e-12:
            break
        x0, x1, f0 = x1, x1 - f1 * (x1 - x0) / (f1 - f0), f1
        f1 = fn(x1)
    return x1, f1


def rotate_local(rig, name, axis, angle):
    """Rotate a pose bone about an armature-space axis through its head; returns the local pre-rotation."""
    pb = rig.pose.bones[name]
    frame = parent_frame(rig, name).to_quaternion()
    pre = frame.inverted() @ Quaternion(axis, angle) @ frame
    pb.rotation_quaternion = pre @ pb.rotation_quaternion
    bpy.context.view_layer.update()
    return pre


UPRIGHT_CHAIN = ("spine_01", "spine_02", "spine_03", "neck_01", "Head")


def sagittal_deg(rig, name):
    """Forward tilt of a bone's axis (head to tail) in the side view, armature space; + leans forward."""
    y = rig.pose.bones[name].matrix.col[1].xyz
    return math.degrees(math.atan2(-y.y, y.z))


def upright(ctx, ref, targets):
    """Pre-rotations that give each spine, neck and head bone of `ref` the approved guard idle's forward
    tilt (`targets`, degrees), bone by bone from the pelvis up. Rotating about the side-to-side axis
    changes only that tilt, so the donor's twist and side bend survive. Returns ({bone: pre}, report)."""
    rig = ctx.rig
    apply_pose(ctx, ref)
    before = {"lean": round(lean_deg(rig), 2), "gaze": round(gaze_pitch_deg(rig), 2)}
    pres, turns = {}, {}
    for b in UPRIGHT_CHAIN:
        delta = targets[b] - sagittal_deg(rig, b)
        pres[b] = rotate_local(rig, b, LAT, math.radians(delta))
        turns[b] = round(delta, 2)
    report = {"turn_deg": turns, "lean_before": before["lean"], "gaze_before": before["gaze"],
              "lean_after": round(lean_deg(rig), 2), "gaze_after": round(gaze_pitch_deg(rig), 2)}
    return pres, report


def upright_full(ctx, ref, chain_rot):
    """Pre-rotations that give each spine, neck and head bone of `ref` the approved guard idle's full
    armature-space orientation (forward tilt, side tilt and turn), from the pelvis up. The donor then
    adds only its motion around `ref` on top (playbook 5.3). B2 uses this: matching the forward tilt
    alone left Idle_Shield_Loop's shield-guard chest turn (29 deg) and side tilt (11 deg), which read as
    a bowed back from the side and tilted the spear. Returns ({bone: pre}, report)."""
    rig = ctx.rig
    apply_pose(ctx, ref)
    before = {"lean": round(lean_deg(rig), 2), "gaze": round(gaze_pitch_deg(rig), 2)}
    pres, turns = {}, {}
    for b in UPRIGHT_CHAIN:
        pb = rig.pose.bones[b]
        turn = chain_rot[b] @ pb.matrix.to_quaternion().inverted()
        frame = parent_frame(rig, b).to_quaternion()
        pre = frame.inverted() @ turn @ frame
        pb.rotation_quaternion = pre @ pb.rotation_quaternion
        bpy.context.view_layer.update()
        pres[b] = pre
        turns[b] = round(math.degrees(turn.angle), 2)
    report = {"turn_deg": turns, "lean_before": before["lean"], "gaze_before": before["gaze"],
              "lean_after": round(lean_deg(rig), 2), "gaze_after": round(gaze_pitch_deg(rig), 2)}
    return pres, report


def set_lean(ctx, pose, target, gaze_target=None, split=(0.30, 0.35, 0.35)):
    """The playbook's "lean forward / back" edit: bend spine_01-03 (30/35/35 %) about the side-to-side
    axis until the lean is `target` degrees, then turn the head back to `gaze_target` pitch."""
    rig = ctx.rig
    spine = ("spine_01", "spine_02", "spine_03")

    def bend(theta):
        apply_pose(ctx, pose)
        for b, w in zip(spine, split):
            rotate_local(rig, b, LAT, theta * w)
        return lean_deg(rig) - target

    theta, _err = secant(bend, 0.0, math.radians(3.0))
    bend(theta)
    if gaze_target is not None:
        head = rig.pose.bones["Head"].rotation_quaternion.copy()
        g = gaze(rig)
        axis = Vector((g.x, g.y, 0.0)).normalized().cross(UP).normalized()

        def nod(phi):
            rig.pose.bones["Head"].rotation_quaternion = head
            bpy.context.view_layer.update()
            rotate_local(rig, "Head", axis, phi)
            return gaze_pitch_deg(rig) - gaze_target

        phi, _err = secant(nod, 0.0, math.radians(3.0))
        nod(phi)
    return capture(rig)


def set_gaze(ctx, pose, gaze_target):
    """Tip the head (Head bone only) until the gaze pitch is `gaze_target` degrees (+ looks up)."""
    rig = ctx.rig
    apply_pose(ctx, pose)
    head = rig.pose.bones["Head"].rotation_quaternion.copy()
    g = gaze(rig)
    axis = Vector((g.x, g.y, 0.0)).normalized().cross(UP).normalized()

    def nod(phi):
        rig.pose.bones["Head"].rotation_quaternion = head
        bpy.context.view_layer.update()
        rotate_local(rig, "Head", axis, phi)
        return gaze_pitch_deg(rig) - gaze_target

    phi, _err = secant(nod, 0.0, math.radians(3.0))
    nod(phi)
    return capture(rig)


def posture_from(ref, pres, arms=None):
    """q_posture per bone: the upright pre-rotations on the reference pose, plus fixed arm poses."""
    posture = {n: pres[n] @ ref[n][0] for n in pres}
    for n, q in (arms or {}).items():
        posture[n] = q.copy()
    return posture


def sole_min(ctx, side=None):
    co, _ = ac.world_mesh(ctx.feet)
    if side:
        co = co[ctx.sole_side[side]]
    return float(co[:, 2].min())


def pelvis_shift(ctx, pose, dz_world):
    """Pelvis local location change that moves it `dz_world` metres in world Z (0.9 height parent aware)."""
    apply_pose(ctx, pose)
    arm = ctx.rig.matrix_world.inverted().to_3x3() @ Vector((0.0, 0.0, dz_world))
    return parent_frame(ctx.rig, "pelvis").to_3x3().inverted() @ arm


# --------------------------------------------------------------------------- shared references

def references(ctx):
    """Upright targets from the approved guard idle, arm carry pose, and the ground calibration.

    - lean and gaze: Byzantine_Spear_Guard_Idle at its standing frame 16, which the author approved;
    - arms: that frame's arm rotations, the approved spear-and-shield carry pose (B2 replaces them);
    - calibration: the world Z shift that puts the canonical staggered stance's soles on the ground.
    The canonical stance is UAL2 Idle_Shield_Loop's reference frame; UAL1 Punch_Cross, Hit_Chest and
    Death01 stand on the same feet (Stage A: within 7 mm)."""
    guard = bpy.data.actions.get(GUARD_IDLE)       # the equipped base carries its own migrated copy
    if guard is None:
        with bpy.data.libraries.load(str(SPEARMAN), link=False) as (_src, dst):
            dst.actions = [GUARD_IDLE]
        guard = dst.actions[0]
        guard.name = "B1_REF_Guard_Idle"
    pose = sample(ctx, guard, [16])[0]
    apply_pose(ctx, pose)
    lean_target, gaze_target = lean_deg(ctx.rig), gaze_pitch_deg(ctx.rig)
    tilt = {b: sagittal_deg(ctx.rig, b) for b in UPRIGHT_CHAIN}
    chain_rot = {b: ctx.rig.pose.bones[b].matrix.to_quaternion() for b in UPRIGHT_CHAIN}
    arms = {n: pose[n][0].copy() for n in BODY if REGION[n] in ("arm_r", "arm_l")}
    action, first, last = ctx.retarget("UAL2", "Idle_Shield_Loop")
    poses = sample(ctx, action, range(first, last + 1))
    ref_i = closest_to_mean(poses)
    apply_pose(ctx, poses[ref_i])
    dz = CONTACT_Z - min(sole_min(ctx, "l"), sole_min(ctx, "r"))
    shift = pelvis_shift(ctx, poses[ref_i], dz)
    stance = dict(poses[ref_i])
    stance["pelvis"] = (stance["pelvis"][0], stance["pelvis"][1] + shift)
    apply_pose(ctx, stance)
    mw = ctx.rig.matrix_world
    ankles = {s: list(mw @ ctx.rig.pose.bones[f"foot_{s}"].head) for s in "lr"}
    return {"lean_target": lean_target, "gaze_target": gaze_target, "tilt_targets": tilt, "chain_rot": chain_rot,
            "arms": arms, "guard_pose": pose, "calibration_dz": dz, "canonical_ref_frame": ref_i,
            "canonical_ankles": ankles, "stance_pose": stance}


def calibrate(ctx, poses, dz):
    """Apply the one ground calibration (world Z) to every pose's pelvis."""
    out = []
    for pose in poses:
        shift = pelvis_shift(ctx, pose, dz)
        p = dict(pose)
        p["pelvis"] = (pose["pelvis"][0], pose["pelvis"][1] + shift)
        out.append(p)
    return out


# --------------------------------------------------------------------------- foot locking

def aim(rig, name, old_point, new_point):
    pb = rig.pose.bones[name]
    head = pb.head.copy()
    turn = (old_point - head).rotation_difference(new_point - head)
    pb.matrix = Matrix.Translation(head) @ turn.to_matrix().to_4x4() @ Matrix.Translation(-head) @ pb.matrix
    bpy.context.view_layer.update()


def solve_limb(ctx, bones, target_world, end_rot=None, bend_hint=None):
    """Two-bone solve for (upper, lower, end): the end bone's head goes to `target_world`, the middle
    joint stays in its current bend plane, and the end bone keeps the armature rotation `end_rot` when
    given (else it follows the lower bone). Returns how far the target was out of reach (m)."""
    rig = ctx.rig
    up_b, lo_b, end_b = (rig.pose.bones[n] for n in bones)
    target = rig.matrix_world.inverted() @ Vector(target_world)
    root, mid, end = up_b.head.copy(), lo_b.head.copy(), end_b.head.copy()
    upper, lower = (mid - root).length, (end - mid).length
    reach = target - root
    dist = reach.length
    short = max(0.0, dist - (upper + lower - 0.002))
    dist = min(max(dist, abs(upper - lower) + 1e-4), upper + lower - 0.002)
    u = reach.normalized()
    bend = (mid - root) - u * (mid - root).dot(u)
    if bend.length < 1e-5:
        bend = Vector(bend_hint or (0.0, -1.0, 0.0))
    bend.normalize()
    along = (upper * upper + dist * dist - lower * lower) / (2.0 * dist)
    out = math.sqrt(max(0.0, upper * upper - along * along))
    aim(rig, up_b.name, mid, root + u * along + bend * out)
    aim(rig, lo_b.name, end_b.head.copy(), root + u * dist)
    if end_rot is not None:
        end_b.matrix = Matrix.Translation(end_b.head.copy()) @ end_rot.to_matrix().to_4x4()
        bpy.context.view_layer.update()
    return short


def solve_leg(ctx, side, target_world, foot_rot, bend_hint=None):
    """Two-bone leg solve: the ankle (foot head) to `target_world`, the foot keeping `foot_rot`."""
    return solve_limb(ctx, LEGS[side], target_world, foot_rot, bend_hint)


ARMS = {"l": ("upperarm_l", "lowerarm_l", "hand_l"), "r": ("upperarm_r", "lowerarm_r", "hand_r")}


def set_twist(ctx, pose, degrees, split=(0.30, 0.35, 0.35)):
    """Turn the chest about the vertical, spread over spine_01-03; + brings the right shoulder forward."""
    apply_pose(ctx, pose)
    for b, w in zip(("spine_01", "spine_02", "spine_03"), split):
        rotate_local(ctx.rig, b, UP, math.radians(degrees) * w)
    return capture(ctx.rig)


def unit_point(ctx, pose, fwd=0.0, right=0.0, up=0.0, origin="pelvis"):
    """World point offset from a bone head along the unit's forward (-Y), right (-X) and up axes."""
    apply_pose(ctx, pose)
    base = ctx.rig.matrix_world @ ctx.rig.pose.bones[origin].head
    return base + Vector((-right, -fwd, up))


def _runs(labels, cyclic):
    n = len(labels)
    lab = list(labels)
    for i in range(n):                      # fill single-sample gaps
        a, b = (i - 1) % n if cyclic else i - 1, (i + 1) % n if cyclic else i + 1
        if not lab[i] and 0 <= a < n and 0 <= b < n and labels[a] and labels[b]:
            lab[i] = True
    runs, i = [], 0
    while i < n:
        if lab[i]:
            j = i
            while j + 1 < n and lab[j + 1]:
                j += 1
            runs.append([i, j])
            i = j + 1
        else:
            i += 1
    if cyclic and len(runs) > 1 and runs[0][0] == 0 and runs[-1][1] == n - 1:
        last = runs.pop()
        runs[0] = [last[0] - n, runs[0][1]]   # a run through the seam, as negative start index
    return [r for r in runs if r[1] - r[0] >= 1]


def lock_feet(ctx, poses, step_world=None, cyclic=False, pins=None, plant_height=0.02, plant_speed=0.015,
              ease=2, pelvis_margin=0.004):
    """playbook 5.5 step 4: detect plants (sole within 2 cm of the ground, moving < 1.5 cm per sample in
    the ground's frame), pin each plant to its mean position (or to pins[side] for the first plant),
    ease the pin in and out over `ease` samples, keep every sole on or above the ground, and lower the
    pelvis where a leg cannot reach. `step_world` is the ground's motion per sample (a treadmill walk).
    Returns (new poses, report)."""
    n = len(poses)
    step = Vector(step_world or (0.0, 0.0, 0.0))
    mw = ctx.rig.matrix_world
    ankle, sole, rot = {s: [] for s in "lr"}, {s: [] for s in "lr"}, {s: [] for s in "lr"}
    for pose in poses:
        apply_pose(ctx, pose)
        for s in "lr":
            fo = ctx.rig.pose.bones[f"foot_{s}"]
            ankle[s].append(mw @ fo.head)
            rot[s].append(fo.matrix.to_quaternion())
            sole[s].append(sole_min(ctx, s))
    targets = {s: [None] * n for s in "lr"}
    report = {"plants": {}}
    for s in "lr":
        def ground(k):
            return ankle[s][k % n] - step * k      # the ankle in the ground's frame; k may cross the seam
        speeds = []
        for i in range(n):
            ks = [i + d for d in (-1, 1) if cyclic or 0 <= i + d < n]
            speeds.append(max((ground(k).xy - ground(i).xy).length for k in ks))
        labels = [sole[s][i] - GROUND_Z <= plant_height and speeds[i] < plant_speed for i in range(n)]
        runs = _runs(labels, cyclic)
        weight = [0.0] * n
        pin_xy = [None] * n
        for r_index, (a, b) in enumerate(runs):
            idx = [(k % n, k) for k in range(a, b + 1)]
            unwrapped = [ankle[s][i] - step * k for i, k in idx]
            mean = sum((p.xy for p in unwrapped), Vector((0.0, 0.0))) / len(unwrapped)
            if pins and s in pins and r_index == 0:
                mean = Vector(pins[s][:2]) - (step * a).xy
            for i, k in idx:
                weight[i] = 1.0
                pin_xy[i] = mean + (step * k).xy
            for e in range(1, ease + 1):
                w = 1.0 - e / (ease + 1.0)
                for k in (a - e, b + e):
                    i = k % n if cyclic else k
                    if 0 <= i < n and weight[i] < w:
                        weight[i] = w
                        pin_xy[i] = mean + (step * k).xy
        for i in range(n):
            p = ankle[s][i].copy()
            if weight[i] > 0.0:
                p.xy = p.xy.lerp(pin_xy[i], weight[i])
                p.z += (CONTACT_Z - sole[s][i]) * weight[i]
            lift = CONTACT_Z - (sole[s][i] + (p.z - ankle[s][i].z))
            if lift > 0.0:
                p.z += lift
            targets[s][i] = p
        report["plants"][s] = [[a, b] for a, b in runs]
    # pelvis drop (world Z) where a leg cannot reach its target, estimated in armature space
    drops = []
    inv = mw.inverted()
    z_scale = (mw.to_3x3() @ UP).length
    for i, pose in enumerate(poses):
        apply_pose(ctx, pose)
        worst = 0.0
        for s in "lr":
            th, ca, fo = (ctx.rig.pose.bones[x] for x in LEGS[s])
            reach = (ca.head - th.head).length + (fo.head - ca.head).length - pelvis_margin
            to_target = inv @ targets[s][i] - th.head
            short = to_target.length - reach
            if short > 0.0:
                worst = max(worst, short / max(abs(to_target.normalized().z), 0.5) * z_scale)
        drops.append(worst)
    held = [max(drops[k % n] for k in range(i - 2, i + 3) if cyclic or 0 <= k < n) for i in range(n)]
    smooth = []                          # hold the peak, then ease its edges so the pelvis does not jolt
    for i in range(n):
        window = [(held[k % n], w) for k, w in zip(range(i - 2, i + 3), (1, 2, 3, 2, 1)) if cyclic or 0 <= k < n]
        smooth.append(max(drops[i], sum(v * w for v, w in window) / sum(w for _v, w in window)))
    out = []
    for i, pose in enumerate(poses):
        p = dict(pose)
        if smooth[i] > 0.0:
            p["pelvis"] = (pose["pelvis"][0], pose["pelvis"][1] + pelvis_shift(ctx, pose, -smooth[i]))
        apply_pose(ctx, p)
        for s in "lr":
            solve_leg(ctx, s, targets[s][i], rot[s][i])
        out.append(capture(ctx.rig))
    report["pelvis_drop_max_mm"] = round(max(smooth) * 1000, 1) if smooth else 0.0
    before = check_feet(ctx, poses, step, cyclic, report["plants"])
    report["planted_drift_before_mm"] = before["planted_drift_mm"]
    report.update(check_feet(ctx, out, step, cyclic, report["plants"]))
    return out, report


def mix(sources):
    """Assemble a pose region by region: sources = {region or bone: pose}, with key "rest" for the rest."""
    out = {}
    for n in BODY:
        src = sources.get(n, sources.get(REGION[n], sources["rest"]))
        out[n] = (src[n][0].copy(), src[n][1].copy())
    return out


def place_feet(ctx, pose, targets, planted=("l", "r")):
    """Single-pose foot placement: ankles (foot heads) to `targets` {side: world point or None}; a planted
    side also rests its sole on the ground; every sole ends on or above it. Returns the new pose."""
    apply_pose(ctx, pose)
    mw = ctx.rig.matrix_world
    for s in "lr":
        fo = ctx.rig.pose.bones[f"foot_{s}"]
        rot = fo.matrix.to_quaternion()
        ankle = mw @ fo.head
        goal = Vector(targets[s]) if targets.get(s) is not None else ankle.copy()
        solve_leg(ctx, s, goal, rot)
        drop = CONTACT_Z - sole_min(ctx, s)
        if drop > 0.0 or s in planted:
            solve_leg(ctx, s, goal + Vector((0.0, 0.0, drop)), rot)
    return capture(ctx.rig)


def check_feet(ctx, poses, step=Vector((0.0, 0.0, 0.0)), cyclic=False, plants=None):
    """Sole clearance and planted-marker drift (playbook 5.7)."""
    mw = ctx.rig.matrix_world
    soles, ankles = {s: [] for s in "lr"}, {s: [] for s in "lr"}
    for pose in poses:
        apply_pose(ctx, pose)
        for s in "lr":
            soles[s].append(sole_min(ctx, s))
            ankles[s].append(mw @ ctx.rig.pose.bones[f"foot_{s}"].head)
    n = len(poses)
    drift = 0.0
    for s in "lr":
        for a, b in (plants or {}).get(s, []):
            pts = [(ankles[s][k % n] - Vector(step) * k).xy for k in range(a, b + 1)]
            drift = max(drift, max((p - q).length for p in pts for q in pts))
    return {"sole_min_mm": round((min(min(v) for v in soles.values()) - GROUND_Z) * 1000, 1),
            "planted_drift_mm": round(drift * 1000, 1)}


# --------------------------------------------------------------------------- phases

KEY_JOINTS = ("pelvis", "spine_03", "Head", "hand_r", "hand_l", "lowerarm_r", "lowerarm_l",
              "calf_r", "calf_l", "foot_r", "foot_l")


def joints(ctx, pose):
    apply_pose(ctx, pose)
    mw = ctx.rig.matrix_world
    return np.array([list(mw @ ctx.rig.pose.bones[n].head) for n in KEY_JOINTS])


def pick_by_motion(ctx, poses, count, start=0.0, end=None, sub=4, time_weight=0.0):
    """Fractional indices of `count` poses from start to end (inclusive), equally spaced by the
    cumulative change of the key joints (playbook 5.9: space frames by motion, not by time).
    time_weight (0..1) mixes in elapsed time, so a fall keeps some of its acceleration."""
    end = len(poses) - 1 if end is None else end
    ts = np.linspace(start, end, int(round((end - start) * sub)) + 1)
    pts = [joints(ctx, interp(poses, t)) for t in ts]
    step = [0.0] + [float(np.sqrt(((pts[i] - pts[i - 1]) ** 2).sum(axis=1).sum())) for i in range(1, len(pts))]
    s = np.cumsum(step)
    mixed = (1.0 - time_weight) * s / max(s[-1], 1e-9) + time_weight * (ts - start) / max(end - start, 1e-9)
    goals = np.linspace(0.0, mixed[-1], count)
    return [float(np.interp(g, mixed, ts)) for g in goals], float(s[-1])


def fade(posture, keep, ref, w):
    """Posture and keep values faded toward the pure donor (w = 1 full layer, w = 0 donor only)."""
    post = {n: ref[n][0].slerp(q, w) for n, q in posture.items()}
    kept = {k: v + (1.0 - v) * (1.0 - w) for k, v in keep.items()}
    return post, kept


def smoothstep(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


def body_floor(ctx, poses):
    """Lift the whole body (pelvis) where any body point goes below the ground, eased over time."""
    lows, skirt, owners = [], [], []
    for pose in poses:
        apply_pose(ctx, pose)
        per = {}
        for obj in ctx.solid_objects:
            co = ac.world_mesh(obj)[0]
            mask = ctx.solid.get(obj.name)
            per[obj.name] = float((co[mask] if mask is not None else co)[:, 2].min())
        owner = min(per, key=per.get)
        lows.append(per[owner])
        owners.append(owner)
        skirt.append(skirt_low(ctx))
    owner_by_sample = {i: owners[i] for i, z in enumerate(lows) if z < CONTACT_Z - 0.0005}
    lift = [max(0.0, CONTACT_Z - z) for z in lows]
    n = len(lift)
    smooth = [max(lift[i], sum(lift[k] * w for k, w in zip(range(i - 2, i + 3), (1, 2, 3, 2, 1)) if 0 <= k < n)
                  / sum(w for k, w in zip(range(i - 2, i + 3), (1, 2, 3, 2, 1)) if 0 <= k < n)) for i in range(n)]
    out = []
    for pose, dz in zip(poses, smooth):
        p = dict(pose)
        if dz > 0.0:
            p["pelvis"] = (pose["pelvis"][0], pose["pelvis"][1] + pelvis_shift(ctx, pose, dz))
        out.append(p)
    parts = sorted(set(owner_by_sample.values()))
    return out, {"body_lift_max_mm": round(max(smooth) * 1000, 1),
                 "lowest_before_mm": round((min(lows) - GROUND_Z) * 1000, 1),
                 "lifted_for": parts, "skirt_lowest_mm": round((min(skirt) - GROUND_Z) * 1000, 1)}


def _solid_points(ctx):
    parts = []
    for obj in ctx.solid_objects:
        co = ac.world_mesh(obj)[0]
        mask = ctx.solid.get(obj.name)
        parts.append(co[mask] if mask is not None else co)
    return np.vstack(parts)


def skirt_low(ctx):
    obj = next(o for o in ctx.skinned if o.name == SKIRT_MESH)
    return float(ac.world_mesh(obj)[0][~ctx.solid[SKIRT_MESH]][:, 2].min())


def lowest_mm(ctx, pose):
    """Lowest solid body point above the ground (mm); the skirt is reported by skirt_mm."""
    apply_pose(ctx, pose)
    return round((float(_solid_points(ctx)[:, 2].min()) - GROUND_Z) * 1000, 1)


def skirt_mm(ctx, pose):
    apply_pose(ctx, pose)
    return round((skirt_low(ctx) - GROUND_Z) * 1000, 1)


# --------------------------------------------------------------------------- output

def compatible(seq):
    out, prev = [], None
    for q in seq:
        q = q.copy()
        if prev is not None:
            q.make_compatible(prev)
        out.append(q)
        prev = q
    return out


def pose_rows(poses):
    """JSON-friendly per-frame transforms: bone -> [[w, x, y, z], ...], plus locations for root/pelvis."""
    rot = {n: [[round(v, 7) for v in q] for q in compatible([p[n][0] for p in poses])] for n in BODY}
    loc = {n: [[round(v, 7) for v in p[n][1]] for p in poses] for n in MOVE}
    return {"rotation_quaternion": rot, "location": loc}


def save_state(state, actions, meta):
    """Write b1/<state>.json: actions = {name: (frames, poses)}; meta = sources, keeps and checks."""
    DATA.mkdir(parents=True, exist_ok=True)
    body = {"schema": "hoplite_b1_state/1", "state": state, "rig": RIG, "fps": FPS,
            "base": Path(bpy.data.filepath).name, "finger_policy": "not keyed (anatomy_map protection)",
            "meta": meta, "actions": {}}
    for name, (frames, poses) in actions.items():
        body["actions"][name] = {"frames": [round(f, 4) for f in frames], **pose_rows(poses)}
    path = DATA / f"{state}.json"
    path.write_text(json.dumps(body, indent=1), encoding="utf-8")
    print("## saved", path)
    return path


def write_action(ctx, name, frames, poses):
    keys = {}
    rows = pose_rows(poses)
    for n in BODY:
        base = f'pose.bones["{n}"]'
        for i in range(4):
            keys[(base + ".rotation_quaternion", i)] = [v for f, q in zip(frames, rows["rotation_quaternion"][n])
                                                        for v in (f, q[i])]
        if n in MOVE:
            for i in range(3):
                keys[(base + ".location", i)] = [v for f, l in zip(frames, rows["location"][n]) for v in (f, l[i])]
    action = ac.write_keys(name, ctx.rig, keys)
    action.use_fake_user = True
    return action


# --------------------------------------------------------------------------- checks

def max_step_deg(poses, cyclic=False):
    """Largest single-step rotation of any body bone between consecutive poses (rotation spikes)."""
    worst, where = 0.0, None
    pairs = list(zip(poses[:-1], poses[1:])) + ([(poses[-1], poses[0])] if cyclic else [])
    for i, (a, b) in enumerate(pairs):
        d = pose_angle(a, b)
        if d > worst:
            worst, where = d, i
    return round(worst, 2), where


def knee_elbow(ctx, pose):
    apply_pose(ctx, pose)
    out = {}
    for name, (a, b, c) in {"knee_l": ("thigh_l", "calf_l", "foot_l"), "knee_r": ("thigh_r", "calf_r", "foot_r"),
                            "elbow_l": ("upperarm_l", "lowerarm_l", "hand_l"),
                            "elbow_r": ("upperarm_r", "lowerarm_r", "hand_r")}.items():
        out[name] = round(ac.joint_angle(ctx.rig, a, b, c), 1)
    return out


def stance_match(ctx, pose, canonical):
    """Largest ankle offset from the canonical stance on the ground plane (mm)."""
    apply_pose(ctx, pose)
    mw = ctx.rig.matrix_world
    return round(max(((mw @ ctx.rig.pose.bones[f"foot_{s}"].head).xy - Vector(canonical[s]).xy).length
                     for s in "lr") * 1000, 1)


# --------------------------------------------------------------------------- rendering

def setup_render(ctx, transparent=True):
    scene = ctx.scene
    r = scene.render
    r.engine = "BLENDER_WORKBENCH"
    r.film_transparent = transparent
    scene.display.render_aa = "8"
    sh = scene.display.shading
    sh.light = "STUDIO"
    sh.color_type = "TEXTURE"
    sh.show_shadows = sh.show_cavity = sh.show_object_outline = sh.show_specular_highlight = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"


def _axes(cam):
    m = cam.matrix_world.to_3x3()
    return np.array(m.col[0]), np.array(m.col[1])


def _body_points(ctx):
    return np.vstack([ac.world_mesh(o)[0] for o in ctx.meshes if not o.hide_render])


def render_views(ctx, state, poses, labels, views=("3q", "g1", "g3"), tag="phase", ppm=None, transparent=True,
                 hook=None):
    """Render every pose from each view on one fitted canvas per view. Returns the render manifest.
    `hook(i)`, when given, runs after pose i is applied (B2: released props, per-phase extras)."""
    ppm = dict(PPM, **(ppm or {}))
    setup_render(ctx, transparent)
    cams = {"3q": gk.three_quarter_camera(), "mp4": gk.three_quarter_camera(name="B1_MP4_Camera")}
    dirs = {"3q": THREE_Q_DIR, "mp4": THREE_Q_DIR}
    turn = {"3q": 0.0, "mp4": 0.0}
    for view in views:                          # "g<n>": the game camera at native facing n
        if view.startswith("g"):
            cams[view] = gk.game_camera(name=f"B1_Game_{view[1:]}")
            dirs[view], turn[view] = GAME_DIR, facing_turn(int(view[1:]))
    out_dir = WORK / state
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = {"state": state, "tag": tag, "labels": labels, "views": {}}
    storage_bytes = 0
    for view in views:
        cam = cams[view]
        ctx.turntable.rotation_euler.z = turn[view]
        if ctx.ground:
            ctx.ground.hide_render = view.startswith("g")
        bpy.context.view_layer.update()
        right, up = _axes(cam)
        b = [math.inf, -math.inf, math.inf, -math.inf]
        for i, pose in enumerate(poses):
            apply_pose(ctx, pose)
            if hook:
                hook(i)
            pts = _body_points(ctx)
            u, v = pts @ right, pts @ up
            b = [min(b[0], u.min()), max(b[1], u.max()), min(b[2], v.min()), max(b[3], v.max())]
        margin = 0.05
        w = int(math.ceil((b[1] - b[0] + 2 * margin) * ppm[view] / 2) * 2)
        h = int(math.ceil((b[3] - b[2] + 2 * margin) * ppm[view] / 2) * 2)
        storage_bytes = check_review_frames(w, h, len(poses), accumulated_bytes=storage_bytes)
        target = Vector(right * 0.5 * (b[0] + b[1]) + up * 0.5 * (b[2] + b[3]))
        gk.aim_camera(cam, target, dirs[view], max(w, h) / ppm[view])
        ctx.scene.render.resolution_x, ctx.scene.render.resolution_y = w, h
        bpy.context.view_layer.update()
        x, y, _z = world_to_camera_view(ctx.scene, cam, Vector((0.0, 0.0, GROUND_Z)))
        paths = []
        for i, pose in enumerate(poses):
            apply_pose(ctx, pose)
            if hook:
                hook(i)
            path = out_dir / f"{tag}_{view}_{i:02d}.png"
            gk.render_png(cam, path, (w, h))
            paths.append(str(path))
        manifest["views"][view] = {"paths": paths, "size": [w, h], "px_per_m": ppm[view],
                                   "pivot_px": [round(x * w, 1), round((1 - y) * h, 1)]}
    ctx.turntable.rotation_euler.z = 0.0
    bpy.context.view_layer.update()
    return manifest


def head_top_px(ctx, pose, facing=3):
    """Height of the highest body point above the pivot in the game view at 60 px/m (sprite check)."""
    ctx.turntable.rotation_euler.z = facing_turn(facing)
    apply_pose(ctx, pose)
    up = Vector(GAME_DIR).cross(Vector((1.0, 0.0, 0.0)))
    up = up if up.z > 0 else -up
    pts = _body_points(ctx)
    top = max(float(np.dot(p, np.array(up))) for p in pts)
    pivot = float(np.dot(np.array([0.0, 0.0, GROUND_Z]), np.array(up)))
    ctx.turntable.rotation_euler.z = 0.0
    bpy.context.view_layer.update()
    return round((top - pivot) * PPM["g3"], 1)


def render_mp4(ctx, state, poses, sequence, fps=40, loops=3, name=None, hook=None):
    """A three-quarter movie at game timing: `sequence` is [(pose index, updates), ...]; 40 updates
    per second (CARRIER_PIKEMAN.md). Frames are rendered once per pose and repeated by the sequencer."""
    setup_render(ctx, transparent=False)
    world = ctx.scene.world or bpy.data.worlds.new("B1_World")
    ctx.scene.world = world
    world.color = (0.30, 0.31, 0.33)
    manifest = render_views(ctx, state, poses, [str(i) for i in range(len(poses))], views=("mp4",),
                            tag=f"mp4_{name or state}", transparent=False, hook=hook)
    frames = manifest["views"]["mp4"]["paths"]
    w, h = manifest["views"]["mp4"]["size"]
    movie = REVIEW / f"{name or state}_game_timing_{fps}fps.mp4"
    REVIEW.mkdir(parents=True, exist_ok=True)
    seq_scene = bpy.data.scenes.new("B1_MP4")
    editor = seq_scene.sequence_editor_create()
    t = 1
    for _ in range(loops):
        for index, updates in sequence:
            strip = editor.strips.new_image(f"s{t}", frames[index], channel=1, frame_start=t)
            strip.frame_final_duration = updates
            t += updates
    r = seq_scene.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    r.fps, r.fps_base = fps, 1.0
    r.use_sequencer, r.use_compositing = True, False
    r.image_settings.file_format = "FFMPEG"
    r.ffmpeg.format, r.ffmpeg.codec = "MPEG4", "H264"
    r.ffmpeg.constant_rate_factor, r.ffmpeg.ffmpeg_preset = "HIGH", "GOOD"
    seq_scene.frame_start, seq_scene.frame_end = 1, t - 1
    r.filepath = str(movie)
    bpy.ops.render.render(animation=True, scene=seq_scene.name)
    bpy.data.scenes.remove(seq_scene)
    setup_render(ctx, transparent=True)
    clip = bpy.data.movieclips.load(str(movie))
    assert clip.frame_duration == t - 1 and tuple(clip.size) == (w, h), (clip.frame_duration, tuple(clip.size))
    bpy.data.movieclips.remove(clip)
    print("## movie", movie, t - 1, "frames", w, "x", h)
    return str(movie)


def write_render_manifest(state, manifests, extra):
    path = WORK / state / "sheet.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"state": state, "blocks": manifests, **extra}, indent=1), encoding="utf-8")
    return path

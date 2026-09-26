"""Border Rider helpers (headless Blender 4.4): the lightly equipped rider seated on the real-size horse.

Scene: the uniform-scale base (the Hoplite's body, art/shared_humanoid/candidates/uniform_scale/) with
its armour, helmet, shield and spear hidden (the author: "No armor", "Don't give them a shield"), and the
horse and its gaits appended from art/horse/Horse_Gaits.blend. The props are simple placeholders built
here: saddle with cloth and flaps, stirrups on leathers, reins, a felt cap, a composite bow, a quiver, a
bow case, and a spear with a sling strap.

Posing works on armature-space matrices (Pose) and converts them to bone channels at the end:
- seat: the pelvis rides a saddle socket on the horse's Torso2 bone;
- legs: two-bone IK from the hip to the ankle with the knee's hinge kept square; the ball of the foot
  rests on the stirrup tread, knees forward and out round the barrel;
- upper body: the chest cancels 70 % of the saddle's pitch and roll; the head stays level;
- arms: two-bone IK, the elbow swivel searched for the straightest wrist;
- left hand: grip-wrap's power grip (hoplite-actions' B3 file, pinky curled), mirrored, round the bow's
  grip, the reins in the same fist; right hand: resting on the right thigh.
The slung spear hangs on its strap across the back and swings as a damped pendulum driven by the
chest's motion (the author: "basic physics as they ride"), simulated until the loop repeats.
"""

import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ART = HERE.parent
sys.path.insert(0, str(ART / "horse"))
import horse_common as hc  # noqa: E402

hc.WORK, hc.REVIEW = HERE / "_work", HERE / "review"      # this process renders into art/border_rider/
DATA = HERE / "data"
HORSE_GAITS = ART / "horse" / "Horse_Gaits.blend"
GRIP_FILE = ART / "hoplite" / "actions" / "grip" / "power_grip_hand_local_b3.json"
RIG = "Shared_Humanoid_CC0_Rig"
HUMAN_TT = "Shared_Humanoid_Height"
HIDE = ("Byzantine_Fitted_Helmet", "Byzantine_Left_Forearm_Shield", "Shield_Band_lower_Rivet",
        "Shield_Band_upper_Rivet", "Shield_Leather_Forearm_Band", "Byzantine_Mail_Front_Slit_Liner",
        "Byzantine_Mail_Gorget", "Byzantine_Padded_Sleeve_L", "Byzantine_Padded_Sleeve_R",
        "Byzantine_Quilted_Cuirass", "Byzantine_Right_Hand_Spear", "Ground")
UP = Vector((0.0, 0.0, 1.0))
N = 32
CYCLE_S = hc.CYCLE_UPDATES / hc.UPDATES_PER_S          # a gait cycle on screen: 0.8 s

# the seat, in the saddle socket's frame (x left, y back, z up; the unit faces -Y)
SADDLE_Y = -0.28            # saddle centre on the horse (armature space at rest)
CLOTH, SEAT = 0.025, 0.055  # saddle cloth thickness; seat surface above the cloth
PELVIS = Vector((0.0, 0.03, 0.075))          # pelvis head above the seat (calibrated in build: crotch on the seat)
STIRRUP = Vector((0.30, -0.10, -0.56))       # ball of the left foot on the tread (x mirrored for the right)
TOE_OUT, FOOT_PITCH = 12.0, 8.0              # deg: toes out; the ankle-to-ball line slopes down (heel down)
KNEE_POLE = Vector((0.35, -1.0, 0.0))        # left knee forward and a little out, against the saddle flap
LEAN, STEADY = 6.0, 0.70                     # chest forward lean; share of the saddle's pitch and roll cancelled
HEAD_DOWN = 4.0
LEFT_HAND = Vector((0.24, -0.34, 0.34))      # bow grip in the saddle frame: beside the horse's left shoulder,
BOW_TILT = 24.0                              # above the knee; deg: the lower limb leaning out, clear of the knee
# the bow's one grip and low hold, as the shot's search found them (build_actions.py: turned 300 deg in the
# fist; the hold tilted 75 deg, turned 30 deg about the saddle's up, 16 cm up and 6 cm back from LEFT_HAND).
# The ride holds the bow the same way, so switching from riding to shooting does not jump.
BOW_GRIP = {"roll": 300.0, "tilt": 75.0, "yaw": 30.0, "up": 0.16, "fwd": 0.06}
SPEAR_LEN, SPEAR_TIES = 2.40, (0.95, 1.55)   # m from the butt: the sling's lower and upper ties
SPEAR_CENTRE, SPEAR_CM = 1.20, 1.10          # the shaft point resting on the middle of the back; centre of mass
SPEAR_DIR = Vector((0.55, -0.15, 0.83))      # rest direction (standing rest pose): up to the left; the lower end
                                             # stands off the back, clear of the seat and buttocks
SPRING_HZ, DAMPING = 1.5, 0.15               # the slung spear's sway: natural frequency and damping ratio

COLOURS = {"leather": (0.23, 0.13, 0.07), "dark_leather": (0.12, 0.07, 0.04), "felt": (0.55, 0.47, 0.33),
           "cap": (0.30, 0.12, 0.08), "iron": (0.42, 0.43, 0.45), "wood": (0.45, 0.30, 0.16),
           "bow": (0.28, 0.17, 0.08), "string": (0.85, 0.80, 0.68), "feather": (0.88, 0.86, 0.80),
           "strap": (0.20, 0.11, 0.05)}


# --------------------------------------------------------------------------- pose in armature space

class Pose:
    """Armature-space pose matrices of every bone, edited top-down and converted to channels at the end.
    Bone matrix = parent matrix @ (parent rest^-1 @ rest) @ basis, as Blender evaluates it."""

    def __init__(self, rig):
        self.rig = rig
        bones = rig.data.bones
        self.length = {b.name: b.length for b in bones}
        self.parent = {b.name: (b.parent.name if b.parent else None) for b in bones}
        rest = {b.name: b.matrix_local.copy() for b in bones}
        self.rest = rest
        self.rel = {n: (rest[p].inverted() @ rest[n] if p else rest[n].copy()) for n, p in self.parent.items()}
        self.children = {n: [c.name for c in bones[n].children] for n in self.parent}
        self.order = []
        todo = [n for n, p in self.parent.items() if p is None]
        while todo:
            n = todo.pop(0)
            self.order.append(n)
            todo.extend(self.children[n])
        self.m = {}

    def fk(self, basis):
        for n in self.order:
            p = self.parent[n]
            b = basis.get(n, Matrix.Identity(4))
            self.m[n] = (self.m[p] @ self.rel[n] if p else self.rel[n]) @ b
        return self

    def clone(self):
        c = Pose.__new__(Pose)
        c.rig, c.length, c.parent, c.rest = self.rig, self.length, self.parent, self.rest
        c.rel, c.children, c.order = self.rel, self.children, self.order
        c.m = {n: m.copy() for n, m in self.m.items()}
        return c

    def subtree(self, n):
        out, todo = [], [n]
        while todo:
            x = todo.pop()
            out.append(x)
            todo.extend(self.children[x])
        return out

    def apply(self, n, delta):
        for x in self.subtree(n):
            self.m[x] = delta @ self.m[x]

    def rotate(self, n, q, pivot=None):
        pivot = self.head(n) if pivot is None else Vector(pivot)
        self.apply(n, Matrix.Translation(pivot) @ q.to_matrix().to_4x4() @ Matrix.Translation(-pivot))

    def set(self, n, m):
        self.apply(n, m @ self.m[n].inverted())

    def head(self, n):
        return self.m[n].translation.copy()

    def tail(self, n):
        return self.m[n] @ Vector((0.0, self.length[n], 0.0))

    def axis(self, n, i):
        return self.m[n].to_3x3().col[i].normalized()

    def aim(self, n, point):
        cur = (self.tail(n) - self.head(n)).normalized()
        self.rotate(n, cur.rotation_difference((Vector(point) - self.head(n)).normalized()))

    def basis(self, names=None):
        out = {}
        for n in names or self.order:
            p = self.parent[n]
            pm = self.m[p] @ self.rel[n] if p else self.rel[n]
            out[n] = pm.inverted() @ self.m[n]
        return out


def hinge_limb(pose, upper, lower, target, pole, hinge_sign):
    """Two-bone IK: `lower`'s tail to `target`, the middle joint towards `pole`, and `upper` twisted so its
    local X axis is the hinge (hinge_sign x the bend normal), as in the rest pose. Returns (short m, bend deg)."""
    root = pose.head(upper)
    l1, l2 = pose.length[upper], pose.length[lower]
    d = Vector(target) - root
    short = max(0.0, d.length - (l1 + l2 - 0.002))
    dist = min(max(d.length, abs(l1 - l2) + 1e-4), l1 + l2 - 0.002)
    u = d.normalized()
    p = Vector(pole) - u * Vector(pole).dot(u)
    p.normalize()
    a = (l1 * l1 + dist * dist - l2 * l2) / (2.0 * dist)
    joint = root + u * a + p * math.sqrt(max(0.0, l1 * l1 - a * a))
    pose.aim(upper, joint)
    normal = (joint - root).cross(root + u * dist - joint)
    if normal.length > 1e-6:
        want = normal.normalized() * hinge_sign
        cur = pose.axis(upper, 0)
        y = pose.axis(upper, 1)
        cur_p, want_p = (cur - y * cur.dot(y)).normalized(), (want - y * want.dot(y)).normalized()
        ang = math.atan2(y.dot(cur_p.cross(want_p)), cur_p.dot(want_p))
        pose.rotate(upper, Quaternion(y, ang))
    pose.aim(lower, root + u * dist)
    bend = math.degrees((joint - root).angle(root + u * dist - joint))
    return short, bend


def hinge_signs(pose):
    """Per limb, the sign between the upper bone's X axis and its rest bend normal."""
    out = {}
    for upper, lower in (("thigh_l", "calf_l"), ("thigh_r", "calf_r"), ("upperarm_l", "lowerarm_l"),
                         ("upperarm_r", "lowerarm_r")):
        a = pose.tail(upper) - pose.head(upper)
        b = pose.tail(lower) - pose.head(lower)
        n = a.cross(b)
        out[upper] = 1.0 if n.dot(pose.axis(upper, 0)) >= 0 else -1.0
    return out


# --------------------------------------------------------------------------- grips

def mirror_q(q):
    return Quaternion((q[0], q[1], -q[2], -q[3]))


def load_grip():
    """grip-wrap's power grip, right hand, and its mirror image for the left hand (the base's hands are
    exact mirror images across the hand's local YZ plane; checked by mirror_check)."""
    g = json.loads(GRIP_FILE.read_text(encoding="utf-8"))
    sock = g["body_sockets"]["right_palm_power_grip"]
    t, q = Vector(sock["translation_m"]), Quaternion(sock["rotation_wxyz"])
    right = {"socket": Matrix.Translation(t) @ q.to_matrix().to_4x4(),
             "digits": {n: Quaternion(v) for n, v in g["digit_pose"]["rotation_wxyz"].items()},
             "straight": Quaternion(g["wrist"]["straight_wrist_channel_wxyz"])}
    left = {"socket": Matrix.Translation(Vector((-t.x, t.y, t.z))) @ mirror_q(q).to_matrix().to_4x4(),
            "digits": {n[:-2] + "_l": mirror_q(v) for n, v in right["digits"].items()},
            "straight": mirror_q(right["straight"])}
    return {"r": right, "l": left, "file": GRIP_FILE.name}


def mirror_check(rig):
    """Largest gap (mm) between the left hand's finger joints and the mirror image of the right's, each
    in its own hand bone's rest frame."""
    bones = rig.data.bones
    worst = 0.0
    hl, hr = bones["hand_l"].matrix_local.inverted(), bones["hand_r"].matrix_local.inverted()
    for b in bones:
        if b.name.endswith("_r") and b.parent and b.name.split("_")[0] in ("index", "middle", "ring", "pinky", "thumb"):
            pr = hr @ b.head_local
            pl = hl @ bones[b.name[:-2] + "_l"].head_local
            worst = max(worst, (pl - Vector((-pr.x, pr.y, pr.z))).length)
    return round(worst * 1000, 2)


def wrist_bend(pose, side, straight):
    """Swing of the hand against the forearm, measured from the grip file's straight wrist (deg; the twist
    about the hand's own axis is free)."""
    rel = (pose.m[f"lowerarm_{side}"] @ pose.rel[f"hand_{side}"]).to_quaternion().inverted() @ pose.m[f"hand_{side}"].to_quaternion()
    q = (straight.inverted() @ rel).normalized()
    v = Vector((q.x, q.y, q.z))
    along = Vector((0.0, 1.0, 0.0)) * v.dot(Vector((0.0, 1.0, 0.0)))
    twist = Quaternion((q.w, along.x, along.y, along.z))
    if twist.magnitude < 1e-9:
        return 180.0
    d = math.degrees((q @ twist.normalized().inverted()).angle)
    return min(d, 360.0 - d)


# --------------------------------------------------------------------------- props

def material(name, key):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = COLOURS[key] + (1.0,)
    return mat


def mesh_object(name, bm, mat, parent=None, collection=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    obj = bpy.data.objects.new(name, me)
    (collection or bpy.context.scene.collection).objects.link(obj)
    if isinstance(mat, (list, tuple)):
        for m in mat:
            me.materials.append(m)
    else:
        me.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj


def add_box(bm, centre, size, rot=None, mat_index=0):
    geom = bmesh.ops.create_cube(bm, size=1.0)
    verts = geom["verts"]
    m = Matrix.Translation(Vector(centre)) @ (rot or Matrix.Identity(3)).to_4x4() @ Matrix.Diagonal(Vector(size)).to_4x4()
    bmesh.ops.transform(bm, matrix=m, verts=verts)
    for f in {f for v in verts for f in v.link_faces}:
        f.material_index = mat_index
    return verts


def add_tube(bm, points, radius, segments=6, mat_index=0, ups=None):
    """A tube through `points` (square-ish or round cross-section)."""
    rings = []
    pts = [Vector(p) for p in points]
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        up = Vector(ups[i]) if ups else (UP if abs(t.dot(UP)) < 0.95 else Vector((1.0, 0.0, 0.0)))
        a = t.cross(up).normalized()
        b = a.cross(t).normalized()
        ring = [bm.verts.new(p + (a * math.cos(2 * math.pi * k / segments) + b * math.sin(2 * math.pi * k / segments)) * radius)
                for k in range(segments)]
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(segments):
            f = bm.faces.new((r0[k], r0[(k + 1) % segments], r1[(k + 1) % segments], r1[k]))
            f.material_index = mat_index
    for ring in (rings[0], rings[-1]):
        f = bm.faces.new(ring if ring is rings[-1] else list(reversed(ring)))
        f.material_index = mat_index
    return rings


def add_band(bm, points, normals, width, thick, mat_index=0):
    """A flat strap through `points`, its thickness along `normals` (outward from the body)."""
    rings = []
    for i, p in enumerate(points):
        p = Vector(p)
        t = (Vector(points[min(i + 1, len(points) - 1)]) - Vector(points[max(i - 1, 0)])).normalized()
        n = Vector(normals[i])
        n = (n - t * n.dot(t)).normalized()
        w = t.cross(n).normalized()
        rings.append([bm.verts.new(p + w * sw * width / 2 + n * sn * thick / 2)
                      for sw, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(4):
            f = bm.faces.new((r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k]))
            f.material_index = mat_index
    return rings


def build_bow(string=True):
    """Composite recurve bow, 1.15 m tip to tip (GEAR_AND_OUTFITS: 1.17-1.25 m for foot bows). Bow space:
    the grip at the origin, +Z to the upper limb, the back towards +Y, the string on -Y (the archer's
    side) at a brace height of 0.13 m. Limbs 34 x 22 mm and the string 9 mm: slightly oversized. Without
    `string` the string is left to a separate mesh drawn per frame; its ends are stored on the object."""
    bm = bmesh.new()
    half, brace = 0.575, 0.13
    pts = []
    for i in range(-12, 13):
        s = i / 12.0
        z = s * half
        y = -brace * min(1.0, abs(s) / 0.78) ** 1.7                    # the working limb bends towards the archer
        if abs(s) > 0.78:
            y += 0.09 * ((abs(s) - 0.78) / 0.22) ** 1.3                 # the stiff ear (siyah) turns forward
        pts.append(Vector((0.0, y, z)))
    add_tube(bm, pts, 0.017, segments=6, mat_index=0, ups=[(0.0, 1.0, 0.0)] * len(pts))
    if string:
        add_tube(bm, [pts[1], pts[-2]], 0.0045, segments=4, mat_index=1)
    obj = mesh_object("BR_Bow", bm, [material("br_bow", "bow"), material("br_string", "string")])
    obj["string_ends"] = [list(pts[1]), list(pts[-2])]
    return obj


def build_arrow():
    """Arrow, 0.80 m, oversized for the sprite (the author: the arrow "will have to be fairly thick and large
    to be seen in-game"): shaft radius 7 mm, a 70 mm iron head, three pale fletchings. Arrow space: the
    nock at the origin, +Z to the head."""
    bm = bmesh.new()
    add_tube(bm, [(0, 0, 0.005), (0, 0, 0.73)], 0.007, segments=5, mat_index=0)
    add_tube(bm, [(0, 0, 0.73), (0, 0, 0.77), (0, 0, 0.80)], 0.016, segments=4, mat_index=1)
    for k in range(3):
        rot = Matrix.Rotation(2 * math.pi * k / 3, 3, "Z")
        add_box(bm, rot @ Vector((0.014, 0.0, 0.09)), (0.020, 0.003, 0.12), rot=rot, mat_index=2)
    return mesh_object("BR_Arrow", bm, [material("br_wood", "wood"), material("br_iron", "iron"),
                                        material("br_feather", "feather")])


def string_mesh(top, nock, bottom):
    """The bowstring from the upper nock through the nocking point to the lower nock (9 mm, oversized)."""
    bm = bmesh.new()
    add_tube(bm, [top, nock], 0.0045, segments=4)
    add_tube(bm, [nock, bottom], 0.0045, segments=4)
    return bm


def build_spear():
    """Cavalry spear, 2.40 m: ash shaft (radius 18 mm, oversized for the sprite), leaf blade, butt spike.
    Spear space: the butt at the origin, +Z to the tip (like the Hoplite's spear)."""
    bm = bmesh.new()
    add_tube(bm, [(0, 0, 0.05), (0, 0, SPEAR_LEN - 0.26)], 0.018, segments=6, mat_index=0)
    add_tube(bm, [(0, 0, 0.0), (0, 0, 0.06)], 0.014, segments=6, mat_index=1)
    blade = [Vector((0, 0, SPEAR_LEN - 0.28)), Vector((0, 0, SPEAR_LEN - 0.20)), Vector((0, 0, SPEAR_LEN - 0.08)),
             Vector((0, 0, SPEAR_LEN))]
    radii = (0.022, 0.040, 0.030, 0.004)
    rings = []
    for p, r in zip(blade, radii):
        rings.append([bm.verts.new(p + Vector((r * math.cos(a), 0.35 * r * math.sin(a), 0.0)))
                      for a in np.linspace(0, 2 * math.pi, 8, endpoint=False)])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(8):
            f = bm.faces.new((r0[k], r0[(k + 1) % 8], r1[(k + 1) % 8], r1[k]))
            f.material_index = 1
    bm.faces.new(list(reversed(rings[0]))).material_index = 1
    bm.faces.new(rings[-1]).material_index = 1
    return mesh_object("BR_Spear", bm, [material("br_wood", "wood"), material("br_iron", "iron")])


def build_quiver():
    """Hip quiver, 0.58 m, open mouth with eight arrows' fletchings showing. Quiver space: the mouth at the
    origin, the body down -Z."""
    bm = bmesh.new()
    add_tube(bm, [(0, 0, 0.0), (0, 0.004, -0.29), (0, 0.01, -0.58)], 0.062, segments=8, mat_index=0)
    for k in range(8):
        a = 2 * math.pi * k / 8
        base = Vector((0.035 * math.cos(a), 0.035 * math.sin(a), 0.0))
        add_tube(bm, [base, base + Vector((0, 0, 0.16))], 0.006, segments=4, mat_index=2)
        add_box(bm, base + Vector((0, 0, 0.12)), (0.030, 0.004, 0.09),
                rot=Matrix.Rotation(a, 3, "Z"), mat_index=1)
    return mesh_object("BR_Quiver", bm, [material("br_dark_leather", "dark_leather"), material("br_feather", "feather"),
                                         material("br_wood", "wood")])


def build_bow_case():
    """Bow case (gorytos), empty while the bow is in the hand: a flat leather case 0.62 m long. Case
    space: the mouth at the origin, the case down -Z, flat side along X."""
    bm = bmesh.new()
    add_box(bm, (0.0, 0.0, -0.26), (0.05, 0.20, 0.52))
    add_box(bm, (0.0, 0.03, -0.56), (0.045, 0.12, 0.10))
    return mesh_object("BR_Bow_Case", bm, material("br_leather", "leather"))


def build_cap():
    """Felt cap: a low dome over the crown (placeholder)."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=6, radius=0.108)
    for v in list(bm.verts):
        if v.co.z < -0.01:
            bm.verts.remove(v)
    for v in bm.verts:
        v.co.z *= 0.75
    return mesh_object("BR_Felt_Cap", bm, material("br_cap", "cap"))


def build_tack(back_z):
    """Saddle (seat, pommel, cantle), saddle cloth and flaps, stirrup leathers and irons, in the horse's
    armature space at rest (the saddle socket at x 0, y SADDLE_Y)."""
    bm = bmesh.new()
    y0, top = SADDLE_Y, back_z
    # saddle cloth: an arch over the back, 0.62 m long
    cloth = []
    for ang in np.linspace(-70, 70, 9):
        a = math.radians(ang)
        cloth.append((0.30 * math.sin(a), 0.0, top - 0.30 + 0.30 * math.cos(a) + 0.012))
    for i in range(len(cloth) - 1):
        (x0, _y, z0), (x1, _y1, z1) = cloth[i], cloth[i + 1]
        c = Vector(((x0 + x1) / 2, y0, (z0 + z1) / 2))
        ang = math.atan2(z1 - z0, x1 - x0)
        add_box(bm, c, (math.hypot(x1 - x0, z1 - z0) + 0.004, 0.62, CLOTH), rot=Matrix.Rotation(ang, 3, "Y").transposed(),
                mat_index=1)
    seat_z = top + CLOTH
    add_box(bm, (0.0, y0, seat_z + SEAT / 2), (0.30, 0.46, SEAT))
    add_box(bm, (0.0, y0 - 0.22, seat_z + SEAT + 0.04), (0.22, 0.07, 0.10))     # pommel
    add_box(bm, (0.0, y0 + 0.22, seat_z + SEAT + 0.05), (0.28, 0.07, 0.12))     # cantle
    for s in (1, -1):
        # flaps under the thighs, hanging down the barrel
        add_box(bm, (s * 0.235, y0 - 0.04, top - 0.15), (0.015, 0.34, 0.26), rot=Matrix.Rotation(math.radians(s * 12), 3, "Y"))
        # stirrup leather from the saddle's side to the iron
        tread = Vector((0.0, y0, seat_z + SEAT)) + Vector((s * STIRRUP.x, STIRRUP.y, STIRRUP.z))
        top_pt = Vector((s * 0.17, y0 - 0.06, seat_z + 0.02))
        add_tube(bm, [top_pt, tread + Vector((0, 0.0, 0.14))], 0.008, segments=4, mat_index=0)
        # iron: a small loop round the tread
        loop = [tread + Vector((dx, 0.0, dz)) for dx, dz in ((-0.06, 0.0), (0.06, 0.0), (0.04, 0.14), (-0.04, 0.14), (-0.06, 0.0))]
        add_tube(bm, loop, 0.009, segments=4, mat_index=2)
    return mesh_object("BR_Tack", bm, [material("br_leather", "leather"), material("br_felt", "felt"),
                                       material("br_iron", "iron")])


def replace_mesh(obj, bm):
    me = obj.data
    bm.to_mesh(me)
    bm.free()
    me.update()


# --------------------------------------------------------------------------- scene

class Scene:
    """The base with the Border Rider's kit, the horse and its gaits, and the review turntable."""

    def __init__(self):
        scene = bpy.context.scene
        scene.render.fps, scene.render.fps_base = hc.FPS, 1.0
        scene.frame_set(scene.frame_current)
        self.rig = bpy.data.objects[RIG]
        ad = self.rig.animation_data_create()
        ad.action = None
        for t in ad.nla_tracks:
            t.mute = True
        for pb in self.rig.pose.bones:
            pb.matrix_basis = Matrix.Identity(4)
        for name in HIDE:
            if name in bpy.data.objects:
                bpy.data.objects[name].hide_render = True
                bpy.data.objects[name].hide_viewport = True
        self.human_tt = bpy.data.objects[HUMAN_TT]
        self.human_tt.location = (0.0, 0.0, 0.0)      # was -0.5 mm: the rider's armature space is the world's
        self.horse_tt, self.horse, self.horse_mesh = hc.append_horse(HORSE_GAITS)
        self.tt = hc.review_turntable([self.horse_tt, self.human_tt])
        bpy.context.view_layer.update()
        self.body = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and self._under(o, self.rig)]
        self.pose = Pose(self.rig)
        self.pose.fk({})
        self.signs = hinge_signs(self.pose)
        self.grip = load_grip()
        self.mirror_mm = mirror_check(self.rig)

    @staticmethod
    def _under(obj, root):
        while obj.parent is not None:
            if obj.parent == root:
                return True
            obj = obj.parent
        return False

    def horse_pose(self, action, frame):
        hc.play(self.horse, bpy.data.actions[action])
        hc.frame_set(frame)
        return {pb.name: pb.matrix.copy() for pb in self.horse.pose.bones}

    def horse_rest(self):
        self.horse.animation_data.action = None
        for pb in self.horse.pose.bones:
            pb.matrix_basis = Matrix.Identity(4)
        bpy.context.view_layer.update()
        return {pb.name: pb.matrix.copy() for pb in self.horse.pose.bones}

    def back_height(self, y):
        co, tris = hc.ac.world_mesh(self.horse_mesh)
        tree = BVHTree.FromPolygons(co.tolist(), tris.tolist(), all_triangles=True)
        hit = tree.ray_cast(Vector((0.0, y, 3.0)), Vector((0.0, 0.0, -1.0)))
        return hit[0].z


def saddle_frame(hp, s0, torso_rest):
    """The saddle socket in the horse's armature space for horse pose `hp` (Torso2 carries it)."""
    return hp["Torso2"] @ torso_rest.inverted() @ s0


def parent_keep(obj, parent, bone=None):
    """Parent `obj` (to a bone when given) keeping its current world matrix."""
    world = obj.matrix_world.copy()
    obj.parent = parent
    obj.parent_type = "BONE" if bone else "OBJECT"
    if bone:
        obj.parent_bone = bone
    obj.matrix_parent_inverse = Matrix.Identity(4)
    bpy.context.view_layer.update()
    obj.matrix_world = world
    bpy.context.view_layer.update()


def surface_point(tree, origin, direction, lift=0.012):
    """Where a ray from `origin` first meets the surface, moved `lift` back toward the ray's origin."""
    d = Vector(direction).normalized()
    hit = tree.ray_cast(Vector(origin), d)
    if hit[0] is None:
        raise RuntimeError(f"no surface from {tuple(origin)} along {tuple(direction)}")
    return hit[0] - d * lift


def spear_anchors(tree, pose):
    """Rest-pose (standing) placement of the slung spear and its strap's path over the body, each point in
    the frame of the bone that carries it."""
    c3, c1 = pose.m["spine_03"], pose.m["spine_01"]
    centre = surface_point(tree, (0.0, 0.6, 1.17), (0.0, -1.0, 0.0), lift=0.035)    # 35 mm off the back
    u = SPEAR_DIR.normalized()
    # push the line back until the whole shaft near the body clears the back by 30 mm (shoulder blades,
    # hips); the shaft is 18 mm in radius
    need = 0.0
    for s in np.linspace(0.6, 1.8, 25):
        p = centre + u * (s - SPEAR_CENTRE)
        hit = tree.ray_cast(Vector((p.x, 0.8, p.z)), Vector((0.0, -1.0, 0.0)))
        if hit[0] is not None:
            need = max(need, hit[0].y + 0.030 + 0.018 - p.y)
    centre = centre + Vector((0.0, need, 0.0))
    body = {"B1": ("spine_03", surface_point(tree, (0.13, 0.6, 1.33), (0.0, -1.0, 0.0))),
            "A1": ("spine_03", surface_point(tree, (0.13, 0.02, 1.8), (0.0, 0.0, -1.0))),
            "A2": ("spine_03", surface_point(tree, (0.09, -0.6, 1.24), (0.0, 1.0, 0.0))),
            "A3": ("spine_01", surface_point(tree, (-0.09, -0.6, 1.03), (0.0, 1.0, 0.0))),
            "A4": ("spine_01", surface_point(tree, (-0.6, 0.02, 1.0), (1.0, 0.0, 0.0))),
            "B4": ("spine_01", surface_point(tree, (-0.12, 0.6, 1.0), (0.0, -1.0, 0.0)))}
    frames = {"spine_03": c3, "spine_01": c1}
    tie_up = centre + u * (SPEAR_TIES[1] - SPEAR_CENTRE)
    tie_lo = centre + u * (SPEAR_TIES[0] - SPEAR_CENTRE)
    return {"centre": c3.inverted() @ centre, "dir": (c3.to_3x3().inverted() @ u).normalized(),
            "tie_up": c3.inverted() @ tie_up, "tie_lo": pose.m["pelvis"].inverted() @ tie_lo,
            "tie_lo_chest": c3.inverted() @ tie_lo,
            "body": {k: (b, frames[b].inverted() @ p) for k, (b, p) in body.items()},
            "rest_world": {"centre": centre, **{k: p for k, (b, p) in body.items()}}}


ABSORB_HZ, ABSORB_DAMPING, ABSORB_GAIN = 2.0, 0.5, 0.009    # chest pitch per m/s^2 of the saddle's lift


def absorb_pitch(saddles, cycles=6, steps=384):
    """Playbook 7.2: the upper body absorbs the horse's bounce. The chest's extra forward pitch (rad) at
    each sample, from a damped spring driven by the saddle's vertical acceleration (the rider folds a
    little as the horse lifts him, and straightens as it drops away)."""
    n = len(saddles)
    z = smooth_cycle([[m.translation.z] for m in saddles])
    w0 = 2 * math.pi * ABSORB_HZ
    th, v = 0.0, 0.0
    dt = CYCLE_S / steps
    out = []
    for cyc in range(cycles):
        for s in range(steps):
            t = s / steps
            if cyc == cycles - 1 and s % (steps // n) == 0:
                out.append(th)
            a = float(z(t, 2)[0]) / CYCLE_S ** 2
            acc = -w0 * w0 * (th - ABSORB_GAIN * a) - 2 * ABSORB_DAMPING * w0 * v
            v += acc * dt
            th += v * dt
    return out


def spear_rest_line(pose, anchors, chest_only=False):
    """The pivot (the upper tie, carried by the chest) and the rest direction: through the lower tie
    (carried by the pelvis, which never twists) and the upper tie, so the line follows the torso as it
    flexes while the lower end stays by the hip. With `chest_only` both ties ride the chest: the spear
    stays on the back when the chest turns (the shot), and slide_clear() keeps its butt out of the horse."""
    up = pose.m["spine_03"] @ anchors["tie_up"]
    lo = pose.m["spine_03"] @ anchors["tie_lo_chest"] if chest_only else pose.m["pelvis"] @ anchors["tie_lo"]
    return up, (up - lo).normalized()


def push_clear(spears, rider_trees, centres, step=0.01, most=0.25):
    """Push each slung spear straight out from the body (away from the torso's axis, square to the shaft)
    until the shaft clears the rider by 5 mm; the pushes are smoothed over time like slide_clear's.
    `centres` are points on the torso's axis per frame. Returns the new matrices and the pushes (m)."""
    need, dirs = [], []
    for m, tree, c in zip(spears, rider_trees, centres):
        u = m.to_3x3().col[2].normalized()
        piv = m @ Vector((0.0, 0.0, SPEAR_TIES[1]))
        out = (piv - Vector(c))
        out = (out - u * out.dot(u)).normalized()
        s = 0.0
        while s < most:
            pts = [m @ Vector((0.0, 0.0, z)) + out * s for z in np.linspace(0.1, SPEAR_LEN - 0.1, 24)]
            if all((hit := tree.find_nearest(p))[0] is None or (p - hit[0]).dot(hit[1]) > 0.0 and (p - hit[0]).length > 0.023
                   for p in pts):
                break
            s += step
        need.append(s)
        dirs.append(out)
    n = len(need)
    peak = [max(need[max(0, i - 3):i + 4]) for i in range(n)]
    w = np.exp(-0.5 * (np.arange(-6, 7) / 2.0) ** 2)
    w /= w.sum()
    smooth = [max(float(sum(w[j] * peak[min(max(i + j - 6, 0), n - 1)] for j in range(13))), a) for i, a in enumerate(need)]
    return [Matrix.Translation(d * s) @ m for m, d, s in zip(spears, dirs, smooth)], smooth


def slide_clear(spears, horse_trees, reach=0.9, step=0.02, most=0.6):
    """Slide each slung spear up its sling (along its shaft) until its lower `reach` m is out of the
    horse; the slides are smoothed over time (a running maximum, then a Gaussian) so it moves gently.
    Returns the new matrices and the slides (m)."""
    need = []
    for m, tree in zip(spears, horse_trees):
        u = m.to_3x3().col[2].normalized()
        s = 0.0
        while s < most:
            pts = [m @ Vector((0.0, 0.0, z)) + u * s for z in np.linspace(0.0, reach, 10)]
            hits = 0
            for p in pts:
                hit = tree.find_nearest(p)
                if hit[0] is not None and (p - hit[0]).dot(hit[1]) < 0.0:
                    hits += 1
            if hits == 0:
                break
            s += step
        need.append(s)
    n = len(need)
    peak = [max(need[max(0, i - 3):i + 4]) for i in range(n)]
    w = np.exp(-0.5 * (np.arange(-6, 7) / 2.0) ** 2)
    w /= w.sum()
    smooth = [float(sum(w[j] * peak[min(max(i + j - 6, 0), n - 1)] for j in range(13))) for i in range(n)]
    smooth = [max(a, b) for a, b in zip(smooth, need)]
    return [Matrix.Translation(m.to_3x3().col[2].normalized() * s) @ m for m, s in zip(spears, smooth)], smooth


def simulate_spear(pivots, targets, rolls, cycles=8, steps=384, cycle_s=None):
    """The slung spear as a damped pendulum hanging from its upper tie (the sling across the chest holds
    it near its rest line), driven by the rider's motion over one cycle shown in `cycle_s` seconds (a gait
    cycle, CYCLE_S, by default). Per sample: the pivot, the rest direction and a roll reference axis.
    Returns the spear matrices (butt at the origin, +Z to the tip) at the samples and the sway from the
    rest line (deg)."""
    period = cycle_s or CYCLE_S
    n = len(pivots)
    piv = smooth_cycle([list(p) for p in pivots])
    tgt = smooth_cycle([list(d) for d in targets])
    t_cm = SPEAR_CM - SPEAR_TIES[1]                                   # the centre of mass below the pivot
    inertia = SPEAR_LEN ** 2 / 12.0 + t_cm ** 2                       # per unit mass, about the pivot
    k = inertia * (2 * math.pi * SPRING_HZ) ** 2
    c = 2 * DAMPING * math.sqrt(k * inertia)
    g = Vector((0.0, 0.0, -9.81))

    def target(t):
        return Vector(tgt(t)).normalized()

    dt = 1.0 / steps
    u, w = target(0.0), Vector((0.0, 0.0, 0.0))
    out = []
    for cyc in range(cycles):
        for s in range(steps):
            t = s / steps
            if cyc == cycles - 1 and s % (steps // n) == 0:
                out.append((u.copy(), t))
            a_p = Vector(piv(t, 2)) / (period ** 2)
            ut = target(t)
            w_ref = ut.cross(Vector(tgt(t, 1)) / period)
            tau = (u * t_cm).cross(g - a_p) + k * u.cross(ut) - c * (w - w_ref)
            w += tau / inertia * dt * period
            w -= u * w.dot(u)
            ang = w.length * dt * period
            if ang > 1e-12:
                u = Quaternion(w.normalized(), ang) @ u
                u.normalize()
    mats, sway = [], []
    for (u, t), p, x in zip(out, pivots, rolls):
        x = (x - u * x.dot(u)).normalized()
        frame = Matrix((x, u.cross(x), u)).transposed().to_4x4()
        mats.append(Matrix.Translation(p - u * SPEAR_TIES[1]) @ frame)
        sway.append(math.degrees(u.angle(target(t))))
    return mats, sway


def simulate_spear_seq(pivots, targets, rolls, substeps=8):
    """The slung spear's pendulum over a sequence of samples one game update apart (1/40 s), for actions
    that are not gait loops. The caller passes the sequence twice over and keeps the second pass, so the
    spear starts each pass as it ended the last. Returns the spear matrices and the sway (deg)."""
    n = len(pivots)
    dt = 1.0 / hc.UPDATES_PER_S
    h = dt / substeps
    piv = [Vector(p) for p in pivots]
    tgt = [Vector(t).normalized() for t in targets]
    acc = [(piv[min(i + 1, n - 1)] - 2 * piv[i] + piv[max(i - 1, 0)]) / dt ** 2 for i in range(n)]
    t_cm = SPEAR_CM - SPEAR_TIES[1]
    inertia = SPEAR_LEN ** 2 / 12.0 + t_cm ** 2
    k = inertia * (2 * math.pi * SPRING_HZ) ** 2
    c = 2 * DAMPING * math.sqrt(k * inertia)
    g = Vector((0.0, 0.0, -9.81))
    u, w = tgt[0].copy(), Vector((0.0, 0.0, 0.0))
    mats, sway = [], []
    for i in range(n):
        j = min(i + 1, n - 1)
        x = (rolls[i] - u * rolls[i].dot(u)).normalized()
        mats.append(Matrix.Translation(piv[i] - u * SPEAR_TIES[1]) @ Matrix((x, u.cross(x), u)).transposed().to_4x4())
        sway.append(math.degrees(u.angle(tgt[i])))
        w_ref = tgt[i].cross((tgt[j] - tgt[i]) / dt)
        for s in range(substeps):
            f = s / substeps
            ut = tgt[i].lerp(tgt[j], f).normalized()
            a_p = acc[i].lerp(acc[j], f)
            tau = (u * t_cm).cross(g - a_p) + k * u.cross(ut) - c * (w - w_ref)
            w += tau / inertia * h
            w -= u * w.dot(u)
            ang = w.length * h
            if ang > 1e-12:
                u = Quaternion(w.normalized(), ang) @ u
                u.normalize()
    return mats, sway


STRAP_HANG, STRAP_HZ, STRAP_DAMPING = 0.16, 2.5, 0.2      # the sling's loop hanging from the spear in hand


def hanging_strap(spears, substeps=8):
    """The sling hanging in a loop under the spear held in the hand: its lowest point is a damped spring
    below the middle of the two ties, driven by their motion (samples one game update apart; pass the
    sequence twice over and keep the second pass). Returns the loop's points per sample."""
    n = len(spears)
    dt = 1.0 / hc.UPDATES_PER_S
    h = dt / substeps
    ties = [(m @ Vector((0.0, 0.0, SPEAR_TIES[1])), m @ Vector((0.0, 0.0, SPEAR_TIES[0]))) for m in spears]
    rest = [(a + b) / 2 + Vector((0.0, 0.0, -STRAP_HANG)) for a, b in ties]
    acc = [(rest[min(i + 1, n - 1)] - 2 * rest[i] + rest[max(i - 1, 0)]) / dt ** 2 for i in range(n)]
    w0 = 2 * math.pi * STRAP_HZ
    x, v = Vector((0.0, 0.0, 0.0)), Vector((0.0, 0.0, 0.0))
    out = []
    for i in range(n):
        low = rest[i] + x
        a, b = ties[i]
        pts = [a]
        for f in (0.25, 0.5, 0.75):
            pts.append((1 - f) ** 2 * a + 2 * f * (1 - f) * (2 * low - (a + b) / 2) + f * f * b)
        pts.append(b)
        out.append(pts)
        for _ in range(substeps):
            v += (-w0 * w0 * x - 2 * STRAP_DAMPING * w0 * v - acc[i]) * h
            x += v * h
    return out


def strap_path(pose, anchors, spear):
    """The sling: from the spear's upper tie behind the left shoulder, over it, across the chest to the
    right hip and round to the lower tie. Points and outward normals, in the rider's armature space."""
    pts, nrm = [], []
    t_up = spear @ Vector((0.0, 0.0, SPEAR_TIES[1]))
    t_lo = spear @ Vector((0.0, 0.0, SPEAR_TIES[0]))
    body = {k: pose.m[b] @ p for k, (b, p) in anchors["body"].items()}
    axis0, axis1 = pose.head("spine_01"), pose.tail("spine_03")
    for p in (t_up, body["B1"], body["A1"], body["A2"], body["A3"], body["A4"], body["B4"], t_lo):
        a = axis1 - axis0
        foot = axis0 + a * max(0.0, min(1.0, (p - axis0).dot(a) / a.length_squared))
        n = p - foot
        pts.append(p)
        nrm.append(n.normalized() if n.length > 1e-6 else Vector((0.0, 1.0, 0.0)))
    return pts, nrm


def rein_path(bit_l, bit_r, grip, bow):
    """Two reins from the bit's rings to the fist on the bow's grip, sagging a little."""
    out = []
    side = bow.to_3x3().col[0].normalized()
    for bit, s in ((bit_l, 1.0), (bit_r, -1.0)):
        end = grip + side * 0.012 * s
        mid = (bit + end) / 2 + Vector((0.0, 0.0, -0.04))
        out.append([bit, (bit + mid) / 2 + Vector((0.0, 0.0, -0.01)), mid, (mid + end) / 2 + Vector((0.0, 0.0, -0.01)), end])
    return out


def smooth_cycle(values, harmonics=6):
    """Periodic Fourier fit of samples (n x d): returns f(t) and f'(t), f''(t) for t in cycles."""
    v = np.asarray(values, dtype=float)
    n = len(v)
    c = np.fft.rfft(v, axis=0) / n
    c[harmonics + 1:] = 0.0

    def ev(t, order=0):
        out = np.real(c[0]) * (1.0 if order == 0 else 0.0)
        for k in range(1, harmonics + 1):
            w = 2 * math.pi * k
            e = np.exp(1j * w * t)
            term = 2 * c[k] * e * (1j * w) ** order
            out = out + np.real(term)
        return out
    return ev

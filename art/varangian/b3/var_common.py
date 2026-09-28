"""Varangian B3 (hoplite-actions, art/NIGHT_SHIFT.md item 5): the shared kit for the three loadouts.

Every builder opens art/outfits/outfit_varangian.blend (Sol's placeholder: steel lamellar, helmet with
the mail skirt) read only, never saving it, and adds its own props here. The Hoplite's B3 helpers
(art/hoplite/actions: b1_common, b2_common, b3_common) are imported unchanged; this module only points
their outputs at art/varangian/b3/ and adds, in this process:

  - the left power grip: grip-wrap's B3 power grip mirrored onto the left hand (digits, palm socket and
    straight-wrist channel), so both hands can hold one haft with straight wrists and the knuckle rows
    parallel to it (the author's grip rules);
  - a parametric body on the canonical staggered stance, made upright to the approved guard idle's
    chest (pelvis travel and turn, chest turn and pitch, head kept on the enemy, feet planted);
  - the weapon-led two-hand solve: the weapon's frame is authored, each hand holds it at its own place
    on the haft;
  - props: the Danish axe and the round shield on the back (loadout 1).

The builders build_danish_axe, build_round_shield, build_sword and build_hand_axe always build the procedural
props, for every unit that imports this module (the Icon Bearer, art/shared_motions). The Varangian's own
loadouts ask for the downloaded models (art/varangian/gear/NOTES.md, framed by gear/prepare_gear.py like the
procedural props) by name: varangian_danish_axe, varangian_round_shield, varangian_sword and varangian_hand_axe,
which build the procedural props instead with GEAR["source"] "procedural" (or the environment's
VARANGIAN_GEAR=procedural).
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

HERE = Path(__file__).resolve().parent                 # art/varangian/b3
ART = HERE.parents[1]
ACTIONS = ART / "hoplite" / "actions"
sys.path.insert(0, str(ACTIONS))
import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402
import b3_common as b3  # noqa: E402,F401  (B3 digits: the pinky curled)

OUTFIT = ART / "outfits" / "outfit_varangian.blend"
DATA, WORK, REVIEW = HERE / "data", HERE / "_work", HERE / "review"
b1.DATA, b1.WORK, b1.REVIEW = DATA, WORK, REVIEW
b2.DATA, b2.WORK = DATA, WORK
PPM_GAME = 57.37                                        # art/NIGHT_SHIFT.md: the placeholder game scale
FRONT, RIGHT, UP = b2.FRONT, b2.RIGHT, b2.UP


def uvec(fwd=0.0, right=0.0, up=0.0):
    """World (and armature) vector from the unit's forward, right and up components (it faces -Y)."""
    return FRONT * fwd + RIGHT * right + UP * up


def unit_of(v):
    """(forward, right, up) components of a world vector."""
    return (-v.y, -v.x, v.z)


# --------------------------------------------------------------------------- the left power grip

ML = Matrix.Diagonal((-1.0, 1.0, 1.0, 1.0))             # a bone's local frame mirrored left to right
ML3 = ML.to_3x3()
PALM_L = ML @ b2.L(b2.PALM) @ ML                         # hand_l local: +Z along the haft, index side
LEFT = {"power": False, "digits": {}, "straight": None}
KNUCKLES = {"r": ("index_01_r", "pinky_01_r"), "l": ("index_01_l", "pinky_01_l")}
_ARM_REST, _PALM_SOCKET, _WRIST_BEND = b2.arm_rest, b2.palm_socket, b2.wrist_bend


def mirror_check(rig):
    """Largest difference (mm) between each left finger root's place on its hand and the mirrored right
    one's: 0 confirms the bones' local frames mirror across local X (the rest poses of the two arms
    differ, so the rest matrices themselves cannot be compared)."""
    bones = rig.data.bones
    worst = 0.0
    for f in ("index_01", "middle_01", "ring_01", "pinky_01", "thumb_01"):
        tr = bones["hand_r"].matrix_local.inverted() @ bones[f"{f}_r"].head_local
        tl = bones["hand_l"].matrix_local.inverted() @ bones[f"{f}_l"].head_local
        worst = max(worst, (ML3 @ tr - tl).length)
    return round(worst * 1000, 2)


def straight_left(rig):
    """The left hand's straight wrist against its forearm: the right one's (grip-wrap's channel) mirrored."""
    bones = rig.data.bones
    r_lo, r_ha = (bones[f"{n}_r"].matrix_local.to_3x3().normalized() for n in ("lowerarm", "hand"))
    c_r = r_lo.inverted() @ r_ha @ b2.WRIST_STRAIGHT.to_matrix()
    return (ML3 @ c_r @ ML3).to_quaternion()


def arm_rest(rig, side):
    rest = _ARM_REST(rig, side)
    if side == "l" and LEFT["power"]:
        q = LEFT["straight"]
        rest["lo_to_hand"], rest["C"] = q, b2._np(q.to_matrix())
    return rest


def palm_socket(side):
    return PALM_L.copy() if side == "l" and LEFT["power"] else _PALM_SOCKET(side)


def wrist_bend(ctx, side="r"):
    """Right: b2's. Left with the power grip: flexion and deviation from the mirrored straight wrist."""
    if side == "l" and LEFT["power"]:
        pb = ctx.rig.pose.bones
        now = pb["lowerarm_l"].matrix.to_3x3().normalized().inverted() @ pb["hand_l"].matrix.to_3x3().normalized()
        return b2.swing_deg((LEFT["straight"].to_matrix().inverted() @ now).to_quaternion())
    return _WRIST_BEND(ctx, side)


b2.arm_rest, b2.palm_socket, b2.wrist_bend = arm_rest, palm_socket, wrist_bend
TWIST = {"weight": 1.0}   # b2.arm_cost's cost per deg of forearm roll outside its range, scaled by this
_ARM_COST = b2.arm_cost


def arm_cost(c, pole_weight=0.15, limit=None, wrist_weight=1.0, over_weight=60.0, twist_range=(-70.0, 70.0)):
    cost = _ARM_COST(c, pole_weight, limit, wrist_weight, over_weight, twist_range)
    if TWIST["weight"] != 1.0:
        out = np.maximum(0.0, twist_range[0] - c["twist"]) + np.maximum(0.0, c["twist"] - twist_range[1])
        cost = cost + (TWIST["weight"] - 1.0) * out
    return cost


b2.arm_cost = arm_cost

# His head and neck in the armour (art/varangian/gear/armour.py): its sleeves and vambraces are far thicker than his
# arms (0.10 and 0.085 m round the bones) and the helmet's bowl and aventail reach 0.145 m from his neck and head,
# where b2's head sphere (0.15 m round its centre) keeps only the arm's centre line out, at four points. With
# HEAD["on"] (the Varangian's own builders only), the arm solve also keeps each arm's centre line, sampled along
# the upper arm from `from` of its length (next to the shoulder the pauldron meets the aventail by design) and the
# forearm, radius + its armour clear of a capsule from the neck's base (neck_01) to b2's head centre. The cost is
# b2's body term's (300 per unit of depth share, summed over the samples) times weight.
HEAD = {"on": False, "radius": 0.145, "upper": 0.10, "fore": 0.085, "from": 0.35, "samples": 5, "weight": 1.0}
_ARM_CANDIDATES = b2.arm_candidates


def elbows(rest, shoulder, wrist, pole, swivels):
    """b2.arm_candidates' elbow and wrist ("reach") places for N wrists and M swivels: arrays (N, M, 3)."""
    a, b = rest["a"], rest["b"]
    shoulder = np.asarray(shoulder, dtype=float)
    dv = wrist - shoulder
    dl = np.linalg.norm(dv, axis=1)
    d = np.clip(dl, abs(a - b) + 1e-4, a + b - 1e-4)
    u = dv / dl[:, None]
    along = (a * a - b * b + d * d) / (2.0 * d)
    r = np.sqrt(np.maximum(0.0, a * a - along * along))
    p = np.asarray(pole, dtype=float)
    n1 = p[None, :] - u * (u @ p)[:, None]
    small = np.linalg.norm(n1, axis=1) < 1e-6
    if small.any():
        n1[small] = np.cross(u[small], np.array([1.0, 0.0, 0.0]))
    n1 /= np.linalg.norm(n1, axis=1, keepdims=True)
    n2 = np.cross(u, n1)
    s = np.radians(np.asarray(swivels, dtype=float))
    e = n1[:, None, :] * np.cos(s)[None, :, None] + n2[:, None, :] * np.sin(s)[None, :, None]
    elbow = shoulder + u[:, None, :] * along[:, None, None] + e * r[:, None, None]
    return elbow, np.broadcast_to((shoulder + u * d[:, None])[:, None, :], elbow.shape)


def head_clearance(shoulder, elbow, reach, torso):
    """How deep the arm's samples (HEAD) sit in the head capsule, as a share of their clearance, summed: (N, M)."""
    neck, top = np.array(torso["top"]), np.array(torso["head"])
    axis = top - neck
    shoulder = np.asarray(shoulder, dtype=float)
    pen = 0.0
    for t0, radius, a, b in ((HEAD["from"], HEAD["upper"], shoulder, elbow), (0.0, HEAD["fore"], elbow, reach)):
        for t in np.linspace(t0, 1.0, HEAD["samples"]):
            x = a + (b - a) * t
            s = np.clip(((x - neck) @ axis) / float(axis @ axis), 0.0, 1.0)
            d = np.linalg.norm(x - (neck + s[..., None] * axis), axis=-1)
            pen = pen + np.maximum(0.0, 1.0 - d / (HEAD["radius"] + radius))
    return pen


def arm_candidates(rest, shoulder, wrist, hand_rot, pole, torso, swivels, twist_max=100.0, mats=False):
    out = _ARM_CANDIDATES(rest, shoulder, wrist, hand_rot, pole, torso, swivels, twist_max, mats)
    if HEAD["on"]:
        elbow, reach = elbows(rest, shoulder, wrist, pole, swivels)
        out["head"] = head_clearance(shoulder, elbow, reach, torso)
        out["pen"] = out["pen"] + HEAD["weight"] * out["head"]
    return out


b2.arm_candidates = arm_candidates


def left_power_grip(ctx):
    """Give the left hand the right hand's power-grip digits, mirrored hand-relative, for every later
    apply_pose; switch the left arm solve to the mirrored socket and straight wrist. Returns checks."""
    rig = ctx.rig
    pb = rig.pose.bones
    b1.apply_pose(ctx, b1.capture(rig))
    names = sorted(b2.DIGITS, key=lambda n: len(pb[n].parent_recursive))       # parents first
    hr, hl = pb["hand_r"].matrix.copy(), pb["hand_l"].matrix.copy()
    for n in names:
        m = pb[n[:-2] + "_l"]
        m.matrix = hl @ ML @ (hr.inverted() @ pb[n].matrix) @ ML
        bpy.context.view_layer.update()
        m.location = Vector()
        bpy.context.view_layer.update()
    digits = {n[:-2] + "_l": pb[n[:-2] + "_l"].rotation_quaternion.copy() for n in names}
    for n, q in digits.items():
        ctx.finger_pose[n] = q.copy()
    b1.apply_pose(ctx, b1.capture(rig))
    worst = 0.0                              # every finger head on its hand: left against mirrored right
    for n in names + [f"{f}_04_leaf_r" for f in ("index", "middle", "ring", "pinky", "thumb")]:
        a = ML3 @ (hr.inverted() @ pb[n].head)
        b = hl.inverted() @ pb[n[:-2] + "_l"].head
        worst = max(worst, (a - b).length)
    LEFT.update(power=True, digits=digits, straight=straight_left(rig))
    return {"frame_mirror_mm": mirror_check(rig), "finger_heads_mirror_mm": round(worst * 1000, 2)}


def knuckle_deg(ctx, side, axis):
    """Angle between side's index-to-pinky knuckle row and the haft axis (deg, 0 = parallel)."""
    mw = ctx.rig.matrix_world
    a, b = (mw @ ctx.rig.pose.bones[n].head for n in KNUCKLES[side])
    d = math.degrees((b - a).angle(Vector(axis)))
    return abs(min(d, 180.0 - d))


def socket_world(ctx, side):
    return ctx.rig.matrix_world @ ctx.rig.pose.bones[f"hand_{side}"].matrix @ b2.palm_socket(side)


# --------------------------------------------------------------------------- props

def material(name, color, metallic=0.0, roughness=0.6):
    """An outfit material when the blend has it (the Hoplite's look), else a plain new one."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.diffuse_color = color
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = color
            bsdf.inputs["Metallic"].default_value = metallic
            bsdf.inputs["Roughness"].default_value = roughness
    return mat


def mesh_object(ctx, name, verts, faces, mats, face_mats):
    me = bpy.data.meshes.new(name + "_Mesh")
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    for m in mats:
        me.materials.append(m)
    for poly, mi in zip(me.polygons, face_mats):
        poly.material_index = mi
    for poly in me.polygons:
        poly.use_smooth = False
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    return link_mesh(ctx, name, me)


def link_mesh(ctx, name, me):
    obj = bpy.data.objects.new(name, me)
    ctx.scene.collection.objects.link(obj)
    obj.parent = ctx.rig                       # under the rig: framed and rendered with the body
    ctx.meshes.append(obj)
    return obj


def ring_points(center, radius, n, axis_u, axis_v):
    return [center + radius * (axis_u * math.cos(2 * math.pi * i / n) + axis_v * math.sin(2 * math.pi * i / n))
            for i in range(n)]


class MeshBuilder:
    def __init__(self):
        self.v, self.f, self.m = [], [], []

    def tube(self, z0, z1, r0, r1, mat, n=10, center=(0.0, 0.0)):
        """A capped tube along local Z."""
        c0, c1 = Vector((center[0], center[1], z0)), Vector((center[0], center[1], z1))
        a = len(self.v)
        self.v += ring_points(c0, r0, n, Vector((1, 0, 0)), Vector((0, 1, 0)))
        self.v += ring_points(c1, r1, n, Vector((1, 0, 0)), Vector((0, 1, 0)))
        for i in range(n):
            j = (i + 1) % n
            self.f.append((a + i, a + j, a + n + j, a + n + i))
            self.m.append(mat)
        self.f.append(tuple(a + i for i in reversed(range(n))))
        self.m.append(mat)
        self.f.append(tuple(a + n + i for i in range(n)))
        self.m.append(mat)

    def box(self, x0, x1, y0, y1, z0, z1, mat):
        a = len(self.v)
        self.v += [Vector(p) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                                       (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
        for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            self.f.append(tuple(a + i for i in q))
            self.m.append(mat)

    def slab(self, outline, half, mat):
        """A flat plate: `outline` [(y, z), ...] counter-clockwise in the local YZ plane, `half` thick
        on each side of it along X."""
        a = len(self.v)
        n = len(outline)
        self.v += [Vector((-half, y, z)) for y, z in outline] + [Vector((half, y, z)) for y, z in outline]
        self.f.append(tuple(a + i for i in reversed(range(n))))
        self.m.append(mat)
        self.f.append(tuple(a + n + i for i in range(n)))
        self.m.append(mat)
        for i in range(n):
            j = (i + 1) % n
            self.f.append((a + i, a + j, a + n + j, a + n + i))
            self.m.append(mat)


# Danish axe: haft length, the guard's grip places (m above the butt: held like a polearm, the right fist close
# under the head; var_danish_axe.KEYS gives the blows' own), blade outline (y toward the edge, z along the haft)
AXE = {"haft": 1.38, "radius": 0.0175, "grip_l": 0.50, "grip_r": 0.92,
       "eye": (-0.052, 0.042), "head_z": 1.33}


def build_danish_axe(ctx, name="Varangian_B3_Danish_Axe"):
    """The procedural Danish axe: long haft and a broad crescent blade (edge 0.30 m, horn to horn), slightly
    oversized for the sprite scale. Object space: origin at the butt, +Z up the haft, +Y the edge's direction."""
    wood = material("spear_wood", (0.36, 0.22, 0.11, 1.0))
    iron = material("spear_iron", (0.62, 0.64, 0.66, 1.0), metallic=0.8, roughness=0.35)
    mb = MeshBuilder()
    mb.tube(0.0, AXE["haft"], AXE["radius"] * 1.05, AXE["radius"] * 0.95, 0, n=10)
    zh = AXE["head_z"]
    e0, e1 = AXE["eye"]
    mb.box(-0.024, 0.024, -0.03, 0.028, zh + e0, zh + e1, 1)        # the eye round the haft
    outline = [(0.02, zh + 0.035), (0.07, zh + 0.03), (0.135, zh + 0.052), (0.205, zh + 0.09),
               (0.228, zh + 0.035), (0.238, zh - 0.045), (0.228, zh - 0.125), (0.198, zh - 0.205),
               (0.152, zh - 0.168), (0.098, zh - 0.105), (0.055, zh - 0.062), (0.02, zh - 0.048)]
    mb.slab(outline, 0.0065, 1)
    return mesh_object(ctx, name, mb.v, mb.f, [wood, iron], mb.m)


SHIELD_BACK = {"radius": 0.43, "thick": 0.022, "boss": 0.075}
SHIELD_RIM = 0.006       # the procedural rim band stands this far outside the board (gear_models.SHIELD_RIM)


def build_round_shield(ctx, name="Varangian_B3_Round_Shield", radius=None):
    """The procedural large round shield (0.86 m across unless `radius` is given): board, iron rim and boss.
    Object space: origin at the board's centre, +Y out of the face (the boss side), +Z the board's up."""
    wood = material("shield_back_wood", (0.40, 0.26, 0.14, 1.0))
    rim = material("shield_rim", (0.45, 0.45, 0.46, 1.0), metallic=0.7)
    boss = material("shield_boss_iron", (0.55, 0.56, 0.58, 1.0), metallic=0.8)
    mb = MeshBuilder()
    r, t, n = radius or SHIELD_BACK["radius"], SHIELD_BACK["thick"], 40
    ax, az = Vector((1.0, 0.0, 0.0)), Vector((0.0, 0.0, 1.0))
    a = len(mb.v)
    mb.v += ring_points(Vector((0.0, t / 2, 0.0)), r, n, ax, az) + ring_points(Vector((0.0, -t / 2, 0.0)), r, n, ax, az)
    mb.f.append(tuple(a + i for i in range(n)))
    mb.m.append(0)
    mb.f.append(tuple(a + n + i for i in reversed(range(n))))
    mb.m.append(0)
    for i in range(n):
        j = (i + 1) % n
        mb.f.append((a + j, a + i, a + n + i, a + n + j))
        mb.m.append(1)
    # rim band, slightly proud of both faces
    a = len(mb.v)
    ro, ri = r + SHIELD_RIM, r - 0.022
    for y in (t / 2 + 0.006, -t / 2 - 0.006):
        mb.v += ring_points(Vector((0.0, y, 0.0)), ro, n, ax, az) + ring_points(Vector((0.0, y, 0.0)), ri, n, ax, az)
    for i in range(n):
        j = (i + 1) % n
        for off in (0, 2 * n):            # front and back faces of the band
            o, q = a + off, a + off + n
            face = (o + i, o + j, q + j, q + i) if off == 0 else (o + j, o + i, q + i, q + j)
            mb.f.append(face)
            mb.m.append(1)
        mb.f.append((a + j, a + i, a + 2 * n + i, a + 2 * n + j))   # outer wall
        mb.m.append(1)
    # boss: a low dome on the face
    a = len(mb.v)
    rings = [(SHIELD_BACK["boss"], 0.0), (SHIELD_BACK["boss"] * 0.85, 0.035), (SHIELD_BACK["boss"] * 0.5, 0.06)]
    for rr, h in rings:
        mb.v += ring_points(Vector((0.0, t / 2 + h, 0.0)), rr, 16, ax, az)
    top = len(mb.v)
    mb.v.append(Vector((0.0, t / 2 + 0.068, 0.0)))
    for k in range(len(rings) - 1):
        for i in range(16):
            j = (i + 1) % 16
            mb.f.append((a + 16 * k + i, a + 16 * k + j, a + 16 * (k + 1) + j, a + 16 * (k + 1) + i))
            mb.m.append(2)
    for i in range(16):
        j = (i + 1) % 16
        mb.f.append((a + 32 + i, a + 32 + j, top))
        mb.m.append(2)
    return mesh_object(ctx, name, mb.v, mb.f, [wood, rim, boss], mb.m)


SWORD = {"blade": 0.84, "base": 0.056, "tip_w": 0.034, "grip": (-0.055, 0.045), "guard_z": 0.045}


def build_sword(ctx, name="Varangian_B3_Sword"):
    """The procedural sword: a broad double-edged sword of the period (blade 0.84 m, 5.6 cm at the guard), a straight crossguard
    and a lobed pommel, the blade a little thick so it reads at sprite scale. Object space: origin at the
    fist's grip socket (mid-grip), +Z to the tip, +Y across the blade (an edge's direction)."""
    steel = material("spear_iron", (0.62, 0.64, 0.66, 1.0), metallic=0.8, roughness=0.35)
    leather = material("belt_leather", (0.24, 0.15, 0.08, 1.0))
    iron = material("shield_boss_iron", (0.55, 0.56, 0.58, 1.0), metallic=0.8)
    mb = MeshBuilder()
    g0, g1 = SWORD["grip"]
    mb.tube(g0, g1, 0.0165, 0.0155, 1, n=10)
    gz = SWORD["guard_z"]
    mb.box(-0.013, 0.013, -0.095, 0.095, gz, gz + 0.022, 2)
    mb.box(-0.017, 0.017, -0.032, 0.032, g0 - 0.042, g0, 2)
    z0, L, w0, w1 = gz + 0.022, SWORD["blade"], SWORD["base"] / 2, SWORD["tip_w"] / 2
    outline = [(-w0, z0), (w0, z0), (w1, z0 + L - 0.09), (0.0, z0 + L), (-w1, z0 + L - 0.09)]
    mb.slab([(y, z) for y, z in outline], 0.0045, 0)
    return mesh_object(ctx, name, mb.v, mb.f, [steel, leather, iron], mb.m)


HAND_AXE = {"haft": 0.78, "radius": 0.016, "grip": 0.11, "head_z": 0.70}


def build_hand_axe(ctx, name="Varangian_B3_Hand_Axe"):
    """The procedural one-handed bearded axe: a 0.78 m haft and a bearded head (edge 0.19 m, horn to beard), slightly
    oversized for the sprite scale. Object space: origin at the fist's grip socket, 0.11 m above the butt,
    +Z up the haft, +Y the edge's direction."""
    wood = material("spear_wood", (0.36, 0.22, 0.11, 1.0))
    iron = material("spear_iron", (0.62, 0.64, 0.66, 1.0), metallic=0.8, roughness=0.35)
    mb = MeshBuilder()
    g = HAND_AXE["grip"]
    mb.tube(-g, HAND_AXE["haft"] - g, HAND_AXE["radius"] * 1.05, HAND_AXE["radius"] * 0.95, 0, n=10)
    mb.tube(-g - 0.012, -g + 0.008, HAND_AXE["radius"] * 1.35, HAND_AXE["radius"] * 1.35, 0, n=10)   # butt knob
    zh = HAND_AXE["head_z"] - g
    mb.box(-0.021, 0.021, -0.026, 0.024, zh - 0.045, zh + 0.035, 1)
    outline = [(0.018, zh + 0.030), (0.06, zh + 0.028), (0.105, zh + 0.045), (0.148, zh + 0.070),
               (0.162, zh + 0.030), (0.166, zh - 0.030), (0.155, zh - 0.085), (0.130, zh - 0.125),
               (0.098, zh - 0.098), (0.062, zh - 0.062), (0.035, zh - 0.042), (0.018, zh - 0.040)]
    mb.slab(outline, 0.006, 1)
    return mesh_object(ctx, name, mb.v, mb.f, [wood, iron], mb.m)


# --------------------------------------------------------------------------- downloaded models

# The downloaded models stay out of git (the shield's CGTrader licence forbids passing it on): their prepared
# meshes live only in the git-ignored gear/_source/prepared/ and must never reach a committed .blend, so
# strip_models() runs before any save.
GEAR_DIR = HERE.parent / "gear"
sys.path.insert(0, str(GEAR_DIR))
import gear_models  # noqa: E402  (the models' loader, shared with the in-game atlas renderer)

MODEL_FILES, GEAR, model_mesh = gear_models.FILES, gear_models.GEAR, gear_models.model_mesh
PROCEDURAL = {"hand_axe": build_hand_axe, "danish_axe": build_danish_axe, "sword": build_sword,
              "round_shield": build_round_shield}
# the earlier names of the procedural builders (the Icon Bearer's spathion is build_sword_procedural)
build_hand_axe_procedural, build_danish_axe_procedural = build_hand_axe, build_danish_axe
build_sword_procedural, build_round_shield_procedural = build_sword, build_round_shield
_SWAPPED = {}


def varangian_gear(ctx, key, name, radius=None):
    """The Varangian's own loadouts only: the downloaded model `key` (hand_axe, danish_axe, sword, round_shield,
    the shield scaled to the board `radius`) on a new object, or the procedural prop with GEAR["source"]
    "procedural". No other unit asks for these, so the models never reach another unit's renders."""
    shield = key == "round_shield"
    if GEAR["source"] == "model":
        return link_mesh(ctx, name, model_mesh(key, (radius or SHIELD_BACK["radius"]) if shield else None))
    return PROCEDURAL[key](ctx, name, **({"radius": radius} if shield else {}))


def varangian_danish_axe(ctx, name="Varangian_B3_Danish_Axe"):
    """Taylor's axe, 1.38 m overall, its haft round and about 31 mm across where the fists hold it (the procedural
    axe's frame: origin at the butt, +Z up the haft, +Y the edge's direction)."""
    return varangian_gear(ctx, "danish_axe", name)


def varangian_round_shield(ctx, name="Varangian_B3_Round_Shield", radius=None):
    """The Viking Shield, its rim's outer edge where the procedural shield's is (its frame: origin at the board's
    centre, +Y out of the face, +Z the board's up)."""
    return varangian_gear(ctx, "round_shield", name, radius)


def varangian_sword(ctx, name="Varangian_B3_Sword"):
    """The Viking sword, 0.98 m overall, its grip about 31 mm across where the fist holds it (the procedural
    sword's frame: origin at the fist's grip socket, 4.5 cm below the guard, +Z to the tip, +Y across the
    blade)."""
    return varangian_gear(ctx, "sword", name)


def varangian_hand_axe(ctx, name="Varangian_B3_Hand_Axe"):
    """Cyril43's axe, 0.78 m overall, its grip about 31 mm across where the fist holds it (the procedural axe's
    frame: origin at the fist's grip socket, 0.11 m above the butt, +Z up the haft, +Y the edge's direction)."""
    return varangian_gear(ctx, "hand_axe", name)


def use_model(obj, key, radius=None):
    """Give an existing prop (one saved with the procedural mesh, e.g. in Varangian_Core.blend) the model's
    mesh; strip_models() puts the saved mesh back."""
    if "gear_model" not in obj.data:
        _SWAPPED[obj.name] = obj.data
    obj.data = model_mesh(key, radius)
    return obj


def strip_models(ctx):
    """Before saving a .blend: every prop on a model mesh goes back to its procedural mesh (the one it was
    saved with, or a new one), then the models' meshes, materials and images leave bpy.data, and the helmet and
    mail take off their render-time steel (varangian_look)."""
    for obj in list(bpy.data.objects):
        if obj.type != "MESH" or "gear_model" not in obj.data:
            continue
        me = _SWAPPED.pop(obj.name, None)
        if me is None:
            key = obj.data["gear_model"]
            args = {"radius": obj.data.get("gear_radius", obj.data["gear_reference_radius"])} if key == "round_shield" else {}
            tmp = PROCEDURAL[key](ctx, obj.name + "_Procedural", **args)
            me = tmp.data
            ctx.meshes.remove(tmp)
            bpy.data.objects.remove(tmp)
            me.name = obj.name + "_Mesh"
        obj.data = me
    for blocks in (bpy.data.meshes, bpy.data.materials, bpy.data.images):
        for block in [b for b in blocks if "gear_model" in b]:
            blocks.remove(block)
    gear_models.clear()
    gear_models.plain_look()             # the helmet and mail keep their own values in the saved file


def varangian_look():
    """The Varangian's own builders only (no other unit that imports this module calls it): the helmet and the
    mail as polished steel (gear_models.steel_look), and the review renders' Workbench with its specular highlight
    on, which is what shows metal there (b1.setup_render wrapped, in this process), every other material's display
    values following its own Cycles look so cloth and skin stay matte (gear_models.review_look). Returns the steel
    parts' own values."""
    if not getattr(b1.setup_render, "varangian_specular", False):
        plain = b1.setup_render

        def setup_render(ctx, transparent=True):
            plain(ctx, transparent)
            ctx.scene.display.shading.show_specular_highlight = True

        setup_render.varangian_specular = True
        b1.setup_render = setup_render
    steel = gear_models.steel_look()
    gear_models.review_look()
    return steel


SHIELD_ON_ARM = 0.055    # m from the forearm strap's centre to the board's centre, along the board's face


def shield_on_arm(ctx, pose, center, front, up):
    """The left forearm strapped behind a round shield (b2.place_shield: the strap's centre at `center`,
    the board facing `front`, its top toward `up`). Returns (pose, report, the board's world frame)."""
    pose, rep = b2.place_shield(ctx, pose, center, front, up)
    board = b2.strap_world(ctx) @ Matrix.Translation((0.0, SHIELD_ON_ARM, 0.0))
    return pose, rep, board


# --------------------------------------------------------------------------- the body

class Body:
    """The canonical staggered stance, upright to the approved guard idle's chest, and per-phase edits."""

    def __init__(self, ctx, refs):
        self.ctx, self.refs = ctx, refs
        stance = refs["stance_pose"]
        pres, self.upright = b1.upright_full(ctx, stance, refs["chain_rot"])
        self.base = {n: ((pres[n] @ q) if n in pres else q.copy(), l.copy()) for n, (q, l) in stance.items()}
        b1.apply_pose(ctx, self.base)
        pb, mw = ctx.rig.pose.bones, ctx.rig.matrix_world
        self.ankle = {s: mw @ pb[f"foot_{s}"].head for s in "lr"}
        self.foot_rot = {s: pb[f"foot_{s}"].matrix.to_quaternion() for s in "lr"}
        self.tilt0 = refs["tilt_targets"]["spine_03"]
        self.gaze0 = refs["gaze_target"]

    def pose(self, P):
        """P: pelvis (fwd, right, up) m; hip_yaw and chest_yaw deg (+ turns to his left, bringing the right
        hip or shoulder forward); chest_pitch deg (+ forward, from the approved chest); side deg (+ bends
        the chest toward his left); head_keep (share of the turn the head gives back, default 0.85);
        gaze deg; feet {side: (fwd, right, up[, yaw deg])} from the stance; shrug {side: m}."""
        ctx, rig = self.ctx, self.ctx.rig
        pb = rig.pose.bones
        b1.apply_pose(ctx, self.base)
        to_rig = rig.matrix_world.inverted().to_3x3()
        pb["pelvis"].matrix = Matrix.Translation(to_rig @ uvec(*P.get("pelvis", (0.0, 0.0, 0.0)))) @ pb["pelvis"].matrix
        bpy.context.view_layer.update()
        if P.get("hip_yaw"):
            b1.rotate_local(rig, "pelvis", b1.UP, math.radians(P["hip_yaw"]))
        pose = b2.set_chest_pitch(ctx, b1.capture(rig), self.tilt0 + P.get("chest_pitch", 0.0), None)
        if P.get("chest_yaw"):
            pose = b1.set_twist(ctx, pose, P["chest_yaw"])
        b1.apply_pose(ctx, pose)
        if P.get("side"):
            for b, w in zip(("spine_01", "spine_02", "spine_03"), (0.3, 0.35, 0.35)):
                b1.rotate_local(rig, b, FRONT, -math.radians(P["side"]) * w)
        turn = math.radians(P.get("hip_yaw", 0.0) + P.get("chest_yaw", 0.0)) * P.get("head_keep", 0.85)
        for b, w in (("neck_01", 0.5), ("Head", 0.5)):
            b1.rotate_local(rig, b, b1.UP, -turn * w)
        for s, dz in P.get("shrug", {}).items():
            up_b = pb[f"upperarm_{s}"]
            b1.aim(rig, f"clavicle_{s}", up_b.head.copy(), up_b.head + to_rig @ Vector((0.0, 0.0, dz)))
        pose = b1.set_gaze(ctx, b1.capture(rig), self.gaze0 + P.get("gaze", 0.0))
        b1.apply_pose(ctx, pose)
        short = 0.0
        for s in "lr":
            step = P.get("feet", {}).get(s)
            target = self.ankle[s] + (uvec(*step[:3]) if step else Vector())
            rot = self.foot_rot[s]
            if step and len(step) > 3:
                rot = Quaternion(b1.UP, math.radians(step[3])) @ rot
            short = max(short, b1.solve_leg(ctx, s, target, rot))
        return b1.capture(rig), round(short * 1000, 1)


# --------------------------------------------------------------------------- weapon-led two-hand solve

def hold_left(ctx, pose, grip_world, axis, pole, pole_weight=0.15):
    """Left hand on the haft (roll free), elbow toward pole; applies the arm. Returns a report."""
    b1.apply_pose(ctx, pose)
    a = Vector(axis).normalized()
    ref = UP if abs(a.z) < 0.9 else FRONT
    frame = b2.strap_frame(grip_world, (ref - a * ref.dot(a)).normalized(), a)   # +Z along the haft
    best = b2.shaft_hand(ctx, "l", frame, pole, rolls=range(-180, 180, 10), swivels=range(-180, 180, 6),
                         pole_weight=pole_weight, limit=b2.WRIST_LIMIT - 0.5)
    b2.apply_arm(ctx, "l", best)
    return {"roll_deg": round(float(best["roll"]), 1), "swivel_deg": round(float(best["swivel"]), 1),
            "twist_deg": round(float(best["twist"]), 1), "wrist_deg": round(b2.wrist_bend(ctx, "l"), 2),
            "pen": round(float(best["pen"]), 3), "short_mm": round(float(best["short"]) * 1000, 1)}


FIST = b2.L(b2.PALM).to_3x3().inverted() @ Vector((0.0, 1.0, 0.0))    # the right fist's front, socket frame
FIST_XY = np.array([FIST.x, FIST.y, 0.0]) / math.hypot(FIST.x, FIST.y)
EDGE = {"roll": 0.0}      # the blade's edge: the fist's front turned this far (deg) about the haft


def edge_local():
    """The blade edge's direction in the right palm socket's frame (square to the haft)."""
    r = math.radians(EDGE["roll"])
    x, y = FIST_XY[0], FIST_XY[1]
    return np.array([x * math.cos(r) - y * math.sin(r), x * math.sin(r) + y * math.cos(r), 0.0])


TORSO_HALF = (0.20, 0.19)   # b2's torso model (0.18, 0.16) widened for the lamellar coat


def body_clearance(ctx, pts_arm, thigh_r=0.10, hip_r=0.23):
    """How deep points (..., k, 3; armature space) sit in the torso or head (b2's model), in either
    thigh (a capsule from hip to knee, radius thigh_r) or in the coat's flare round either hip (a sphere
    of hip_r on the hip joint), summed over k."""
    pen = b2._np_clearance(b2.torso_frame(ctx), pts_arm, half=TORSO_HALF)
    pb = ctx.rig.pose.bones
    for s in "lr":
        a, b = np.array(pb[f"thigh_{s}"].head), np.array(pb[f"calf_{s}"].head)
        ab = b - a
        t = np.clip(((pts_arm - a) @ ab) / float(ab @ ab), 0.0, 1.0)
        d = np.linalg.norm(pts_arm - (a + t[..., None] * ab), axis=-1)
        pen = pen + np.maximum(0.0, 1.0 - d / thigh_r).sum(axis=-1)
        pen = pen + np.maximum(0.0, 1.0 - np.linalg.norm(pts_arm - a, axis=-1) / hip_r).sum(axis=-1)
    return pen


def two_hand_cost(ctx, pose, grip, axis0, edge0, pole_r, pole_l, gap, reach=(0.0, 1.0), window=12.0, step=3.0,
                  axis_weight=0.6, edge_weight=0.25, left_weight=1.0, clear_weight=300.0, pole_weight=0.15,
                  twist_r=(-70.0, 70.0)):
    """hold_two_hand's search only (nothing applied): the best combined cost for this grip point."""
    b1.apply_pose(ctx, pose)
    a0 = Vector(axis0).normalized()
    axes, devs, _offs = b2.axis_window(a0, (-window, window), (-window, window), step)
    inv = ctx.rig.matrix_world.inverted()
    g = np.array(list(grip))
    ts = np.linspace(reach[0], reach[1], 12)
    pts = g[None, None, :] + ts[None, :, None] * axes[:, None, :]
    clear = body_clearance(ctx, pts @ np.array(inv.to_3x3()).T + np.array(inv.translation))
    rolls_l = np.arange(-180.0, 180.0, 15.0)
    left_cost = np.zeros(len(axes))
    for k, a in enumerate(axes if gap is not None else []):
        rots = b2.shaft_frames(a[None, :], rolls_l).reshape(-1, 3, 3)
        _n, val = b2.shaft_search(ctx, "l", g - gap * a, rots, pole_l, np.arange(-180.0, 180.0, 10.0),
                                  pole_weight=pole_weight, limit=b2.WRIST_LIMIT - 0.5)
        left_cost[k] = val["cost"]
    rolls = np.arange(-180.0, 180.0, 15.0)
    rots = b2.shaft_frames(axes, rolls)
    front = rots @ edge_local()
    e = np.array(list(Vector(edge0).normalized()))
    e_perp = e[None, :] - axes * (axes @ e)[:, None]
    e_perp /= np.maximum(np.linalg.norm(e_perp, axis=1, keepdims=True), 1e-9)
    edge_dev = np.degrees(np.arccos(np.clip(np.einsum("krj,kj->kr", front, e_perp), -1.0, 1.0)))
    extra = (axis_weight * devs[:, None] + edge_weight * edge_dev + left_weight * left_cost[:, None]
             + clear_weight * clear[:, None])
    _n, val = b2.shaft_search(ctx, "r", grip, rots.reshape(-1, 3, 3), pole_r, np.arange(-180.0, 180.0, 6.0),
                              extra=extra.reshape(-1), twist_max=90.0, pole_weight=pole_weight,
                              limit=b2.WRIST_LIMIT - 0.5, twist_range=twist_r)
    return val["cost"]


def best_grip(ctx, pose, grip0, axis0, edge0, pole_r, pole_l, gap, reach, span=0.08, step=0.04, grip_weight=0.5,
              **kw):
    """The grip point near grip0 (a grid, `span` m each way at `step`) with the least two_hand_cost plus
    grip_weight per cm moved. Returns (grip, cost, cost at grip0)."""
    n = int(round(span / step))
    offs = step * np.arange(-n, n + 1)
    best, base = None, None
    for dx in offs:
        for dy in offs:
            for dz in offs:
                d = Vector((dx, dy, dz))
                c = two_hand_cost(ctx, pose, Vector(grip0) + d, axis0, edge0, pole_r, pole_l, gap, reach, **kw)
                c += grip_weight * d.length * 100.0
                if d.length < 1e-9:
                    base = c
                if best is None or c < best[1]:
                    best = (Vector(grip0) + d, c)
    return best[0], best[1], base


def hold_two_hand(ctx, pose, grip, axis0, edge0, pole_r, pole_l, gap, reach=(0.0, 1.0), window=12.0, step=3.0,
                  axis_weight=0.6, edge_weight=0.25, left_weight=1.0, clear_weight=300.0, pole_weight=0.15,
                  twist_r=(-70.0, 70.0)):
    """Joint two-hand solve on one haft. The right fist's grip point is `grip` (world); the haft runs
    through it within `window` deg (pitch and yaw) of axis0 (butt to head); the left fist holds it `gap`
    m nearer the butt. Over every haft direction and right-fist turn: the right arm's cost (b2.arm_cost:
    wrist, elbow pole, twist, body), axis_weight per deg off axis0, edge_weight per deg of the right fist's
    front (where the blade's edge points) off edge0, the best left arm's cost there, and clear_weight x
    how deep the haft (from reach[0] to reach[1] m along it, from the right grip) sits in the torso or
    head. With gap None it is the right fist alone (a one-handed weapon). Applies the right arm only (the
    caller then places the left). Returns (pose, report, axis)."""
    rig = ctx.rig
    b1.apply_pose(ctx, pose)
    a0 = Vector(axis0).normalized()
    axes, devs, _offs = b2.axis_window(a0, (-window, window), (-window, window), step)
    inv = rig.matrix_world.inverted()
    g = np.array(list(grip))
    ts = np.linspace(reach[0], reach[1], 12)
    pts = g[None, None, :] + ts[None, :, None] * axes[:, None, :]                      # (K, 12, 3) world
    pts_arm = pts @ np.array(inv.to_3x3()).T + np.array(inv.translation)
    clear = body_clearance(ctx, pts_arm)                                               # (K,)
    rolls_l = np.arange(-180.0, 180.0, 10.0)
    left_cost = np.zeros(len(axes))
    for k, a in enumerate(axes if gap is not None else []):
        rots = b2.shaft_frames(a[None, :], rolls_l).reshape(-1, 3, 3)
        _n, val = b2.shaft_search(ctx, "l", g - gap * a, rots, pole_l, np.arange(-180.0, 180.0, 6.0),
                                  pole_weight=pole_weight, limit=b2.WRIST_LIMIT - 0.5)
        left_cost[k] = val["cost"]
    rolls = np.arange(-180.0, 180.0, 10.0)
    rots = b2.shaft_frames(axes, rolls)                                                # (K, R, 3, 3)
    front = rots @ edge_local()                                                        # (K, R, 3)
    e = np.array(list(Vector(edge0).normalized()))
    e_perp = e[None, :] - axes * (axes @ e)[:, None]
    e_perp /= np.maximum(np.linalg.norm(e_perp, axis=1, keepdims=True), 1e-9)
    edge_dev = np.degrees(np.arccos(np.clip(np.einsum("krj,kj->kr", front, e_perp), -1.0, 1.0)))
    extra = (axis_weight * devs[:, None] + edge_weight * edge_dev + left_weight * left_cost[:, None]
             + clear_weight * clear[:, None])
    sw = np.arange(-180.0, 180.0, 4.0)
    n, val = b2.shaft_search(ctx, "r", grip, rots.reshape(-1, 3, 3), pole_r, sw, extra=extra.reshape(-1),
                             twist_max=90.0, pole_weight=pole_weight, limit=b2.WRIST_LIMIT - 0.5,
                             twist_range=twist_r)
    k, r = divmod(n, len(rolls))
    # refine the fist's turn and the elbow swivel on the chosen haft
    rolls2 = rolls[r] + np.arange(-10.0, 10.1, 2.0)
    rots2 = b2.shaft_frames(axes[k:k + 1], rolls2).reshape(-1, 3, 3)
    front2 = rots2 @ edge_local()
    dev2 = np.degrees(np.arccos(np.clip(front2 @ e_perp[k], -1.0, 1.0)))
    n2, val = b2.shaft_search(ctx, "r", grip, rots2, pole_r, b2._wrap(np.arange(val["swivel"] - 6.0, val["swivel"] + 6.1, 1.0)),
                              extra=edge_weight * dev2, twist_max=90.0, pole_weight=pole_weight,
                              limit=b2.WRIST_LIMIT - 0.5, twist_range=twist_r)
    b2.apply_arm(ctx, "r", val)
    axis = Vector(axes[k])
    rep_r = {"axis_off_deg": round(float(devs[k]), 1), "edge_off_deg": round(float(dev2[n2]), 1),
             "wrist_deg": round(b2.wrist_bend(ctx, "r"), 2), "swivel_deg": round(float(val["swivel"]), 1),
             "twist_deg": round(float(val["twist"]), 1), "pen": round(float(val["pen"]), 3),
             "short_mm": round(float(val["short"]) * 1000, 1), "haft_in_body": round(float(clear[k]), 3)}
    return b1.capture(rig), rep_r, axis


ARM_BONES = ("upperarm_r", "lowerarm_r", "hand_r", "upperarm_l", "lowerarm_l", "hand_l")


def arms_between(pose, key_a, key_b, t):
    """`pose` with both arms' local rotations slerped from key_a to key_b (an in-between's arms move on
    the keys' own arcs: no new solve, so no elbow can flip between neighbours)."""
    out = dict(pose)
    for n in ARM_BONES:
        qa, qb = key_a[n][0], key_b[n][0]
        if qa.dot(qb) < 0.0:
            qb = -qb
        out[n] = (qa.slerp(qb, t), pose[n][1].copy())
    return out


def elbow_poles(ctx, pose):
    """Where each elbow points in `pose`: its offset from the shoulder-to-wrist line (world)."""
    b1.apply_pose(ctx, pose)
    pb, mw = ctx.rig.pose.bones, ctx.rig.matrix_world
    out = {}
    for s in "lr":
        shoulder, elbow, wrist = (mw @ pb[f"{n}_{s}"].head for n in ("upperarm", "lowerarm", "hand"))
        line = (wrist - shoulder).normalized()
        out[s] = ((elbow - shoulder) - line * (elbow - shoulder).dot(line)).normalized()
    return out


def haft_frame(butt, axis, edge):
    """Weapon world frame: origin at the butt, +Z along axis, +Y the edge made square to it."""
    z = Vector(axis).normalized()
    y = Vector(edge) - z * Vector(edge).dot(z)
    y.normalize()
    x = y.cross(z)
    return Matrix.Translation(butt) @ Matrix((x, y, z)).transposed().to_4x4()


def right_edge(ctx, axis):
    """Where the blade's edge points: the right fist's front (hand +Y) made square to the haft, turned
    EDGE["roll"] about it."""
    sock = socket_world(ctx, "r").to_3x3().normalized()
    f = sock @ Vector(tuple(edge_local()))
    a = Vector(axis).normalized()
    return (f - a * f.dot(a)).normalized()


# --------------------------------------------------------------------------- key poses and in-betweens

def lerp(a, b, t):
    return a + (b - a) * t


def mix_body(pa, pb, t, step_lift=0.06):
    """Body.pose parameters mixed at share t; a foot that travels more than 5 cm rises step_lift on the way."""
    out = {}
    for k in set(pa) | set(pb):
        if k in ("feet", "shrug"):
            continue
        va, vb = pa.get(k, 0.0 if k != "pelvis" else (0.0, 0.0, 0.0)), pb.get(k, 0.0 if k != "pelvis" else (0.0, 0.0, 0.0))
        out[k] = tuple(lerp(x, y, t) for x, y in zip(va, vb)) if isinstance(va, tuple) else lerp(va, vb, t)
    feet = {}
    for s in "lr":
        fa, fb = Vector(pa.get("feet", {}).get(s, (0.0, 0.0, 0.0))), Vector(pb.get("feet", {}).get(s, (0.0, 0.0, 0.0)))
        f = fa.lerp(fb, t)
        if (fb - fa).xy.length > 0.05:                  # a step: the foot rises and falls on the way
            f.z += step_lift * math.sin(math.pi * t)
        if f.length > 1e-6:
            feet[s] = tuple(f)
    if feet:
        out["feet"] = feet
    shrug = {s: lerp(pa.get("shrug", {}).get(s, 0.0), pb.get("shrug", {}).get(s, 0.0), t) for s in "lr"}
    if any(abs(v) > 1e-6 for v in shrug.values()):
        out["shrug"] = shrug
    return out


def frame_q(axis, edge):
    """Rotation of a weapon frame with +Z along `axis` and +Y the `edge` (unit axes: fwd, right, up)."""
    return haft_frame(Vector(), uvec(*axis), uvec(*edge)).to_quaternion()


def arc(a, b, t):
    """Slerp of the directions, lerp of the lengths: a grip travels on an arc round the shoulder."""
    a, b = Vector(a), Vector(b)
    d = a.normalized().slerp(b.normalized(), t) if a.normalized().dot(b.normalized()) > -0.99 else a.lerp(b, t).normalized()
    return d * lerp(a.length, b.length, t)


# --------------------------------------------------------------------------- checks

def planted_drift(ctx, poses, side, phases):
    """Largest spread (mm) of side's ankle on the ground over the given phases (1-based)."""
    mw = ctx.rig.matrix_world
    pts = []
    for k in phases:
        b1.apply_pose(ctx, poses[k - 1])
        pts.append((mw @ ctx.rig.pose.bones[f"foot_{side}"].head).xy)
    return round(max((p - q).length for p in pts for q in pts) * 1000, 1)


def table_steps(ctx, poses, points, table):
    """Each table step (and the wrap to phase 1): the largest body-joint move and the move of a weapon
    point (`points`, world, one per phase), in game px."""
    j = {k: b1.joints(ctx, poses[k - 1]) for k in range(1, len(poses) + 1)}
    out = {}
    seq = table + [1]
    for a, b in zip(seq, seq[1:]):
        if a != b:
            out[f"{a}-{b}"] = (round(float(np.linalg.norm(j[a] - j[b], axis=1).max()) * PPM_GAME, 1),
                               round((points[a - 1] - points[b - 1]).length * PPM_GAME, 1))
    return out


# --------------------------------------------------------------------------- output

def render_block(ctx, state, poses, labels, tag, heading, hook, views=("3q", "g1", "g3")):
    """b1.render_views at the game scale, `hook(i)` placing the props of pose i."""
    block = b1.render_views(ctx, state, poses, labels, views=views, tag=tag, ppm={"g1": PPM_GAME, "g3": PPM_GAME},
                            hook=hook)
    block["heading"] = heading
    return block


def write_manifest(state, part, blocks, title, notes, per_row=12):
    """_work/<state>/<part>.json for var_sheet.py."""
    path = WORK / state / f"{part}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"state": state, "blocks": blocks, "title": title, "notes": notes,
                                "per_row": per_row}, indent=1), encoding="utf-8")
    return path


# --------------------------------------------------------------------------- body contact checks

def visible_body(ctx):
    return [o for o in ctx.skinned if not o.hide_render] + [ctx.props[b1.HELMET]]


def tree(obj):
    co, tris = b1.ac.world_mesh(obj)
    return BVHTree.FromPolygons(co.tolist(), tris.tolist(), all_triangles=True), co


def overlaps(ctx, prop, skip=()):
    """Intersecting triangle pairs between a prop and each visible body part (not those in skip)."""
    out = {}
    for o in visible_body(ctx):
        if o.name in skip:
            continue
        n = b2.overlap_count(prop, o)
        if n:
            out[o.name] = n
    return out


def hand_masks(ctx):
    """The arms mesh's vertices per side (heaviest group a bone of that side) and per hand (hand or digit)."""
    arms = next(o for o in ctx.skinned if o.name == b2.ARMS_MESH)
    names = {g.index: g.name for g in arms.vertex_groups}
    heavy = [names.get(max(v.groups, key=lambda e: e.weight).group, "") if len(v.groups) else "" for v in arms.data.vertices]
    out = {}
    for s in "lr":
        out[f"arm_{s}"] = np.array([h.endswith(f"_{s}") for h in heavy])
        out[f"hand_{s}"] = np.array([h.endswith(f"_{s}") and (h.startswith("hand") or any(
            h.startswith(f) for f in ("index", "middle", "ring", "pinky", "thumb"))) for h in heavy])
    return arms, out


def min_distance(obj_a, points):
    t, _co = tree(obj_a)
    return min(t.find_nearest(Vector(p))[3] for p in points)


def save(state, actions, props, meta):
    """data/<state>.json: per action the frames, the body bones' local rotations (root and pelvis also
    locations), both hands' static power-grip digits, and each prop's matrix in armature space per frame."""
    DATA.mkdir(parents=True, exist_ok=True)
    body = {"schema": "varangian_b3_state/1", "state": state, "rig": b1.RIG, "base": OUTFIT.name,
            "finger_policy": "both hands: the B3 power grip (left mirrored), keyed unchanged in every frame",
            "digit_pose_wxyz": {n: [round(v, 9) for v in q] for n, q in {**b2.DIGITS, **LEFT["digits"]}.items()},
            "meta": meta, "actions": {}}
    for name, (frames, poses) in actions.items():
        rows = b1.pose_rows(poses)
        body["actions"][name] = {"frames": list(frames), **rows,
                                 "props_armature_space": {k: [[[round(v, 6) for v in row] for row in m] for m in seq]
                                                          for k, seq in props[name].items()}}
    path = DATA / f"{state}.json"
    path.write_text(json.dumps(body, indent=1), encoding="utf-8")
    print("## saved", path)
    return path

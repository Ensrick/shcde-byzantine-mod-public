"""Icon Bearer (hoplite-actions, art/NIGHT_SHIFT.md evening task): shared setup, props and the left arm.

The unit (DESIGN.md): a support unit carrying a holy icon into battle; equipment a Byzantine-style sword
(spathion) and the icon carried as a standard. It runs on the Bedouin healer carrier
(art/hoplite/CARRIER_BEDOUIN_HEALER.md), which has no melee, so the sword stays sheathed at his left hip in
every state. The icon standard is our own placeholder: a painted panel on a pole with a crossbar and a
cross finial, held upright in the left hand in the B3 power grip (mirrored).

Every builder opens the Icon Bearer's outfit, never saved: outfit_icon_bearer_brass.blend here (ib_outfit.py:
the Fire Siphoner's brass lamellar coat and helmet from Sol's recipe, fixed in our copy where the coat met
the body, his own hands; the author, 2026-09-26), which replaced Sol's cloth and cap
(art/outfits/outfit_icon_bearer.blend); coat_checks() counts what still meets the coat. The pose tools are
the Hoplite B3 and Varangian B3 kits (art/hoplite/actions/, art/varangian/b3/), used read only: no bytecode
is written beside them and their outputs point here.

The look (the author, 2026-09-27: every helmet metallic): setup() makes the brass helmet polished metal and the
coat's plates and shoulder guards softer metal (metal_look), and every review renders as the in-game sprites do,
Cycles with the sprite rig (setup_render, in b1's place), since b1's Workbench shows no metal as metal
(review/helmet_look.png).
"""

import json
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True                 # read-only use of the shared tools: write nothing beside them

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Quaternion, Vector  # noqa: E402

HERE = Path(__file__).resolve().parent         # art/icon_bearer
ART = HERE.parent
sys.path.insert(0, str(ART / "varangian" / "b3"))
import var_common as vc  # noqa: E402
from var_common import b1, b2, b3, uvec  # noqa: E402,F401

DATA, WORK, REVIEW = HERE / "data", HERE / "_work", HERE / "review"
b1.DATA, b1.WORK, b1.REVIEW = DATA, WORK, REVIEW
b2.DATA, b2.WORK = DATA, WORK
vc.DATA, vc.WORK, vc.REVIEW = DATA, WORK, REVIEW
OUTFIT = HERE / "outfit_icon_bearer_brass.blend"
PPM_GAME = vc.PPM_GAME

# the icon standard, object space: origin at the left fist's grip, +Z up the pole, the painted faces toward
# -Y (his forward when unturned) and +Y; 1.62 m from butt to finial, gripped 0.30 m above the butt
ICON = {"grip_z": 0.30, "pole_r": 0.021, "panel": (0.34, 0.44, 0.05), "panel_z": (0.74, 1.18), "finial": 0.14}
POLE_L = uvec(fwd=-0.3, right=-0.7, up=-1.0).normalized()      # the left elbow: down, out and back


# --------------------------------------------------------------------------- props

def disc(mb, cx, cz, y, radius, mat, n=16, thick=0.004):
    """A flat disc facing along Y (a thin tube along Y) centred at (cx, y, cz)."""
    a = len(mb.v)
    for yy in (y - thick / 2, y + thick / 2):
        mb.v += [Vector((cx + radius * math.cos(2 * math.pi * i / n), yy, cz + radius * math.sin(2 * math.pi * i / n)))
                 for i in range(n)]
    mb.f.append(tuple(a + i for i in range(n)))
    mb.m.append(mat)
    mb.f.append(tuple(a + n + i for i in reversed(range(n))))
    mb.m.append(mat)
    for i in range(n):
        j = (i + 1) % n
        mb.f.append((a + i, a + n + i, a + n + j, a + j))
        mb.m.append(mat)


def plate(mb, pts, y, mat, thick=0.004):
    """A flat plate facing along Y: outline [(x, z), ...] at depth y."""
    a, n = len(mb.v), len(pts)
    mb.v += [Vector((x, y - thick / 2, z)) for x, z in pts] + [Vector((x, y + thick / 2, z)) for x, z in pts]
    mb.f.append(tuple(a + i for i in range(n)))
    mb.m.append(mat)
    mb.f.append(tuple(a + n + i for i in reversed(range(n))))
    mb.m.append(mat)
    for i in range(n):
        j = (i + 1) % n
        mb.f.append((a + i, a + n + i, a + n + j, a + j))
        mb.m.append(mat)


def build_icon(ctx, name="IB_Icon_Standard"):
    """The icon standard: a wooden pole with an iron ferrule, a gold crossbar under a gold-framed panel
    painted on both faces (deep blue field, a gold halo round a face over a red robe) and a gold cross
    finial on the frame; readable at 57.37 px/m (the panel 0.34 x 0.44 m, about 20 x 25 px)."""
    wood = vc.material("IB_Pole_Wood", (0.36, 0.22, 0.11, 1.0))
    gold = vc.material("IB_Gold", (0.86, 0.64, 0.20, 1.0), metallic=0.8, roughness=0.35)
    iron = vc.material("IB_Iron", (0.45, 0.45, 0.47, 1.0), metallic=0.7)
    field = vc.material("IB_Icon_Field", (0.07, 0.13, 0.42, 1.0))
    skin = vc.material("IB_Icon_Face", (0.80, 0.60, 0.45, 1.0))
    robe = vc.material("IB_Icon_Robe", (0.52, 0.08, 0.08, 1.0))
    mb = vc.MeshBuilder()
    g, r = ICON["grip_z"], ICON["pole_r"]
    w, _h, t = ICON["panel"]
    z0, z1 = ICON["panel_z"]
    mb.tube(-g, z0 - 0.03, r * 1.05, r * 0.95, 0, n=10)                         # the pole up to the crossbar
    mb.tube(-g - 0.005, -g + 0.04, r * 1.25, r * 1.2, 2, n=10)                   # ferrule
    mb.box(-0.21, 0.21, -0.018, 0.018, z0 - 0.035, z0, 1)                        # crossbar under the panel
    b = 0.03                                                                    # the frame's border
    mb.box(-w / 2, w / 2, -t / 2, t / 2, z0, z0 + b, 1)
    mb.box(-w / 2, w / 2, -t / 2, t / 2, z1 - b, z1, 1)
    mb.box(-w / 2, -w / 2 + b, -t / 2, t / 2, z0 + b, z1 - b, 1)
    mb.box(w / 2 - b, w / 2, -t / 2, t / 2, z0 + b, z1 - b, 1)
    mb.box(-w / 2 + b, w / 2 - b, -t / 2 + 0.004, t / 2 - 0.004, z0 + b, z1 - b, 3)
    ft = z1 + ICON["finial"]                                                    # cross finial on the frame
    mb.box(-0.013, 0.013, -0.013, 0.013, z1, ft, 1)
    mb.box(-0.06, 0.06, -0.013, 0.013, ft - 0.055, ft - 0.03, 1)
    zc = (z0 + z1) / 2
    for side in (-1.0, 1.0):                                                    # both faces painted
        y = side * t / 2
        plate(mb, [(-0.10, z0 + b + 0.01), (0.10, z0 + b + 0.01), (0.065, zc + 0.02), (-0.065, zc + 0.02)],
              y, 5)
        disc(mb, 0.0, zc + 0.075, y + side * 0.004, 0.085, 1)
        disc(mb, 0.0, zc + 0.07, y + side * 0.008, 0.05, 4)
    return vc.mesh_object(ctx, name, mb.v, mb.f, [wood, gold, iron, field, skin, robe], mb.m)


def build_scabbard(ctx, name="IB_Scabbard"):
    """A plain leather scabbard for the spathion (its blade 0.07-0.91 m down the sword's +Z), iron chape."""
    leather = vc.material("IB_Scabbard_Leather", (0.20, 0.12, 0.07, 1.0))
    iron = vc.material("IB_Iron", (0.45, 0.45, 0.47, 1.0), metallic=0.7)
    mb = vc.MeshBuilder()
    L = vc.SWORD["blade"] + vc.SWORD["guard_z"] + 0.022
    mb.slab([(-0.038, 0.067), (0.038, 0.067), (0.029, L - 0.03), (0.0, L + 0.02), (-0.029, L - 0.03)], 0.012, 0)
    mb.box(-0.014, 0.014, -0.032, 0.032, L - 0.05, L + 0.025, 1)
    return vc.mesh_object(ctx, name, mb.v, mb.f, [leather, iron], mb.m)


# the sword's grip and blade direction standing: the hilt low and forward at the left hip, below and in front
# of the left elbow (which hangs at the side while the fist holds the icon), the blade 25 deg back and a
# little out, clear of the calf as the leg swings back in the run
SWORD_AT = {"grip": uvec(fwd=0.08, right=-0.22, up=0.88), "blade": uvec(fwd=-0.42, right=-0.13, up=-0.90)}


def attach_sword(ctx):
    """The spathion sheathed at his left hip, hilt forward of the hip, blade down and back; bone-parented to
    the pelvis on the current (standing) pose. The spathion is var_common's procedural sword, the one every
    state was built with, asked for by its procedural name so that no downloaded model can take its place
    (var_common's shared builders briefly returned the Varangian's downloaded models, ccfa671 to 4f856bd).
    Returns (sword, scabbard)."""
    frame = Matrix.Translation(SWORD_AT["grip"]) @ _frame_rot(SWORD_AT["blade"], uvec(fwd=1.0))
    out = []
    for obj in (vc.build_sword_procedural(ctx, "IB_Spathion"), build_scabbard(ctx)):
        obj.parent, obj.parent_type, obj.parent_bone = ctx.rig, "BONE", "pelvis"
        obj.matrix_parent_inverse = Matrix()
        pb = ctx.rig.pose.bones["pelvis"]
        tail = ctx.rig.matrix_world @ pb.matrix @ Matrix.Translation((0.0, pb.bone.length, 0.0))
        obj.matrix_basis = tail.inverted() @ frame
        out.append(obj)
    bpy.context.view_layer.update()
    return out


def _frame_rot(z, y_hint):
    z = Vector(z).normalized()
    y = (Vector(y_hint) - z * Vector(y_hint).dot(z)).normalized()
    return Matrix((y.cross(z), y, z)).transposed().to_4x4()


# --------------------------------------------------------------------------- look

# the author (DESIGN.md, 2026-09-27): every troop's helmet looks metallic, a brass one keeping its brass colour.
# His coat is the Fire Siphoner's gold/brass lamellar, polished metal too but softer, as Sol's lamellar is on every
# unit (the lead, 2026-09-27): at the helmet's 0.9/0.3 its plates catch the key light in white blocks at the game
# scale (up to 7 px), at 0.6/0.45 in none (review/helmet_look.png).
METAL = {"helmet": (0.9, 0.3), "coat": (0.6, 0.45)}               # (metallic, roughness)
METAL_PARTS = {"Byzantine_Fitted_Helmet": ("helmet", ("IB_Brass_Helmet",)),
               "Sol_Lamellar_Plates": ("coat", ("Sol_Lamellar_Light", "Sol_Lamellar_Dark")),
               "Byzantine_Padded_Sleeve_L": ("coat", ("IB_Brass_Shoulder_L",)),
               "Byzantine_Padded_Sleeve_R": ("coat", ("IB_Brass_Shoulder_R",))}


def metal_look():
    """The brass helmet, plates and shoulder guards as polished metal (METAL per part), their brass colour kept, set at
    render time on the outfit's materials (the .blend is never saved): the Principled BSDF's metallic and
    roughness, which the sprites and the reviews render from (Cycles: setup_render), and the material's own
    display values (for a Workbench render). setup() calls it. Returns {material: (metallic, roughness)
    before}."""
    before = {}
    for obj_name, (part, names) in METAL_PARTS.items():
        metallic, roughness = METAL[part]
        mats = {s.material.name: s.material for s in bpy.data.objects[obj_name].material_slots if s.material}
        for name in names:
            m = mats[name]
            bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            before[name] = (round(bsdf.inputs["Metallic"].default_value, 3),
                            round(bsdf.inputs["Roughness"].default_value, 3))
            bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = metallic, roughness
            m.metallic, m.roughness = metallic, roughness
            m.diffuse_color = bsdf.inputs["Base Color"].default_value
    return before


sys.path.insert(0, str(ART / "hoplite" / "sprites"))
import render_sprites as rs  # noqa: E402

SPRITE_CFG = json.loads((ART / "hoplite" / "sprites" / "sprite_config.json").read_text(encoding="utf-8"))
_B1_SETUP_RENDER = b1.setup_render


def setup_render(ctx, transparent=True):
    """The reviews rendered as the in-game sprites are: Cycles with the sprite rig's key, fill and world
    (art/hoplite/sprites/sprite_config.json: render_sprites.setup_render and setup_lights), in b1's place for
    every Icon Bearer render. b1's Workbench reads no metal: it shows the brass as flat yellow, and with its
    specular lighting on it turns the brass olive and the cloth glossy (review/helmet_look.png)."""
    rs.setup_render(SPRITE_CFG, SPRITE_CFG["render"]["samples"])
    rs.setup_lights(SPRITE_CFG, SPRITE_CFG["lighting"]["preset"])
    ctx.scene.render.film_transparent = transparent


b1.setup_render = setup_render


# --------------------------------------------------------------------------- hands

def relaxed_right(ctx, share=0.3):
    """The empty right hand loosely curled: each digit `share` of the way from rest to the power grip."""
    for n, q in b2.DIGITS.items():
        ctx.finger_pose[n] = Quaternion().slerp(q, share)


def hand_rots(frame, rolls):
    base = np.array(b2._np(frame.to_3x3()))
    r = np.radians(np.asarray(rolls, dtype=float))
    rz = np.zeros((len(r), 3, 3))
    rz[:, 0, 0], rz[:, 0, 1], rz[:, 1, 0], rz[:, 1, 1], rz[:, 2, 2] = np.cos(r), -np.sin(r), np.sin(r), np.cos(r), 1.0
    return base @ rz


def left_fixed(ctx, pose, frame, roll, swivel, pole=POLE_L):
    """The left fist on the pole at `frame` (+Z up the pole, origin the grip) at a given turn about the pole
    and elbow swivel; applies the arm. Returns (pose, report)."""
    b1.apply_pose(ctx, pose)
    grip = frame.translation
    _n, val = b2.shaft_search(ctx, "l", grip, hand_rots(frame, [roll]), pole, [swivel])
    b2.apply_arm(ctx, "l", val)
    sock = vc.socket_world(ctx, "l")
    return b1.capture(ctx.rig), {"roll_deg": round(float(roll), 1), "swivel_deg": round(float(swivel), 1),
                                 "wrist_deg": round(b2.wrist_bend(ctx, "l"), 2),
                                 "knuckle_deg": round(vc.knuckle_deg(ctx, "l", frame.to_3x3().col[2]), 2),
                                 "miss_mm": round((sock.translation - grip).length * 1000, 1),
                                 "twist_deg": round(float(val["twist"]), 1), "bend_deg": round(float(val["bend"]), 1)}


def smooth_left(ctx, poses, frames, harmonics=2, pole=POLE_L, pole_weight=0.3):
    """The left arm over a loop without hopping between equally good arms (as b3_common.smooth_spear_arm
    for the spear hand): each sample's best turn on the pole and elbow swivel, fitted by a smooth loop,
    then every sample solved again at exactly those. Returns (poses, reports, first-pass reports)."""
    first = []
    for pose, frame in zip(poses, frames):
        b1.apply_pose(ctx, pose)
        best = b2.shaft_hand(ctx, "l", frame, pole, rolls=range(-180, 180, 10), swivels=range(-180, 180, 6),
                             pole_weight=pole_weight, limit=b2.WRIST_LIMIT - 0.5)
        first.append({"roll_deg": float(best["roll"]), "swivel_deg": float(best["swivel"])})
    rolls = b3.cyclic_smooth([f["roll_deg"] for f in first], harmonics)
    swivels = b3.cyclic_smooth([f["swivel_deg"] for f in first], harmonics)
    out, reps = [], []
    for pose, frame, r, s in zip(poses, frames, rolls, swivels):
        p, rep = left_fixed(ctx, pose, frame, r, s, pole)
        out.append(p)
        reps.append(rep)
    return out, reps, first


def path_left(ctx, poses, frames, pole=(-0.3, -0.7, -1.0), harmonics=6, window=8.0):
    """The left arm over a loop whose hold changes a lot (a raise): the fist's turn on the pole and the elbow
    swivel chosen for the whole loop at once (the Hoplite B3 dig's arm_path: each phase's arm cost plus a
    cost on turning the hand, swinging the elbow or twisting the forearm between phases), smoothed round the
    loop, and every phase solved again near them (the straightest wrist within `window` deg). Returns
    (poses, reports)."""
    import b3_dig as d3                          # read only; its settings are set here for the pole's grip
    d3.GRIP_AT = {"l": 0.0, "r": 0.0}
    d3.POLE = dict(d3.POLE, l=pole)
    d3.PATH_WEIGHTS = dict(d3.PATH_WEIGHTS, side=0.0)
    path = d3.arm_path(ctx, poses, frames, "l", [0.0] * len(poses))
    rolls = d3.loop_smooth([r for r, _w in path], harmonics)
    swivels = d3.loop_smooth([w for _r, w in path], harmonics)
    pole_v = uvec(*pole).normalized()
    out, reps = [], []
    for pose, frame, r, s in zip(poses, frames, rolls, swivels):
        if window:                               # the straightest wrist within `window` deg of the smooth loop
            b1.apply_pose(ctx, pose)
            rs, ss = np.arange(r - window, r + window + 0.1, 2.0), np.arange(s - window, s + window + 0.1, 2.0)
            n, val = b2.shaft_search(ctx, "l", frame.translation, hand_rots(frame, rs), pole_v, ss,
                                     limit=b2.WRIST_LIMIT - 0.5)
            r, s = float(rs[n]), float(val["swivel"])
        p, rep = left_fixed(ctx, pose, frame, r, s, pole_v)
        out.append(p)
        reps.append(rep)
    return out, reps


# --------------------------------------------------------------------------- checks

def visible_body(ctx):
    """The rendered body: skinned meshes and bone props not hidden (the outfit hides the Hoplite's helmet)."""
    return [o for o in ctx.skinned if not o.hide_render] + [o for o in ctx.props.values() if not o.hide_render]


def overlaps(ctx, prop, skip=()):
    return {o.name: n for o in visible_body(ctx) if o.name not in skip and o is not prop
            and (n := b2.overlap_count(prop, o))}


COAT = ("Sol_Lamellar_Coat", "Sol_Lamellar_Plates")


def coat_checks(ctx, hands=None):
    """Triangle pairs where the brass coat (shell or plates) meets any other rendered part, in the current
    pose; the arms mesh split into the left and right arm (`hands`: vc.hand_masks(ctx), when at hand).
    Empty when the coat is clear."""
    arms, masks = hands or vc.hand_masks(ctx)
    coat = [o for o in ctx.skinned if o.name in COAT and not o.hide_render]
    out = {}
    for c in coat:
        for o in visible_body(ctx):
            if o.name in COAT:
                continue
            if o == arms:
                for s in "lr":
                    if n := b2.overlap_count(c, arms, masks[f"arm_{s}"]):
                        out[f"{c.name}|arm_{s}"] = n
            elif n := b2.overlap_count(c, o):
                out[f"{c.name}|{o.name}"] = n
    return out


COAT_PARTS = {"arm_l": "left arm", "arm_r": "right arm", "Male_Peasant_Body": "tunic", "Male_Peasant_Legs": "legs",
              "Byzantine_Mail_Gorget": "mail collar", "Byzantine_Fitted_Helmet": "helmet",
              "Byzantine_Padded_Sleeve_L": "left sleeve", "Byzantine_Padded_Sleeve_R": "right sleeve",
              "CC0_Head_Only": "head"}


def coat_max(ck):
    """Per part the coat meets (shell and plates together), the most triangle pairs in any pose of the
    per-pose checks `ck` (each with a "coat" entry from coat_checks)."""
    out = {}
    for c in ck:
        per = {}
        for key, n in c["coat"].items():
            part = key.split("|", 1)[1]
            part = COAT_PARTS.get(part, part)
            per[part] = per.get(part, 0) + n
        for part, n in per.items():
            out[part] = max(out.get(part, 0), n)
    return out


def coat_note(ck, where):
    """The sheet's outfit note: what the coat meets (coat_max) and where (`where`, from the close renders)."""
    parts = ", ".join(f"{p} ({n})" for p, n in sorted(coat_max(ck).items()))
    return ("Outfit: the Fire Siphoner's brass lamellar coat and helmet (ib_outfit.py), his own hands. The coat "
            f"meets {parts} triangle pairs at most: {where}.")


def joint_steps(ctx, poses, cyclic=True):
    """The largest key-joint move between neighbouring poses, game px."""
    j = [b1.joints(ctx, p) for p in poses]
    n = len(j) if cyclic else len(j) - 1
    return [round(float(np.linalg.norm(j[(i + 1) % len(j)] - j[i], axis=1).max()) * PPM_GAME, 1) for i in range(n)]


# --------------------------------------------------------------------------- output

FINGER_POLICY = "left hand: the B3 power grip mirrored; right hand: 30 % of the way to it (relaxed)"


def save_state(state, actions, meta, finger_policy=FINGER_POLICY):
    """data/<state>.json: per action the frames, the body bones' local rotations (root and pelvis also
    locations) and the props' armature-space matrices per frame; the digits of both hands (DIGITS_NOW: a
    builder that changes a hand after setup() calls refresh_digits, and says so in `finger_policy`)."""
    DATA.mkdir(parents=True, exist_ok=True)
    body = {"schema": "icon_bearer_state/1", "state": state, "rig": b1.RIG, "base": OUTFIT.name,
            "finger_policy": finger_policy,
            "digit_pose_wxyz": {n: [round(v, 9) for v in q] for n, q in sorted(DIGITS_NOW.items())},
            "meta": meta, "actions": {}}
    for name, (frames, poses, props) in actions.items():
        body["actions"][name] = {"frames": list(frames), **b1.pose_rows(poses),
                                 "props_armature_space": {k: [[[round(v, 6) for v in row] for row in m] for m in seq]
                                                          for k, seq in props.items()}}
    path = DATA / f"{state}.json"
    path.write_text(json.dumps(body, indent=1), encoding="utf-8")
    print("## saved", path)
    return path


DIGITS_NOW = {}


def refresh_digits(ctx):
    """DIGITS_NOW taken again from the hands as they are now (setup() takes it once)."""
    DIGITS_NOW.clear()
    DIGITS_NOW.update({n: q.copy() for n, q in ctx.finger_pose.items()
                       if n.rsplit("_", 1)[-1] in ("l", "r") and n.split("_")[0] in
                       ("index", "middle", "ring", "pinky", "thumb")})


def setup(ctx):
    """The hands for every state: the left in the mirrored power grip, the right relaxed; the metal look
    (metal_look). Returns checks."""
    metal_look()
    grip = vc.left_power_grip(ctx)
    relaxed_right(ctx)
    DIGITS_NOW.clear()
    DIGITS_NOW.update({n: q.copy() for n, q in ctx.finger_pose.items()
                       if n.rsplit("_", 1)[-1] in ("l", "r") and n.split("_")[0] in
                       ("index", "middle", "ring", "pinky", "thumb")})
    return grip

"""Varangian B3 loadout 1: the Danish axe used two-handed, a large round shield slung on the back.

The author (2026-09-26): "The Varangian Guard will need a danish axe, a helmet with the chain skirt. I
envision these guys as wielding an axe two-handed with a large round shield on their back half the
time." Medium speed, better melee. The lead: a long haft (1.2-1.5 m) with a broad crescent blade; both
hands in power grips with the knuckle rows parallel to the haft and a sensible distance apart.

Carrier: the Swordsman's melee (art/hoplite/CARRIER_SWORDSMAN.md, state 106), two 12-phase variants
that alternate, every fight opening with variant 0; 3 updates per table entry; the swish at counter 4,
the hit sound at phase 7 in both. Variant 0 (slots 224-319, table 1,2,3,4,4,5,6,7,8,9,9,9,10,11,12; also
attacking buildings) is an overhead chop: 1 guard (the haft across the body, the head up by the right
shoulder), 2-3 the axe lifted, 4 (held two entries) loaded high over the head, 5-6 the downswing over the
top with the weight driving forward, 7 contact at head height, 8 cutting down, 9 (held three entries)
the blow's end low in front, 10-12 back to the guard. Variant 1 (slots 320-415, table
1,2,3,4,5,6,7,7,7,8,9,10,11,12) is the lunge block done as a diagonal cut with a lunging step: 2-3 the
axe raised, 4 wound up over the right shoulder with the chest turned away, 5-6 the cut (the swish at 5)
while the lead foot steps, 7 (held three entries) contact at full lunge, front-left, 8-9 down through
to his left, 10-12 the foot back and the guard again. The doc's first axe option for this block, a
flat sweep, was tried: with both wrists straight it put the left fist in the belly or bent the right
wrist 40-80 deg; the hooking pull was not tried.

Method (var_common): the canonical staggered stance made upright to the approved guard idle's chest;
per phase the pelvis travel and turn, chest turn and pitch, head kept on the enemy, feet planted (the
lunge's lead foot stepping). Key poses (KEYS) are authored and solved whole: the haft line within 12 deg
of the authored one and the right fist's turn about it chosen together with both arms (both wrists
straight, the blade's edge near the authored direction, the haft clear of the body; the right forearm's
roll kept on one side, TWIST_R); the right grips of L, F, W, S and T were found by the lab's grip search
(var_common.best_grip). In-betweens mix two keys with eased shares, the body a little ahead of the axe
in the downswing and the cut; each is solved along the mixed haft line with both elbows held near
where the two keys' arms, slerped, put them (POLE_HOLD), so no arm can flip. The axe is rigid in the
right fist (its edge along the fist's front); the left fist holds it GRIP_GAP lower, near the butt.

Run from the repository root (add "lab" for the key poses only, "quick" for the checks only):
  blender --background -t 2 --factory-startup --python-exit-code 1 art/outfits/outfit_varangian.blend \
      --python art/varangian/b3/var_danish_axe.py
then:  py -3 art/varangian/b3/var_sheet.py danish_axe          (and "hands")
"""

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import var_common as vc  # noqa: E402
from var_common import b1, b2, b3, uvec  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
MODE = "lab" if "lab" in ARGS else ("quick" if "quick" in ARGS else "full")
STATE = "danish_axe"
TABLES = {0: [1, 2, 3, 4, 4, 5, 6, 7, 8, 9, 9, 9, 10, 11, 12], 1: [1, 2, 3, 4, 5, 6, 7, 7, 7, 8, 9, 10, 11, 12]}
SLOTS = {0: "224-319", 1: "320-415"}
UPDATES = 3                     # delay 2: each table entry lasts 3 updates at 40 per second
GRIP_GAP = vc.AXE["grip_r"] - vc.AXE["grip_l"]

# Key poses. body: var_common.Body.pose parameters. grip: the right fist's grip point from the right
# shoulder joint (fwd, right, up; m). axis: the haft, butt to head; edge: where the blade faces (made
# square to the haft); pole_r / pole_l: where each elbow prefers to point (all in the unit's own axes).
KEYS = {
    "G": {"body": {"pelvis": (0.0, 0.0, -0.03), "chest_yaw": 8.0, "chest_pitch": 3.0},
          "grip": (0.42, -0.06, -0.06), "axis": (0.45, 0.45, 0.77), "edge": (1.0, 0.0, 0.0),
          "pole_r": (-0.2, 1.0, -1.0), "pole_l": (-0.2, -1.0, -1.0)},
    "L": {"body": {"pelvis": (-0.05, 0.0, -0.01), "hip_yaw": -8.0, "chest_yaw": -14.0, "chest_pitch": -6.0,
                   "gaze": 3.0, "shrug": {"r": 0.03, "l": 0.03}},
          "grip": (0.02, -0.02, 0.56), "axis": (-0.88, 0.15, 0.40), "edge": (0.0, 0.0, 1.0),
          "pole_r": (0.2, 1.0, 0.3), "pole_l": (0.6, -1.0, 0.0)},
    "C": {"body": {"pelvis": (0.05, 0.0, -0.06), "hip_yaw": 10.0, "chest_yaw": 18.0, "chest_pitch": 10.0, "gaze": -2.0},
          "grip": (0.41, -0.10, -0.23), "axis": (0.766, -0.06, 0.643), "edge": (0.643, 0.0, -0.766),
          "pole_r": (0.2, 0.4, 1.0), "pole_l": (0.0, -1.0, -0.3)},
    "F": {"body": {"pelvis": (0.0, -0.03, -0.12), "hip_yaw": 12.0, "chest_yaw": 28.0, "chest_pitch": 26.0,
                   "side": 2.0, "gaze": -12.0},
          "grip": (0.26, -0.24, -0.44), "axis": (0.95, 0.22, -0.22), "edge": (0.2, 0.0, -1.0),
          "pole_r": (0.3, 0.3, 1.0), "pole_l": (-0.2, -1.0, 0.4)},
    "W": {"body": {"pelvis": (-0.05, 0.02, -0.03), "hip_yaw": -16.0, "chest_yaw": -26.0, "chest_pitch": -2.0,
                   "feet": {"l": (0.0, 0.0, 0.02)}},
          "grip": (0.0, 0.0, 0.54), "axis": (-0.685, 0.575, 0.40), "edge": (0.0, 0.0, 1.0),
          "pole_r": (0.0, 1.0, 0.2), "pole_l": (0.5, -1.0, -0.3)},
    "S": {"body": {"pelvis": (0.12, -0.02, -0.10), "hip_yaw": 16.0, "chest_yaw": 24.0, "chest_pitch": 12.0, "gaze": -3.0,
                   "feet": {"l": (0.24, 0.03, 0.0)}},
          "grip": (0.32, -0.34, -0.30), "axis": (0.68, -0.45, 0.58), "edge": (0.4, -0.3, -0.87),
          "pole_r": (0.2, 0.6, 0.8), "pole_l": (-0.2, -1.0, -0.3)},
    "T": {"body": {"pelvis": (0.06, -0.04, -0.13), "hip_yaw": 20.0, "chest_yaw": 34.0, "chest_pitch": 24.0,
                   "side": 3.0, "gaze": -10.0, "feet": {"l": (0.24, 0.03, 0.0)}},
          "grip": (0.04, -0.46, -0.30), "axis": (0.80, -0.45, -0.30), "edge": (0.2, -0.3, -0.9),
          "pole_r": (0.2, 0.5, 1.0), "pole_l": (-0.3, -1.0, 0.3)},
}
# phases per variant: (key,) or (key a, key b, axe share, body share)
PHASES = {0: [("G",), ("G", "L", 0.28, 0.32), ("G", "L", 0.72, 0.75), ("L",), ("L", "C", 0.22, 0.42),
              ("L", "C", 0.62, 0.80), ("C",), ("C", "F", 0.62, 0.62), ("F",), ("F", "G", 0.32, 0.30),
              ("F", "G", 0.68, 0.66), ("F", "G", 0.90, 0.90)],
          1: [("G",), ("G", "W", 0.30, 0.33), ("G", "W", 0.72, 0.75), ("W",), ("W", "S", 0.20, 0.35),
              ("W", "S", 0.60, 0.78), ("S",), ("S", "T", 0.55, 0.55), ("T",), ("T", "G", 0.35, 0.33),
              ("T", "G", 0.72, 0.70), ("T", "G", 0.92, 0.92)]}
NAMES = {0: ["guard", "lift", "lift", "loaded", "downswing", "downswing", "contact", "cut", "blow's end", "recover",
             "recover", "recover"],
         1: ["guard", "wind-up", "wind-up", "wound up", "cut", "cut", "contact", "through", "cut's end", "recover",
             "recover", "recover"]}
STEP_LIFT = 0.06                # m the stepping foot rises at mid-step
LAB_KEYS = ["G", "L", "C", "F", "W", "S", "T"]
# the round shield slung on the back, on the upright stance: board centre (fwd, right, up; m), its top
# leaning in toward the shoulder blades (deg); it rides the chest (spine_03)
SHIELD_CENTRE, SHIELD_TILT = (-0.345, 0.03, 0.98), 3.0
# in-betweens follow the mixed haft line more closely than the keys (narrower window, stiffer axis), and
# hold each elbow near its interpolated direction (cost per deg of swivel away)
INBETWEEN = {"window": 8.0, "axis_weight": 1.2}
POLE_HOLD = 1.0
SPAN = {"W": 0.06, "F": 0.04}              # lab grip search reach per key (m each way); W stays at his right side
# the right forearm's roll kept on one side through both blows (range in deg, cost 8 per deg outside):
# left free, the contact keys solve on the far side and the forearm flips about 165 deg in one step
TWIST_R = tuple(float(v) for v in next((a.split("=")[1].split(",") for a in ARGS if a.startswith("twist=")),
                                       ("-90", "-30")))
vc.EDGE["roll"] = float(next((a.split("=")[1] for a in ARGS if a.startswith("edge=")), "0"))
vc.TWIST["weight"] = float(next((a.split("=")[1] for a in ARGS if a.startswith("twistw=")), "8"))


# --------------------------------------------------------------------------- phase specs

def lerp(a, b, t):
    return a + (b - a) * t


def mix_body(pa, pb, t):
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
            f.z += STEP_LIFT * math.sin(math.pi * t)
        if f.length > 1e-6:
            feet[s] = tuple(f)
    if feet:
        out["feet"] = feet
    shrug = {s: lerp(pa.get("shrug", {}).get(s, 0.0), pb.get("shrug", {}).get(s, 0.0), t) for s in "lr"}
    if any(abs(v) > 1e-6 for v in shrug.values()):
        out["shrug"] = shrug
    return out


def frame_q(axis, edge):
    return vc.haft_frame(Vector(), uvec(*axis), uvec(*edge)).to_quaternion()


def arc(a, b, t):
    """Slerp of the directions, lerp of the lengths: the grip travels on an arc round the shoulder."""
    a, b = Vector(a), Vector(b)
    d = a.normalized().slerp(b.normalized(), t) if a.normalized().dot(b.normalized()) > -0.99 else a.lerp(b, t).normalized()
    return d * lerp(a.length, b.length, t)


def spec(entry):
    if len(entry) == 1:
        k = KEYS[entry[0]]
        return {"body": k["body"], "grip": uvec(*k["grip"]), "rot": frame_q(k["axis"], k["edge"]),
                "pole_r": uvec(*k["pole_r"]).normalized(), "pole_l": uvec(*k["pole_l"]).normalized()}
    a, b, ta, tb = entry
    ka, kb = KEYS[a], KEYS[b]
    qa, qb = frame_q(ka["axis"], ka["edge"]), frame_q(kb["axis"], kb["edge"])
    if qa.dot(qb) < 0:
        qb = -qb
    return {"body": mix_body(ka["body"], kb["body"], tb), "grip": arc(uvec(*ka["grip"]), uvec(*kb["grip"]), ta),
            "rot": qa.slerp(qb, ta),
            "pole_r": uvec(*ka["pole_r"]).normalized().lerp(uvec(*kb["pole_r"]).normalized(), ta).normalized(),
            "pole_l": uvec(*ka["pole_l"]).normalized().lerp(uvec(*kb["pole_l"]).normalized(), ta).normalized(),
            **INBETWEEN}


# --------------------------------------------------------------------------- one phase

class Kit:
    def __init__(self):
        ctx = b1.Ctx()
        assert ctx.uniform, "open art/outfits/outfit_varangian.blend"
        b2.attach_spear_to_palm(ctx)                    # the right hand's B3 power-grip digits
        self.grip_check = vc.left_power_grip(ctx)        # and the left's, mirrored
        self.ctx = ctx
        self.refs = b1.references(ctx)
        self.body = vc.Body(ctx, self.refs)
        self.axe = vc.build_danish_axe(ctx)
        self.shield = vc.build_round_shield(ctx)
        b1.apply_pose(ctx, self.body.base)
        # the shield slung on the back, carried by the chest (spine_03): board centre a little right of the
        # spine, its face out behind him, the top leaning in 5 deg; placed on the upright stance
        tilt = math.radians(SHIELD_TILT)
        out = uvec(fwd=-math.cos(tilt), up=-math.sin(tilt))
        up = uvec(fwd=-math.sin(tilt), up=math.cos(tilt))
        centre = uvec(*SHIELD_CENTRE)
        self.shield_world0 = b2.strap_frame(centre, out, up)
        chest = ctx.rig.matrix_world @ ctx.rig.pose.bones["spine_03"].matrix
        self.shield_local = chest.inverted() @ self.shield_world0
        self.masks = vc.hand_masks(ctx)

    def shield_world(self):
        rig = self.ctx.rig
        return rig.matrix_world @ rig.pose.bones["spine_03"].matrix @ self.shield_local

    def build(self, s):
        """Body, then the right arm on the haft line, then the left hand GRIP_GAP lower on it."""
        ctx = self.ctx
        pose, leg_short = self.body.pose(s["body"])
        b1.apply_pose(ctx, pose)
        shoulder = ctx.rig.matrix_world @ ctx.rig.pose.bones["upperarm_r"].head
        grip = shoulder + s["grip"]
        rot = s["rot"].to_matrix()
        axis, edge = rot.col[2].normalized(), rot.col[1].normalized()
        pw = s.get("pole_weight", 0.15)
        pose, rep_r, _axis = vc.hold_two_hand(ctx, pose, grip, axis, edge, s["pole_r"], s["pole_l"], GRIP_GAP,
                                              reach=(-vc.AXE["grip_r"], vc.AXE["haft"] - vc.AXE["grip_r"]),
                                              window=s.get("window", 12.0), axis_weight=s.get("axis_weight", 0.6),
                                              pole_weight=pw, twist_r=TWIST_R)
        sock = vc.socket_world(ctx, "r")
        axis_got = sock.to_3x3().col[2].normalized()
        edge_got = vc.right_edge(ctx, axis_got)
        butt = sock.translation - axis_got * vc.AXE["grip_r"]
        axe = vc.haft_frame(butt, axis_got, edge_got)
        left_at = butt + axis_got * vc.AXE["grip_l"]
        rep_l = vc.hold_left(ctx, pose, left_at, axis_got, s["pole_l"], pole_weight=pw)
        pose = b1.capture(ctx.rig)
        sock_l = vc.socket_world(ctx, "l")
        rep = {"leg_short_mm": leg_short, "right": rep_r, "left": rep_l,
               "edge_off_deg": round(math.degrees(edge_got.angle(edge - axis * edge.dot(axis))), 1),
               "grip_miss_r_mm": round((sock.translation - grip).length * 1000, 1),
               "grip_miss_l_mm": round((sock_l.translation - left_at).length * 1000, 1),
               "knuckle_r_deg": round(vc.knuckle_deg(ctx, "r", axis_got), 2),
               "knuckle_l_deg": round(vc.knuckle_deg(ctx, "l", axis_got), 2),
               "left_axis_off_deg": round(math.degrees(sock_l.to_3x3().col[2].angle(axis_got)), 2)}
        inv = ctx.rig.matrix_world.inverted()
        return pose, rep, {"axe": inv @ axe, "shield": inv @ self.shield_world()}

    def between(self, keys, entry):
        """An in-between: solved like a key along the mixed haft line, but each elbow held hard near where
        the two keys' arms, slerped at the axe share, put it (so no arm can flip between neighbours)."""
        a, b, ta, tb = entry
        body, _short = self.body.pose(mix_body(KEYS[a]["body"], KEYS[b]["body"], tb))
        poles = vc.elbow_poles(self.ctx, vc.arms_between(body, keys[a][0], keys[b][0], ta))
        s = dict(spec(entry), pole_r=poles["r"], pole_l=poles["l"], pole_weight=POLE_HOLD)
        return self.build(s)

    def place_props(self, props):
        """Hook: the axe where the right fist holds it; the shield on the back."""
        mw = self.ctx.rig.matrix_world
        self.axe.matrix_world = mw @ props["axe"]
        self.shield.matrix_world = self.shield_world()
        bpy.context.view_layer.update()


# --------------------------------------------------------------------------- checks

def checks(kit, poses, props):
    ctx = kit.ctx
    arms, masks = kit.masks
    hands = masks["hand_l"] | masks["hand_r"]
    out = {"axe_body": [], "axe_arms": [], "shield_body": [], "axe_shield": [], "head_mm": [], "lowest_mm": [],
           "shield_to_helmet_mm": []}
    helmet = ctx.props[b1.HELMET]
    for pose, pr in zip(poses, props):
        b1.apply_pose(ctx, pose)
        kit.place_props(pr)
        out["axe_body"].append(vc.overlaps(ctx, kit.axe, skip=(b2.ARMS_MESH, b2.SLEEVE["l"], b2.SLEEVE["r"])))
        out["axe_arms"].append(b2.overlap_count(kit.axe, arms, ~hands) + b2.overlap_count(kit.axe, bpy.data.objects[b2.SLEEVE["l"]])
                               + b2.overlap_count(kit.axe, bpy.data.objects[b2.SLEEVE["r"]]))
        out["shield_body"].append(vc.overlaps(ctx, kit.shield))
        out["axe_shield"].append(b2.overlap_count(kit.axe, kit.shield))
        head = next(o for o in ctx.skinned if o.name == "CC0_Head_Only")
        co, _ = b1.ac.world_mesh(helmet)
        out["head_mm"].append(round(min(vc.min_distance(kit.axe, co[::7]), 9.999) * 1000, 1))
        out["shield_to_helmet_mm"].append(round(min(vc.min_distance(kit.shield, co[::7]), 9.999) * 1000, 1))
        out["lowest_mm"].append(b1.lowest_mm(ctx, pose))
    return out


def head_point(kit, pr):
    return kit.ctx.rig.matrix_world @ pr["axe"] @ Vector((0.0, 0.2, vc.AXE["head_z"]))


def table_steps(kit, poses, props, table):
    """Each table step (and the wrap to phase 1): largest body-joint move and axe-head move, game px."""
    j = {k: b1.joints(kit.ctx, poses[k - 1]) for k in range(1, 13)}
    h = {k: head_point(kit, props[k - 1]) for k in range(1, 13)}
    out = {}
    seq = table + [1]
    for a, b in zip(seq, seq[1:]):
        if a != b:
            out[f"{a}-{b}"] = (round(float(np.linalg.norm(j[a] - j[b], axis=1).max()) * vc.PPM_GAME, 1),
                               round((h[a] - h[b]).length * vc.PPM_GAME, 1))
    return out


# --------------------------------------------------------------------------- output

def render_block(kit, state, poses, props, labels, views, tag, heading):
    hook = (lambda i: kit.place_props(props[i]))
    block = b1.render_views(kit.ctx, state, poses, labels, views=views, tag=tag,
                            ppm={"g1": vc.PPM_GAME, "g3": vc.PPM_GAME}, hook=hook)
    block["heading"] = heading
    return block


def write_manifest(state, part, blocks, title, notes, per_row=12):
    path = vc.WORK / state / f"{part}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"state": state, "blocks": blocks, "title": title, "notes": notes,
                                "per_row": per_row}, indent=1), encoding="utf-8")
    return path


def search_keys(kit, names):
    """Lab aid: a feasible right grip near each named key's (var_common.best_grip); prints it as a KEYS
    entry (from the right shoulder, the unit's axes) and uses it for this run."""
    ctx = kit.ctx
    for k in names:
        s = spec((k,))
        pose, _short = kit.body.pose(s["body"])
        b1.apply_pose(ctx, pose)
        shoulder = ctx.rig.matrix_world @ ctx.rig.pose.bones["upperarm_r"].head
        rot = s["rot"].to_matrix()
        grip, cost, base = vc.best_grip(ctx, pose, shoulder + s["grip"], rot.col[2], rot.col[1], s["pole_r"], s["pole_l"],
                                        GRIP_GAP, (-vc.AXE["grip_r"], vc.AXE["haft"] - vc.AXE["grip_r"]),
                                        span=SPAN.get(k, 0.12), twist_r=TWIST_R)
        rel = tuple(round(v, 3) for v in vc.unit_of(grip - shoulder))
        print(f"## search {k}: grip {rel} cost {cost:.1f} (authored {base:.1f})")
        KEYS[k]["grip"] = rel


def lab(kit):
    if "search" in ARGS:
        search_keys(kit, [a for a in ARGS if a in KEYS])
    poses, props, reps = [], [], {}
    for k in LAB_KEYS:
        pose, rep, pr = kit.build(spec((k,)))
        poses.append(pose)
        props.append(pr)
        reps[k] = rep
        print(f"## key {k}", json.dumps(rep))
    ck = checks(kit, poses, props)
    for k, v in ck.items():
        print(f"## {k}", dict(zip(LAB_KEYS, v)))
    block = render_block(kit, STATE, poses, props, LAB_KEYS, ("3q", "g1", "g3"), "lab", "key poses")
    write_manifest(STATE, "lab", [block], "Danish axe: key poses (lab)", [], per_row=len(LAB_KEYS))


def build_all(kit):
    """Keys by the full two-hand solve; each in-between from its two keys (Kit.between)."""
    keys = {k: kit.build(spec((k,))) for k in sorted({e[0] for v in PHASES for e in PHASES[v] if len(e) == 1})}
    out = {}
    for v in (0, 1):
        poses, props, reps = [], [], []
        for entry in PHASES[v]:
            pose, rep, pr = keys[entry[0]] if len(entry) == 1 else kit.between(keys, entry)
            poses.append(pose)
            props.append(pr)
            reps.append(rep)
        out[v] = (poses, props, reps)
    return out


def planted_drift(kit, poses, side, phases):
    mw = kit.ctx.rig.matrix_world
    pts = []
    for k in phases:
        b1.apply_pose(kit.ctx, poses[k - 1])
        pts.append((mw @ kit.ctx.rig.pose.bones[f"foot_{side}"].head).xy)
    return round(max((p - q).length for p in pts for q in pts) * 1000, 1)


def variant_checks(kit, v, poses, props, reps):
    ctx = kit.ctx
    ck = checks(kit, poses, props)
    wrists_r = [r["right"]["wrist_deg"] for r in reps]
    wrists_l = [r["left"]["wrist_deg"] for r in reps]
    out = {"wrist_r_deg": wrists_r, "wrist_l_deg": wrists_l,
           "wrist_deg_max": max(wrists_r + wrists_l),
           "knuckle_deg_max": max(max(r["knuckle_r_deg"], r["knuckle_l_deg"]) for r in reps),
           "grip_miss_mm_max": max(max(r["grip_miss_r_mm"], r["grip_miss_l_mm"]) for r in reps),
           "edge_off_deg": [r["edge_off_deg"] for r in reps],
           "leg_short_mm_max": max(r["leg_short_mm"] for r in reps),
           "table_steps_px": table_steps(kit, poses, props, TABLES[v]),
           "max_bone_step_deg": b1.max_step_deg(poses, cyclic=True),
           "elbow_r": {k: v2 for k, v2 in b3.elbow_path(ctx, poses, "r").items() if k != "step_mm"},
           "elbow_l": {k: v2 for k, v2 in b3.elbow_path(ctx, poses, "l").items() if k != "step_mm"},
           "feet": b1.check_feet(ctx, poses),
           "planted_drift_mm": ({"l": planted_drift(kit, poses, "l", range(1, 13)), "r": planted_drift(kit, poses, "r", range(1, 13))}
                                if v == 0 else {"l (lead foot, phases 7-9)": planted_drift(kit, poses, "l", (7, 8, 9)),
                                                "r": planted_drift(kit, poses, "r", range(1, 13))}),
           **ck}
    return out


def render_hands(kit, poses, props, labels):
    """Both fists on the haft, orthographic, centred between the two grip sockets: from his right side
    and from the front. Returns a custom sheet block."""
    ctx = kit.ctx
    b1.setup_render(ctx, transparent=True)
    cam = b1.gk.ensure_camera("Var_Hands_Camera")
    cam.data.type = "ORTHO"
    out_dir = vc.WORK / STATE
    rows = []
    for view, (direction, name) in (("right", ((2.0, 0.0, -0.16), "from his right side")),
                                    ("front", ((0.0, 2.0, -0.20), "from the front"))):
        paths = []
        for i, (pose, pr) in enumerate(zip(poses, props)):
            b1.apply_pose(ctx, pose)
            kit.place_props(pr)
            mid = (vc.socket_world(ctx, "r").translation + vc.socket_world(ctx, "l").translation) / 2.0
            b1.gk.aim_camera(cam, mid, Vector(direction).normalized(), 0.50)
            cam.data.clip_start, cam.data.clip_end = 0.1, 100.0
            path = out_dir / f"hands_{view}_{i:02d}.png"
            b1.gk.render_png(cam, path, (360, 360))
            paths.append(str(path))
        rows.append({"label": ["both fists", name, "50 cm across"], "paths": paths, "labels": list(labels),
                     "scale": 1, "bg": "3q"})
    return {"heading": "two-hand power grip on the haft", "custom_rows": rows}


def full(kit):
    built = build_all(kit)
    cks = {}
    for v in (0, 1):
        poses, props, reps = built[v]
        cks[v] = variant_checks(kit, v, poses, props, reps)
        c = cks[v]
        print(f"## v{v} wrists r", c["wrist_r_deg"], "l", c["wrist_l_deg"], "knuckle max", c["knuckle_deg_max"],
              "miss", c["grip_miss_mm_max"], "legs short", c["leg_short_mm_max"])
        print(f"## v{v} edge off", c["edge_off_deg"])
        print(f"## v{v} steps", c["table_steps_px"], "bone step", c["max_bone_step_deg"])
        print(f"## v{v} elbows", c["elbow_r"], c["elbow_l"])
        print(f"## v{v} feet", c["feet"], c["planted_drift_mm"])
        for k in ("axe_body", "axe_arms", "shield_body", "axe_shield", "head_mm", "shield_to_helmet_mm", "lowest_mm"):
            print(f"## v{v} {k}", c[k])
        if MODE == "quick":
            seq = poses + poses[:1]
            steps = []
            for i in range(12):
                worst = max(b1.BODY, key=lambda n: b1.pose_angle({n: seq[i][n]}, {n: seq[i + 1][n]}))
                steps.append(f"{i + 1}-{(i + 1) % 12 + 1} {worst} {b1.pose_angle({worst: seq[i][worst]}, {worst: seq[i + 1][worst]}):.0f}")
            print(f"## v{v} worst bone per step", steps)
            print(f"## v{v} arms r", [(r["right"].get("swivel_deg"), r["right"].get("twist_deg")) for r in reps])
            print(f"## v{v} arms l", [(r["left"].get("swivel_deg"), r["left"].get("twist_deg")) for r in reps])
    if MODE == "quick":
        return
    meta = {"base": vc.OUTFIT.name, "axe": vc.AXE, "grip_gap_m": GRIP_GAP, "shield": vc.SHIELD_BACK,
            "shield_centre_m": SHIELD_CENTRE, "shield_tilt_deg": SHIELD_TILT, "keys": KEYS,
            "phases": {str(v): [list(e) for e in PHASES[v]] for v in PHASES}, "names": NAMES,
            "carrier": {"state": 106, "variant_0": {"slots": SLOTS[0], "table": TABLES[0]},
                        "variant_1": {"slots": SLOTS[1], "table": TABLES[1]}, "updates_per_entry": UPDATES,
                        "hit_beat": "phase 7 in both", "attack_building": "variant 0 slots, delay 3"},
            "left_grip_mirror": kit.grip_check,
            "checks": {f"variant_{v}": {k: val for k, val in cks[v].items()} for v in (0, 1)}}
    vc.save(STATE, {"Varangian_B3_Danish_Axe_Chop": (list(range(1, 13)), built[0][0]),
                    "Varangian_B3_Danish_Axe_Cut": (list(range(1, 13)), built[1][0])},
            {"Varangian_B3_Danish_Axe_Chop": {k: [p[k] for p in built[0][1]] for k in ("axe", "shield")},
             "Varangian_B3_Danish_Axe_Cut": {k: [p[k] for p in built[1][1]] for k in ("axe", "shield")}}, meta)
    blocks = []
    for v, title in ((0, f"variant 0: overhead chop (slots {SLOTS[0]}; also attacking buildings)"),
                     (1, f"variant 1: diagonal cut with a lunging step (slots {SLOTS[1]})")):
        poses, props, _reps = built[v]
        labels = [f"{k + 1} {NAMES[v][k]}" for k in range(12)]
        blocks.append(render_block(kit, STATE, poses, props, labels, ("3q", "g1", "g3"), f"v{v}", title))
    b1.PPM["mp4"] = 200.0
    poses = built[0][0] + built[1][0]
    props = built[0][1] + built[1][1]
    seq = [(k - 1, UPDATES) for k in TABLES[0]] + [(12 + k - 1, UPDATES) for k in TABLES[1]]
    movie = b1.render_mp4(kit.ctx, STATE, poses, seq, loops=2, name=STATE,
                          hook=lambda i: kit.place_props(props[i]))
    hand_idx = [(0, 1), (0, 4), (0, 7), (1, 4), (1, 7)]
    hands = render_hands(kit, [built[v][0][k - 1] for v, k in hand_idx], [built[v][1][k - 1] for v, k in hand_idx],
                         [f"v{v} {k} {NAMES[v][k - 1]}" for v, k in hand_idx])
    c0, c1 = cks[0], cks[1]
    worst = {v: max(max(s) for s in cks[v]["table_steps_px"].values()) for v in (0, 1)}
    notes = [f"Swordsman melee, 12 phases per variant, 3 updates per table entry (40 per second); the hit sound comes "
             f"at phase 7 in both. Variant 0 table {','.join(map(str, TABLES[0]))}; variant 1 "
             f"{','.join(map(str, TABLES[1]))}. The movie plays variant 0 then 1, twice, as a fight alternates them.",
             f"Danish axe: haft {vc.AXE['haft']:.2f} m, crescent edge 0.30 m; left fist at the butt, right fist "
             f"{GRIP_GAP:.2f} m above it. Both fists in the B3 power grip (the left mirrored): wrists at most "
             f"{max(c0['wrist_deg_max'], c1['wrist_deg_max']):.1f} deg from straight (limit 8), knuckle rows "
             f"{max(c0['knuckle_deg_max'], c1['knuckle_deg_max']):.1f} deg off the haft. The blade's edge faces the "
             f"right fist's front, so it leads both blows.",
             f"Largest move in any table step (joints / axe head, game px): variant 0 {worst[0]}, variant 1 {worst[1]}. "
             f"Round shield 0.86 m on the back, riding the chest. Game views at {vc.PPM_GAME} px/m."]
    write_manifest(STATE, "sheet", blocks, "Varangian B3, loadout 1: Danish axe two-handed, round shield on the back",
                   notes)
    write_manifest(STATE, "hands", [hands], "Varangian B3, loadout 1: both fists on the Danish axe's haft",
                   [f"Right fist {vc.AXE['grip_r']:.2f} m and left fist {vc.AXE['grip_l']:.2f} m above the butt "
                    f"({GRIP_GAP:.2f} m apart), both the B3 power grip: pinky curled, knuckle row along the haft, "
                    f"wrist straight."], per_row=5)
    print("## movie", movie)


def main():
    kit = Kit()
    print("## left grip mirror", kit.grip_check)
    if MODE == "lab":
        lab(kit)
        return
    full(kit)


if __name__ == "__main__":
    main()

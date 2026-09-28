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

The grips (the author, 2026-09-27: "a lot of the animations are very crude ... Let's start with the Two-Handed
Axe Varangian, which is gripping the axe too close to the bottom. I want him to hold the axe a little more like a
polearm in his default pose as well. One hand close to the upper haft of the axe, and one lower"): in the guard G
the fists hold the haft 0.50 and 0.92 m above the butt (var_common.AXE), the axe in front of him head up by his
right shoulder, butt down by his left hip, like a polearm (gear/NOTES.md: chosen from grids of haft lines, fist
places, edges and grips); in every blow key 0.14 and 0.37 m, the left fist 0.10 m clear of the butt. Each blow
key's right grip point moved up its haft line with the fists (C and S 0.063 m, F 0.032 m; L, W and T, whose arms
reach no further, not at all), F and S then searched (var_common.best_grip). The in-betweens slide the fists along
the haft.

Method (var_common): the canonical staggered stance made upright to the approved guard idle's chest;
per phase the pelvis travel and turn, chest turn and pitch, head kept on the enemy, feet planted (the
lunge's lead foot stepping). Key poses (KEYS) are authored and solved whole: the haft line within 12 deg
of the authored one and the right fist's turn about it chosen together with both arms (both wrists
straight, the blade's edge near the authored direction, the haft clear of the body; the right forearm's
roll kept on one side, TWIST_R); the right grips of L, F, W, S and T were found by the lab's grip search
(var_common.best_grip). In-betweens mix two keys with eased shares, the body a little ahead of the axe
in the downswing and the cut; each is solved along the mixed haft line with both elbows held near
where the two keys' arms, slerped, put them (POLE_HOLD), so no arm can flip. The axe is rigid in the
right fist (its edge along the fist's front); the left fist holds it lower: at the key's own grips on the
haft if it has them, else at AXE's (the guard's).

In the armour (art/varangian/gear/armour.py) both blows' wind-ups and first downswing frames passed his right
elbow through his chin and neck, from in front of him in the guard to above or behind his shoulder when loaded:
the loaded key L and the wound-up key W now hold the axe over his right shoulder with the elbow out to his side
(L's right fist 16 cm lower and 6 cm further out; W's 16 cm lower and 10 cm further out, its haft turned 30 deg
and its left fist 6 cm further down the haft, clear of his face; both forearms rolled the other way; found by
scans of haft lines and fist places), and each blow's phases 2-6 (HEAD_PHASES) are solved keeping his arms clear
of his head and neck (var_common.HEAD; "head=off" leaves that out). The price: the right forearm rolls over
between the guard and the first lift frame and again into the contact, and the right wrist bends up to 21 deg in
the last downswing frame, where the head clearance holds the elbow out.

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
# grips (optional): the left and right fists' places on the haft, m above the butt (else AXE's grip_l and
# grip_r, the guard's); an in-between slides them at the axe share.
BLOWS = (0.14, 0.37)            # the fists in every blow key, m above the butt
KEYS = {
    "G": {"body": {"pelvis": (0.0, 0.0, -0.03), "chest_yaw": 8.0, "chest_pitch": 3.0},
          "grip": (0.44, 0.08, 0.0), "axis": (0.30, 0.52, 0.80), "edge": (1.0, 0.6, 0.0),
          "pole_r": (-0.2, 1.0, -1.0), "pole_l": (-0.2, -1.0, -1.0)},
    "L": {"body": {"pelvis": (-0.05, 0.0, -0.01), "hip_yaw": -8.0, "chest_yaw": -14.0, "chest_pitch": -6.0,
                   "gaze": 3.0, "shrug": {"r": 0.03, "l": 0.03}},
          "grip": (0.02, 0.04, 0.40), "axis": (-0.88, 0.15, 0.40), "edge": (0.403, -0.069, 0.913),
          "pole_r": (0.2, 1.0, 0.3), "pole_l": (0.6, -1.0, 0.0), "grips": BLOWS, "twist_r": (30.0, 110.0)},
    "C": {"body": {"pelvis": (0.05, 0.0, -0.06), "hip_yaw": 10.0, "chest_yaw": 18.0, "chest_pitch": 10.0, "gaze": -2.0},
          "grip": (0.4582, -0.1038, -0.1896), "axis": (0.766, -0.06, 0.643), "edge": (0.643, 0.0, -0.766),
          "pole_r": (0.2, 0.4, 1.0), "pole_l": (0.0, -1.0, -0.3), "grips": BLOWS},
    "F": {"body": {"pelvis": (0.0, -0.03, -0.12), "hip_yaw": 12.0, "chest_yaw": 28.0, "chest_pitch": 26.0,
                   "side": 2.0, "gaze": -12.0},
          "grip": (0.25, -0.273, -0.407), "axis": (0.95, 0.22, -0.22), "edge": (0.2, 0.0, -1.0),
          "pole_r": (0.3, 0.3, 1.0), "pole_l": (-0.2, -1.0, 0.4), "grips": BLOWS},
    "W": {"body": {"pelvis": (-0.05, 0.02, -0.03), "hip_yaw": -16.0, "chest_yaw": -26.0, "chest_pitch": -2.0,
                   "feet": {"l": (0.0, 0.0, 0.02)}},
          "grip": (0.0, 0.10, 0.38), "axis": (-0.899, 0.159, 0.408), "edge": (0.402, -0.071, 0.913),
          "pole_r": (0.0, 1.0, 0.2), "pole_l": (0.5, -1.0, -0.3), "grips": (0.08, BLOWS[1]),
          "twist_r": (30.0, 110.0)},
    "S": {"body": {"pelvis": (0.12, -0.02, -0.10), "hip_yaw": 16.0, "chest_yaw": 24.0, "chest_pitch": 12.0, "gaze": -3.0,
                   "feet": {"l": (0.24, 0.03, 0.0)}},
          "grip": (0.363, -0.408, -0.143), "axis": (0.68, -0.45, 0.58), "edge": (0.4, -0.3, -0.87),
          "pole_r": (0.2, 0.6, 0.8), "pole_l": (-0.2, -1.0, -0.3), "grips": BLOWS},
    "T": {"body": {"pelvis": (0.06, -0.04, -0.13), "hip_yaw": 20.0, "chest_yaw": 34.0, "chest_pitch": 24.0,
                   "side": 3.0, "gaze": -10.0, "feet": {"l": (0.24, 0.03, 0.0)}},
          "grip": (0.04, -0.46, -0.30), "axis": (0.80, -0.45, -0.30), "edge": (0.2, -0.3, -0.9),
          "pole_r": (0.2, 0.5, 1.0), "pole_l": (-0.3, -1.0, 0.3), "grips": BLOWS},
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
# the phases (1-based, per variant) solved keeping his arms clear of his head and neck in the armour's sleeves
# (var_common.HEAD), and the keys among them; "head=off" leaves that out
HEAD_PHASES = {0: (2, 3, 4, 5, 6), 1: (2, 3, 4, 5, 6)}
HEAD_ON = {"on": "head=off" not in ARGS}


def head_keys():
    return {PHASES[v][p - 1][0] for v, ps in HEAD_PHASES.items() for p in ps if len(PHASES[v][p - 1]) == 1}


# --------------------------------------------------------------------------- phase specs

def grips_of(key):
    """(left, right): the fists' places on the haft in a key pose, m above the butt."""
    return tuple(KEYS[key].get("grips", (vc.AXE["grip_l"], vc.AXE["grip_r"])))


def spec(entry):
    """A phase's solve: a key's own, or two keys mixed. A key may have its own pole_weight and twist_r (the right
    forearm's roll range, else TWIST_R); an in-between slides between its keys' ranges at the axe share."""
    if len(entry) == 1:
        k = KEYS[entry[0]]
        return {"body": k["body"], "grip": uvec(*k["grip"]), "rot": vc.frame_q(k["axis"], k["edge"]),
                "pole_r": uvec(*k["pole_r"]).normalized(), "pole_l": uvec(*k["pole_l"]).normalized(),
                "grips": grips_of(entry[0]), "twist_r": tuple(k.get("twist_r", TWIST_R)),
                **({"pole_weight": k["pole_weight"]} if "pole_weight" in k else {})}
    a, b, ta, tb = entry
    ka, kb = KEYS[a], KEYS[b]
    qa, qb = vc.frame_q(ka["axis"], ka["edge"]), vc.frame_q(kb["axis"], kb["edge"])
    if qa.dot(qb) < 0:
        qb = -qb
    return {"body": vc.mix_body(ka["body"], kb["body"], tb, STEP_LIFT), "grip": vc.arc(uvec(*ka["grip"]), uvec(*kb["grip"]), ta),
            "rot": qa.slerp(qb, ta),
            "pole_r": uvec(*ka["pole_r"]).normalized().lerp(uvec(*kb["pole_r"]).normalized(), ta).normalized(),
            "pole_l": uvec(*ka["pole_l"]).normalized().lerp(uvec(*kb["pole_l"]).normalized(), ta).normalized(),
            "grips": tuple(x + (y - x) * ta for x, y in zip(grips_of(a), grips_of(b))),
            "twist_r": tuple(vc.lerp(x, y, ta) for x, y in zip(ka.get("twist_r", TWIST_R), kb.get("twist_r", TWIST_R))),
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
        self.axe = vc.varangian_danish_axe(ctx)
        self.shield = vc.varangian_round_shield(ctx)
        self.steel = vc.varangian_look()                 # the helmet and mail as steel, for the reviews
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
        """Body, then the right arm on the haft line, then the left hand lower on it (s["grips"])."""
        ctx = self.ctx
        grip_l, grip_r = s["grips"]
        pose, leg_short = self.body.pose(s["body"])
        b1.apply_pose(ctx, pose)
        shoulder = ctx.rig.matrix_world @ ctx.rig.pose.bones["upperarm_r"].head
        grip = shoulder + s["grip"]
        rot = s["rot"].to_matrix()
        axis, edge = rot.col[2].normalized(), rot.col[1].normalized()
        pw = s.get("pole_weight", 0.15)
        pose, rep_r, _axis = vc.hold_two_hand(ctx, pose, grip, axis, edge, s["pole_r"], s["pole_l"], grip_r - grip_l,
                                              reach=(-grip_r, vc.AXE["haft"] - grip_r),
                                              window=s.get("window", 12.0), axis_weight=s.get("axis_weight", 0.6),
                                              pole_weight=pw, twist_r=s.get("twist_r", TWIST_R))
        sock = vc.socket_world(ctx, "r")
        axis_got = sock.to_3x3().col[2].normalized()
        edge_got = vc.right_edge(ctx, axis_got)
        butt = sock.translation - axis_got * grip_r
        axe = vc.haft_frame(butt, axis_got, edge_got)
        left_at = butt + axis_got * grip_l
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
        body, _short = self.body.pose(vc.mix_body(KEYS[a]["body"], KEYS[b]["body"], tb, STEP_LIFT))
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


def head_point(kit, pr):
    return kit.ctx.rig.matrix_world @ pr["axe"] @ Vector((0.0, 0.2, vc.AXE["head_z"]))


# --------------------------------------------------------------------------- output

def search_keys(kit, names):
    """Lab aid: a feasible right grip near each named key's (var_common.best_grip); prints it as a KEYS
    entry (from the right shoulder, the unit's axes) and uses it for this run."""
    ctx = kit.ctx
    for k in names:
        vc.HEAD["on"] = HEAD_ON["on"] and k in head_keys()
        s = spec((k,))
        pose, _short = kit.body.pose(s["body"])
        b1.apply_pose(ctx, pose)
        shoulder = ctx.rig.matrix_world @ ctx.rig.pose.bones["upperarm_r"].head
        rot = s["rot"].to_matrix()
        grip_l, grip_r = s["grips"]
        grip, cost, base = vc.best_grip(ctx, pose, shoulder + s["grip"], rot.col[2], rot.col[1], s["pole_r"], s["pole_l"],
                                        grip_r - grip_l, (-grip_r, vc.AXE["haft"] - grip_r),
                                        span=SPAN.get(k, 0.12), twist_r=s["twist_r"])
        rel = tuple(round(v, 3) for v in vc.unit_of(grip - shoulder))
        print(f"## search {k}: grip {rel} cost {cost:.1f} (authored {base:.1f})")
        KEYS[k]["grip"] = rel
    vc.HEAD["on"] = False


def lab(kit):
    if "search" in ARGS:
        search_keys(kit, [a for a in ARGS if a in KEYS])
    poses, props, reps = [], [], {}
    for k in LAB_KEYS:
        vc.HEAD["on"] = HEAD_ON["on"] and k in head_keys()
        pose, rep, pr = kit.build(spec((k,)))
        poses.append(pose)
        props.append(pr)
        reps[k] = rep
        print(f"## key {k}", json.dumps(rep))
    vc.HEAD["on"] = False
    ck = checks(kit, poses, props)
    for k, v in ck.items():
        print(f"## {k}", dict(zip(LAB_KEYS, v)))
    block = vc.render_block(kit.ctx, STATE, poses, LAB_KEYS, "lab", "key poses", lambda i: kit.place_props(props[i]))
    vc.write_manifest(STATE, "lab", [block], "Danish axe: key poses (lab)", [], per_row=len(LAB_KEYS))


def build_all(kit):
    """Keys by the full two-hand solve; each in-between from its two keys (Kit.between); HEAD_PHASES and their
    keys with his head and neck's clearance."""
    keys = {}
    for k in sorted({e[0] for v in PHASES for e in PHASES[v] if len(e) == 1}):
        vc.HEAD["on"] = HEAD_ON["on"] and k in head_keys()
        keys[k] = kit.build(spec((k,)))
    out = {}
    for v in (0, 1):
        poses, props, reps = [], [], []
        for p, entry in enumerate(PHASES[v], 1):
            vc.HEAD["on"] = HEAD_ON["on"] and p in HEAD_PHASES.get(v, ())
            pose, rep, pr = keys[entry[0]] if len(entry) == 1 else kit.between(keys, entry)
            poses.append(pose)
            props.append(pr)
            reps.append(rep)
        out[v] = (poses, props, reps)
    vc.HEAD["on"] = False
    return out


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
           "table_steps_px": vc.table_steps(ctx, poses, [head_point(kit, p) for p in props], TABLES[v]),
           "max_bone_step_deg": b1.max_step_deg(poses, cyclic=True),
           "elbow_r": {k: v2 for k, v2 in b3.elbow_path(ctx, poses, "r").items() if k != "step_mm"},
           "elbow_l": {k: v2 for k, v2 in b3.elbow_path(ctx, poses, "l").items() if k != "step_mm"},
           "feet": b1.check_feet(ctx, poses),
           "planted_drift_mm": ({"l": vc.planted_drift(ctx, poses, "l", range(1, 13)),
                                 "r": vc.planted_drift(ctx, poses, "r", range(1, 13))}
                                if v == 0 else {"l (lead foot, phases 7-9)": vc.planted_drift(ctx, poses, "l", (7, 8, 9)),
                                                "r": vc.planted_drift(ctx, poses, "r", range(1, 13))}),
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
    meta = {"base": vc.OUTFIT.name, "axe": vc.AXE, "grip_gap_m": GRIP_GAP,
            "grips_by_key_m": {k: grips_of(k) for k in KEYS}, "shield": vc.SHIELD_BACK,
            "shield_centre_m": SHIELD_CENTRE, "shield_tilt_deg": SHIELD_TILT, "keys": KEYS,
            "phases": {str(v): [list(e) for e in PHASES[v]] for v in PHASES}, "names": NAMES,
            "carrier": {"state": 106, "variant_0": {"slots": SLOTS[0], "table": TABLES[0]},
                        "variant_1": {"slots": SLOTS[1], "table": TABLES[1]}, "updates_per_entry": UPDATES,
                        "hit_beat": "phase 7 in both", "attack_building": "variant 0 slots, delay 3"},
            "left_grip_mirror": kit.grip_check,
            "head_clearance": {"phases": {str(v): list(p) for v, p in HEAD_PHASES.items()}, "on": HEAD_ON["on"],
                               **{k: vc.HEAD[k] for k in ("radius", "upper", "fore", "from", "samples", "weight")}},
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
        blocks.append(vc.render_block(kit.ctx, STATE, poses, labels, f"v{v}", title,
                                      lambda i, props=props: kit.place_props(props[i])))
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
             f"Danish axe: haft {vc.AXE['haft']:.2f} m, crescent edge 0.30 m; the left and right fists "
             f"{' / '.join(sorted({f'{l:.2f} and {r:.2f} m' for l, r in (grips_of(k) for k in KEYS)}))} above the "
             f"butt (the guard: {grips_of('G')[0]:.2f} and {grips_of('G')[1]:.2f} m). Both fists in the B3 power grip "
             f"(the left mirrored): wrists at most "
             f"{max(c0['wrist_deg_max'], c1['wrist_deg_max']):.1f} deg from straight (limit 8), knuckle rows "
             f"{max(c0['knuckle_deg_max'], c1['knuckle_deg_max']):.1f} deg off the haft. The blade's edge faces the "
             f"right fist's front, so it leads both blows.",
             f"Largest move in any table step (joints / axe head, game px): variant 0 {worst[0]}, variant 1 {worst[1]}. "
             f"Round shield 0.86 m on the back, riding the chest. Game views at {vc.PPM_GAME} px/m."]
    if HEAD_ON["on"]:
        notes.append("His arms kept clear of his head and neck in the armour's sleeves: "
                     + "; ".join(f"variant {v} phases {', '.join(map(str, p))}" for v, p in HEAD_PHASES.items()) + ".")
    vc.write_manifest(STATE, "sheet", blocks, "Varangian B3, loadout 1: Danish axe two-handed, round shield on the back",
                   notes)
    vc.write_manifest(STATE, "hands", [hands], "Varangian B3, loadout 1: both fists on the Danish axe's haft",
                   [f"Right fist {grips_of('G')[1]:.2f} m and left fist {grips_of('G')[0]:.2f} m above the butt in "
                    f"the guard ({grips_of('G')[1] - grips_of('G')[0]:.2f} m apart), both the B3 power grip: pinky "
                    f"curled, knuckle row along the haft, wrist straight."], per_row=5)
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

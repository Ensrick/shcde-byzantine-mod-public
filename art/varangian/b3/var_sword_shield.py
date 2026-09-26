"""Varangian B3 loadout 2: sword and round shield.

The author (2026-09-26): "... the other half having a sword and shield" (round shield), medium speed,
better melee. Sol's first pass (art/varangian/, one short poke filling both blocks, the legs still) is
left as it is.

Carrier: the Swordsman's melee (art/hoplite/CARRIER_SWORDSMAN.md, state 106), the stock unit's own
weapon: two 12-phase variants that alternate, 3 updates per table entry, the swish at counter 4 and the
hit sound at phase 7 in both. Variant 0 (slots 224-319, table 1,2,3,4,4,5,6,7,8,9,9,9,10,11,12; also
attacking buildings) is the overhead cut: 1 guard (sword up in front, shield forward), 2-3 the sword
raised, 4 (held two entries) cocked over the right shoulder, 5-6 the cut down with the weight driving
forward, 7 contact at head height, 8 cutting down, 9 (held three entries) the blow's end low in front,
10-12 back to the guard. Variant 1 (slots 320-415, table 1,2,3,4,5,6,7,7,7,8,9,10,11,12) is the stock
lunge: 2-5 the sword drawn back to the right hip, the weight back, 6 the thrust with a lunging step,
7 (held three entries) full extension, 8-9 the sword drawn back a little, 10-12 the foot back and the
guard. The shield rides the left forearm (the Hoplite's strap socket) and stays forward, opening to his
left as the sword arm drives through.

Method: as var_danish_axe.py (var_common). The sword is weapon-led and one-handed: its blade line and
edge are authored per key; the right fist holds the grip in the B3 power grip with the straightest wrist
(var_common.hold_two_hand without a left hand), the blade's edge along the fist's front. The shield's
strap centre, facing and tilt are authored per key from the left shoulder (b2.place_shield). The right
forearm's roll is kept on one side (TWIST_R, as the Danish axe's); the key grips were found by the lab's
grip search. In-betweens mix two keys with eased shares and hold the right elbow near where the two
keys' arms, slerped, put it.

Run from the repository root (add "lab" for the key poses only, "quick" for the checks only):
  blender --background -t 2 --factory-startup --python-exit-code 1 art/outfits/outfit_varangian.blend \
      --python art/varangian/b3/var_sword_shield.py
then:  py -3 art/varangian/b3/var_sheet.py sword_shield
"""

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import var_common as vc  # noqa: E402
from var_common import b1, b2, b3, uvec  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
MODE = "lab" if "lab" in ARGS else ("quick" if "quick" in ARGS else "full")
STATE = "sword_shield"
TABLES = {0: [1, 2, 3, 4, 4, 5, 6, 7, 8, 9, 9, 9, 10, 11, 12], 1: [1, 2, 3, 4, 5, 6, 7, 7, 7, 8, 9, 10, 11, 12]}
SLOTS = {0: "224-319", 1: "320-415"}
UPDATES = 3
SHIELD_RADIUS = 0.40            # m: a 0.80 m round shield on the arm
BLADE_REACH = (-0.10, vc.SWORD["guard_z"] + 0.022 + vc.SWORD["blade"])   # pommel to tip, m from the grip

# Key poses. body: var_common.Body.pose. grip: the right fist from the right shoulder joint (fwd, right,
# up; m); axis: the blade, grip to tip; edge: where the leading edge faces; pole_r: where the right elbow
# prefers to point. shield: (strap centre from the left shoulder joint (fwd, right, up; m), board turned
# to his left (deg), face tilted up (deg)).
KEYS = {
    "G": {"body": {"pelvis": (0.0, 0.0, -0.03), "chest_yaw": 10.0, "chest_pitch": 4.0},
          "grip": (0.42, 0.10, -0.30), "axis": (0.55, 0.05, 0.83), "edge": (1.0, 0.0, 0.0),
          "pole_r": (-0.2, 1.0, -1.0), "shield": ((0.26, -0.05, -0.14), 36.0, 4.0)},
    "L": {"body": {"pelvis": (-0.04, 0.0, -0.01), "hip_yaw": -8.0, "chest_yaw": -16.0, "chest_pitch": -4.0,
                   "gaze": 2.0, "shrug": {"r": 0.03}},
          "grip": (0.08, -0.04, 0.48), "axis": (-0.60, 0.20, 0.75), "edge": (0.3, 0.0, 1.0),
          "pole_r": (0.2, 1.0, 0.3), "shield": ((0.28, 0.0, -0.10), 30.0, 6.0)},
    "C": {"body": {"pelvis": (0.06, 0.0, -0.06), "hip_yaw": 10.0, "chest_yaw": 22.0, "chest_pitch": 10.0, "gaze": -2.0},
          "grip": (0.48, -0.10, -0.24), "axis": (0.90, -0.05, 0.42), "edge": (0.4, 0.0, -0.9),
          "pole_r": (0.2, 0.4, 1.0), "shield": ((0.16, -0.16, -0.14), 52.0, 2.0)},
    "F": {"body": {"pelvis": (0.02, -0.02, -0.10), "hip_yaw": 14.0, "chest_yaw": 28.0, "chest_pitch": 18.0,
                   "side": 3.0, "gaze": -8.0},
          "grip": (0.28, -0.14, -0.42), "axis": (0.95, 0.05, -0.20), "edge": (0.2, 0.0, -0.95),
          "pole_r": (0.3, 0.3, 1.0), "shield": ((0.20, -0.20, -0.20), 60.0, 0.0)},
    "W": {"body": {"pelvis": (-0.05, 0.02, -0.04), "hip_yaw": -14.0, "chest_yaw": -22.0, "chest_pitch": 2.0,
                   "feet": {"l": (0.0, 0.0, 0.02)}},
          "grip": (0.10, 0.22, -0.32), "axis": (0.85, 0.15, 0.50), "edge": (0.0, -1.0, 0.0),
          "pole_r": (-0.5, 0.8, -0.2), "shield": ((0.26, -0.08, -0.08), 34.0, 4.0)},
    "S": {"body": {"pelvis": (0.14, -0.02, -0.10), "hip_yaw": 16.0, "chest_yaw": 26.0, "chest_pitch": 10.0, "gaze": -2.0,
                   "feet": {"l": (0.26, 0.03, 0.0)}},
          "grip": (0.42, -0.24, -0.26), "axis": (0.93, -0.06, 0.36), "edge": (0.0, -1.0, 0.0),
          "pole_r": (0.0, 1.0, -0.2), "shield": ((0.12, -0.16, -0.12), 55.0, 2.0)},
    "T": {"body": {"pelvis": (0.08, -0.02, -0.08), "hip_yaw": 8.0, "chest_yaw": 14.0, "chest_pitch": 6.0,
                   "feet": {"l": (0.26, 0.03, 0.0)}},
          "grip": (0.44, -0.16, -0.30), "axis": (0.70, 0.15, 0.70), "edge": (0.0, -1.0, 0.0),
          "pole_r": (-0.2, 1.0, -0.6), "shield": ((0.22, -0.12, -0.12), 44.0, 3.0)},
}
PHASES = {0: [("G",), ("G", "L", 0.35, 0.36), ("G", "L", 0.70, 0.72), ("L",), ("L", "C", 0.22, 0.42),
              ("L", "C", 0.62, 0.80), ("C",), ("C", "F", 0.62, 0.62), ("F",), ("F", "G", 0.32, 0.30),
              ("F", "G", 0.68, 0.66), ("F", "G", 0.90, 0.90)],
          1: [("G",), ("G", "W", 0.30, 0.33), ("G", "W", 0.62, 0.66), ("G", "W", 0.88, 0.90), ("W",),
              ("W", "S", 0.55, 0.70), ("S",), ("S", "T", 0.45, 0.45), ("T",), ("T", "G", 0.38, 0.35),
              ("T", "G", 0.72, 0.70), ("T", "G", 0.92, 0.92)]}
NAMES = {0: ["guard", "raise", "raise", "cocked", "cut", "cut", "contact", "cut", "blow's end", "recover",
             "recover", "recover"],
         1: ["guard", "draw", "draw", "draw", "drawn back", "thrust", "full lunge", "withdraw", "withdraw",
             "recover", "recover", "recover"]}
LAB_KEYS = ["G", "L", "C", "F", "W", "S", "T"]
STEP_LIFT = 0.06
INBETWEEN = {"window": 12.0, "axis_weight": 0.8}
POLE_HOLD = 0.6
SPAN = {}
# the right forearm's roll kept on one side through both blows (as the Danish axe's, cost 8 per deg outside)
TWIST_R = tuple(float(v) for v in next((a.split("=")[1].split(",") for a in ARGS if a.startswith("twist=")),
                                       ("-90", "-30")))
vc.TWIST["weight"] = float(next((a.split("=")[1] for a in ARGS if a.startswith("twistw=")), "8"))
FACE = "CC0_Head_Only"


# --------------------------------------------------------------------------- phase specs

def shield_spec(k):
    off, turn, tilt = k["shield"]
    return {"offset": Vector(off), "turn": turn, "tilt": tilt}


def spec(entry):
    if len(entry) == 1:
        k = KEYS[entry[0]]
        return {"body": k["body"], "grip": uvec(*k["grip"]), "rot": vc.frame_q(k["axis"], k["edge"]),
                "pole_r": uvec(*k["pole_r"]).normalized(), "shield": shield_spec(k)}
    a, b, ta, tb = entry
    ka, kb = KEYS[a], KEYS[b]
    qa, qb = vc.frame_q(ka["axis"], ka["edge"]), vc.frame_q(kb["axis"], kb["edge"])
    if qa.dot(qb) < 0:
        qb = -qb
    sa, sb = shield_spec(ka), shield_spec(kb)
    return {"body": vc.mix_body(ka["body"], kb["body"], tb, STEP_LIFT), "grip": vc.arc(uvec(*ka["grip"]), uvec(*kb["grip"]), ta),
            "rot": qa.slerp(qb, ta),
            "pole_r": uvec(*ka["pole_r"]).normalized().lerp(uvec(*kb["pole_r"]).normalized(), ta).normalized(),
            "shield": {"offset": sa["offset"].lerp(sb["offset"], tb), "turn": vc.lerp(sa["turn"], sb["turn"], tb),
                       "tilt": vc.lerp(sa["tilt"], sb["tilt"], tb)},
            **INBETWEEN}


# --------------------------------------------------------------------------- one phase

class Kit:
    def __init__(self):
        ctx = b1.Ctx()
        assert ctx.uniform, "open art/outfits/outfit_varangian.blend"
        b2.attach_spear_to_palm(ctx)                    # the right hand's B3 power-grip digits
        self.ctx = ctx
        self.refs = b1.references(ctx)
        self.body = vc.Body(ctx, self.refs)
        self.sword = vc.build_sword(ctx)
        self.shield = vc.build_round_shield(ctx, "Varangian_B3_Round_Shield_Arm", SHIELD_RADIUS)
        self.masks = vc.hand_masks(ctx)

    def place_shield(self, pose, sh):
        """The left arm strapped behind the shield: strap centre `offset` from the left shoulder, the board
        facing forward turned `turn` deg to his left and tilted `tilt` deg up."""
        ctx = self.ctx
        b1.apply_pose(ctx, pose)
        shoulder = ctx.rig.matrix_world @ ctx.rig.pose.bones["upperarm_l"].head
        t, u = math.radians(sh["turn"]), math.radians(sh["tilt"])
        front = uvec(fwd=math.cos(t) * math.cos(u), right=-math.sin(t) * math.cos(u), up=math.sin(u))
        up = (vc.UP - front * vc.UP.dot(front)).normalized()
        return vc.shield_on_arm(ctx, pose, shoulder + uvec(*sh["offset"]), front, up)

    def build(self, s):
        """Body, then the shield arm, then the sword arm on the blade line."""
        ctx = self.ctx
        pose, leg_short = self.body.pose(s["body"])
        pose, rep_s, board = self.place_shield(pose, s["shield"])
        b1.apply_pose(ctx, pose)
        shoulder = ctx.rig.matrix_world @ ctx.rig.pose.bones["upperarm_r"].head
        grip = shoulder + s["grip"]
        rot = s["rot"].to_matrix()
        axis, edge = rot.col[2].normalized(), rot.col[1].normalized()
        pose, rep_r, _axis = vc.hold_two_hand(ctx, pose, grip, axis, edge, s["pole_r"], None, None, reach=BLADE_REACH,
                                              window=s.get("window", 12.0), axis_weight=s.get("axis_weight", 0.6),
                                              pole_weight=s.get("pole_weight", 0.15), twist_r=TWIST_R)
        sock = vc.socket_world(ctx, "r")
        axis_got = sock.to_3x3().col[2].normalized()
        sword = vc.haft_frame(sock.translation, axis_got, vc.right_edge(ctx, axis_got))
        rep = {"leg_short_mm": leg_short, "right": rep_r, "shield": rep_s,
               "grip_miss_r_mm": round((sock.translation - grip).length * 1000, 1),
               "knuckle_r_deg": round(vc.knuckle_deg(ctx, "r", axis_got), 2)}
        inv = ctx.rig.matrix_world.inverted()
        return pose, rep, {"sword": inv @ sword, "shield": inv @ board}

    def between(self, keys, entry):
        a, b, ta, tb = entry
        body, _short = self.body.pose(vc.mix_body(KEYS[a]["body"], KEYS[b]["body"], tb, STEP_LIFT))
        poles = vc.elbow_poles(self.ctx, vc.arms_between(body, keys[a][0], keys[b][0], ta))
        return self.build(dict(spec(entry), pole_r=poles["r"], pole_weight=POLE_HOLD))

    def place_props(self, props):
        mw = self.ctx.rig.matrix_world
        self.sword.matrix_world = mw @ props["sword"]
        self.shield.matrix_world = mw @ props["shield"]
        bpy.context.view_layer.update()


# --------------------------------------------------------------------------- checks

def face_to_shield(kit, pose, pr):
    """Closest distance (mm) from the face (the head mesh's vertices on the Head bone) and from the helmet
    to the shield board."""
    ctx = kit.ctx
    b1.apply_pose(ctx, pose)
    kit.place_props(pr)
    tree, _co = vc.tree(kit.shield)
    head = next(o for o in ctx.skinned if o.name == FACE)
    names = {g.index: g.name for g in head.vertex_groups}
    mask = np.array([bool(len(v.groups)) and names.get(max(v.groups, key=lambda e: e.weight).group) == "Head"
                     for v in head.data.vertices])
    hco, _ = b1.ac.world_mesh(head)
    mco, _ = b1.ac.world_mesh(ctx.props[b1.HELMET])
    return (round(min(tree.find_nearest(Vector(p))[3] for p in hco[mask][::3]) * 1000, 1),
            round(min(tree.find_nearest(Vector(p))[3] for p in mco[::5]) * 1000, 1))


def checks(kit, poses, props):
    ctx = kit.ctx
    arms, masks = kit.masks
    left_side = masks["arm_l"]
    out = {"sword_body": [], "sword_arms": [], "shield_body": [], "shield_right_arm": [], "sword_shield": [],
           "face_helmet_to_shield_mm": [], "lowest_mm": []}
    sleeve = {s: bpy.data.objects[b2.SLEEVE[s]] for s in "lr"}
    for pose, pr in zip(poses, props):
        b1.apply_pose(ctx, pose)
        kit.place_props(pr)
        out["sword_body"].append(vc.overlaps(ctx, kit.sword, skip=(b2.ARMS_MESH, b2.SLEEVE["l"], b2.SLEEVE["r"])))
        out["sword_arms"].append(b2.overlap_count(kit.sword, arms, ~masks["hand_r"]) + b2.overlap_count(kit.sword, sleeve["l"])
                                 + b2.overlap_count(kit.sword, sleeve["r"]))
        out["shield_body"].append(vc.overlaps(ctx, kit.shield, skip=(b2.ARMS_MESH, b2.SLEEVE["l"], b2.SLEEVE["r"])))
        out["shield_right_arm"].append(b2.overlap_count(kit.shield, arms, ~left_side) + b2.overlap_count(kit.shield, sleeve["r"]))
        out["sword_shield"].append(b2.overlap_count(kit.sword, kit.shield))
        out["face_helmet_to_shield_mm"].append(face_to_shield(kit, pose, pr))
        out["lowest_mm"].append(b1.lowest_mm(ctx, pose))
    return out


def tip_point(kit, pr):
    return kit.ctx.rig.matrix_world @ pr["sword"] @ Vector((0.0, 0.0, BLADE_REACH[1]))


def variant_checks(kit, v, poses, props, reps):
    ctx = kit.ctx
    ck = checks(kit, poses, props)
    return {"wrist_r_deg": [r["right"]["wrist_deg"] for r in reps],
            "wrist_deg_max": max(r["right"]["wrist_deg"] for r in reps),
            "knuckle_deg_max": max(r["knuckle_r_deg"] for r in reps),
            "grip_miss_mm_max": max(r["grip_miss_r_mm"] for r in reps),
            "edge_off_deg": [r["right"]["edge_off_deg"] for r in reps],
            "shield_arm": [(r["shield"]["shield_miss_mm"], r["shield"]["elbow_bend_deg"]) for r in reps],
            "leg_short_mm_max": max(r["leg_short_mm"] for r in reps),
            "table_steps_px": vc.table_steps(ctx, poses, [tip_point(kit, p) for p in props], TABLES[v]),
            "max_bone_step_deg": b1.max_step_deg(poses, cyclic=True),
            "elbow_r": {k: v2 for k, v2 in b3.elbow_path(ctx, poses, "r").items() if k != "step_mm"},
            "elbow_l": {k: v2 for k, v2 in b3.elbow_path(ctx, poses, "l").items() if k != "step_mm"},
            "feet": b1.check_feet(ctx, poses),
            "planted_drift_mm": ({"l": vc.planted_drift(ctx, poses, "l", range(1, 13)),
                                  "r": vc.planted_drift(ctx, poses, "r", range(1, 13))}
                                 if v == 0 else {"l (lead foot, phases 7-9)": vc.planted_drift(ctx, poses, "l", (7, 8, 9)),
                                                 "r": vc.planted_drift(ctx, poses, "r", range(1, 13))}),
            **ck}


# --------------------------------------------------------------------------- output

def search_keys(kit, names):
    ctx = kit.ctx
    for k in names:
        s = spec((k,))
        pose, _short = kit.body.pose(s["body"])
        pose, _rep, _board = kit.place_shield(pose, s["shield"])
        b1.apply_pose(ctx, pose)
        shoulder = ctx.rig.matrix_world @ ctx.rig.pose.bones["upperarm_r"].head
        rot = s["rot"].to_matrix()
        grip, cost, base = vc.best_grip(ctx, pose, shoulder + s["grip"], rot.col[2], rot.col[1], s["pole_r"], None,
                                        None, BLADE_REACH, span=SPAN.get(k, 0.12), twist_r=TWIST_R)
        rel = tuple(round(v, 3) for v in vc.unit_of(grip - shoulder))
        print(f"## search {k}: grip {rel} cost {cost:.1f} (authored {base:.1f})")
        KEYS[k]["grip"] = rel


def lab(kit):
    if "search" in ARGS:
        search_keys(kit, [a for a in ARGS if a in KEYS])
    poses, props = [], []
    for k in LAB_KEYS:
        pose, rep, pr = kit.build(spec((k,)))
        poses.append(pose)
        props.append(pr)
        print(f"## key {k}", json.dumps(rep))
    ck = checks(kit, poses, props)
    for k, v in ck.items():
        print(f"## {k}", dict(zip(LAB_KEYS, v)))
    block = vc.render_block(kit.ctx, STATE, poses, LAB_KEYS, "lab", "key poses", lambda i: kit.place_props(props[i]))
    vc.write_manifest(STATE, "lab", [block], "Sword and shield: key poses (lab)", [], per_row=len(LAB_KEYS))


def build_all(kit):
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


def full(kit):
    built = build_all(kit)
    cks = {}
    for v in (0, 1):
        poses, props, reps = built[v]
        cks[v] = c = variant_checks(kit, v, poses, props, reps)
        print(f"## v{v} wrists", c["wrist_r_deg"], "knuckle max", c["knuckle_deg_max"], "miss", c["grip_miss_mm_max"],
              "legs short", c["leg_short_mm_max"])
        print(f"## v{v} edge off", c["edge_off_deg"])
        print(f"## v{v} shield arm", c["shield_arm"])
        print(f"## v{v} steps", c["table_steps_px"], "bone step", c["max_bone_step_deg"])
        print(f"## v{v} elbows", c["elbow_r"], c["elbow_l"])
        print(f"## v{v} feet", c["feet"], c["planted_drift_mm"])
        for k in ("sword_body", "sword_arms", "shield_body", "shield_right_arm", "sword_shield",
                  "face_helmet_to_shield_mm", "lowest_mm"):
            print(f"## v{v} {k}", c[k])
        if MODE == "quick":
            seq = poses + poses[:1]
            steps = []
            for i in range(12):
                worst = max(b1.BODY, key=lambda n: b1.pose_angle({n: seq[i][n]}, {n: seq[i + 1][n]}))
                steps.append(f"{i + 1}-{(i + 1) % 12 + 1} {worst} {b1.pose_angle({worst: seq[i][worst]}, {worst: seq[i + 1][worst]}):.0f}")
            print(f"## v{v} worst bone per step", steps)
            print(f"## v{v} arm r", [(r["right"].get("swivel_deg"), r["right"].get("twist_deg")) for r in reps])
    if MODE == "quick":
        return
    meta = {"base": vc.OUTFIT.name, "sword": vc.SWORD, "shield_radius_m": SHIELD_RADIUS, "keys": KEYS,
            "phases": {str(v): [list(e) for e in PHASES[v]] for v in PHASES}, "names": NAMES,
            "carrier": {"state": 106, "variant_0": {"slots": SLOTS[0], "table": TABLES[0]},
                        "variant_1": {"slots": SLOTS[1], "table": TABLES[1]}, "updates_per_entry": UPDATES,
                        "hit_beat": "phase 7 in both", "attack_building": "variant 0 slots, delay 3"},
            "checks": {f"variant_{v}": cks[v] for v in (0, 1)}}
    vc.save(STATE, {"Varangian_B3_Sword_Cut": (list(range(1, 13)), built[0][0]),
                    "Varangian_B3_Sword_Lunge": (list(range(1, 13)), built[1][0])},
            {"Varangian_B3_Sword_Cut": {k: [p[k] for p in built[0][1]] for k in ("sword", "shield")},
             "Varangian_B3_Sword_Lunge": {k: [p[k] for p in built[1][1]] for k in ("sword", "shield")}}, meta)
    blocks = []
    for v, title in ((0, f"variant 0: overhead cut (slots {SLOTS[0]}; also attacking buildings)"),
                     (1, f"variant 1: lunging thrust (slots {SLOTS[1]})")):
        poses, props, _reps = built[v]
        labels = [f"{k + 1} {NAMES[v][k]}" for k in range(12)]
        blocks.append(vc.render_block(kit.ctx, STATE, poses, labels, f"v{v}", title,
                                      lambda i, props=props: kit.place_props(props[i])))
    b1.PPM["mp4"] = 200.0
    poses = built[0][0] + built[1][0]
    props = built[0][1] + built[1][1]
    seq = [(k - 1, UPDATES) for k in TABLES[0]] + [(12 + k - 1, UPDATES) for k in TABLES[1]]
    movie = b1.render_mp4(kit.ctx, STATE, poses, seq, loops=2, name=STATE, hook=lambda i: kit.place_props(props[i]))
    c0, c1 = cks[0], cks[1]
    worst = {v: max(max(s) for s in cks[v]["table_steps_px"].values()) for v in (0, 1)}
    face = min(min(f for f, _h in cks[v]["face_helmet_to_shield_mm"]) for v in (0, 1))
    notes = [f"Swordsman melee, 12 phases per variant, 3 updates per table entry (40 per second); the hit sound comes "
             f"at phase 7 in both. The movie plays variant 0 then 1, twice, as a fight alternates them.",
             f"Sword: blade {vc.SWORD['blade']:.2f} m; the right fist in the B3 power grip, wrist at most "
             f"{max(c0['wrist_deg_max'], c1['wrist_deg_max']):.1f} deg from straight (limit 8), knuckle row "
             f"{max(c0['knuckle_deg_max'], c1['knuckle_deg_max']):.1f} deg off the grip. Round shield "
             f"{2 * SHIELD_RADIUS:.2f} m on the left forearm; the face stays at least {face:.0f} mm behind the board.",
             f"Largest move in any table step (joints / sword tip, game px): variant 0 {worst[0]}, variant 1 {worst[1]}. "
             f"Game views at {vc.PPM_GAME} px/m."]
    vc.write_manifest(STATE, "sheet", blocks, "Varangian B3, loadout 2: sword and round shield", notes)
    print("## movie", movie)


def main():
    kit = Kit()
    if MODE == "lab":
        lab(kit)
        return
    full(kit)


if __name__ == "__main__":
    main()

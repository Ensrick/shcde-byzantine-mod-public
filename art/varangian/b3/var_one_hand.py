"""Varangian B3: the builder for a one-handed weapon with the round shield on the left forearm
(loadouts 2 and 3). Each loadout's script holds only its configuration (a Loadout) and calls run().

Method (var_common): the canonical staggered stance made upright to the approved guard idle's chest, per
phase the pelvis travel and turn, chest turn and pitch, head kept on the enemy, feet planted (the lunge's
lead foot stepping). The weapon is weapon-led: its line and edge are authored per key; the right fist
holds the grip in the B3 power grip with the straightest wrist (var_common.hold_two_hand without a left
hand), the edge along the fist's front, the right forearm's roll kept on one side (twist_r). The
shield's strap centre, facing and tilt are authored per key from the left shoulder (b2.place_shield).
In-betweens mix two keys with eased shares and hold the right elbow near where the two keys' arms,
slerped, put it. The loadout's head phases (Loadout.head) are solved keeping the arms clear of his head and
neck in the armour's sleeves (var_common.HEAD; "head=off" leaves that out). "lab" renders the key poses;
"lab search K1 K2" finds a feasible right grip near each named key (var_common.best_grip) for its KEYS entry;
"quick" prints the checks only.
"""

import json
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import var_common as vc  # noqa: E402
from var_common import b1, b2, b3, uvec  # noqa: E402

TABLES = {0: [1, 2, 3, 4, 4, 5, 6, 7, 8, 9, 9, 9, 10, 11, 12], 1: [1, 2, 3, 4, 5, 6, 7, 7, 7, 8, 9, 10, 11, 12]}
SLOTS = {0: "224-319", 1: "320-415"}
UPDATES = 3                     # delay 2: each table entry lasts 3 updates at 40 per second
FACE = "CC0_Head_Only"
HEAD_ON = {"on": True}          # the head phases' clearance ("head=off": none, as before it)


@dataclass
class Loadout:
    """One loadout. keys: {name: {body, grip, axis, edge, pole_r, shield}}: body as var_common.Body.pose;
    grip the right fist from the right shoulder joint (fwd, right, up; m); axis the weapon, grip to tip;
    edge where the leading edge faces; pole_r where the right elbow prefers to point; shield (strap centre
    from the left shoulder joint (fwd, right, up; m), board turned to his left (deg), face tilted up (deg));
    optional pole_weight and twist_r (the right forearm's roll range, else the loadout's).
    phases: {variant: [(key,) or (key a, key b, weapon share, body share), ...]} (12 each).
    head: {variant: phases (1-based)} solved with his head and neck's clearance (var_common.HEAD), and the keys
    among them."""
    state: str
    title: str
    weapon: str                                  # the prop's name in the data and the checks
    build_weapon: Callable
    reach: tuple                                 # m along the weapon from the grip: butt end, far end
    keys: dict
    phases: dict
    names: dict
    variants: dict                               # {variant: (action name, sheet heading)}
    weapon_note: Callable                        # checks -> the sheet's weapon line
    shield_radius: float = 0.40
    twist_r: tuple = (-90.0, -30.0)
    twist_weight: float = 8.0
    inbetween: dict = field(default_factory=lambda: {"window": 12.0, "axis_weight": 0.8})
    pole_hold: float = 0.6
    step_lift: float = 0.06
    span: dict = field(default_factory=dict)
    meta: dict = field(default_factory=dict)
    head: dict = field(default_factory=dict)


# --------------------------------------------------------------------------- phase specs

def shield_spec(k):
    off, turn, tilt = k["shield"]
    return {"offset": Vector(off), "turn": turn, "tilt": tilt}


def spec(cfg, entry):
    """A phase's solve: a key's own, or two keys mixed. A key may have its own pole_weight and twist_r (the right
    forearm's roll range, else the loadout's); an in-between slides between its keys' ranges at the weapon share."""
    if len(entry) == 1:
        k = cfg.keys[entry[0]]
        return {"body": k["body"], "grip": uvec(*k["grip"]), "rot": vc.frame_q(k["axis"], k["edge"]),
                "pole_r": uvec(*k["pole_r"]).normalized(), "shield": shield_spec(k),
                "twist_r": tuple(k.get("twist_r", cfg.twist_r)),
                **({"pole_weight": k["pole_weight"]} if "pole_weight" in k else {})}
    a, b, ta, tb = entry
    ka, kb = cfg.keys[a], cfg.keys[b]
    qa, qb = vc.frame_q(ka["axis"], ka["edge"]), vc.frame_q(kb["axis"], kb["edge"])
    if qa.dot(qb) < 0:
        qb = -qb
    sa, sb = shield_spec(ka), shield_spec(kb)
    return {"body": vc.mix_body(ka["body"], kb["body"], tb, cfg.step_lift),
            "grip": vc.arc(uvec(*ka["grip"]), uvec(*kb["grip"]), ta), "rot": qa.slerp(qb, ta),
            "pole_r": uvec(*ka["pole_r"]).normalized().lerp(uvec(*kb["pole_r"]).normalized(), ta).normalized(),
            "shield": {"offset": sa["offset"].lerp(sb["offset"], tb), "turn": vc.lerp(sa["turn"], sb["turn"], tb),
                       "tilt": vc.lerp(sa["tilt"], sb["tilt"], tb)},
            "twist_r": tuple(vc.lerp(x, y, ta) for x, y in zip(ka.get("twist_r", cfg.twist_r),
                                                                kb.get("twist_r", cfg.twist_r))),
            **cfg.inbetween}


# --------------------------------------------------------------------------- one phase

class Kit:
    def __init__(self, cfg):
        ctx = b1.Ctx()
        assert ctx.uniform, "open art/outfits/outfit_varangian.blend"
        b2.attach_spear_to_palm(ctx)                    # the right hand's B3 power-grip digits
        self.cfg, self.ctx = cfg, ctx
        self.refs = b1.references(ctx)
        self.body = vc.Body(ctx, self.refs)
        self.weapon = cfg.build_weapon(ctx)
        self.shield = vc.varangian_round_shield(ctx, "Varangian_B3_Round_Shield_Arm", cfg.shield_radius)
        self.steel = vc.varangian_look()                 # the helmet and mail as steel, for the reviews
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
        """Body, then the shield arm, then the weapon arm on the weapon's line."""
        ctx, cfg = self.ctx, self.cfg
        pose, leg_short = self.body.pose(s["body"])
        pose, rep_s, board = self.place_shield(pose, s["shield"])
        b1.apply_pose(ctx, pose)
        shoulder = ctx.rig.matrix_world @ ctx.rig.pose.bones["upperarm_r"].head
        grip = shoulder + s["grip"]
        rot = s["rot"].to_matrix()
        axis, edge = rot.col[2].normalized(), rot.col[1].normalized()
        pose, rep_r, _axis = vc.hold_two_hand(ctx, pose, grip, axis, edge, s["pole_r"], None, None, reach=cfg.reach,
                                              window=s.get("window", 12.0), axis_weight=s.get("axis_weight", 0.6),
                                              pole_weight=s.get("pole_weight", 0.15),
                                              twist_r=s.get("twist_r", cfg.twist_r))
        sock = vc.socket_world(ctx, "r")
        axis_got = sock.to_3x3().col[2].normalized()
        weapon = vc.haft_frame(sock.translation, axis_got, vc.right_edge(ctx, axis_got))
        rep = {"leg_short_mm": leg_short, "right": rep_r, "shield": rep_s,
               "grip_miss_r_mm": round((sock.translation - grip).length * 1000, 1),
               "knuckle_r_deg": round(vc.knuckle_deg(ctx, "r", axis_got), 2)}
        inv = ctx.rig.matrix_world.inverted()
        return pose, rep, {cfg.weapon: inv @ weapon, "shield": inv @ board}

    def between(self, keys, entry):
        cfg = self.cfg
        a, b, ta, tb = entry
        body, _short = self.body.pose(vc.mix_body(cfg.keys[a]["body"], cfg.keys[b]["body"], tb, cfg.step_lift))
        poles = vc.elbow_poles(self.ctx, vc.arms_between(body, keys[a][0], keys[b][0], ta))
        return self.build(dict(spec(cfg, entry), pole_r=poles["r"], pole_weight=cfg.pole_hold))

    def place_props(self, props):
        mw = self.ctx.rig.matrix_world
        self.weapon.matrix_world = mw @ props[self.cfg.weapon]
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
    ctx, w = kit.ctx, kit.cfg.weapon
    arms, masks = kit.masks
    out = {f"{w}_body": [], f"{w}_arms": [], "shield_body": [], "shield_right_arm": [], f"{w}_shield": [],
           "face_helmet_to_shield_mm": [], "lowest_mm": []}
    sleeve = {s: bpy.data.objects[b2.SLEEVE[s]] for s in "lr"}
    for pose, pr in zip(poses, props):
        b1.apply_pose(ctx, pose)
        kit.place_props(pr)
        out[f"{w}_body"].append(vc.overlaps(ctx, kit.weapon, skip=(b2.ARMS_MESH, b2.SLEEVE["l"], b2.SLEEVE["r"])))
        out[f"{w}_arms"].append(b2.overlap_count(kit.weapon, arms, ~masks["hand_r"])
                                + b2.overlap_count(kit.weapon, sleeve["l"]) + b2.overlap_count(kit.weapon, sleeve["r"]))
        out["shield_body"].append(vc.overlaps(ctx, kit.shield, skip=(b2.ARMS_MESH, b2.SLEEVE["l"], b2.SLEEVE["r"])))
        out["shield_right_arm"].append(b2.overlap_count(kit.shield, arms, ~masks["arm_l"])
                                       + b2.overlap_count(kit.shield, sleeve["r"]))
        out[f"{w}_shield"].append(b2.overlap_count(kit.weapon, kit.shield))
        out["face_helmet_to_shield_mm"].append(face_to_shield(kit, pose, pr))
        out["lowest_mm"].append(b1.lowest_mm(ctx, pose))
    return out


def far_point(kit, pr):
    return kit.ctx.rig.matrix_world @ pr[kit.cfg.weapon] @ Vector((0.0, 0.0, kit.cfg.reach[1]))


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
            "table_steps_px": vc.table_steps(ctx, poses, [far_point(kit, p) for p in props], TABLES[v]),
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
    ctx, cfg = kit.ctx, kit.cfg
    for k in names:
        vc.HEAD["on"] = HEAD_ON["on"] and k in head_keys(cfg)
        s = spec(cfg, (k,))
        pose, _short = kit.body.pose(s["body"])
        pose, _rep, _board = kit.place_shield(pose, s["shield"])
        b1.apply_pose(ctx, pose)
        shoulder = ctx.rig.matrix_world @ ctx.rig.pose.bones["upperarm_r"].head
        rot = s["rot"].to_matrix()
        grip, cost, base = vc.best_grip(ctx, pose, shoulder + s["grip"], rot.col[2], rot.col[1], s["pole_r"], None,
                                        None, cfg.reach, span=cfg.span.get(k, 0.12), twist_r=s["twist_r"])
        rel = tuple(round(v, 3) for v in vc.unit_of(grip - shoulder))
        print(f"## search {k}: grip {rel} cost {cost:.1f} (authored {base:.1f})")
        cfg.keys[k]["grip"] = rel
    vc.HEAD["on"] = False


def lab(kit, args):
    cfg = kit.cfg
    if "search" in args:
        search_keys(kit, [a for a in args if a in cfg.keys])
    names = sorted(cfg.keys, key=list(cfg.keys).index)
    poses, props = [], []
    for k in names:
        vc.HEAD["on"] = HEAD_ON["on"] and k in head_keys(cfg)
        pose, rep, pr = kit.build(spec(cfg, (k,)))
        poses.append(pose)
        props.append(pr)
        print(f"## key {k}", json.dumps(rep))
    vc.HEAD["on"] = False
    ck = checks(kit, poses, props)
    for k, v in ck.items():
        print(f"## {k}", dict(zip(names, v)))
    block = vc.render_block(kit.ctx, cfg.state, poses, names, "lab", "key poses", lambda i: kit.place_props(props[i]))
    vc.write_manifest(cfg.state, "lab", [block], f"{cfg.title}: key poses (lab)", [], per_row=len(names))


def head_keys(cfg):
    """The keys solved with his head and neck's clearance: those among cfg.head's phases."""
    return {cfg.phases[v][p - 1][0] for v, ps in cfg.head.items() for p in ps if len(cfg.phases[v][p - 1]) == 1}


def build_all(kit):
    cfg = kit.cfg
    on = HEAD_ON["on"]
    keys = {}
    for k in sorted({e[0] for v in cfg.phases for e in cfg.phases[v] if len(e) == 1}):
        vc.HEAD["on"] = on and k in head_keys(cfg)
        keys[k] = kit.build(spec(cfg, (k,)))
    out = {}
    for v in (0, 1):
        poses, props, reps = [], [], []
        for p, entry in enumerate(cfg.phases[v], 1):
            vc.HEAD["on"] = on and p in cfg.head.get(v, ())
            pose, rep, pr = keys[entry[0]] if len(entry) == 1 else kit.between(keys, entry)
            poses.append(pose)
            props.append(pr)
            reps.append(rep)
        out[v] = (poses, props, reps)
    vc.HEAD["on"] = False
    return out


def full(kit, quick):
    cfg, w = kit.cfg, kit.cfg.weapon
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
        for k in (f"{w}_body", f"{w}_arms", "shield_body", "shield_right_arm", f"{w}_shield",
                  "face_helmet_to_shield_mm", "lowest_mm"):
            print(f"## v{v} {k}", c[k])
        if quick:
            seq = poses + poses[:1]
            steps = []
            for i in range(12):
                worst = max(b1.BODY, key=lambda n: b1.pose_angle({n: seq[i][n]}, {n: seq[i + 1][n]}))
                steps.append(f"{i + 1}-{(i + 1) % 12 + 1} {worst} {b1.pose_angle({worst: seq[i][worst]}, {worst: seq[i + 1][worst]}):.0f}")
            print(f"## v{v} worst bone per step", steps)
            print(f"## v{v} arm r", [(r["right"].get("swivel_deg"), r["right"].get("twist_deg")) for r in reps])
    if quick:
        return
    meta = {"base": vc.OUTFIT.name, **cfg.meta, "shield_radius_m": cfg.shield_radius, "keys": cfg.keys,
            "phases": {str(v): [list(e) for e in cfg.phases[v]] for v in cfg.phases}, "names": cfg.names,
            "carrier": {"state": 106, "variant_0": {"slots": SLOTS[0], "table": TABLES[0]},
                        "variant_1": {"slots": SLOTS[1], "table": TABLES[1]}, "updates_per_entry": UPDATES,
                        "hit_beat": "phase 7 in both", "attack_building": "variant 0 slots, delay 3"},
            "head_clearance": {"phases": {str(v): list(p) for v, p in cfg.head.items()}, "on": HEAD_ON["on"],
                               **{k: vc.HEAD[k] for k in ("radius", "upper", "fore", "from", "samples", "weight")}},
            "checks": {f"variant_{v}": cks[v] for v in (0, 1)}}
    acts = {v: cfg.variants[v][0] for v in (0, 1)}
    vc.save(cfg.state, {acts[v]: (list(range(1, 13)), built[v][0]) for v in (0, 1)},
            {acts[v]: {k: [p[k] for p in built[v][1]] for k in (w, "shield")} for v in (0, 1)}, meta)
    blocks = []
    for v in (0, 1):
        poses, props, _reps = built[v]
        labels = [f"{k + 1} {cfg.names[v][k]}" for k in range(12)]
        blocks.append(vc.render_block(kit.ctx, cfg.state, poses, labels, f"v{v}", cfg.variants[v][1],
                                      lambda i, props=props: kit.place_props(props[i])))
    b1.PPM["mp4"] = 200.0
    poses = built[0][0] + built[1][0]
    props = built[0][1] + built[1][1]
    seq = [(k - 1, UPDATES) for k in TABLES[0]] + [(12 + k - 1, UPDATES) for k in TABLES[1]]
    movie = b1.render_mp4(kit.ctx, cfg.state, poses, seq, loops=2, name=cfg.state,
                          hook=lambda i: kit.place_props(props[i]))
    worst = {v: max(max(s) for s in cks[v]["table_steps_px"].values()) for v in (0, 1)}
    face = min(min(f for f, _h in cks[v]["face_helmet_to_shield_mm"]) for v in (0, 1))
    notes = [f"Swordsman melee, 12 phases per variant, 3 updates per table entry (40 per second); the hit sound comes "
             f"at phase 7 in both. The movie plays variant 0 then 1, twice, as a fight alternates them.",
             f"{cfg.weapon_note(cks)} Round shield {2 * cfg.shield_radius:.2f} m on the left forearm; the face stays at "
             f"least {face:.0f} mm behind the board.",
             f"Largest move in any table step (joints / {w}'s far end, game px): variant 0 {worst[0]}, "
             f"variant 1 {worst[1]}. Game views at {vc.PPM_GAME} px/m."]
    if cfg.head and HEAD_ON["on"]:
        notes.append("His arms kept clear of his head and neck in the armour's sleeves: "
                     + "; ".join(f"variant {v} phases {', '.join(map(str, p))}" for v, p in cfg.head.items()) + ".")
    vc.write_manifest(cfg.state, "sheet", blocks, cfg.title, notes)
    print("## movie", movie)


def run(cfg):
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    cfg.twist_r = tuple(float(v) for v in next((a.split("=")[1].split(",") for a in args if a.startswith("twist=")),
                                               cfg.twist_r))
    vc.TWIST["weight"] = float(next((a.split("=")[1] for a in args if a.startswith("twistw=")), cfg.twist_weight))
    HEAD_ON["on"] = "head=off" not in args
    kit = Kit(cfg)
    if "lab" in args:
        lab(kit, args)
        return
    full(kit, "quick" in args)

"""Fifth-list item 2c: three Swordsman victory cheers.

The first four B3 overhead-attack poses supply a proved guard-to-raised-weapon
path.  A short whole-body lift and arch make the held high pose a cheer rather
than another attack wind-up.  The return retraces that safe path to guard.
The weapon hangs from the right hand as each of those poses holds it (the
Danish axe's fists slide down its haft from the guard to the loaded blow).
The native carrier addresses the 64 frames phase-major, four facing pairs per
phase: slot = 448 + 4 * (phase - 1) + pair.
"""

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import varangian_core_common as core

b1, b2, b3, vc = core.b1, core.b2, core.b3, core.vc

PHASES = 16
GAME_PPM = 57.37
KEYS = (0, 2, 4, 6, 8, 10, 12, 15)
# B3 chop positions, zero-based.  The curve eases up into the held pose,
# gives it four native frames, then eases down.  Phases 1 and 16 meet at guard.
PATH = (0.0, 0.20, 0.56, 1.05, 1.58, 2.13, 2.64, 3.0,
        3.0, 3.0, 2.72, 2.19, 1.55, 0.98, 0.43, 0.0)
# The Danish chop's right forearm rolls over between its guard and its first lift frame (var_danish_axe: the elbow
# goes out to his side, clear of his face in the armour), where a blend of the two would lose the haft: its cheer
# steps from the guard to that frame as the chop does, then rises through the chop's own lift. It holds a little
# short of the loaded key, where the arch would bring his face into his left forearm's vambrace.
PATH_DANISH = (0.0, 1.0, 1.3, 1.65, 2.05, 2.45, 2.75, 2.9,
               2.9, 2.9, 2.7, 2.3, 1.85, 1.4, 1.0, 0.0)
assert len(PATH) == len(PATH_DANISH) == PHASES


def path_of(state):
    return PATH_DANISH if state == "danish_axe" else PATH


def attack_poses(state):
    cfg = core.LOADOUTS[state]
    payload = json.loads((core.HERE / "b3" / "data" / f"{state}.json").read_text(encoding="utf-8"))
    action = payload["actions"][cfg["attack"]]
    return [core.pose_at(action, i) for i in range(4)]


def attack_holds(ctx, kit, source):
    """How the right fist holds the weapon in each of the B3 phases: the weapon's frame on the right hand, and the
    fists' places along it (m from its origin; the Danish axe's fists slide up and down its haft between the guard
    and the blows, var_danish_axe.KEYS)."""
    payload = json.loads((core.HERE / "b3" / "data" / f"{kit['state']}.json").read_text(encoding="utf-8"))
    action = payload["actions"][kit["cfg"]["attack"]]
    weapon = kit["cfg"]["weapon"]
    holds = []
    for i, pose in enumerate(source):
        b1.apply_pose(ctx, pose)
        pb = ctx.rig.pose.bones
        held = core.matrix_at(action, weapon, i)
        at = {s: (held.inverted() @ pb[f"hand_{s}"].matrix @ b2.palm_socket(s)).translation.z for s in "lr"}
        holds.append({"anchor": pb["hand_r"].matrix.inverted() @ held, "grip_r": at["r"], "grip_l": at["l"]})
    return holds


def hold_at(holds, pos):
    """The hold at a B3 chop position: the weapon's frame on the right hand and the fists' places, interpolated."""
    lo = min(len(holds) - 2, int(pos))
    t = pos - lo
    a, b = holds[lo], holds[lo + 1]
    (la, ra, _sa), (lb, rb, _sb) = a["anchor"].decompose(), b["anchor"].decompose()
    anchor = Matrix.Translation(la.lerp(lb, t)) @ ra.slerp(rb, t).to_matrix().to_4x4()
    return {"anchor": anchor, "grip_r": a["grip_r"] + (b["grip_r"] - a["grip_r"]) * t,
            "grip_l": a["grip_l"] + (b["grip_l"] - a["grip_l"]) * t}


def mix(a, b, t):
    """Interpolate every native rig channel, taking the short quaternion arc."""
    return {name: (a[name][0].slerp(b[name][0], t), a[name][1].lerp(b[name][1], t))
            for name in a}


def smoothstep(t):
    return t * t * (3.0 - 2.0 * t)


def fix_danish_left_grip(ctx, hold):
    """Keep the interpolated elbow bend while seating the left fist on the haft.

    The original B3 key poses solve both arms together, but plain quaternion
    interpolation between those solutions can miss the rigid haft by centimetres.
    Moving the left hand target with a two-bone solve preserves its forearm roll
    and existing bend plane, so there is no searched swivel to hop between frames.
    The axe hangs from the right hand as this phase's hold has it, and the left fist
    goes to its place on the haft there.
    """
    rig = ctx.rig
    pb = rig.pose.bones
    axe = pb["hand_r"].matrix @ hold["anchor"]
    left_at = axe @ Vector((0, 0, hold["grip_l"]))
    hand = pb["hand_l"]
    socket_offset = hand.matrix.to_3x3() @ b2.palm_socket("l").translation
    target_hand = rig.matrix_world @ (left_at - socket_offset)
    b1.solve_limb(ctx, b1.ARMS["l"], target_hand, hand.matrix.to_quaternion())


def build_celebrate(ctx, kit):
    """The poses, and each one's hold (hold_at): the weapon on the right hand and the fists' places."""
    source = attack_poses(kit["state"])
    holds = attack_holds(ctx, kit, source)
    b1.apply_pose(ctx, kit["guard"])
    mw = ctx.rig.matrix_world
    ankle = {s: mw @ ctx.rig.pose.bones[f"foot_{s}"].head for s in "lr"}
    foot_rot = {s: ctx.rig.pose.bones[f"foot_{s}"].matrix.to_quaternion() for s in "lr"}
    poses, held = [], []
    for pos in path_of(kit["state"]):
        held.append(hold_at(holds, pos))
        if pos == 0.0:
            poses.append({name: (q.copy(), loc.copy()) for name, (q, loc) in source[0].items()})
            continue
        lo = min(2, int(pos))
        t = pos - lo
        pose = mix(source[lo], source[lo + 1], t)
        accent = smoothstep(pos / 3.0)
        # The shoulders, face and weapon rise together.  Local arm channels
        # stay from the B3 solved poses, preserving the two-handed axe grip.
        dz = 0.020 * accent
        q, loc = pose["pelvis"]
        pose["pelvis"] = (q, loc + b1.pelvis_shift(ctx, pose, dz))
        b1.apply_pose(ctx, pose)
        rig = ctx.rig
        b1.rotate_local(rig, "spine_01", b1.LAT, math.radians(-1.0 * accent))
        b1.rotate_local(rig, "spine_02", b1.LAT, math.radians(-2.0 * accent))
        b1.rotate_local(rig, "spine_03", b1.LAT, math.radians(-2.0 * accent))
        b1.rotate_local(rig, "neck_01", b1.LAT, math.radians(1.1 * accent))
        b1.rotate_local(rig, "Head", b1.LAT, math.radians(1.4 * accent))
        for side in "lr":
            b1.solve_leg(ctx, side, ankle[side], foot_rot[side])
        if kit["state"] == "danish_axe":
            fix_danish_left_grip(ctx, held[-1])
        poses.append(b1.capture(rig))
    return poses, held


def hold_matrices(ctx, kit, pose, hold):
    """The props' armature-space matrices in a pose: the weapon on the right hand as the hold has it."""
    mats = core.prop_matrices(ctx, kit, pose)
    mats[kit["cfg"]["weapon"]] = ctx.rig.pose.bones["hand_r"].matrix @ hold["anchor"]
    return mats


SWING_STEP_DEG, SWING_MAX_DEG = 0.5, 20.0


def clear_back_shield(ctx, kit, poses, mats):
    """The Danish shield rides the chest (spine_03). In the cheer's arch its lower half meets his seat, so in those
    phases it swings out about its top edge, as a slung shield would, just far enough to clear the body and arms
    (SWING_STEP_DEG steps). Each phase takes the largest swing of its neighbours, so it eases in and out. Returns
    the swing per phase (deg); mats are changed in place."""
    shield = kit["objects"]["shield"]
    top = Vector((0.0, 0.0, kit["cfg"]["shield_radius"] + vc.SHIELD_RIM))    # its frame: +Y out of the face

    def hinge(deg):
        return Matrix.Translation(top) @ Matrix.Rotation(math.radians(deg), 4, "X") @ Matrix.Translation(-top)

    need = []
    for pose, props in zip(poses, mats):
        b1.apply_pose(ctx, pose)
        deg = 0.0
        while True:
            core.place_props(ctx, kit, {"shield": props["shield"] @ hinge(deg)})
            if not sum(vc.overlaps(ctx, shield).values()):
                break
            deg += SWING_STEP_DEG
            assert deg <= SWING_MAX_DEG, "the back shield cannot swing clear of the body"
        need.append(deg)
    swing = [max(need[max(0, i - 1):i + 2]) for i in range(len(need))]
    for props, deg in zip(mats, swing):
        props["shield"] = props["shield"] @ hinge(deg)
    return swing


def shield_face_clearance(ctx, kit, pose, props):
    """B3's face/helmet-to-shield distance check on the held-shield loadouts."""
    b1.apply_pose(ctx, pose)
    core.place_props(ctx, kit, props)
    tree, _vertices = vc.tree(kit["objects"]["shield"])
    head = next(o for o in ctx.skinned if o.name == "CC0_Head_Only")
    names = {g.index: g.name for g in head.vertex_groups}
    mask = np.array([bool(len(v.groups)) and names.get(max(v.groups, key=lambda e: e.weight).group) == "Head"
                     for v in head.data.vertices])
    hco, _ = b1.ac.world_mesh(head)
    mco, _ = b1.ac.world_mesh(ctx.props[b1.HELMET])
    face = min(tree.find_nearest(Vector(v))[3] for v in hco[mask][::3])
    helmet = min(tree.find_nearest(Vector(v))[3] for v in mco[::5])
    return round(face * 1000, 1), round(helmet * 1000, 1)


def validate(ctx, kit, poses, mats, holds):
    weapon = kit["cfg"]["weapon"]
    ankle = {s: [] for s in "lr"}
    sole, wrist_r, wrist_l, grip_r, grip_l, knuckle_r, knuckle_l = [], [], [], [], [], [], []
    face_clear = []
    for pose, props, hold in zip(poses, mats, holds):
        b1.apply_pose(ctx, pose)
        rig, mw = ctx.rig, ctx.rig.matrix_world
        for side in "lr":
            ankle[side].append(mw @ rig.pose.bones[f"foot_{side}"].head)
        sole.append((b1.sole_min(ctx) - b1.CONTACT_Z) * 1000)
        axis = props[weapon].to_3x3().col[2].normalized()
        wrist_r.append(b2.wrist_bend(ctx, "r"))
        knuckle_r.append(vc.knuckle_deg(ctx, "r", axis))
        sr = mw.inverted() @ vc.socket_world(ctx, "r").translation
        right_at = Vector((0, 0, hold["grip_r"])) if kit["state"] == "danish_axe" else Vector()
        grip_r.append((sr - props[weapon] @ right_at).length * 1000)
        if kit["state"] == "danish_axe":
            wrist_l.append(vc.wrist_bend(ctx, "l"))
            knuckle_l.append(vc.knuckle_deg(ctx, "l", axis))
            sl = mw.inverted() @ vc.socket_world(ctx, "l").translation
            grip_l.append((sl - props[weapon] @ Vector((0, 0, hold["grip_l"]))).length * 1000)
        else:
            face_clear.append(shield_face_clearance(ctx, kit, pose, props))
    drift = max((v - ankle[side][0]).length for side in "lr" for v in ankle[side]) * 1000
    check = {
        "planted_ankle_drift_mm": round(drift, 2),
        "sole_above_contact_mm_min_max": [round(min(sole), 1), round(max(sole), 1)],
        "right_wrist_deg_max": round(max(wrist_r), 2),
        "right_knuckle_deg_max": round(max(knuckle_r), 2),
        "right_grip_miss_mm_max": round(max(grip_r), 2),
        "left_wrist_deg_max": round(max(wrist_l), 2) if wrist_l else None,
        "left_knuckle_deg_max": round(max(knuckle_l), 2) if knuckle_l else None,
        "left_grip_miss_mm_max": round(max(grip_l), 2) if grip_l else None,
        "face_to_shield_mm_min": min(v[0] for v in face_clear) if face_clear else None,
        "helmet_to_shield_mm_min": min(v[1] for v in face_clear) if face_clear else None,
        "right_elbow_path": {k: v for k, v in b3.elbow_path(ctx, poses, "r").items() if k != "step_mm"},
        "left_elbow_path": {k: v for k, v in b3.elbow_path(ctx, poses, "l").items() if k != "step_mm"},
        "body_step_deg_max": b1.max_step_deg(poses, cyclic=True),
        "b3_chop_positions": path_of(kit["state"]),
        "carrier": "Swordsman celebrate, slots 448-511, 16 phases x 4 facing pairs, phase-major",
        "slot_formula": "448 + 4 * (phase - 1) + pair; phase=1..16, pair=facing//2=0..3",
        "review_timing": "5 updates/phase at 40 Hz; 80 updates (2 s) per loop",
    }
    assert drift < 3.0, check
    assert max(wrist_r) < 12.0, check
    assert max(grip_r) < 8.0, check
    if grip_l:
        assert max(grip_l) < 8.0, check
    if face_clear:
        assert check["face_to_shield_mm_min"] > 20.0, check
        assert check["helmet_to_shield_mm_min"] > 15.0, check
    return check


def prepare_review(state):
    work = core.WORK / state
    if work.exists():
        for path in work.iterdir():
            if path.is_file() and ".bak.v" not in path.name:
                core.backup(path)
    core.backup(core.REVIEW / f"{state}_game_timing_40fps.mp4")
    core.backup(core.REVIEW / f"{state}_sheet.png")


def render_review(ctx, kit, kits, poses, mats, checks):
    state = f"celebrate_{kit['state']}"
    prepare_review(state)
    core.activate(ctx, kit, kits)
    # The prop actions just written above otherwise reassert their saved
    # locations whenever Blender updates the view layer during rendering.
    # The manual render hook needs to place the props for the current pose.
    for obj in kit["objects"].values():
        if obj.animation_data:
            obj.animation_data.action = None
            for track in obj.animation_data.nla_tracks:
                track.mute = True
    picked, chosen_mats = [poses[i] for i in KEYS], [mats[i] for i in KEYS]
    block = b1.render_views(ctx, state, picked, [f"{i + 1:02d}" for i in KEYS], tag="phase",
                            ppm={"g1": GAME_PPM, "g3": GAME_PPM},
                            hook=lambda i: core.place_props(ctx, kit, chosen_mats[i]))
    block["heading"] = "Victory cheer: guard, raise, hold, recover"
    b1.PPM["mp4"] = 190.0
    movie = b1.render_mp4(ctx, state, poses, [(i, 5) for i in range(PHASES)], loops=2,
                          name=state, hook=lambda i: core.place_props(ctx, kit, mats[i]))
    notes = ["Swordsman celebrate: phase-major slots 448-511, four facing pairs; 5 updates per phase at 40 Hz.",
             "B3 props and guard; two-second loop, weapon raised with a whole-body lift and arch.",
             f"Feet drift {checks['planted_ankle_drift_mm']:.1f} mm; right grip miss {checks['right_grip_miss_mm_max']:.1f} mm."]
    if checks["left_grip_miss_mm_max"] is not None:
        notes.append(f"Left axe grip miss {checks['left_grip_miss_mm_max']:.1f} mm; the fists slide down the haft "
                     f"from the guard's grips to the loaded blow's, as in the B3 chop.")
    else:
        notes.append(f"Face-to-shield gap at least {checks['face_to_shield_mm_min']:.0f} mm.")
    manifest = {"state": state, "title": f"Varangian celebrate: {kit['cfg']['title']}",
                "blocks": [block], "notes": notes, "movie": movie, "per_row": 8}
    path = core.WORK / state / "sheet.json"
    path.write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    print("## review", state, movie, path)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    quick = "quick" in args
    ctx = b1.Ctx()
    assert ctx.uniform, "open art/varangian/Varangian_Core.blend"
    if "cleanup" in args:
        duplicates = [a for a in bpy.data.actions
                      if a.name.startswith("Varangian_Core_Celebrate_") and ".001" in a.name]
        for action in duplicates:
            print("## remove duplicate", action.name)
            bpy.data.actions.remove(action, do_unlink=True)
        names = [a.name for a in bpy.data.actions if a.name.startswith("Varangian_Core_Celebrate_")]
        assert len(names) == 9 and len(names) == len(set(names)), names
        core.save_core_blend(ctx)
        print("## cleaned celebrate actions", sorted(names))
        return
    kits = {state: core.existing_kit(ctx, state) for state in core.LOADOUTS}
    results = {}
    for state, kit in kits.items():
        core.activate(ctx, kit, kits)
        poses, holds = build_celebrate(ctx, kit)
        mats = [hold_matrices(ctx, kit, pose, hold) for pose, hold in zip(poses, holds)]
        swing = clear_back_shield(ctx, kit, poses, mats) if state == "danish_axe" else None
        checks = validate(ctx, kit, poses, mats, holds)
        if swing is not None:
            checks["back_shield_swing_deg"] = swing
        results[state] = {"kit": kit, "poses": poses, "mats": mats, "checks": checks}
        print("## celebrate", state, checks, flush=True)
    if quick:
        return

    # A review rerun starts from our previous core blend.  Replace only this
    # state's prior action datablocks so no .001 variants accumulate.
    for old in list(bpy.data.actions):
        if old.name.startswith("Varangian_Core_Celebrate_"):
            bpy.data.actions.remove(old, do_unlink=True)

    actions = {}
    frames = list(range(1, PHASES + 1))
    for state, result in results.items():
        kit, poses, mats = result["kit"], result["poses"], result["mats"]
        name = f"Varangian_Core_Celebrate_{''.join(p.title() for p in state.split('_'))}"
        core.write_rig_action(ctx, name, frames, poses, kit["digits"])
        for prop, obj in kit["objects"].items():
            core.write_prop_action(obj, f"{name}_{prop.title()}_Prop", frames, [m[prop] for m in mats])
        actions[name] = {"loadout": state, "frames": frames, **b1.pose_rows(poses),
                         "digit_pose_wxyz": kit["digits"],
                         "props_armature_space": {prop: [[[round(v, 6) for v in row] for row in m[prop]] for m in mats]
                                                  for prop in kit["objects"]},
                         "checks": result["checks"]}
    payload = {"schema": "varangian_core_celebrate/1", "base": "Varangian_Core.blend",
               "carrier": "Swordsman body_swordsman file 42, slots 448-511, phase-major four facing pairs",
               "slot_formula": "448 + 4 * (phase - 1) + pair", "fps": 40,
               "updates_per_phase": 5, "actions": actions}
    core.DATA.mkdir(parents=True, exist_ok=True)
    out = core.DATA / "celebrate.json"
    core.backup(out)
    out.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    for result in results.values():
        render_review(ctx, result["kit"], kits, result["poses"], result["mats"], result["checks"])
    danish = results["danish_axe"]["kit"]
    core.activate(ctx, danish, kits)
    core.ac.play(ctx.rig, bpy.data.actions["Varangian_Core_Celebrate_DanishAxe"])
    for prop, obj in danish["objects"].items():
        core.ac.play(obj, bpy.data.actions[f"Varangian_Core_Celebrate_DanishAxe_{prop.title()}_Prop"])
    ctx.scene.frame_set(8)
    core.save_core_blend(ctx)
    print("## saved", out, core.BLEND)


if __name__ == "__main__":
    main()

"""Shared Varangian core-state kit, using the committed B3 attacks as its equipment reference.

The attack JSON's first phase supplies the guard and prop frames.  Props are
rebuilt with the B3 mesh builders and attached to their actual carrying bones;
this keeps the Danish axe's two grips 0.23 m apart and lets the shield move with
the forearm (or the chest for the shield worn on the back).
"""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parent
sys.path.insert(0, str(ART / "hoplite" / "actions"))
sys.path.insert(0, str(HERE / "b3"))

import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402
import b3_common as b3  # noqa: E402,F401 - selects the curled-pinky grip
import var_common as vc  # noqa: E402
import anim_cookbook as ac  # noqa: E402

DATA = HERE / "data"
WORK = HERE / "_work" / "core"
REVIEW = HERE / "review"
BLEND = HERE / "Varangian_Core.blend"

# B3 imports point the Hoplite render helpers at B3 paths.  All writes from
# this module are redirected to Sol's own Varangian paths.
b1.DATA, b1.WORK, b1.REVIEW = DATA, WORK, REVIEW
b2.DATA, b2.WORK = DATA, WORK

LOADOUTS = {
    "danish_axe": {
        "attack": "Varangian_B3_Danish_Axe_Chop", "weapon": "axe",
        "weapon_builder": vc.varangian_danish_axe, "shield_radius": 0.43,
        "shield_bone": "spine_03", "title": "Danish axe, shield on back",
        "weapon_model": "danish_axe",
    },
    "sword_shield": {
        "attack": "Varangian_B3_Sword_Cut", "weapon": "sword",
        "weapon_builder": vc.varangian_sword, "shield_radius": 0.40,
        "shield_bone": "lowerarm_l", "title": "Sword and round shield",
        "weapon_model": "sword",
    },
    "one_hand_axe": {
        "attack": "Varangian_B3_Hand_Axe_Chop", "weapon": "axe",
        "weapon_builder": vc.varangian_hand_axe, "shield_radius": 0.40,
        "shield_bone": "lowerarm_l", "title": "One-handed axe and round shield",
        "weapon_model": "hand_axe",
    },
}


def backup(path):
    """Move an existing owned output aside, never silently overwrite it."""
    path = Path(path)
    if not path.exists():
        return
    n = 1
    while path.with_name(f"{path.name}.bak.v{n}").exists():
        n += 1
    path.rename(path.with_name(f"{path.name}.bak.v{n}"))


def pose_at(action, i=0):
    """Read a B3 attack pose from its JSON rows in the native rig's local channels."""
    rotations = action["rotation_quaternion"]
    locations = action["location"]
    return {name: (Quaternion(rows[i]), Vector(locations[name][i] if name in locations else (0, 0, 0)))
            for name, rows in rotations.items()}


def matrix_at(action, prop, i=0):
    return Matrix(action["props_armature_space"][prop][i])


def load_guard(state):
    cfg = LOADOUTS[state]
    path = HERE / "b3" / "data" / f"{state}.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    action = payload["actions"][cfg["attack"]]
    return payload, pose_at(action), {k: matrix_at(action, k) for k in (cfg["weapon"], "shield")}


def make_kit(ctx, state, default_fingers):
    """Build exact B3 props and anchor them from the B3 attack's phase-1 guard."""
    cfg = LOADOUTS[state]
    payload, guard, prop_matrices = load_guard(state)
    ctx.finger_pose = {n: q.copy() for n, q in default_fingers.items()}
    ctx.finger_pose.update({n: Quaternion(q) for n, q in payload["digit_pose_wxyz"].items()})
    if state == "danish_axe":
        vc.LEFT["power"] = True
        vc.LEFT["straight"] = vc.straight_left(ctx.rig)
    else:
        vc.LEFT["power"] = False
    weapon = cfg["weapon_builder"](ctx, f"Varangian_Core_{state}_Weapon")
    shield = vc.varangian_round_shield(ctx, f"Varangian_Core_{state}_Shield", cfg["shield_radius"])
    vc.varangian_look()                  # the helmet and mail as steel for the reviews; save_core_blend takes it off
    b1.apply_pose(ctx, guard)
    pb = ctx.rig.pose.bones
    anchor = {
        cfg["weapon"]: pb["hand_r"].matrix.inverted() @ prop_matrices[cfg["weapon"]],
        "shield": pb[cfg["shield_bone"]].matrix.inverted() @ prop_matrices["shield"],
    }
    digits = {n: [float(v) for v in q] for n, q in ctx.finger_pose.items()}
    return {"state": state, "cfg": cfg, "guard": guard, "digits": digits,
            "objects": {cfg["weapon"]: weapon, "shield": shield}, "anchors": anchor,
            "bones": {cfg["weapon"]: "hand_r", "shield": cfg["shield_bone"]},
            "attack_data": str(HERE / "b3" / "data" / f"{state}.json")}


def existing_kit(ctx, state):
    """Reuse the committed core blend's B3 meshes and its keyed walk fingers.

    Later core builders call this instead of make_kit, so no duplicate meshes
    or .001 object names appear in Varangian_Core.blend.
    """
    cfg = LOADOUTS[state]
    _payload, guard, prop_matrices = load_guard(state)
    walk = json.loads((DATA / "walk.json").read_text(encoding="utf-8"))
    action_name = f"Varangian_Core_Walk_{''.join(p.title() for p in state.split('_'))}"
    digits = walk["actions"][action_name]["digit_pose_wxyz"]
    ctx.finger_pose = {n: Quaternion(q) for n, q in digits.items()}
    b1.apply_pose(ctx, guard)
    pb = ctx.rig.pose.bones
    weapon = cfg["weapon"]
    anchors = {weapon: pb["hand_r"].matrix.inverted() @ prop_matrices[weapon],
               "shield": pb[cfg["shield_bone"]].matrix.inverted() @ prop_matrices["shield"]}
    objects = {weapon: bpy.data.objects[f"Varangian_Core_{state}_Weapon"],
               "shield": bpy.data.objects[f"Varangian_Core_{state}_Shield"]}
    if vc.GEAR["source"] == "model":     # the blend keeps the procedural meshes; the downloads swap in
        if cfg.get("weapon_model"):
            vc.use_model(objects[weapon], cfg["weapon_model"])
        vc.use_model(objects["shield"], "round_shield", cfg["shield_radius"])
    vc.varangian_look()                  # the helmet and mail as steel for the reviews; save_core_blend takes it off
    return {"state": state, "cfg": cfg, "guard": guard, "digits": digits,
            "objects": objects, "anchors": anchors,
            "bones": {weapon: "hand_r", "shield": cfg["shield_bone"]},
            "attack_data": str(HERE / "b3" / "data" / f"{state}.json")}


def gear_note(kit):
    """A review sheet's line naming the downloaded models the loadout shows (None with procedural gear)."""
    names = [f'"{me["gear_title"]}" by {me["gear_author"]} ({me["gear_licence"]})' if me["gear_author"] != "UNVERIFIED"
             else f'"{me["gear_title"]}" (author and licence not yet confirmed)'
             for me in (obj.data for obj in kit["objects"].values()) if "gear_title" in me]
    return "Gear: " + " and ".join(names) + "; see CREDITS.md." if names else None


def activate(ctx, kit, all_kits):
    """Equip a loadout for review rendering or editing in the core blend."""
    for k in all_kits.values():
        for obj in k["objects"].values():
            obj.hide_render = k is not kit
            obj.hide_viewport = k is not kit
    ctx.finger_pose = {name: Quaternion(q) for name, q in kit["digits"].items()}
    vc.LEFT["power"] = kit["state"] == "danish_axe"
    if vc.LEFT["power"]:
        vc.LEFT["straight"] = vc.straight_left(ctx.rig)
    bpy.context.view_layer.update()


def prop_matrices(ctx, kit, pose):
    b1.apply_pose(ctx, pose)
    pb = ctx.rig.pose.bones
    return {name: pb[kit["bones"][name]].matrix @ anchor for name, anchor in kit["anchors"].items()}


def place_props(ctx, kit, mats):
    for name, mat in mats.items():
        kit["objects"][name].matrix_world = ctx.rig.matrix_world @ mat
    bpy.context.view_layer.update()


def write_rig_action(ctx, name, frames, poses, digits):
    """Key body and fingers, including the B3 pinky, into a Blender 4.4 action."""
    rows = b1.pose_rows(poses)
    keys = {}
    for bone, quats in rows["rotation_quaternion"].items():
        for component in range(4):
            keys[(f'pose.bones["{bone}"].rotation_quaternion', component)] = [v for f, q in zip(frames, quats)
                                                                             for v in (f, q[component])]
    for bone, locs in rows["location"].items():
        for component in range(3):
            keys[(f'pose.bones["{bone}"].location', component)] = [v for f, loc in zip(frames, locs)
                                                                  for v in (f, loc[component])]
    for bone, quat in digits.items():
        for component in range(4):
            keys[(f'pose.bones["{bone}"].rotation_quaternion', component)] = [v for f in frames
                                                                             for v in (f, quat[component])]
    action = ac.write_keys(name, ctx.rig, keys)
    action.use_fake_user = True
    return action


def write_prop_action(obj, name, frames, mats):
    """Key one rigid B3 prop in rig space so the .blend can preview it directly."""
    obj.rotation_mode = "QUATERNION"
    keys = {}
    locations = [m.translation for m in mats]
    rotations = b1.compatible([m.to_quaternion() for m in mats])
    for channel, values, count in (("location", locations, 3), ("rotation_quaternion", rotations, 4)):
        for component in range(count):
            keys[(channel, component)] = [v for f, row in zip(frames, values) for v in (f, row[component])]
    action = ac.write_keys(name, obj, keys)
    action.use_fake_user = True
    return action


def save_core_blend(ctx):
    vc.strip_models(ctx)                 # the downloaded models never go into the committed blend
    backup(BLEND)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND), compress=True)

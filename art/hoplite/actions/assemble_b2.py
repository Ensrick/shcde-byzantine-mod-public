"""Assemble every Stage B2 state (b2/*.json) into Hoplite_B2_Actions.blend, props included.

Opens the uniform-scale base, gives the right hand grip-wrap's power grip (b2_common.attach_spear_to_palm,
as every B2 builder does) and writes each saved body action onto the rig as a named action with a fake
user. Every body action also keys the right hand's 15 finger and thumb rotations, unchanged on every
frame: the grip file's digit_pose, with which alone its palm socket is valid (the left hand is not keyed).
Props, keyed in every body action so that switching actions never leaves one where another put it:
  - the spear: an object action "<body action>__<spear>" keyed on the action's frames with the spear's
    local transform under hand_r. Where it stays in the fist that is the state's grip height
    (checks.grip_height_m; default the grip file's 1.155 m above the butt); where it slides through the
    fist or leaves the hand (deaths, sit, dig), the builder's saved armature-space matrices;
  - the shield, the same way: on the left forearm's strap, or the saved matrices where a state takes it
    off the arm (deaths, dig, sit);
  - objects the builders make: the arrow (on spine_03) and blood pool of the arrow death, the blood pool
    of the forward death, the shovel and soil of the dig; their transforms and visibility are keyed per
    phase the same way (hidden outside their state), and each carries a "hoplite_b2_state" property
    naming its state.
Frame n of every phase action is carrier phase n. The base file is never written.

Run from the repository root, after the b2_<state>.py builders:
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/hoplite/actions/assemble_b2.py
"""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402

OUT = b1.ACTIONS / "Hoplite_B2_Actions.blend"
ORDER = ["idle", "walk", "melee", "melee_up", "melee_down", "death_back", "death_back_arrow", "death_forward",
         "dig", "celebrate", "sit"]


def poses_from(entry):
    rot, loc = entry["rotation_quaternion"], entry["location"]
    return [{n: (Quaternion(rot[n][i]), Vector(loc[n][i]) if n in b1.MOVE else Vector((0.0, 0.0, 0.0)))
             for n in b1.BODY} for i in range(len(entry["frames"]))]


def matrix(flat):
    return Matrix([flat[0:4], flat[4:8], flat[8:12], flat[12:16]])


def write_body_action(ctx, name, frames, poses):
    """b1.write_action plus the right hand's digit pose keyed unchanged on every frame."""
    keys = {}
    rows = b1.pose_rows(poses)
    for n in b1.BODY:
        base = f'pose.bones["{n}"]'
        for i in range(4):
            keys[(base + ".rotation_quaternion", i)] = [v for f, q in zip(frames, rows["rotation_quaternion"][n])
                                                        for v in (f, q[i])]
        if n in b1.MOVE:
            for i in range(3):
                keys[(base + ".location", i)] = [v for f, l in zip(frames, rows["location"][n]) for v in (f, l[i])]
    for n, q in b2.DIGITS.items():
        for i in range(4):
            keys[(f'pose.bones["{n}"].rotation_quaternion', i)] = [v for f in frames for v in (f, q[i])]
    action = b1.ac.write_keys(name, ctx.rig, keys)
    action.use_fake_user = True
    return action


def key_object(ctx, name, obj, frames, poses, mats, visible=None):
    """Object action: per phase, the local transform that puts `obj` at the armature-space matrix, with the
    rig in that phase's pose (bone parents follow it), and optionally its render visibility."""
    obj.rotation_mode = "QUATERNION"
    basis0 = obj.matrix_basis.copy()
    keys = {("location", i): [] for i in range(3)}
    keys.update({("rotation_quaternion", i): [] for i in range(4)})
    keys.update({("scale", i): [] for i in range(3)})
    if visible is not None:
        keys[("hide_render", 0)] = []
    for i, (f, pose) in enumerate(zip(frames, poses)):
        b1.apply_pose(ctx, pose)
        obj.matrix_world = ctx.rig.matrix_world @ mats[i]
        bpy.context.view_layer.update()
        loc, rot, scale = obj.matrix_basis.decompose()
        for j in range(3):
            keys[("location", j)] += [f, loc[j]]
            keys[("scale", j)] += [f, scale[j]]
        for j in range(4):
            keys[("rotation_quaternion", j)] += [f, rot[j]]
        if visible is not None:
            keys[("hide_render", 0)] += [f, 0.0 if visible[i] else 1.0]
    action = b1.ac.write_keys(name, obj, keys, interpolation="CONSTANT")
    action.use_fake_user = True
    action["hoplite_b2_object"] = obj.name              # names can be cut at 63 characters; these are exact
    action["hoplite_b2_body_action"] = name.split("__")[0]
    obj.animation_data.action = None
    obj.matrix_basis = basis0
    return action


def held_spear(ctx, poses, height):
    """Armature-space spear matrices with the spear in the fist, gripped `height` m above the butt."""
    inv = ctx.rig.matrix_world.inverted()
    out = []
    for pose in poses:
        b1.apply_pose(ctx, pose)
        out.append(inv @ b2.spear_world(ctx, height))
    return out


def follow(ctx, obj, poses, basis=None):
    """Armature-space matrices of `obj` keeping its local transform (`basis`, default its current one)
    under its bone parent, pose by pose."""
    if basis is not None:
        obj.matrix_basis = basis
    inv = ctx.rig.matrix_world.inverted()
    out = []
    for pose in poses:
        b1.apply_pose(ctx, pose)
        out.append(inv @ obj.matrix_world)
    return out


def main():
    base = bpy.data.filepath
    ctx = b1.Ctx()
    assert ctx.uniform, "open the uniform-scale base"
    b2.attach_spear_to_palm(ctx)
    spear, shield = ctx.props[b2.SPEAR], ctx.props[b2.SHIELD]
    shield_carry = shield.matrix_basis.copy()        # the shield on the left forearm's strap
    made, keyed = [], set()

    def key(state, name, obj, frames, poses, mats, visible=None):
        a = key_object(ctx, f"{name}__{obj.name}", obj, frames, poses, mats, visible)
        a["hoplite_b2_state"] = state
        made.append((a.name, len(frames)))
        keyed.add((name, obj.name))

    bodies = []
    for state in ORDER:
        data = json.loads((b2.DATA / f"{state}.json").read_text(encoding="utf-8"))
        meta = data["meta"]
        height = meta.get("checks", {}).get("grip_height_m", b2.GRIP_HEIGHT)
        for name, entry in data["actions"].items():
            poses = poses_from(entry)
            frames = entry["frames"]
            action = write_body_action(ctx, name, frames, poses)
            action["hoplite_b2_state"] = state
            made.append((name, len(frames)))
            bodies.append((name, frames[0], state))
            phases = name.endswith("_Phases")
            saved = {}
            props = meta.get("props_armature_space_4x4_row_major") if phases else None
            if props:                                   # deaths, sit: spear and shield leave or slide
                saved = {spear.name: props["spear"], shield.name: props["shield"]}
            objects = meta.get("objects_armature_space_4x4_row_major") if phases else None
            if objects:                                 # dig: shovel, soil, slung shield, planted spear
                saved = dict(objects)
            # every body action keys both props, so switching actions never leaves one where another put it
            key(state, name, spear, frames, poses, [matrix(m) for m in saved[spear.name]] if spear.name in saved
                else held_spear(ctx, poses, height))
            key(state, name, shield, frames, poses, [matrix(m) for m in saved[shield.name]] if shield.name in saved
                else follow(ctx, shield, poses, shield_carry))
            if objects:
                import b2_dig
                built = {"B2_Shovel": b2_dig.make_shovel(ctx),
                         "B2_Soil_Lump": b2_dig.make_blob(ctx, "B2_Soil_Lump", b2_dig.SOIL["lump"], 3)}
                for j in range(b2_dig.SOIL["clods"]):
                    size = (0.035 + 0.01 * (j % 3),) * 3
                    built[f"B2_Soil_Clod_{j}"] = b2_dig.make_blob(ctx, f"B2_Soil_Clod_{j}", size, 10 + j)
                for obj_name, mats in objects.items():
                    if obj_name in (spear.name, shield.name):
                        continue
                    obj = built[obj_name]
                    obj["hoplite_b2_state"] = state
                    vis = meta.get("visible", {}).get(obj_name, [True] * len(frames))
                    key(state, name, obj, frames, poses, [matrix(m) for m in mats], vis)
            if phases and state in ("death_back_arrow", "death_forward"):
                import b2_death
                if state == "death_back_arrow":
                    arrow, _info = b2_death.make_arrow(ctx, poses[0])       # stuck in the chest from phase 1
                    arrow["hoplite_b2_state"] = state
                    key(state, name, arrow, frames, poses, follow(ctx, arrow, poses), [True] * len(frames))
                blood, _info = b2_death.make_blood(ctx, poses[-1], "spine_02")
                blood.name = f"B2_Blood_{state}"
                blood["hoplite_b2_state"] = state
                inv = ctx.rig.matrix_world.inverted()
                mats = [inv @ blood.matrix_world] * len(frames)
                vis = [i == len(frames) - 1 for i in range(len(frames))]
                key(state, name, blood, frames, poses, mats, vis)
    # every other body action keys the state-only objects hidden
    extras = [o for o in bpy.data.objects if "hoplite_b2_state" in o and o not in (spear, shield)]
    for name, first, state in bodies:
        for obj in extras:
            if (name, obj.name) in keyed:
                continue
            a = b1.ac.write_keys(f"{name}__{obj.name}", obj, {("hide_render", 0): [first, 1.0]},
                                 interpolation="CONSTANT")
            a.use_fake_user = True
            a["hoplite_b2_object"], a["hoplite_b2_body_action"], a["hoplite_b2_state"] = obj.name, name, state
            obj.animation_data.action = None
            made.append((a.name, 1))
    for obj in extras:                                # state-only objects start hidden; props in the hands
        obj.hide_render = True
    idle = bpy.data.actions["Hoplite_B2_Idle_Phases"]
    b1.ac.play(ctx.rig, idle)
    for a in bpy.data.actions:
        if a.get("hoplite_b2_body_action") == idle.name and a["hoplite_b2_object"] in (spear.name, shield.name):
            b1.ac.play(bpy.data.objects[a["hoplite_b2_object"]], a)
    ctx.scene.frame_start, ctx.scene.frame_end = 1, 30
    ctx.scene.frame_set(1)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True, copy=True)
    assert bpy.data.filepath == base, "the base file must stay the open file"
    for name, keys in made:
        print(f"## action {name}: {keys} keys")
    print("## saved", OUT)


if __name__ == "__main__":
    main()

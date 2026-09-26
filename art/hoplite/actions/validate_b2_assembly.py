"""Check Hoplite_B2_Actions.blend against the builders' saved states.

For every body action it plays the action on the rig and each prop action on its object (matched by the
actions' hoplite_b2_body_action / hoplite_b2_object properties), then compares:
  - body bones with the saved rotations (degrees);
  - the right hand's digits with the grip file's digit_pose (degrees);
  - props with the saved armature-space matrices (mm), where a state saved them; elsewhere the spear with
    the power-grip socket at the state's grip height and the shield with its place on the left forearm in
    the base's carry (as the idle keys it);
  - that every body action keys the spear, the shield and every state-only object, and the state-only
    objects' visibility: their own state's flags, hidden in every other action;
and repeats the author's grip checks on the assembled poses, in every frame whose right hand holds the
spear (the shovel in the dig): wrist within 8 deg of straight, knuckle row within 5 deg of the shaft.
Exits non-zero when anything is off by more than the tolerances.

Run from the repository root:
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/hoplite/actions/Hoplite_B2_Actions.blend --python art/hoplite/actions/validate_b2_assembly.py
"""

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402

TOL_DEG, TOL_MM = 0.05, 0.5


def matrix(flat):
    return Matrix([flat[0:4], flat[4:8], flat[8:12], flat[12:16]])


def play(obj, action):
    ad = obj.animation_data_create()
    ad.action = action
    ad.action_slot = action.slots[0]


def angle_deg(a, b):
    d = math.degrees(a.rotation_difference(b).angle)
    return min(d, 360.0 - d)


def knuckle_deg(rig, shaft_world):
    mw = rig.matrix_world
    row = (mw @ rig.pose.bones[b2.KNUCKLES[1]].head) - (mw @ rig.pose.bones[b2.KNUCKLES[0]].head)
    d = math.degrees(row.angle(shaft_world.to_3x3().col[2]))
    return abs(min(d, 180.0 - d))


def expected_visibility(state, meta, frames, extras):
    """Render visibility per phase for every state-only object: its own state's flags, hidden elsewhere."""
    n = len(frames)
    own = {}
    if state == "dig":
        own = {"B2_Shovel": [True] * n, **meta.get("visible", {})}
    elif state == "death_back_arrow":
        own = {"B2_Arrow": [True] * n, f"B2_Blood_{state}": [i == n - 1 for i in range(n)]}
    elif state == "death_forward":
        own = {f"B2_Blood_{state}": [i == n - 1 for i in range(n)]}
    return {o.name: own.get(o.name, [False] * n) for o in extras}


def main():
    rig = bpy.data.objects[b1.RIG]
    spear, shield = bpy.data.objects[b2.SPEAR], bpy.data.objects[b2.SHIELD]
    extras = [o for o in bpy.data.objects if "hoplite_b2_state" in o and o not in (spear, shield)]
    scene = bpy.context.scene
    props_by_body = {}
    for a in bpy.data.actions:
        if "hoplite_b2_object" in a:
            props_by_body.setdefault(a["hoplite_b2_body_action"], []).append(a)
    worst = {"bone_deg": 0.0, "digit_deg": 0.0, "prop_mm": 0.0, "visibility_errors": 0, "unkeyed_objects": 0}

    def forearm(obj):
        return (rig.matrix_world @ rig.pose.bones["lowerarm_l"].matrix).inverted() @ obj.matrix_world

    # the shield's place on the forearm in the carry: the base's own, as the idle keys it at phase 1
    play(rig, bpy.data.actions["Hoplite_B2_Idle_Phases"])
    for a in props_by_body["Hoplite_B2_Idle_Phases"]:
        play(bpy.data.objects[a["hoplite_b2_object"]], a)
    scene.frame_set(1)
    strap = forearm(shield)
    grip_worst = {}
    checked = 0
    for path in sorted(b2.DATA.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        meta = data["meta"]
        state = path.stem
        height = meta.get("checks", {}).get("grip_height_m", b2.GRIP_HEIGHT)
        release = meta.get("release", {}).get("spear")
        for name, entry in data["actions"].items():
            action = bpy.data.actions[name]
            play(rig, action)
            phases = name.endswith("_Phases")
            saved_props = {}
            if meta.get("props_armature_space_4x4_row_major") and phases:
                p = meta["props_armature_space_4x4_row_major"]
                saved_props = {b2.SPEAR: p["spear"], b2.SHIELD: p["shield"]}
            if meta.get("objects_armature_space_4x4_row_major") and phases:
                saved_props = dict(meta["objects_armature_space_4x4_row_major"])
            visible = (expected_visibility(state, meta, entry["frames"], extras) if phases
                       else {o.name: [False] * len(entry["frames"]) for o in extras})
            prop_actions = props_by_body.get(name, [])
            keyed = {a["hoplite_b2_object"] for a in prop_actions}
            worst["unkeyed_objects"] += len({spear.name, shield.name, *(o.name for o in extras)} - keyed)
            for a in prop_actions:
                play(bpy.data.objects[a["hoplite_b2_object"]], a)
            here = {"bone_deg": 0.0, "digit_deg": 0.0, "prop_mm": 0.0}
            for i, f in enumerate(entry["frames"]):
                whole = int(f // 1)
                scene.frame_set(whole, subframe=f - whole)
                for n in b1.BODY:
                    here["bone_deg"] = max(here["bone_deg"], angle_deg(rig.pose.bones[n].rotation_quaternion,
                                                                       Quaternion(entry["rotation_quaternion"][n][i])))
                for n, q in b2.DIGITS.items():
                    here["digit_deg"] = max(here["digit_deg"], angle_deg(rig.pose.bones[n].rotation_quaternion, q))
                for obj_name, mats in saved_props.items():
                    obj = bpy.data.objects[obj_name]
                    want = rig.matrix_world @ matrix(mats[i])
                    here["prop_mm"] = max(here["prop_mm"], (obj.matrix_world.translation - want.translation).length * 1000)
                if b2.SPEAR not in saved_props:            # held in the fist at the state's grip height
                    want = rig.matrix_world @ rig.pose.bones["hand_r"].matrix @ b2.L(b2.PALM) @ b2.grip_local(height).inverted()
                    here["prop_mm"] = max(here["prop_mm"], (spear.matrix_world.translation - want.translation).length * 1000)
                if b2.SHIELD not in saved_props:           # on the left forearm, where the base's carry has it
                    here["prop_mm"] = max(here["prop_mm"], (forearm(shield).translation - strap.translation).length * 1000)
                for obj_name, flags in visible.items():
                    if bpy.data.objects[obj_name].hide_render == flags[i]:
                        worst["visibility_errors"] += 1
                if phases:                                  # the author's grip checks on the assembled pose
                    shaft = None
                    if state == "dig":
                        shaft = bpy.data.objects["B2_Shovel"].matrix_world
                    elif release is None or i < release[0]:
                        shaft = spear.matrix_world
                    if shaft is not None:
                        g = grip_worst.setdefault(state, [0.0, 0.0])
                        g[0] = max(g[0], b2.swing_deg(b2.WRIST_REST @ rig.pose.bones["hand_r"].rotation_quaternion))
                        g[1] = max(g[1], knuckle_deg(rig, shaft))
                checked += 1
            print(f"## {name}: bones {here['bone_deg']:.3f} deg, digits {here['digit_deg']:.3f} deg, props "
                  f"{here['prop_mm']:.2f} mm, {len(prop_actions)} prop actions")
            for k in here:
                worst[k] = max(worst[k], here[k])
            for a in prop_actions:
                bpy.data.objects[a["hoplite_b2_object"]].animation_data.action = None
    for state, (wrist, knuckle) in sorted(grip_worst.items()):
        print(f"## grip {state}: wrist {wrist:.2f} deg, knuckle row {knuckle:.2f} deg")
    grip_ok = all(w <= b2.WRIST_LIMIT and k <= b2.KNUCKLE_LIMIT for w, k in grip_worst.values())
    print("## checked", checked, "frames;", {k: round(v, 3) for k, v in worst.items()})
    ok = (worst["bone_deg"] <= TOL_DEG and worst["digit_deg"] <= TOL_DEG and worst["prop_mm"] <= TOL_MM
          and worst["visibility_errors"] == 0 and worst["unkeyed_objects"] == 0 and grip_ok)
    print("## result", "PASS" if ok else "FAIL")
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()

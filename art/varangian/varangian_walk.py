"""Fifth-list item 2a: three Varangian walks on the Swordsman carrier.

Run with Blender 4.4 headless, outfit_varangian.blend open.  The CC0 UAL1
Walk_Loop is retargeted in world space, sampled 32 times per stride, layered
onto each B3 attack's guard, and its planted feet are locked to moving ground.
Even samples are the 16 native phases; odd samples are the 16 x frames.
"""

import json
import statistics
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import varangian_core_common as core

b1, b2, b3, vc = core.b1, core.b2, core.b3, core.vc
ART, HERE = core.ART, core.HERE

DONOR = ("UAL1", "Walk_Loop")
PHASES, SAMPLES = 16, 32
GAME_PPM = 57.37
KEYS = (0, 2, 4, 6, 8, 10, 12, 14)
KEEP = {"core": 1.0, "legs": 1.0, "spine": 0.52, "neck": 0.24,
        "arm_r": 0.0, "arm_l": 0.0}


def ground_speed(ctx, poses):
    """Ground travel per sample from the donor's near-ground soles."""
    mw = ctx.rig.matrix_world
    rows = []
    for pose in poses:
        b1.apply_pose(ctx, pose)
        rows.append({s: (mw @ ctx.rig.pose.bones[f"foot_{s}"].head, b1.sole_min(ctx, s)) for s in "lr"})
    speeds = [rows[(i + 1) % len(rows)][s][0].y - rows[i][s][0].y
              for i in range(len(rows)) for s in "lr"
              if rows[i][s][1] - b1.GROUND_Z < 0.02
              and rows[(i + 1) % len(rows)][s][1] - b1.GROUND_Z < 0.02]
    return statistics.median(speeds)


def prepare_review(state):
    work = core.WORK / state
    if work.exists():
        for path in work.iterdir():
            if path.is_file():
                core.backup(path)
    for path in (core.REVIEW / f"{state}_sheet.png",
                 core.REVIEW / f"{state}_game_timing_40fps.mp4"):
        core.backup(path)


def build_walk(ctx, refs, donor, ref, kit):
    """Layer a heavy, level upper body and B3 guard arms onto the full walking legs."""
    pres, upright = b1.upright_full(ctx, ref, refs["chain_rot"])
    posture = b1.posture_from(ref, pres)
    for name, (rotation, _location) in kit["guard"].items():
        if b1.REGION[name] in ("spine", "neck", "arm_r", "arm_l"):
            posture[name] = rotation.copy()
    keep = dict(KEEP)
    if kit["state"] != "danish_axe":
        # A small arm pendulum keeps the shield forward and the weapon ready.
        # Lower arms and wrists stay in their B3 guard channels.
        keep.update(upperarm_r=0.45, upperarm_l=0.12)
    layered = b1.calibrate(ctx, [b1.layer(p, ref, posture, keep) for p in donor], refs["calibration_dz"])
    speed = ground_speed(ctx, layered)
    poses, feet = b1.lock_feet(ctx, layered, step_world=(0.0, speed, 0.0), cyclic=True, ease=3)
    mats = [core.prop_matrices(ctx, kit, pose) for pose in poses]
    return poses, mats, {"upright": upright, "keep": keep, "feet": feet,
                         "ground_speed_mm_per_sample": round(speed * 1000, 1),
                         "stride_per_cycle_m": round(abs(speed) * SAMPLES, 3)}


def validate(ctx, kit, poses, mats, report):
    weapon = kit["cfg"]["weapon"]
    wrist_r, wrist_l, knuckle_r, knuckle_l = [], [], [], []
    grip_r, grip_l = [], []
    moving, shield = [], []
    for pose, props in zip(poses, mats):
        b1.apply_pose(ctx, pose)
        axis = props[weapon].to_3x3().col[2].normalized()
        wrist_r.append(b2.wrist_bend(ctx, "r"))
        knuckle_r.append(vc.knuckle_deg(ctx, "r", axis))
        sock_r = ctx.rig.matrix_world.inverted() @ vc.socket_world(ctx, "r").translation
        local_r = Vector((0.0, 0.0, vc.AXE["grip_r"])) if kit["state"] == "danish_axe" else Vector()
        grip_r.append((sock_r - props[weapon] @ local_r).length * 1000)
        if kit["state"] == "danish_axe":
            wrist_l.append(vc.wrist_bend(ctx, "l"))
            knuckle_l.append(vc.knuckle_deg(ctx, "l", axis))
            sock_l = ctx.rig.matrix_world.inverted() @ vc.socket_world(ctx, "l").translation
            grip_l.append((sock_l - props[weapon] @ Vector((0, 0, vc.AXE["grip_l"]))).length * 1000)
        far = (vc.AXE["head_z"] if kit["state"] == "danish_axe" else
               vc.SWORD["blade"] + vc.SWORD["guard_z"] + 0.022 if kit["state"] == "sword_shield" else
               vc.HAND_AXE["haft"] - vc.HAND_AXE["grip"])
        moving.append(props[weapon] @ Vector((0.0, 0.0, far)))
        shield.append(props["shield"].translation.copy())
    def max_step(points):
        return round(max((points[(i + 1) % len(points)] - p).length for i, p in enumerate(points)) * GAME_PPM, 2)
    checks = {
        **report,
        "right_wrist_deg_max": round(max(wrist_r), 2),
        "right_knuckle_deg_max": round(max(knuckle_r), 2),
        "right_grip_miss_mm_max": round(max(grip_r), 2),
        "left_wrist_deg_max": round(max(wrist_l), 2) if wrist_l else None,
        "left_knuckle_deg_max": round(max(knuckle_l), 2) if knuckle_l else None,
        "left_grip_miss_mm_max": round(max(grip_l), 2) if grip_l else None,
        "right_elbow_path": {k: v for k, v in b3.elbow_path(ctx, poses, side="r").items() if k != "step_mm"},
        "left_elbow_path": {k: v for k, v in b3.elbow_path(ctx, poses, side="l").items() if k != "step_mm"},
        "weapon_far_step_px_max": max_step(moving),
        "shield_center_step_px_max": max_step(shield),
        "body_step_deg_max": b1.max_step_deg(poses, cyclic=True),
        "lowest_mm_per_sample": [b1.lowest_mm(ctx, p) for p in poses],
        "carrier": "Swordsman: slots 0-127 plus 0x-127x, 16 phases and 16 midpoints, 8 facings",
        "timing": "nominal 5 updates/phase = 80 updates per loop at 40 Hz",
    }
    assert checks["feet"]["planted_drift_mm"] < 10.0, checks["feet"]
    assert checks["right_wrist_deg_max"] < 12.0, checks["right_wrist_deg_max"]
    assert checks["right_grip_miss_mm_max"] < 8.0, checks["right_grip_miss_mm_max"]
    if grip_l:
        assert checks["left_grip_miss_mm_max"] < 8.0, checks["left_grip_miss_mm_max"]
    return checks


def render_review(ctx, state, kit, all_kits, poses, mats, checks):
    review_state = f"walk_{state}"
    prepare_review(review_state)
    core.activate(ctx, kit, all_kits)
    def hook(i):
        core.place_props(ctx, kit, mats[i])
    keys = [poses[i] for i in KEYS]
    key_mats = [mats[i] for i in KEYS]
    block = b1.render_views(ctx, review_state, keys, [f"{i // 2:02d}" for i in KEYS],
                            tag="phase", ppm={"g1": GAME_PPM, "g3": GAME_PPM},
                            hook=lambda i: core.place_props(ctx, kit, key_mats[i]))
    block["heading"] = "Walk phases 0-15 (even key phases shown)"
    b1.PPM["mp4"] = 190.0
    movie = b1.render_mp4(ctx, review_state, poses, [(i, 3 if i % 2 == 0 else 2) for i in range(SAMPLES)],
                          loops=2, name=review_state, hook=hook)
    notes = ["Swordsman walk: 16 phases + 16 midpoint frames, 8 facings; two-second loop at 40 Hz.",
             f"B3 equipment: {kit['cfg']['title']}; feet locked, drift {checks['feet']['planted_drift_mm']:.1f} mm.",
             f"Right wrist {checks['right_wrist_deg_max']:.1f} deg; far weapon step {checks['weapon_far_step_px_max']:.1f} px at 57.37 px/m."]
    manifest = {"state": review_state, "title": f"Varangian walk: {kit['cfg']['title']}", "blocks": [block],
                "notes": notes, "movie": movie, "per_row": 8}
    path = core.WORK / review_state / "sheet.json"
    path.write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    print("## review", state, movie, path)


def main():
    ctx = b1.Ctx()
    assert ctx.uniform, "open art/outfits/outfit_varangian.blend"
    default_fingers = {n: q.copy() for n, q in ctx.finger_pose.items()}
    b2.attach_spear_to_palm(ctx)
    for name in ("Byzantine_Right_Hand_Spear", "Byzantine_Left_Forearm_Shield",
                 "Shield_Leather_Forearm_Band", "Shield_Band_lower_Rivet", "Shield_Band_upper_Rivet"):
        old = bpy.data.objects.get(name)
        if old:
            old.hide_render = True
            old.hide_viewport = True
    refs = b1.references(ctx)
    action, first, last = ctx.retarget(*DONOR)
    times = [first + (last - first) * k / SAMPLES for k in range(SAMPLES)]
    donor = b1.sample(ctx, action, times)
    ref = donor[b1.closest_to_mean(donor)]
    kits = {state: core.make_kit(ctx, state, default_fingers) for state in core.LOADOUTS}
    all_results = {}
    for state, kit in kits.items():
        core.activate(ctx, kit, kits)
        poses, mats, report = build_walk(ctx, refs, donor, ref, kit)
        checks = validate(ctx, kit, poses, mats, report)
        all_results[state] = {"kit": kit, "poses": poses, "mats": mats, "checks": checks}
        print("## walk", state, {k: v for k, v in checks.items() if k not in ("lowest_mm_per_sample", "feet")},
              "feet", checks["feet"])

    # The JSON is immediately useful to the carrier preview pipeline.  Even
    # entries are primary phases 0-15 and odd entries are 0x-15x.
    actions = {}
    frames = list(range(1, SAMPLES + 1))
    for state, result in all_results.items():
        kit, poses, mats = result["kit"], result["poses"], result["mats"]
        name = f"Varangian_Core_Walk_{''.join(part.title() for part in state.split('_'))}"
        core.write_rig_action(ctx, name, frames + [SAMPLES + 1], poses + [poses[0]], kit["digits"])
        for prop, obj in kit["objects"].items():
            core.write_prop_action(obj, f"{name}_{prop.title()}_Prop", frames + [SAMPLES + 1],
                                   [m[prop] for m in mats] + [mats[0][prop]])
        actions[name] = {"loadout": state, "frames": list(range(SAMPLES)), "phase_indices": list(range(0, SAMPLES, 2)),
                         "x_indices": list(range(1, SAMPLES, 2)), **b1.pose_rows(poses),
                         "digit_pose_wxyz": kit["digits"],
                         "props_armature_space": {prop: [[[round(v, 6) for v in row] for row in m[prop]] for m in mats]
                                                  for prop in kit["objects"]},
                         "checks": result["checks"]}
    payload = {"schema": "varangian_core_walk/1", "base": "outfit_varangian.blend",
               "attack_reference": "art/varangian/b3/data/<loadout>.json, phase 1",
               "carrier": "Swordsman body_swordsman file 42, slots 0-127 plus 0x-127x, 8 facings",
               "fps": 40, "nominal_updates_per_phase": 5, "actions": actions}
    core.DATA.mkdir(parents=True, exist_ok=True)
    out = core.DATA / "walk.json"
    core.backup(out)
    out.write_text(json.dumps(payload, indent=1), encoding="utf-8")

    for state, result in all_results.items():
        render_review(ctx, state, result["kit"], kits, result["poses"], result["mats"], result["checks"])

    # Store the Danish loadout active.  Each of the other two rig actions and
    # each loadout's rigid-prop actions remain in this editable blend.
    danish = all_results["danish_axe"]["kit"]
    core.activate(ctx, danish, kits)
    core.ac.play(ctx.rig, bpy.data.actions["Varangian_Core_Walk_DanishAxe"])
    ctx.scene.frame_set(1)
    core.save_core_blend(ctx)
    print("## saved", out, core.BLEND)


if __name__ == "__main__":
    main()

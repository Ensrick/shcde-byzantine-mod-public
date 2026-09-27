"""Fifth-list item 2b: three subtle on-guard Swordsman idles.

Open Varangian_Core.blend with Blender 4.4 headless.  The first phase of each
committed B3 attack is the resting guard.  A slow breath moves the pelvis,
thorax and head while the feet remain planted and the hands retain the B3
grips.  Phases 1 and 24 are identical, so every native ping-pong idle table
reverses without a cut.  The review MP4 follows native table 0 in full.
"""

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import varangian_core_common as core

b1, b2, b3, vc = core.b1, core.b2, core.b3, core.vc

PHASES = 24
GAME_PPM = 57.37
KEYS = (0, 3, 6, 9, 11, 16, 19, 23)
TABLE0_HALF = ([1] * 11 + list(range(2, 7)) + [7] * 10 + list(range(8, 12))
               + [12] * 11 + list(range(13, 25)) + list(range(23, 17, -1))
               + [17] * 11 + list(range(16, 12, -1)) + [12] * 11 + list(range(11, 0, -1)))
assert len(TABLE0_HALF) == 96
TABLE0 = TABLE0_HALF * 2
assert len(TABLE0) == 192


def build_idle(ctx, kit):
    """Breath amplitude: 3 mm of body lift and <1 degree thoracic motion."""
    guard = kit["guard"]
    b1.apply_pose(ctx, guard)
    mw = ctx.rig.matrix_world
    ankles = {s: mw @ ctx.rig.pose.bones[f"foot_{s}"].head for s in "lr"}
    foot_rots = {s: ctx.rig.pose.bones[f"foot_{s}"].matrix.to_quaternion() for s in "lr"}
    out = []
    for i in range(PHASES):
        t = i / (PHASES - 1)
        inhale = math.sin(math.pi * t) ** 2
        sway = math.sin(2 * math.pi * t)
        pose = dict(guard)
        # The pelvis moves, and the planted legs quietly absorb that motion.
        dz = 0.003 * inhale
        if dz:
            pose["pelvis"] = (guard["pelvis"][0].copy(), guard["pelvis"][1] + b1.pelvis_shift(ctx, guard, dz))
        b1.apply_pose(ctx, pose)
        rig = ctx.rig
        b1.rotate_local(rig, "spine_01", b1.LAT, math.radians(-0.12 * inhale + 0.05 * sway))
        b1.rotate_local(rig, "spine_02", b1.LAT, math.radians(-0.34 * inhale))
        b1.rotate_local(rig, "spine_03", b1.LAT, math.radians(-0.42 * inhale - 0.05 * sway))
        b1.rotate_local(rig, "neck_01", b1.LAT, math.radians(0.17 * inhale))
        b1.rotate_local(rig, "Head", b1.LAT, math.radians(0.18 * inhale))
        for side in "lr":
            b1.solve_leg(ctx, side, ankles[side], foot_rots[side])
        out.append(b1.capture(rig))
    return out, {"pelvis_lift_mm": 3.0, "thorax_pitch_deg_peak": 0.88,
                 "head_counter_pitch_deg_peak": 0.35, "phase_1_and_24_equal": True}


def validate(ctx, kit, poses, mats, motion):
    weapon = kit["cfg"]["weapon"]
    ankle = {s: [] for s in "lr"}
    feet_low, wrist_r, wrist_l, grip_r, grip_l, knuckle_r, knuckle_l = [], [], [], [], [], [], []
    for pose, props in zip(poses, mats):
        b1.apply_pose(ctx, pose)
        rig, mw = ctx.rig, ctx.rig.matrix_world
        for s in "lr":
            ankle[s].append(mw @ rig.pose.bones[f"foot_{s}"].head)
        feet_low.append(round((b1.sole_min(ctx) - b1.CONTACT_Z) * 1000, 2))
        axis = props[weapon].to_3x3().col[2].normalized()
        wrist_r.append(b2.wrist_bend(ctx, "r"))
        knuckle_r.append(vc.knuckle_deg(ctx, "r", axis))
        sr = mw.inverted() @ vc.socket_world(ctx, "r").translation
        right_at = Vector((0, 0, vc.AXE["grip_r"])) if kit["state"] == "danish_axe" else Vector()
        grip_r.append((sr - props[weapon] @ right_at).length * 1000)
        if kit["state"] == "danish_axe":
            wrist_l.append(vc.wrist_bend(ctx, "l"))
            knuckle_l.append(vc.knuckle_deg(ctx, "l", axis))
            sl = mw.inverted() @ vc.socket_world(ctx, "l").translation
            grip_l.append((sl - props[weapon] @ Vector((0, 0, vc.AXE["grip_l"]))).length * 1000)
    drift = max((p - ankle[s][0]).length for s in "lr" for p in ankle[s]) * 1000
    result = {**motion,
              "planted_ankle_drift_mm": round(drift, 3),
              "sole_above_contact_mm_min_max": [min(feet_low), max(feet_low)],
              "right_wrist_deg_max": round(max(wrist_r), 2),
              "right_knuckle_deg_max": round(max(knuckle_r), 2),
              "right_grip_miss_mm_max": round(max(grip_r), 2),
              "left_wrist_deg_max": round(max(wrist_l), 2) if wrist_l else None,
              "left_knuckle_deg_max": round(max(knuckle_l), 2) if knuckle_l else None,
              "left_grip_miss_mm_max": round(max(grip_l), 2) if grip_l else None,
              "right_elbow_path": {k: v for k, v in b3.elbow_path(ctx, poses, "r").items() if k != "step_mm"},
              "left_elbow_path": {k: v for k, v in b3.elbow_path(ctx, poses, "l").items() if k != "step_mm"},
              "body_step_deg_max": b1.max_step_deg(poses, cyclic=True),
              "carrier": "Swordsman idle: slots 128-223, 24 phases x 4 facing pairs, delay 2",
              "review_timing": "native table 0 (unit index AND 3 = 0), 192 entries, 3 updates each at 40 Hz = 14.4 s",
              "review_table_0_one_half": TABLE0_HALF}
    assert result["planted_ankle_drift_mm"] < 0.5, result
    assert result["right_wrist_deg_max"] < 8.0, result
    assert result["right_grip_miss_mm_max"] < 8.0, result
    if grip_l:
        assert result["left_grip_miss_mm_max"] < 8.0, result
    return result


def prepare_review(state):
    work = core.WORK / state
    if work.exists():
        for path in work.iterdir():
            if path.is_file() and ".bak.v" not in path.name:
                core.backup(path)
    core.backup(core.REVIEW / f"{state}_game_timing_40fps.mp4")
    core.backup(core.REVIEW / f"{state}_sheet.png")


def render_review(ctx, kit, kits, poses, mats, checks):
    state = f"idle_{kit['state']}"
    prepare_review(state)
    core.activate(ctx, kit, kits)
    # Saved prop actions otherwise override the manually placed B3 equipment
    # during each render update.  They remain datablocks (with fake users) in
    # the core blend; this only detaches evaluation for the review pass.
    for obj in kit["objects"].values():
        if obj.animation_data:
            obj.animation_data.action = None
            for track in obj.animation_data.nla_tracks:
                track.mute = True
    picked = [poses[i] for i in KEYS]
    chosen_mats = [mats[i] for i in KEYS]
    block = b1.render_views(ctx, state, picked, [f"{i + 1:02d}" for i in KEYS], tag="phase",
                            ppm={"g1": GAME_PPM, "g3": GAME_PPM},
                            hook=lambda i: core.place_props(ctx, kit, chosen_mats[i]))
    block["heading"] = "Guard idle: key phases 1-24"
    b1.PPM["mp4"] = 190.0
    movie = b1.render_mp4(ctx, state, poses, [(p - 1, 3) for p in TABLE0], loops=1,
                          name=state, hook=lambda i: core.place_props(ctx, kit, mats[i]))
    notes = ["Swordsman idle: 24 phases across four facing pairs, native table 0 at 40 Hz (14.4 s).",
             f"B3 guard and props; thorax shifts under 1 deg, pelvis lifts 3 mm; foot drift {checks['planted_ankle_drift_mm']:.2f} mm.",
             f"Right wrist {checks['right_wrist_deg_max']:.1f} deg; right grip miss {checks['right_grip_miss_mm_max']:.1f} mm."]
    if core.gear_note(kit):
        notes.append(core.gear_note(kit))
    manifest = {"state": state, "title": f"Varangian idle: {kit['cfg']['title']}",
                "blocks": [block], "notes": notes, "movie": movie, "per_row": 8}
    path = core.WORK / state / "sheet.json"
    path.write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    print("## review", state, movie, path)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    review_only = "review_only" in args
    only = [a for a in args if a in core.LOADOUTS] or list(core.LOADOUTS)   # review_only: these loadouts' reviews
    ctx = b1.Ctx()
    assert ctx.uniform, "open art/varangian/Varangian_Core.blend"
    kits = {state: core.existing_kit(ctx, state) for state in core.LOADOUTS}
    results = {}
    for state, kit in kits.items():
        core.activate(ctx, kit, kits)
        poses, motion = build_idle(ctx, kit)
        mats = [core.prop_matrices(ctx, kit, pose) for pose in poses]
        checks = validate(ctx, kit, poses, mats, motion)
        results[state] = {"kit": kit, "poses": poses, "mats": mats, "checks": checks}
        print("## idle", state, {k: v for k, v in checks.items() if k not in ("review_table_0_one_half",)})

    if review_only:
        for state in only:
            result = results[state]
            render_review(ctx, result["kit"], kits, result["poses"], result["mats"], result["checks"])
        print("## review-only:", ", ".join(only), "- idle JSON, actions and blend left unchanged")
        return

    actions = {}
    frames = list(range(1, PHASES + 1))
    for state, result in results.items():
        kit, poses, mats = result["kit"], result["poses"], result["mats"]
        name = f"Varangian_Core_Idle_{''.join(p.title() for p in state.split('_'))}"
        core.write_rig_action(ctx, name, frames, poses, kit["digits"])
        for prop, obj in kit["objects"].items():
            core.write_prop_action(obj, f"{name}_{prop.title()}_Prop", frames, [m[prop] for m in mats])
        actions[name] = {"loadout": state, "frames": frames, **b1.pose_rows(poses),
                         "digit_pose_wxyz": kit["digits"],
                         "props_armature_space": {prop: [[[round(v, 6) for v in row] for row in m[prop]] for m in mats]
                                                  for prop in kit["objects"]},
                         "checks": result["checks"]}
    payload = {"schema": "varangian_core_idle/1", "base": "Varangian_Core.blend",
               "carrier": "Swordsman body_swordsman file 42, slots 128-223, four facing pairs",
               "fps": 40, "updates_per_table_entry": 3, "actions": actions}
    core.DATA.mkdir(parents=True, exist_ok=True)
    out = core.DATA / "idle.json"
    core.backup(out)
    out.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    for result in results.values():
        render_review(ctx, result["kit"], kits, result["poses"], result["mats"], result["checks"])
    danish = results["danish_axe"]["kit"]
    core.activate(ctx, danish, kits)
    core.ac.play(ctx.rig, bpy.data.actions["Varangian_Core_Idle_DanishAxe"])
    ctx.scene.frame_set(1)
    core.save_core_blend(ctx)
    print("## saved", out, core.BLEND)


if __name__ == "__main__":
    main()

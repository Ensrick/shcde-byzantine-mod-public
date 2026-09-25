"""Validate the saved candidate in a fresh process and compare it with the approved spearman.

  blender --background -t 2 --factory-startup --python-exit-code 1 \
      <this folder>/Byzantine_Spearman_UniformScale_CANDIDATE.blend --python <this folder>/validate_candidate.py

Needs out/old_raw.npz and old_metrics.json from measure_approved.py (same measuring code).
Writes validation.json; exits non-zero when a hard check fails.
"""

import math
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import us_lib as us  # noqa: E402
from us_lib import ac, gk, log  # noqa: E402

T0 = time.time()
FAIL = []


def check(ok, message):
    if not ok:
        FAIL.append(message)
        log("FAIL", message)
    return ok


def angles_deg(a, b):
    """Row-wise angle between two (n, 3) arrays of directions."""
    a = a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)
    b = b / np.maximum(np.linalg.norm(b, axis=-1, keepdims=True), 1e-12)
    return np.degrees(np.arccos(np.clip((a * b).sum(-1), -1.0, 1.0)))


def main():
    variant = us.script_variant()
    blend = us.variant_blend(variant)
    assert Path(bpy.data.filepath).resolve() == blend.resolve(), bpy.data.filepath
    old = us.load_json(us.HERE / "old_metrics.json")
    old_raw = np.load(us.OUT / "old_raw.npz")
    O = bpy.data.objects
    rig, names, parent, children = us.rig_and_bones()
    height = O[us.HEIGHT]
    res = {"blender": bpy.app.version_string, "variant": variant, "candidate": us.rel(blend),
           "candidate_sha256": us.sha256(blend), "approved": old["file"],
           "approved_sha256_measured": old["source_sha256"], "approved_sha256_now": us.sha256(us.APPROVED)}
    check(res["approved_sha256_now"] == old["source_sha256"], "approved file changed since measure_approved.py")

    # ------------------------------------------------------------------ structure
    struct = {"objects": {}}
    for obj in us.hierarchy(height):
        sv = us.singular_values(obj.matrix_world)
        struct["objects"][obj.name] = {"scale": list(obj.scale), "world_singular_values": [float(sv.min()),
                                                                                           float(sv.max())]}
        check(all(abs(s - 1.0) < 1e-6 for s in obj.scale), f"{obj.name} scale {tuple(obj.scale)}")
        check(abs(sv.max() - 1) < 1e-5 and abs(sv.min() - 1) < 1e-5, f"{obj.name} world not rigid {sv}")
    struct["rig_action"] = rig.animation_data.action.name if rig.animation_data and rig.animation_data.action else None
    check(struct["rig_action"] is None, "rig has an action assigned")
    ident = max(gk.matrix_error(pb.matrix_basis, Matrix.Identity(4)) for pb in rig.pose.bones)
    struct["standing_pose_is_rest_max_basis_error"] = ident
    check(ident < 1e-9, "standing pose is not the rest pose")
    struct["actions"] = {}
    for name in us.load_json(us.variant_json(variant, "build_report"))["actions"]:
        a = bpy.data.actions.get(name)
        check(a is not None, f"missing action {name}")
        if a is None:
            continue
        bag = ac.channelbag(a)
        struct["actions"][name] = {"fcurves": len(bag.fcurves), "slots": len(a.slots), "fake_user": a.use_fake_user,
                                   "interpolation": sorted({k.interpolation for fc in bag.fcurves
                                                            for k in fc.keyframe_points})}
        check(len(bag.fcurves) == 263 and len(a.slots) == 1 and a.use_fake_user, f"{name} channels/slot")
    res["structure"] = struct

    # ------------------------------------------------------------------ measure the candidate
    actions = [bpy.data.actions[n] for n in struct["actions"]]
    summary, raw = us.record_file("new", actions, us.REVIEW_ACTIONS, us.REVIEW_ACTIONS)
    np.savez_compressed(us.OUT / f"new_raw_{variant}.npz", **raw)
    log("recorded candidate", f"{time.time() - T0:.0f} s")

    # standing: world geometry and shading normals vs the approved file
    standing = {}
    for key in raw:
        if not key.startswith("standing_mesh::"):
            continue
        obj = key.split("::", 1)[1]
        d = np.linalg.norm(raw[key] - old_raw[key], axis=1)
        nk = "standing_normals::" + obj
        ang = angles_deg(raw[nk].astype(np.float64), old_raw[nk].astype(np.float64))
        standing[obj] = {"vertices": int(len(d)), "max_vertex_error_mm": float(d.max() * 1000),
                         "normal_angle_deg_max": float(ang.max()), "normal_angle_deg_p99": float(np.percentile(ang, 99))}
    res["standing_geometry"] = standing
    rigid_props = set(us.PROPS) | set(us.SHIELD_PARTS)
    for obj, v in standing.items():
        if obj not in rigid_props and O[obj].type == "MESH" and not any(m.type in ("SOLIDIFY", "SUBSURF")
                                                                        for m in O[obj].modifiers):
            check(v["max_vertex_error_mm"] < 0.01, f"standing {obj} moved {v['max_vertex_error_mm']:.4f} mm")
    bone_names = [str(n) for n in raw["bone_names"]]
    assert bone_names == [str(n) for n in old_raw["bone_names"]]
    idx = {n: i for i, n in enumerate(bone_names)}
    res["standing_joints_max_error_mm"] = float(np.linalg.norm(raw["standing_heads"] - old_raw["standing_heads"],
                                                               axis=1).max() * 1000)

    # ------------------------------------------------------------------ per action
    pairs_list = [f"{a.name}|{b.name}" for a, b in us.baseline_pairs()]
    baseline = us.load_json(us.APPROVED_BASELINE)
    edges = [(idx[n], idx[k], n, k) for n in bone_names if parent[n] is not None for k in children[n]]
    res["actions"] = {}
    for name in struct["actions"]:
        a_new, a_old = summary["actions"][name], old["actions"][name]
        H_new, H_old = raw[f"{name}::heads"], old_raw[f"{name}::heads"]
        entry = {"frames": a_new["frames"]}
        e_new = np.stack([H_new[:, k] - H_new[:, n] for n, k, _a, _b in edges], axis=1)
        e_old = np.stack([H_old[:, k] - H_old[:, n] for n, k, _a, _b in edges], axis=1)
        ang = angles_deg(e_new, e_old)
        f, e = np.unravel_index(int(ang.argmax()), ang.shape)
        entry["joint_direction_deg"] = {"max": float(ang.max()), "mean": float(ang.mean()),
                                        "p95": float(np.percentile(ang, 95)),
                                        "worst": f"{edges[e][2]}->{edges[e][3]} @ f{f}"}
        body_only = [i for i, (_n, _k, a, b) in enumerate(edges) if not any(
            t in b for t in ("index", "middle", "ring", "pinky", "thumb"))]
        entry["joint_direction_deg_without_fingers"] = {"max": float(ang[:, body_only].max()),
                                                        "mean": float(ang[:, body_only].mean())}
        pos = {}
        for b in us.REPORT_JOINTS:
            d = np.linalg.norm(H_new[:, idx[b]] - H_old[:, idx[b]], axis=1) * 1000
            pos[b] = {"max_mm": float(d.max()), "mean_mm": float(d.mean()), "worst_frame": int(d.argmax())}
        entry["end_effector_error"] = pos
        entry["stances"] = {"old": a_old["stances"], "new": a_new["stances"]}
        closure_old = float(np.linalg.norm(H_old[0] - H_old[-1], axis=1).max())
        closure_new = float(np.linalg.norm(H_new[0] - H_new[-1], axis=1).max())
        entry["loop_closure_mm"] = {"old": closure_old * 1000, "new": closure_new * 1000}
        if closure_old < 1e-5:
            check(closure_new < 1e-4, f"{name}: loop no longer closes ({closure_new * 1000:.3f} mm)")
        if name in us.REVIEW_ACTIONS:
            entry["props"] = {"old": a_old["props"], "new": a_new["props"]}
            for p in list(us.PROPS) + list(us.SHIELD_PARTS):
                sv = a_new["props"][p]["singular_values"]
                check(abs(sv[0] - 1) < 1e-5 and abs(sv[1] - 1) < 1e-5, f"{name} {p} not rigid {sv}")
            for p in us.PROPS:
                for axis, (lo, hi) in a_new["props"][p]["spans_m"].items():
                    check(hi - lo < 1e-5, f"{name} {p} {axis} span varies {lo}..{hi}")
            spear_old, spear_new = old_raw[f"{name}::prop::{us.SPEAR}"], raw[f"{name}::prop::{us.SPEAR}"]
            grip = np.array([0.0, 0.0, 0.985, 1.0])
            axis_err = angles_deg(spear_new[:, :3, 2], spear_old[:, :3, 2])
            grip_err = np.linalg.norm((spear_new @ grip)[:, :3] - (spear_old @ grip)[:, :3], axis=1) * 1000
            shield_old, shield_new = old_raw[f"{name}::prop::{us.SHIELD}"], raw[f"{name}::prop::{us.SHIELD}"]
            helmet_old, helmet_new = old_raw[f"{name}::prop::{us.HELMET}"], raw[f"{name}::prop::{us.HELMET}"]
            entry["prop_pose_vs_old"] = {
                "spear_axis_deg_max": float(axis_err.max()), "spear_grip_mm_max": float(grip_err.max()),
                "shield_up_deg_max": float(angles_deg(shield_new[:, :3, 2], shield_old[:, :3, 2]).max()),
                "shield_front_deg_max": float(angles_deg(shield_new[:, :3, 1], shield_old[:, :3, 1]).max()),
                "helmet_up_deg_max": float(angles_deg(helmet_new[:, :3, 2], helmet_old[:, :3, 2]).max()),
                "helmet_front_deg_max": float(angles_deg(helmet_new[:, :3, 1], helmet_old[:, :3, 1]).max())}
            low_new, low_old = raw[f"{name}::feet_low"], old_raw[f"{name}::feet_low"]
            entry["feet_lowest_z"] = {"old": a_old["feet_lowest_z"], "new": a_new["feet_lowest_z"],
                                      "new_minus_old_mm": [float((low_new - low_old).min() * 1000),
                                                           float((low_new - low_old).max() * 1000)],
                                      "sole_below_ground_mm": {
                                          "old_keyed": float((us.GROUND_Z - low_old[:, ::2].min()) * 1000),
                                          "old_half": float((us.GROUND_Z - low_old[:, 1::2].min()) * 1000),
                                          "new_keyed": float((us.GROUND_Z - low_new[:, ::2].min()) * 1000),
                                          "new_half": float((us.GROUND_Z - low_new[:, 1::2].min()) * 1000)},
                                      "ground_z": us.GROUND_Z}
            p_new, p_old = raw[f"{name}::pairs"], old_raw[f"{name}::pairs"]
            worse = {}
            for i, key in enumerate(pairs_list):
                if p_new[:, i].max() > p_old[:, i].max() or (p_new[:, i] > p_old[:, i]).any():
                    worse[key] = {"old_max": int(p_old[:, i].max()), "new_max": int(p_new[:, i].max()),
                                  "frames_worse": int((p_new[:, i] > p_old[:, i]).sum()),
                                  "frames_better": int((p_new[:, i] < p_old[:, i]).sum())}
            nonzero = {key: {"old_max": int(p_old[:, i].max()), "new_max": int(p_new[:, i].max()),
                             "approved_baseline": baseline.get(key, {}).get(name)}
                       for i, key in enumerate(pairs_list) if p_old[:, i].max() or p_new[:, i].max()}
            entry["intersections"] = {"pairs_checked": len(pairs_list), "nonzero": nonzero,
                                      "pairs_with_any_frame_worse": worse,
                                      "total_old": int(p_old.sum()), "total_new": int(p_new.sum())}
            disp = {}
            for obj in [str(n) for n in raw["skinned_names"]]:
                d = np.linalg.norm(raw[f"{name}::mesh::{obj}"] - old_raw[f"{name}::mesh::{obj}"], axis=2) * 1000
                disp[obj] = {"max_mm": float(d.max()), "p95_mm": float(np.percentile(d, 95))}
            entry["skin_vertex_shift_vs_old"] = disp
        res["actions"][name] = entry
        log(name, "joint dir max/mean", round(entry["joint_direction_deg"]["max"], 3),
            round(entry["joint_direction_deg"]["mean"], 3), entry["joint_direction_deg"]["worst"],
            {b: round(v["max_mm"], 2) for b, v in pos.items()})

    # Prop size in every keyed and half frame of EVERY migrated action (the review actions above also
    # carry intersections and feet); a rigid, unit-scale hierarchy must give constant spans.
    props = {n: O[n] for n in (us.SPEAR, us.SHIELD, us.HELMET)}
    spans = {n: us.prop_axes_pairs(o) for n, o in props.items()}
    dims = {n: {a: [1e9, -1e9] for a in "xyz"} for n in props}
    samples = 0
    for action in actions:
        us.play(rig, action)
        for s in range(2 * us.action_last(action) + 1):
            bpy.context.scene.frame_set(s // 2, subframe=0.5 if s % 2 else 0.0)
            samples += 1
            for n, o in props.items():
                for a, v in us.prop_spans(o, spans[n]).items():
                    dims[n][a] = [min(dims[n][a][0], v), max(dims[n][a][1], v)]
    rig.animation_data_clear()
    for pb in rig.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()
    res["prop_spans_all_actions_m"] = {"actions": len(actions), "samples": samples, "spans": dims}
    for n, d in dims.items():
        for a, (lo, hi) in d.items():
            check(hi - lo < 1e-5, f"{n} {a} span varies {lo}..{hi} across actions")

    # Sol's body sockets: the migrated frame on the new rig vs the orthonormalised old standing frame
    frames = gk.load_frames([us.NEW_SOL_FRAMES, us.NEW_GEAR_FRAMES], us.sockets)
    old_frames = gk.load_frames([us.SOL_FRAMES, us.GEAR_FRAMES], us.sockets)
    anatomy = us.load_json(us.ANATOMY)
    old_world = {n: us.np_mat(m) for n, m in zip(bone_names, old_raw["standing_bone_world"])}
    socket_check = {}
    for name, entry in old_frames["body_sockets"].items():
        bone = anatomy["roles"][entry["bone_role"]]["bone"]
        want = gk.orthonormal(old_world[bone] @ gk.local_matrix(entry), "Z", "Y")
        got = us.sockets.body_socket_world(rig, bone, frames["body_sockets"][name])
        dist, deg = us.sockets.frame_error(want, got)
        socket_check[name] = {"origin_mm": dist * 1000, "deg": min(deg, 360.0 - deg)}
        check(dist < 1e-5 and min(deg, 360.0 - deg) < 1e-3, f"socket {name} moved {dist * 1000:.4f} mm {deg:.4f} deg")
    res["manifest_migration_check"] = socket_check

    # standing props placed through the migrated manifests vs the saved placement
    via = {}
    for prop, body_socket, prop_socket in ((us.SHIELD, "left_forearm_shield_strap", "shield_strap_center"),
                                           (us.HELMET, "head_helmet_seat", "helmet_seat"),
                                           (us.SPEAR, "right_palm_shaft_grip", "spear_main_grip")):
        entry = frames["body_sockets"][body_socket]
        bone = anatomy["roles"][entry["bone_role"]]["bone"]
        want = us.sockets.body_socket_world(rig, bone, entry) @ gk.local_matrix(frames["prop_sockets"][prop_socket]).inverted()
        got = O[prop].matrix_world
        dist, deg = us.sockets.frame_error(want, got)
        via[prop] = {"body_socket": body_socket, "origin_mm": dist * 1000, "deg": deg}
    res["manifest_vs_saved_placement"] = via

    # gear_kit's own loadout check through every review action (moves props; never saved)
    res["loadout"] = {"new": us.loadout_check("new", [us.NEW_SOL_FRAMES, us.NEW_GEAR_FRAMES],
                                              [bpy.data.actions[n] for n in us.REVIEW_ACTIONS]),
                      "old": old["loadout"]}
    for side in ("new", "old"):
        # gear_kit.validate_loadout reports ~360 deg for two equal rotations whose quaternions have
        # opposite signs; the wrapped value is the real angle.
        res["loadout"][side]["drift_mm_deg_wrapped"] = {
            k: [v[0], abs(min(v[1] % 360.0, 360.0 - v[1] % 360.0))]
            for k, v in res["loadout"][side]["drift_mm_deg"].items()}
    for prop, lo_hi in res["loadout"]["new"]["length_m"].items():
        check(lo_hi["max"] - lo_hi["min"] < 1e-4, f"loadout {prop} length varies {lo_hi}")
    res["failures"] = FAIL
    res["validate_s"] = round(time.time() - T0, 1)
    us.write_json(us.variant_json(variant, "validation"), res)
    log("validation written;", "FAILURES:" if FAIL else "all hard checks passed", FAIL)
    if FAIL:
        sys.exit(1)


main()

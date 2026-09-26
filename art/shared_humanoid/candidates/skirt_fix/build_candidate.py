"""Build the skirt-fix candidate from the uniform-scale spearman (opened read-only).

  blender --background -t 2 --factory-startup --python-exit-code 1 <BASE .blend> \
      --python <this folder>/build_candidate.py

1. Record the base: every vertex weight of every mesh, the standing (rest) world mesh, and every
   action's body keys.
2. skirt_rig.install(): the centre-back cut, 28 skirt bones, skirt and liner weights below the belt,
   Shrinkwrap safety nets.
3. Bake the skirt into every action in the file (skirt_rig.bake), frame by frame.
4. Check: the 65 source bones, their rest matrices and every weight outside the skirt and liner are
   unchanged; the standing mesh is unchanged (the cut's new vertices sit exactly on the ones they were
   split from); each action's body keys are unchanged; the baked skirt keys replay the solver exactly.
5. Save Byzantine_Spearman_SkirtFix_CANDIDATE.blend and build_report.json. The base is never saved.
"""

import hashlib
import json
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
import bpy  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sf_lib as sf  # noqa: E402
import skirt_rig as sr  # noqa: E402

T0 = time.time()


def weights_table(obj):
    names = {g.index: g.name for g in obj.vertex_groups}
    return [{names[g.group]: round(g.weight, 7) for g in v.groups} for v in obj.data.vertices]


def body_keys(action):
    bag = sf.ac.channelbag(action)
    out = {}
    for fc in bag.fcurves:
        if fc.data_path.startswith(f'pose.bones["{sr.PREFIX}'):
            continue
        co = np.empty(len(fc.keyframe_points) * 2)
        fc.keyframe_points.foreach_get("co", co)
        out[(fc.data_path, fc.array_index)] = hashlib.sha256(co.tobytes()).hexdigest()
    return out


def main():
    assert Path(bpy.data.filepath).resolve() == sf.BASE.resolve(), bpy.data.filepath
    base_sha = sf.sha256(sf.BASE)
    O = bpy.data.objects
    rig, body, liner = O[sf.RIG], O[sf.BODY], O[sf.LINER]
    assert rig.animation_data is None or rig.animation_data.action is None
    report = {"blender": bpy.app.version_string, "base": sf.rel(sf.BASE), "base_sha256": base_sha}

    # 1. record
    meshes = sorted((o for o in O if o.type == "MESH"), key=lambda o: o.name)
    weights = {o.name: weights_table(o) for o in meshes if o.vertex_groups}
    sf.reset_pose(rig)
    standing = {o.name: sf.world_co(o) for o in meshes}
    rest_bones = {b.name: [list(r) for r in b.matrix_local] for b in rig.data.bones}
    actions = [a for a in bpy.data.actions if a.slots and a.slots[0].identifier == "OB" + rig.name]
    keys_before = {a.name: body_keys(a) for a in actions}
    skirt = set(int(i) for i in sr.skirt_vertices(body))

    # 2. install
    rep = sr.install(rig)
    report["install"] = rep
    sf.reset_pose(rig)
    sr.reset(rig)
    bpy.context.view_layer.update()

    # 3. bake every action of the rig
    report["baked"] = {}
    for a in actions:
        n = sr.bake(rig, a)
        report["baked"][a.name] = n
        sf.log("baked", a.name, n, "frames")
    rig.animation_data.action = None
    sf.reset_pose(rig)
    sr.reset(rig)
    bpy.context.view_layer.update()

    # 4. checks
    checks = {}
    new_names = set(sr.all_seg_names())
    checks["source_bones_unchanged"] = all(
        [list(r) for r in rig.data.bones[n].matrix_local] == m for n, m in rest_bones.items())
    checks["bones_added"] = sorted(set(b.name for b in rig.data.bones) - set(rest_bones))
    assert checks["source_bones_unchanged"] and set(checks["bones_added"]) == new_names
    changed = {}
    for o in meshes:
        if o.name not in weights:
            continue
        now = weights_table(o)
        diff = [i for i, (a, b) in enumerate(zip(weights[o.name], now)) if a != b]
        if diff:
            changed[o.name] = len(diff)
            if o.name == sf.BODY:
                assert set(diff) <= skirt, "body weights changed outside the skirt"
            else:
                assert o.name == sf.LINER, f"weights changed on {o.name}"
    checks["weights_changed"] = changed
    rest_err, added = {}, {}
    for o in meshes:
        co, n0 = sf.world_co(o), len(standing[o.name])
        rest_err[o.name] = float(np.abs(co[:n0] - standing[o.name]).max())
        if len(co) > n0:                           # the cut's copies: each on an original vertex
            new = co[n0:]
            gap = max(float(np.linalg.norm(standing[o.name] - p, axis=1).min()) for p in new)
            added[o.name] = {"vertices": int(len(new)), "max_distance_to_an_original_m": gap}
            rest_err[o.name] = max(rest_err[o.name], gap)
            assert o.name == sf.BODY, f"vertices added to {o.name}"
    checks["vertices_added"] = added
    checks["standing_mesh_max_change_m"] = max(rest_err.values())
    assert checks["standing_mesh_max_change_m"] < 1e-6, rest_err
    for a in actions:
        assert body_keys(a) == keys_before[a.name], f"body keys changed in {a.name}"
    checks["body_keys_unchanged"] = True
    # replay: the baked keys give the solver's filtered pose at every keyed frame; and how far the
    # temporal filter moved the bone tips from the per-frame solve
    worst, moved = 0.0, 0.0
    scene = bpy.context.scene
    names = sr.all_seg_names()
    for a in actions:
        sf.ac.play(rig, a)
        first, last = (int(round(v)) for v in a.frame_range)
        baked, raw, tips_raw = [], [], []
        for f in range(first, last + 1):
            scene.frame_set(f)
            baked.append(sr.capture(rig))
            tips_b = np.array([tuple(rig.pose.bones[n].tail) for n in names])
            sr.solve(rig)
            raw.append(sr.capture(rig))
            tips_raw.append(np.array([tuple(rig.pose.bones[n].tail) for n in names]))
            moved = max(moved, float(np.linalg.norm(tips_b - tips_raw[-1], axis=1).max()))
        ends = []
        for f in (first, last):
            scene.frame_set(f)
            ends.append(np.array([list(rig.pose.bones[b.name].matrix) for b in rig.data.bones
                                  if not b.name.startswith(sr.PREFIX)]))
        cyclic = sr.is_loop(ends[0], ends[1])                        # the same test as skirt_rig.bake
        want = sr.smooth(raw, cyclic)
        for b, w in zip(baked, want):
            q = np.abs(np.sum(b[:, 3:7] * w[:, 3:7], axis=1))            # q and -q are the same rotation
            worst = max(worst, float(np.abs(b[:, :3] - w[:, :3]).max()), float(np.abs(b[:, 7:] - w[:, 7:]).max()),
                        float(np.abs(1.0 - q).max()))
    rig.animation_data.action = None
    sf.reset_pose(rig)
    sr.reset(rig)
    checks["bake_replay_max_error"] = worst
    checks["temporal_filter_max_tip_shift_m"] = moved
    assert worst < 1e-4, worst
    report["checks"] = checks
    sf.log("checks", json.dumps(checks))

    # 5. save
    bpy.context.view_layer.update()
    scene.frame_set(16)
    info = {"status": "isolated candidate; not approved; base untouched", "base": sf.rel(sf.BASE),
            "base_sha256": base_sha, "skirt_rig_version": sr.VERSION,
            "method": "skirt helper bones posed by skirt_rig.solve (hang, thigh push, ground) + Shrinkwrap safety nets"}
    scene["skirt_fix_candidate"] = json.dumps(info, sort_keys=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(sf.CANDIDATE))
    report["saved"] = sf.rel(sf.CANDIDATE)
    report["seconds"] = round(time.time() - T0, 1)
    sf.write_json(sf.HERE / "build_report.json", report)
    sf.log("saved", sf.CANDIDATE, report["seconds"], "s")


main()

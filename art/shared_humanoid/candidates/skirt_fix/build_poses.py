"""Put every validation state on the uniform-scale base and cache it in out/poses.npz.

  blender --background -t 2 --factory-startup --python-exit-code 1 <BASE .blend> \
      --python <this folder>/build_poses.py

B1 states: hoplite-actions' saved frames (out/b1_world.npz from record_b1_world.py) world-matched
onto BASE, fingers held in the base's grip. RAW states (dig, celebrate as full frame runs): the
UAL donor retargeted onto BASE with anim_cookbook.retarget_action, the pelvis calibrated once so the
first frame's soles meet the ground. Every state then gets B1's floor rule on this rig: the pelvis is
lifted (eased over +-2 frames) wherever a solid body point is below the ground. The skirt (tunic
below the belt) and the mail liner are not solid; the skirt fix handles them.
"""

import json
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sf_lib as sf  # noqa: E402
import skirt_rig as sr  # noqa: E402

T0 = time.time()


def old_frames(npz, action, names_old, lengths_old, W_new_inv):
    mats = npz[f"{action}::world"]
    frames = []
    for f in range(mats.shape[0]):
        old = {}
        for j, n in enumerate(names_old):
            F = W_new_inv @ Matrix(mats[f, j].tolist())
            old[n] = (F.translation.copy(), F @ Vector((0.0, lengths_old[j], 0.0)), F.to_3x3().col[0].copy())
        frames.append(old)
    return frames


def donor_rig(lib, cache):
    if lib not in cache:
        glb = {"UAL1": "UAL1_Standard.glb", "UAL2": "UAL2_Standard.glb"}[lib]
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(sf.ASSETS / glb))
        new = [o for o in bpy.data.objects if o not in before]
        for o in new:
            o.hide_render = True          # not hide_viewport: that drops the donor from evaluation
        cache[lib] = next(o for o in new if o.type == "ARMATURE")
        sf.log("donor", lib, cache[lib].name, "world", [round(x, 4) for x in cache[lib].matrix_world.col[3]])
    return cache[lib]


def solid_low(rig, masks):
    low, owner = 1e9, None
    for obj, mask in masks:
        co = sf.world_co(obj)
        if mask is not None:
            co = co[mask]
        z = float(co[:, 2].min())
        if z < low:
            low, owner = z, obj.name
    return low, owner


def floor_pass(rig, names, poses, masks):
    """B1 body_floor on this rig: lift the pelvis where the solid body is below the ground."""
    lows, owners = [], set()
    for arr in poses:
        sf.apply_pose_array(rig, names, arr)
        z, owner = solid_low(rig, masks)
        lows.append(z)
        if z < sf.CONTACT_Z - 0.0005:
            owners.add(owner)
    lift = [max(0.0, sf.CONTACT_Z - z) for z in lows]
    n = len(lift)
    w5 = (1, 2, 3, 2, 1)
    smooth = [max(lift[i], sum(lift[k] * w for k, w in zip(range(i - 2, i + 3), w5) if 0 <= k < n)
                  / sum(w for k, w in zip(range(i - 2, i + 3), w5) if 0 <= k < n)) for i in range(n)]
    ip = names.index("pelvis")
    out = []
    for arr, dz in zip(poses, smooth):
        arr = arr.copy()
        if dz > 0.0:
            sf.apply_pose_array(rig, names, arr)
            arr[ip, 4:] += np.array(sf.pelvis_shift_local(rig, dz))
        out.append(arr)
    return out, {"lift_max_mm": round(max(smooth) * 1000, 1), "lowest_before_mm": round((min(lows) - sf.GROUND_Z) * 1000, 1),
                 "lifted_for": sorted(owners)}


def main():
    assert Path(bpy.data.filepath).resolve() == sf.BASE.resolve(), bpy.data.filepath
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = sf.FPS, 1.0
    rig = bpy.data.objects[sf.RIG]
    assert rig.animation_data is None or rig.animation_data.action is None
    names = sf.body_bones(rig)
    R = sf.RigInfo(rig, only=set(names))
    fingers = set()
    for hand in ("hand_l", "hand_r"):
        fingers.update(R.descendants(hand))
    W_new_inv = rig.matrix_world.inverted()
    npz = np.load(sf.OUT / "b1_world.npz")
    b1_meta = sf.load_json(sf.OUT / "b1_world.json")
    names_old = [str(x) for x in npz["bone_names"]]
    assert set(names_old) == set(names), "B1 rig bones differ from the base"
    lengths_old = [float(x) for x in npz["bone_lengths"]]
    body = bpy.data.objects[sf.BODY]
    skirt = sr.skirt_vertices(body)
    solid_mask = np.ones(len(body.data.vertices), dtype=bool)
    solid_mask[skirt] = False
    masks = [(o, solid_mask if o.name == sf.BODY else None) for o in sf.solid_meshes(rig)]
    sf.log("solid meshes", [o.name for o, _m in masks], "skirt vertices", len(skirt))
    out = {"bone_names": np.array(names)}
    meta = {"base": sf.rel(sf.BASE), "base_sha256": sf.sha256(sf.BASE), "b1": b1_meta["sources"], "states": {}}
    donors = {}
    for state, (kind, src, loop) in sf.STATES.items():
        if kind == "B1":
            poses = []
            for old in old_frames(npz, src, names_old, lengths_old, W_new_inv):
                G = sf.solve_world(R, old, fingers)
                poses.append(np.array([list(sf.basis_of(R, G, n).to_quaternion()) + list(sf.basis_of(R, G, n).translation)
                                       for n in names]))
            frames = [float(x) for x in npz[f"{src}::frames"]]
            info = {"source": f"B1 {src} ({b1_meta['actions'][src]['source']}), world-matched"}
        else:
            lib, clip, first, last = src
            drig = donor_rig(lib, donors)
            action = bpy.data.actions[clip]
            ac_first, ac_last = (int(round(v)) for v in action.frame_range)
            last = min(last, ac_last)
            ac = sf.ac
            ac.play(drig, action)
            tgt = ac.retarget_action(drig, rig, range(first, last + 1), f"SF_RAW_{lib}_{clip}")
            rig.animation_data.action = None
            # read the keys straight from the F-curves (the rig was posed by hand above, so do not
            # depend on frame_set re-evaluating it)
            bag = ac.channelbag(tgt)
            curves = {}
            for i, n in enumerate(names):
                for k in range(4):
                    curves[(i, k)] = bag.fcurves.find(f'pose.bones["{n}"].rotation_quaternion', index=k)
                for k in range(3):
                    curves[(i, 4 + k)] = bag.fcurves.find(f'pose.bones["{n}"].location', index=k)
            poses = []
            for f in range(first, last + 1):
                arr = np.zeros((len(names), 7))
                arr[:, 0] = 1.0
                for (i, k), fc in curves.items():
                    if fc is not None and names[i] not in fingers:
                        arr[i, k] = fc.evaluate(f)
                poses.append(arr)
            assert max(np.abs(p - poses[0]).max() for p in poses) > 1e-3, f"{clip}: every frame is the same"
            # one calibration: the first (standing) frame's soles on the ground
            sf.apply_pose_array(rig, names, poses[0])
            feet = bpy.data.objects[sf.FEET]
            dz = sf.CONTACT_Z - float(sf.world_co(feet)[:, 2].min())
            ip = names.index("pelvis")
            for arr in poses:
                sf.apply_pose_array(rig, names, arr)
                arr[ip, 4:] += np.array(sf.pelvis_shift_local(rig, dz))
            frames = list(range(first, last + 1))
            info = {"source": f"RAW {lib} {clip} f{first}-f{last} (clip f{ac_first}-f{ac_last}), retargeted",
                    "calibration_dz_mm": round(dz * 1000, 1)}
        poses, floor = floor_pass(rig, names, poses, masks)
        info.update({"frames": frames, "count": len(poses), "loop": loop, "floor": floor})
        out[f"{state}::pose"] = np.array(poses)
        meta["states"][state] = info
        sf.log(state, len(poses), "poses", floor, info.get("calibration_dz_mm", ""), f"{time.time() - T0:.0f} s")
    sf.reset_pose(rig)
    sf.OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(sf.OUT / "poses.npz", **out)
    sf.write_json(sf.OUT / "poses.json", meta)
    sf.log("saved", sf.OUT / "poses.npz", f"{time.time() - T0:.0f} s")


main()

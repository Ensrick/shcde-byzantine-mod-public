"""Make the real-size horse: Quaternius' CC0 horse (assets/Horse.blend) scaled to 1.5 m at the withers.

Run from the repository root (pwsh -File art/horse/run_horse.ps1 runs it):
  blender --background -t 2 --factory-startup --python-exit-code 1 art/horse/assets/Horse.blend \
      --python art/horse/build_horse.py

- Withers: the body's highest point where the mane ends (the base of the neck), in the source's
  standing Idle at frame 0.
- One uniform matrix M (scale to 1.5 m withers, then move the point midway between the front and hind
  hooves to the origin and the lowest hoof point to 1 mm above the review ground) is baked into the
  bones' rest and the mesh; every location key of every action is scaled by the same factor. Object
  transforms stay identity, scale 1.
- The NLA tracks are removed (every action keeps its fake user); the IK legs are kept.
- Checks (data/horse_source.json): every action replayed against M x the source (bone joints and
  skinned vertices), and each gait's footfalls, stance slip and loop closure.
Writes Horse_RealSize.blend.
"""

import hashlib
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import horse_common as hc  # noqa: E402

BODY_MATS = {"Main", "Main_Dark", "Main_Light"}
WITHERS_WINDOW = (-0.10, 0.30)     # source units around the mane's rear end, along +Y (toward the tail)
GAITS = {"Walk": (0, 35), "Gallop": (0, 18)}
IDLES = {"Idle": (0, 100), "Idle_2": (0, 100), "Idle_Headlow": (0, 100)}


def fcurves(action):
    if getattr(action, "layers", None) and len(action.layers):
        return [fc for layer in action.layers for strip in layer.strips for bag in strip.channelbags
                for fc in bag.fcurves]
    return list(action.fcurves)


def material_vertices(obj, names):
    me = obj.data
    idx = {i for i, slot in enumerate(obj.material_slots) if slot.name in names}
    verts = set()
    for p in me.polygons:
        if p.material_index in idx:
            verts.update(p.vertices)
    return np.array(sorted(verts))


def sample_all(rig, mesh, frames_per_action):
    out = {}
    for name, frames in frames_per_action.items():
        hc.play(rig, bpy.data.actions[name])
        for f in frames:
            hc.frame_set(f)
            out[(name, f)] = (hc.mesh_points(mesh), hc.bone_points(rig))
    return out


def main():
    rig, mesh = bpy.data.objects[hc.RIG], bpy.data.objects[hc.MESH]
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = hc.FPS, 1.0
    assert mesh.parent == rig and mesh.matrix_parent_inverse == Matrix.Identity(4)
    assert rig.matrix_world == Matrix.Identity(4) and mesh.matrix_basis == Matrix.Identity(4)
    for track in list(rig.animation_data.nla_tracks):
        rig.animation_data.nla_tracks.remove(track)
    for action in bpy.data.actions:
        action.use_fake_user = True

    # withers on the standing idle (source units)
    hc.play(rig, bpy.data.actions["Idle"])
    hc.frame_set(0)
    co = hc.mesh_points(mesh)
    hair = material_vertices(mesh, {"Hair"})
    mane = hair[co[hair, 1] < 0.0]                     # the tail's hair lies behind the origin (+Y)
    body = material_vertices(mesh, BODY_MATS)
    mane_end = float(co[mane, 1].max())
    window = body[(co[body, 1] >= mane_end + WITHERS_WINDOW[0]) & (co[body, 1] <= mane_end + WITHERS_WINDOW[1])]
    top = window[np.argmax(co[window, 2])]
    withers_src = co[top]
    hooves = hc.hoof_points(rig)
    y_mid = 0.5 * (0.5 * (hooves["FL"][1] + hooves["FR"][1]) + 0.5 * (hooves["HL"][1] + hooves["HR"][1]))
    s = hc.WITHERS_M / float(withers_src[2] - co[:, 2].min())       # withers above the hooves' lowest point
    dz = hc.CONTACT_Z - s * float(co[:, 2].min())
    M = Matrix.Translation((0.0, -s * y_mid, dz)) @ Matrix.Scale(s, 4)

    # the source, sampled before the change (every action at its first, middle and last frame)
    frames = {a.name: sorted({a.frame_range[0], round(0.5 * (a.frame_range[0] + a.frame_range[1]), 1),
                              a.frame_range[1]}) for a in bpy.data.actions}
    before = sample_all(rig, mesh, frames)

    # bake M into the rest and the mesh; scale every location key
    rig.animation_data.action = None
    for pb in rig.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    mesh.data.transform(M)
    rig.data.transform(M)
    keys = 0
    for action in bpy.data.actions:
        for fc in fcurves(action):
            if fc.data_path.endswith(".location"):
                for kp in fc.keyframe_points:
                    kp.co[1] *= s
                    kp.handle_left[1] *= s
                    kp.handle_right[1] *= s
                    keys += 1
                fc.update()
    bpy.context.view_layer.update()

    after = sample_all(rig, mesh, frames)
    R, t = np.array(M.to_3x3()), np.array(M.translation)
    replay = {}
    for (name, f), (co_b, bo_b) in before.items():
        e_mesh = float(np.linalg.norm(after[(name, f)][0] - (co_b @ R.T + t), axis=1).max()) * 1000
        e_bone = float(np.linalg.norm(after[(name, f)][1] - (bo_b @ R.T + t), axis=1).max()) * 1000
        worst = replay.setdefault(name, [0.0, 0.0])
        replay[name] = [round(max(worst[0], e_mesh), 3), round(max(worst[1], e_bone), 3)]

    # the turntable: an empty at the origin (the ground point under the middle of the horse)
    tt = bpy.data.objects.new(hc.TURNTABLE, None)
    scene.collection.objects.link(tt)
    rig.parent = tt
    rig.matrix_parent_inverse = Matrix.Identity(4)
    rig["withers_m"] = hc.WITHERS_M
    rig["scale_from_source"] = s
    rig["source_file"] = "art/horse/assets/Horse.blend"

    # measurements on the real-size horse
    hc.play(rig, bpy.data.actions["Idle"])
    hc.frame_set(0)
    co = hc.mesh_points(mesh)
    hooves = hc.hoof_points(rig)
    size = {"withers_m": round(float((M @ Vector(withers_src)).z - co[:, 2].min()), 4),
            "withers_point_m": [round(v, 4) for v in (M @ Vector(withers_src))],
            "head_top_m": round(float(co[:, 2].max()), 3),
            "length_nose_to_tail_m": round(float(co[:, 1].max() - co[:, 1].min()), 3),
            "width_m": round(float(co[:, 0].max() - co[:, 0].min()), 3),
            "lowest_mm": round(float((co[:, 2].min() - hc.GROUND_Z) * 1000), 2),
            "hoof_columns_m": {k: [round(float(v), 3) for v in p[:2]] for k, p in hooves.items()},
            "front_to_hind_hooves_m": round(float(0.5 * (hooves["HL"][1] + hooves["HR"][1])
                                                   - 0.5 * (hooves["FL"][1] + hooves["FR"][1])), 3)}
    me = mesh.data
    me.calc_loop_triangles()
    gaits = {name: hc.gait_report(rig, mesh, bpy.data.actions[name], first, cycle)
             for name, (first, cycle) in GAITS.items()}
    idles = {name: hc.loop_report(rig, mesh, bpy.data.actions[name], first, cycle)
             for name, (first, cycle) in IDLES.items()}
    hc.play(rig, bpy.data.actions["Idle"])
    hc.frame_set(0)
    src = hc.SOURCE
    report = {"source": {"file": "art/horse/assets/Horse.blend", "sha256": hashlib.sha256(src.read_bytes()).hexdigest(),
                         "blender_version_saved": "2.79"},
              "scale_from_source": round(s, 6), "withers_source_units": round(float(withers_src[2]), 4),
              "matrix": [[round(v, 6) for v in row] for row in M],
              "size": size, "mesh": {"vertices": len(me.vertices), "triangles": len(me.loop_triangles),
                                     "materials": [m.name for m in me.materials]},
              "bones": len(rig.data.bones), "location_keys_scaled": keys,
              "actions": {a.name: [round(v, 2) for v in a.frame_range] for a in bpy.data.actions},
              "replay_vs_source": {"per_action_mesh_bones_mm": replay,
                                   "mesh_mm_max_used": max(replay[n][0] for n in (*GAITS, *IDLES)),
                                   "note": "first, middle and last frame of every action against M x the source",
                                   "samples": sum(len(v) for v in frames.values())},
              "gaits": gaits, "idles": idles}
    hc.write_json(hc.DATA / "horse_source.json", report)
    bpy.ops.wm.save_as_mainfile(filepath=str(hc.REAL), compress=True)
    print("## scale", s, "withers", size["withers_m"], "replay mm", report["replay_vs_source"])
    for name, g in gaits.items():
        print("## gait", name, g["footfall_order"], "ground", g["ground_speed_m_s"], "stride", g["stride_m"], "loop", g["loop"])
    for name, g in idles.items():
        print("## idle", name, g)


if __name__ == "__main__":
    main()

"""Read the author-approved Vanguard R53 overhead cut as local pose data.

Run headless on the R53 scene. Writes r53_motion.json next to this file:
local matrix_basis for every pose bone at 65 evenly spaced times over
frames 1-49 (the native builder's key count), plus the kite shield's measured relation to the
left forearm and the sword's blade line in right-hand space.

The Vanguard and Sentinel share Shared_Humanoid_CC0_Rig with identical rest
bones (checked at extraction), so these local matrices mean the same pose on
both bodies. Nothing in the R53 scene is modified or saved.
"""
import hashlib, json, sys
from pathlib import Path
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
R53 = 'Vanguard_Mild_Elbow_Extension_Cut_R53'
R53_SHA = '59b5ea6fb831b2a74d8b06740d8198ea81ecd8ba9d6b7b57cf8495839ed49f44'


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def rows(m):
    return [list(r) for r in m]


def mesh_in_bone(ob, rig, bone):
    """Vertices of ob in the bone's rest-pose local space (pose-independent)."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    to_bone = (rig.matrix_world @ rig.pose.bones[bone].matrix).inverted() @ ob.matrix_world
    pts = [to_bone @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    return pts


def pca(pts):
    import numpy as np
    a = np.array([tuple(p) for p in pts])
    c = a.mean(0)
    w, v = np.linalg.eigh(np.cov((a - c).T))
    return c, w, v  # ascending eigenvalues; columns are axes


def main():
    src = bpy.data.filepath
    assert sha(src) == R53_SHA, 'unexpected R53 scene bytes'
    rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
    act = bpy.data.actions[R53]
    rig.animation_data.action = act
    sc = bpy.context.scene
    lo, hi = (int(round(x)) for x in act.frame_range)
    frames = []
    for j in range(65):
        f = lo + (hi - lo) * j / 64
        sc.frame_set(int(f), subframe=f - int(f))
        bpy.context.view_layer.update()
        frames.append({pb.name: rows(pb.matrix_basis) for pb in rig.pose.bones})

    # Kite shield relation to the left forearm, measured at frame 1.
    sc.frame_set(lo)
    bpy.context.view_layer.update()
    import numpy as np
    pts = mesh_in_bone(bpy.data.objects['Vanguard_Kite_Shield'], rig, 'lowerarm_l')
    c, w, v = pca(pts)
    normal = Vector(v[:, 0])
    # Orient the normal away from the forearm axis (bone Y through origin).
    axis_pt = Vector((0, c[1], 0))
    if normal.dot(Vector(c) - axis_pt) < 0:
        normal = -normal
    long_axis = Vector(v[:, 2])
    a = np.array([tuple(p) for p in pts])
    depth = (a - c) @ np.array(normal)
    # Closest board surface to the forearm axis: perpendicular distance.
    radial = np.sqrt(a[:, 0] ** 2 + a[:, 2] ** 2)
    pb = rig.pose.bones['lowerarm_l']
    forearm_len = (pb.tail - pb.head).length

    sw = mesh_in_bone(bpy.data.objects['Vanguard_Sword'], rig, 'hand_r')
    sc_, sw_w, sw_v = pca(sw)
    blade = Vector(sw_v[:, 2])
    s = np.array([tuple(p) for p in sw])
    proj = (s - sc_) @ np.array(blade)
    tip = Vector(s[int(proj.argmax())])
    if blade.dot(tip - Vector(sc_)) < 0:
        blade = -blade

    rest = {b.name: rows(b.matrix_local) for b in rig.data.bones}
    out = {
        'source_scene_sha256': R53_SHA,
        'source_scene': 'art/vanguard/animation_review/elbow_open_r53/vanguard_elbow_open_r53.blend',
        'action': R53,
        'author_verdict': "That'll do (2026-10-02, R53 README)",
        'frame_range': [lo, hi],
        'fps': sc.render.fps,
        'sample_frames': [lo + (hi - lo) * j / 64 for j in range(65)],
        'frames': frames,
        'rest_bones': rest,
        'kite_shield_in_lowerarm_l': {
            'center': list(c), 'normal_out': list(normal), 'long_axis': list(long_axis),
            'extent_sd': [float(x) ** .5 for x in w],
            'min_radial_from_forearm_axis_m': float(radial.min()),
            'depth_range_m': [float(depth.min()), float(depth.max())],
            'forearm_length_m': forearm_len,
        },
        'sword_in_hand_r': {'center': list(sc_), 'blade_dir': list(blade), 'tip': list(tip)},
    }
    (HERE / 'r53_motion.json').write_text(json.dumps(out) + '\n', encoding='utf-8')
    print('R51 EXTRACT', len(frames), 'samples; kite', out['kite_shield_in_lowerarm_l'], flush=True)


main()

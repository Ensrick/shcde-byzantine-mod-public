"""Read the Vanguard R69 horizontal cut as local pose data (Sentinel R53 horizontal swing).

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
R53 = 'Vanguard_Longer_Accelerating_Cut_R69'
R53_SHA = 'a097e22a59690b06f9b28803e0463406cb9c0028d55b984bf63d49df711aecc1'
# R69's rig adds five right-arm guard controls (VANGUARD_R55_*) that drive the
# arm through constraints, so local poses are rebuilt from the EVALUATED bone
# matrices relative to each bone's nearest standard ancestor, not read from
# matrix_basis channels.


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
    std = [b.name for b in rig.data.bones if not b.name.startswith('VANGUARD_')]
    def std_parent(name):
        b = rig.data.bones[name].parent
        while b is not None and b.name not in std:
            b = b.parent
        return b.name if b else None
    parent = {n: std_parent(n) for n in std}
    rest = {n: rig.data.bones[n].matrix_local.copy() for n in std}
    frames, worst = [], 0.0
    for j in range(65):
        f = lo + (hi - lo) * j / 64
        sc.frame_set(int(f), subframe=f - int(f))
        bpy.context.view_layer.update()
        M = {n: rig.pose.bones[n].matrix.copy() for n in std}
        basis = {}
        for n in std:
            pn = parent[n]
            rel = rest[pn].inverted() @ rest[n] if pn else rest[n]
            basis[n] = ((M[pn] @ rel) if pn else rel).inverted() @ M[n]
        # Verify: rebuilding the standard chain reproduces the evaluated pose.
        built = {}
        todo = [n for n in std if parent[n] is None]
        while todo:
            n = todo.pop(0)
            pn = parent[n]
            rel = rest[pn].inverted() @ rest[n] if pn else rest[n]
            built[n] = ((built[pn] @ rel) if pn else rel) @ basis[n]
            todo += [c for c in std if parent[c] == n]
        worst = max(worst, max(abs(built[n][r][c] - M[n][r][c]) for n in std for r in range(4) for c in range(4)))
        frames.append({n: rows(basis[n]) for n in std})
    print('R53 EXTRACT rebuild max error', worst, flush=True)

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
        'source_scene': 'art/reference_workflow/cases/vanguard-passing-cut-r69/candidate_v2.blend',
        'action': R53,
        'author_verdict': 'Accepted R69 attack work (DESIGN.md 3187, "Preserve the accepted R69 model and attack work"); author 2026-10-05: "we have done this too for the vanguard"',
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
    out['rebuild_max_error'] = worst
    out['standard_parent'] = parent
    (HERE / 'source_motion.json').write_text(json.dumps(out) + '\n', encoding='utf-8')
    print('R53 EXTRACT', len(frames), 'samples; kite', out['kite_shield_in_lowerarm_l'], flush=True)


main()

"""Measure, in the evaluated pose, where the tunic upper sleeve ends and the padded forearm sleeve starts.

Read-only. Reports t (fraction along the posed upper arm, shoulder=0, elbow=1) of
the tunic sleeve hem and the padded sleeve top ring, plus the open distance between them.
Usage: blender -b SCENE.blend --python measure_sleeve_gap.py -- TAG [FRAME]
"""
import bpy, json, sys
from pathlib import Path
from collections import defaultdict

H = Path(__file__).resolve().parent
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
tag = args[0] if args else 'scene'
frame = int(args[1]) if len(args) > 1 else 1
scene = bpy.context.scene
scene.frame_set(frame)
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
dg = bpy.context.evaluated_depsgraph_get()
pb = rig.pose.bones
W = rig.matrix_world


def boundary_loops(me):
    cnt = defaultdict(int)
    for f in me.polygons:
        for k in f.edge_keys:
            cnt[k] += 1
    return {i for k, c in cnt.items() if c == 1 for i in k}


report = {'file': bpy.data.filepath, 'frame': frame}
body = bpy.data.objects['Male_Peasant_Body']
linen = [i for i, m in enumerate(body.data.materials) if m and 'Linen' in m.name]
for s in 'lr':
    S = s.upper()
    sh = W @ pb['upperarm_' + s].head
    el = W @ pb['lowerarm_' + s].head
    axis = (el - sh)
    L = axis.length
    axis.normalize()

    def tpos(p):
        d = (p - sh).dot(axis)
        return d / L, ((p - sh) - axis * d).length

    # Padded sleeve: evaluate without solidify/subsurf by reading the armature result only.
    sl = bpy.data.objects['Byzantine_Padded_Sleeve_' + S]
    keep = {m.name: m.show_viewport for m in sl.modifiers}
    for m in sl.modifiers:
        m.show_viewport = m.type == 'ARMATURE'
    dg.update()
    e = sl.evaluated_get(dg)
    me = e.to_mesh()
    bnd = boundary_loops(sl.data)
    pts = [(tpos(e.matrix_world @ me.vertices[i].co), i) for i in bnd]
    top = [p for p in pts if p[0][0] < 1.0]
    sleeve_top_t = min(p[0][0] for p in top) if top else None
    sleeve_top_mean = sum(p[0][0] for p in top) / len(top) if top else None
    sleeve_top_r = sum(p[0][1] for p in top) / len(top) if top else None
    e.to_mesh_clear()
    for m in sl.modifiers:
        m.show_viewport = keep[m.name]
    # Tunic: linen faces along this upper arm; hem = boundary vertices of linen faces near the arm axis.
    dg.update()
    eb = body.evaluated_get(dg)
    mb = eb.to_mesh()
    vs = set()
    for f in mb.polygons:
        if f.material_index in linen:
            vs.update(f.vertices)
    lb = defaultdict(int)
    for f in mb.polygons:
        if f.material_index in linen:
            for k in f.edge_keys:
                lb[k] += 1
    hem = {i for k, c in lb.items() if c == 1 for i in k}
    hem_pts = []
    sleeve_pts = []
    for i in vs:
        t, r = tpos(eb.matrix_world @ mb.vertices[i].co)
        if 0 < t < 1.2 and r < .10:
            sleeve_pts.append(t)
            if i in hem:
                hem_pts.append((t, r))
    eb.to_mesh_clear()
    hem_far = max((p[0] for p in hem_pts), default=None)
    report[s] = {
        'upperarm_len_posed': L,
        'padded_sleeve_top_t_min': sleeve_top_t, 'padded_sleeve_top_t_mean': sleeve_top_mean, 'padded_sleeve_top_radius': sleeve_top_r,
        'tunic_linen_sleeve_max_t': max(sleeve_pts, default=None),
        'tunic_hem_far_t': hem_far,
        'hem_count': len(hem_pts),
        'open_length_m': (sleeve_top_t - hem_far) * L if (sleeve_top_t is not None and hem_far is not None) else None,
    }
(H / 'out' / f'sleeve_gap_{tag}.json').write_text(json.dumps(report, indent=1))
print('SLEEVE_GAP', json.dumps(report), flush=True)

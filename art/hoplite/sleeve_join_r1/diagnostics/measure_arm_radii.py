"""Read-only: radial distance from the rest upper-arm axis to skin, tunic linen sleeve and padded sleeve.

Rays are cast outward from the bone axis at 16 angles for t in 0.40..1.00 (shoulder=0, elbow=1).
Usage: blender -b SCENE --python THIS -- TAG
"""
import bpy, json, sys, math
from pathlib import Path
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

H = Path(__file__).resolve().parent
tag = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'scene'
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
rig.data.pose_position = 'REST'
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
RI = rig.matrix_world.inverted()


def bvh(name, material_filter=None, raw=True):
    o = bpy.data.objects[name]
    keep = {}
    for m in o.modifiers:
        keep[m.name] = m.show_viewport
        if raw and m.type in ('MASK', 'SOLIDIFY', 'SUBSURF'):
            m.show_viewport = False
    dg.update()
    e = o.evaluated_get(dg)
    me = e.to_mesh()
    T = RI @ e.matrix_world
    verts = [T @ v.co for v in me.vertices]
    polys = [list(p.vertices) for p in me.polygons if material_filter is None or (o.material_slots[p.material_index].material and material_filter in o.material_slots[p.material_index].material.name)]
    e.to_mesh_clear()
    for m in o.modifiers:
        m.show_viewport = keep[m.name]
    return BVHTree.FromPolygons(verts, polys)


out = {}
for s in 'lr':
    S = s.upper()
    b = rig.data.bones['upperarm_' + s]
    h, t = b.head_local, b.tail_local
    ax = (t - h).normalized()
    L = (t - h).length
    ref = Vector((0, 0, 1))
    p1 = (ref - ax * ref.dot(ax)).normalized()
    p2 = ax.cross(p1)
    trees = {'skin': bvh('Male_Peasant_Arms'), 'tunic': bvh('Male_Peasant_Body', 'Linen'), 'sleeve': bvh('Byzantine_Padded_Sleeve_' + S)}
    rows = []
    for ti in [x / 100 for x in range(40, 101, 5)]:
        c = h + ax * L * ti
        row = {'t': ti}
        for k, tr in trees.items():
            ds = []
            for a in range(16):
                ang = a * math.pi / 8
                d = p1 * math.cos(ang) + p2 * math.sin(ang)
                hit = tr.ray_cast(c, d, .2)
                ds.append(round(hit[3], 4) if hit[0] is not None else None)
            row[k] = ds
        rows.append(row)
    out[s] = {'upperarm_len': L, 'rows': rows}
(H / 'out' / f'arm_radii_{tag}.json').write_text(json.dumps(out, indent=1))
for s in 'lr':
    for r in out[s]['rows']:
        def mean(v):
            v = [x for x in v if x is not None]
            return (round(sum(v) / len(v), 4), len(v)) if v else (None, 0)
        print('RADII', s, r['t'], 'skin', mean(r['skin']), 'tunic', mean(r['tunic']), 'sleeve', mean(r['sleeve']), flush=True)

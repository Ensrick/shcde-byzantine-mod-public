"""Coverage / poke-through check for the upper-arm garment join in evaluated poses.

For each requested frame (or the current pose), rays are cast outward from the posed upper-arm
axis (shoulder=0, elbow=1) at t = 0.50..0.95 and 24 angles, against fully evaluated garments
(render modifiers, arm skin mask as saved). A ray that meets no tunic linen and no padded sleeve
within 0.16 m is an uncovered upper-arm direction. A ray that meets the padded sleeve outside
the tunic where the tunic also covers that direction counts as dark-over-white poke-through.
Usage: blender -b SCENE --python check_coverage.py -- REPORT.json [frame ...]
"""
import bpy, json, sys, math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:]
report_path = Path(argv[0])
frames = [int(x) for x in argv[1:]] or [bpy.context.scene.frame_current]
scene = bpy.context.scene
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
RANGE = .16


def tree(obj, material_filter=None):
    dg = bpy.context.evaluated_depsgraph_get()
    e = obj.evaluated_get(dg)
    me = e.to_mesh()
    W = e.matrix_world
    verts = [W @ v.co for v in me.vertices]
    polys = []
    for p in me.polygons:
        mat = obj.material_slots[p.material_index].material if obj.material_slots and p.material_index < len(obj.material_slots) else None
        if material_filter is None or (mat and material_filter in mat.name):
            polys.append(list(p.vertices))
    e.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys) if polys else None


rows = []
for fr in frames:
    scene.frame_set(fr)
    bpy.context.view_layer.update()
    pb = rig.pose.bones
    W = rig.matrix_world
    tun = tree(bpy.data.objects['Male_Peasant_Body'], 'Linen')
    others = [x for x in (tree(bpy.data.objects[n]) for n in ('Byzantine_Quilted_Cuirass', 'Hoplite_Shoulder_Cover_L', 'Hoplite_Shoulder_Cover_R', 'Byzantine_Left_Forearm_Shield') if bpy.data.objects.get(n) and not bpy.data.objects[n].hide_render) if x]
    res = {'frame': fr}
    for s in 'lr':
        sl = tree(bpy.data.objects['Byzantine_Padded_Sleeve_' + s.upper()])
        sh = W @ pb['upperarm_' + s].head
        el = W @ pb['lowerarm_' + s].head
        ax = (el - sh).normalized()
        L = (el - sh).length
        ref = Vector((0, 0, 1)) if abs(ax.z) < .9 else Vector((1, 0, 0))
        p1 = (ref - ax * ref.dot(ax)).normalized()
        p2 = ax.cross(p1)
        uncovered = []
        open_any = []
        poke = []
        total = 0
        for ti in [x / 1000 for x in range(500, 951, 25)]:
            c = sh + ax * L * ti
            for a in range(24):
                ang = a * math.pi / 12
                d = p1 * math.cos(ang) + p2 * math.sin(ang)
                ht = tun.ray_cast(c, d, RANGE) if tun else (None,) * 4
                hs = sl.ray_cast(c, d, RANGE) if sl else (None,) * 4
                total += 1
                if ht[0] is None and hs[0] is None:
                    uncovered.append([ti, a])
                    if not any(o.ray_cast(c, d, RANGE)[0] is not None for o in others):
                        open_any.append([ti, a])
                elif ht[0] is not None and hs[0] is not None and hs[3] > ht[3] + .0015:
                    poke.append([ti, a, round(hs[3] - ht[3], 4)])
        res[s] = {'rays': total, 'uncovered': len(uncovered), 'open_through_all_equipment': len(open_any), 'open_rays': open_any, 'uncovered_t': sorted({u[0] for u in uncovered}),
                  'sleeve_outside_tunic': len(poke), 'poke': poke, 'uncovered_rays': uncovered, 'poke_t': sorted({p[0] for p in poke}), 'max_poke_m': max((p[2] for p in poke), default=0)}
    rows.append(res)
    print('COVERAGE', json.dumps({k: v if k == 'frame' else {kk: vv for kk, vv in v.items() if kk in ('uncovered', 'open_through_all_equipment', 'uncovered_t', 'sleeve_outside_tunic', 'max_poke_m')} for k, v in res.items()}), flush=True)
report_path.write_text(json.dumps({'file': bpy.data.filepath, 'scope': 'Upper-arm rays t=0.50..0.95 x 24 angles, 0.16 m, tunic linen + padded sleeve; open_through_all_equipment also tests cuirass, shoulder covers and shield', 'frames': rows}, indent=1))

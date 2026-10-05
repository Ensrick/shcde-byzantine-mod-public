"""How deep, and in which direction, does the right arm enter the torso?

Diagnostic only. For every fourth fitted key, each right-arm vertex (padded
sleeve and skin) is tested against the cuirass, body, shoulder cover, head and
helmet skirt: nearest surface point and normal; a vertex behind the surface
counts as inside, with its depth. Reports the maximum and 95th-percentile depth
per target, the bone region of the deepest vertex, and the depth-weighted mean
push-out direction in armature space. Writes depth.json.
"""
import importlib.util, json, math, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sp = importlib.util.spec_from_file_location('r51_main', HERE / 'r51.py')
m = importlib.util.module_from_spec(sp)
sp.loader.exec_module(m)

ARM = ('Byzantine_Padded_Sleeve_R', 'Male_Peasant_Arms')
TARGETS = ('Byzantine_Quilted_Cuirass', 'Male_Peasant_Body', 'Hoplite_Shoulder_Cover_R',
           'CC0_Head_Only', 'Look2_Helmet_Skirt')
BONES = ('upperarm_r', 'lowerarm_r', 'hand_r')


def world_mesh(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    mw = ob.matrix_world
    co = [mw @ v.co for v in me.vertices]
    tris = [tuple(t.vertices) for t in me.loop_triangles]
    ev.to_mesh_clear()
    return co, tris


def region(sen, p, rwinv, c):
    best = None
    for b in BONES:
        loc = p.m[b].inverted() @ (rwinv @ c)
        along = loc.y / sen.rig.data.bones[b].length
        if -0.15 <= along <= 1.15:
            radial = math.hypot(loc.x, loc.z)
            if best is None or radial < best[1]:
                best = (b, radial, round(along, 2))
    return best


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    keys = [int(x) for x in args[0].split(',')] if args else list(range(0, 65, 4))
    ab, sw = (float(args[1]), float(args[2])) if len(args) > 2 else (0.0, 0.0)
    sen = m.setup()
    sen.rig.animation_data.action = None
    rows = [{k: m.m4(v) for k, v in b.items()} for b in m.read('fitted.json')['basis']['swing']]
    out = []
    for j in keys:
        p = m.arm_pose(sen, m.pose(sen, rows[j]), ab, sw)
        sen.apply(p)
        bpy.context.view_layer.update()
        rw = sen.rig.matrix_world
        rwinv = rw.inverted()
        arm_pts = []
        for name in ARM:
            co, _ = world_mesh(bpy.data.objects[name])
            arm_pts += [c for c in co if (rwinv @ c).x < -0.12]
        rec = {'key': j, 'abduct': ab, 'swivel': sw, 'targets': {}}
        for t in TARGETS:
            co, tris = world_mesh(bpy.data.objects[t])
            tree = BVHTree.FromPolygons(co, tris, all_triangles=True)
            depths, push, deepest = [], Vector(), None
            for c in arm_pts:
                hit = tree.find_nearest(c, 0.08)
                if hit[0] is None:
                    continue
                loc, nrm, _, dist = hit
                if (c - loc).dot(nrm) < 0:
                    depths.append(dist)
                    push += nrm * dist
                    if deepest is None or dist > deepest[0]:
                        deepest = (dist, c.copy())
            if depths:
                d = np.array(depths)
                push_arm = (rwinv.to_3x3() @ push).normalized()
                rec['targets'][t] = {'inside_vertices': len(d), 'max_m': float(d.max()),
                                     'p95_m': float(np.percentile(d, 95)),
                                     'push_dir_armature': list(push_arm),
                                     'deepest_region': region(sen, p, rwinv, deepest[1])}
        out.append(rec)
        print('R51 DEPTH', j, {t: (v['inside_vertices'], round(v['max_m'] * 1000), round(v['p95_m'] * 1000),
                                   [round(x, 2) for x in v['push_dir_armature']], v['deepest_region'][0],
                                   v['deepest_region'][2]) for t, v in rec['targets'].items()}, flush=True)
    m.write('depth.json' if not args or len(args) < 3 else f'depth_{int(ab)}_{int(sw)}.json',
            {'rows': out, 'note': 'Nearest-surface signed test; inside = behind the target normal. Diagnostic only.'})


main()

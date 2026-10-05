"""Where on the right arm do the remaining arm/body crossings sit?

Diagnostic only. For chosen keys and swivel angles, intersect the right arm's
padded sleeve and skin triangles with the cuirass, body, shoulder cover, head
and helmet skirt, and report each crossing arm triangle's position along the
upper arm, forearm or hand, plus its side (inner, outer, front, back) in the
bone's frame. Writes locate.json.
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
           'CC0_Head_Only', 'Look2_Helmet_Skirt', 'Look2_Helmet')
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


def main():
    keys = [int(x) for x in sys.argv[sys.argv.index('--') + 1].split(',')]
    angles = [float(x) for x in sys.argv[sys.argv.index('--') + 2].split(',')]
    sen = m.setup()
    sen.rig.animation_data.action = None
    rows = [{k: m.m4(v) for k, v in b.items()} for b in m.read('fitted.json')['basis']['swing']]
    out = []
    for j in keys:
        for deg in angles:
            p = m.swivel_pose(m.pose(sen, rows[j]), deg)
            sen.apply(p)
            bpy.context.view_layer.update()
            rw = sen.rig.matrix_world
            frames = {b: (rw @ p.m[b]) for b in BONES}
            targets = {}
            for name in TARGETS:
                co, tris = world_mesh(bpy.data.objects[name])
                targets[name] = BVHTree.FromPolygons(co, tris, all_triangles=True)
            found = {}
            for name in ARM:
                co, tris = world_mesh(bpy.data.objects[name])
                # Right side of the body only (rig -X), so the left arm never counts.
                keep = [t for t in tris if sum((rw.inverted() @ co[i]).x for i in t) / 3 < -0.12]
                arm = BVHTree.FromPolygons(co, keep, all_triangles=True)
                for tname, tree in targets.items():
                    pairs = arm.overlap(tree)
                    for ai, _ in pairs:
                        c = sum((co[i] for i in keep[ai]), Vector()) / 3
                        best = None
                        for b, fm in frames.items():
                            loc = fm.inverted() @ c
                            length = sen.rig.data.bones[b].length
                            along = loc.y / length
                            if -0.15 <= along <= 1.15:
                                radial = math.hypot(loc.x, loc.z)
                                if best is None or radial < best[1]:
                                    side = ('+x' if abs(loc.x) > abs(loc.z) and loc.x > 0 else
                                            '-x' if abs(loc.x) > abs(loc.z) else
                                            '+z' if loc.z > 0 else '-z')
                                    best = (b, radial, round(along, 1), side)
                        key = (name, tname) + ((best[0], best[2], best[3]) if best else ('?', None, None))
                        found[key] = found.get(key, 0) + 1
            rowsout = [{'arm': k[0], 'target': k[1], 'bone': k[2], 'along': k[3], 'side': k[4], 'pairs': v}
                       for k, v in sorted(found.items(), key=lambda kv: -kv[1])]
            out.append({'key': j, 'swivel_deg': deg, 'total_pairs': sum(found.values()), 'where': rowsout[:25]})
            print('R51 LOCATE', j, deg, sum(found.values()), rowsout[:8], flush=True)
    m.write('locate.json', {'rows': out, 'note': 'Diagnostic triangle-pair locations; bone-local axes: y along bone, x/z across.'})


main()

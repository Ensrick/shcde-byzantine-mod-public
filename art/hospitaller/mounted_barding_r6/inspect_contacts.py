"""Locate donor saddle crossings without treating their count as a visible pass."""
import json
import sys
from pathlib import Path
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

source,out=map(Path,sys.argv[sys.argv.index('--')+1:][:2])
bpy.ops.wm.open_mainfile(filepath=str(source))
def data(name):
    o=bpy.data.objects[name]
    o.hide_viewport=False
    o.hide_set(False)
    bpy.context.view_layer.update()
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me=e.to_mesh()
    me.calc_loop_triangles()
    p=[e.matrix_world@v.co for v in me.vertices]
    fs=[tuple(t.vertices) for t in me.loop_triangles]
    polygon=[t.polygon_index for t in me.loop_triangles]
    e.to_mesh_clear()
    return p,fs,polygon
names=['Naminoff_Gear_07','Kenchoo_Body_CC0_Gaits_PROOF',
       'Crusader R6 | saddle-tucked forepart and clasped neck']
ds={n:data(n) for n in names}
trees={n:BVHTree.FromPolygons(d[0],d[1],all_triangles=True) for n,d in ds.items()}
result={}
for n in names[1:]:
    ids=sorted({a for a,b in trees[names[0]].overlap(trees[n])})
    rows=[]
    p,fs,polygons=ds[names[0]]
    for j in ids:
        a,b,c=[p[i] for i in fs[j]]
        center=(a+b+c)/3
        normal=(b-a).cross(c-a).normalized()
        radial=Vector((center.x,0,center.z-1.10)).normalized()
        rows.append({'triangle':j,'polygon':polygons[j],'center':list(center),
                     'radial_normal_dot':normal.dot(radial)})
    result[n]=rows
out.write_text(json.dumps(result,indent=2))
print({n:{'triangles':len(rows),'inward':sum(r['radial_normal_dot']<0 for r in rows)}
       for n,rows in result.items()},flush=True)

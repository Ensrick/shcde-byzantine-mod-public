"""Measure visible saddle layering and the rear drape against actual skin."""
import json
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

source,out=map(Path,sys.argv[sys.argv.index('--')+1:][:2])
bpy.ops.wm.open_mainfile(filepath=str(source))
for o in bpy.context.scene.objects:
    if not o.hide_render:
        o.hide_set(False)
        o.hide_viewport=False
bpy.context.view_layer.update()

def data(o):
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me=ev.to_mesh()
    me.calc_loop_triangles()
    p=[ev.matrix_world@v.co for v in me.vertices]
    fs=[tuple(t.vertices) for t in me.loop_triangles]
    ev.to_mesh_clear()
    return p,fs

names=['Kenchoo_Body_CC0_Gaits_PROOF','Naminoff_Gear_01','Naminoff_Gear_07',
       'Crusader R5 | close forepart and clasped neck','Mounted rear cloth caparison','Mounted rear mail trapper']
ds={n:data(bpy.data.objects[n]) for n in names}
trees={n:BVHTree.FromPolygons(*d,all_triangles=True) for n,d in ds.items()}
result={}
for n in names:
    raw=bpy.data.objects[n]
    p=np.array([v[:] for v in ds[n][0]])
    result[n]={'raw_vertices':len(raw.data.vertices),'raw_faces':len(raw.data.polygons),
               'bounds':[p.min(0).tolist(),p.max(0).tolist()],
               'modifiers':[{'name':m.name,'type':m.type,'render':m.show_render} for m in raw.modifiers]}
    raw_points=np.array([list(raw.matrix_world@v.co) for v in raw.data.vertices])
    result[n]['evaluated_raw_max_delta_m']=float(np.linalg.norm(p[:len(raw_points)]-raw_points,axis=1).max())
for n in names[-3:]:
    result[n]['contacts']={other:len(trees[n].overlap(trees[other])) for other in names[:3]}
result['source_saddle_blanket_pairs']=len(trees[names[2]].overlap(trees[names[1]]))
horse=trees[names[0]]
sections=[]
for y in np.linspace(-.45,.7,24):
    hits={}
    for label,origin,direction in [('top',(0,float(y),2),(0,0,-1)),
                                    ('left',(.7,float(y),1.18),(-1,0,0)),
                                    ('right',(-.7,float(y),1.18),(1,0,0))]:
        q,n,j,d=horse.ray_cast(origin,direction,2)
        hits[label]=list(q) if q else None
    sections.append({'y':float(y),'hits':hits})
result['horse_sections']=sections
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(result,indent=2))
print(json.dumps(result),flush=True)

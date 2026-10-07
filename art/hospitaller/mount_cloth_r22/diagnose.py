"""Distinguish cage topology/binding errors from native collision failures."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'mounted_posture_r14'))
import fit
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

candidate,samples,out=map(Path,sys.argv[sys.argv.index('--')+1:][:3])
bpy.ops.wm.open_mainfile(filepath=str(candidate))
scene=bpy.context.scene
for obj in scene.objects:
    obj.hide_viewport=False
    obj.hide_set(False)
data=np.load(samples)


def uv_vertices(obj):
    sums=np.zeros((len(obj.data.vertices),2))
    count=np.zeros(len(sums))
    for loop,uv in zip(obj.data.loops,obj.data.uv_layers[0].data):
        sums[loop.vertex_index]+=uv.uv
        count[loop.vertex_index]+=1
    assert np.all(count>0)
    return sums/count[:,None]


def tree(obj):
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=ev.to_mesh()
    mesh.calc_loop_triangles()
    points=[ev.matrix_world @ v.co for v in mesh.vertices]
    triangles=[tuple(t.vertices) for t in mesh.loop_triangles]
    ev.to_mesh_clear()
    return points,triangles


result={}
for role,oldname in (('shoulder mantle','Hospitaller shoulder mantle'),('back cape','Hospitaller back cape')):
    original=bpy.data.objects['R14 | fitted '+role]
    source=bpy.data.objects[oldname]
    cage=bpy.data.objects[f'R22 native {role} control']
    n=len(cage.data.vertices)
    cage.data.calc_loop_triangles()
    triangles=[tuple(t.vertices) for t in cage.data.loop_triangles]
    a,b=uv_vertices(source),uv_vertices(original)
    distances=np.linalg.norm(a-b[:n],axis=1)
    nearest=np.array([np.argmin(np.sum((b[:len(b)//2]-p)**2,axis=1)) for p in a])
    edge=np.array([e.vertices[:] for e in cage.data.edges])
    seed=data[role+'::anchors'][0]
    lengths=np.linalg.norm(seed[edge[:,0]]-seed[edge[:,1]],axis=1)
    counts=[]
    for frame in (1,30,60,126,144):
        scene.frame_set(frame)
        points=[Vector(p) for p in data[role+'::raw'][frame-1]]
        counts.append(dict(frame=frame,
            native_body=len(fit.crossings(points,triangles,*tree(bpy.data.objects['R21 | transfer body and dependent drape']))),
            native_sheath=len(fit.crossings(points,triangles,*tree(bpy.data.objects['R21 | sheathed longsword carrier']))),
            fitted_source_body=len(fit.crossings(*tree(original),*tree(bpy.data.objects['R21 | transfer body and dependent drape'])))))
    result[role]=dict(uv_first_n_max_difference=float(distances.max()),uv_nearest_map_identity=bool(np.array_equal(nearest,np.arange(n))),
        nearest_uv_map=nearest.tolist(),native_seed_edge_max_m=float(lengths.max()),native_seed_edge_median_m=float(np.median(lengths)),contacts=counts)
out.write_text(json.dumps(result,indent=2))
print(json.dumps({k:{x:y for x,y in v.items() if x!='nearest_uv_map'} for k,v in result.items()},indent=2))

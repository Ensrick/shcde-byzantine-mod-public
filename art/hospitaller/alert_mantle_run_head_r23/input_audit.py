"""Read back closed collider input tracks and their selected actual-skin coverage."""
import sys
import json
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'combat_ready_slash_r17'))
from common_r17 import dump,fit,frame,sha

source=Path(sys.argv[sys.argv.index('--source')+1])
out=Path(sys.argv[sys.argv.index('--out')+1])
r=json.loads(source.with_name('bake.json').read_text())
assert sha(source)==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
colliders=r['mantle_correction']['closed_collision_inputs']
assert colliders
objects={info['source']:bpy.data.objects[info['source']] for info in colliders}
for obj in [*objects.values(),*(bpy.data.objects[info['object']] for info in colliders)]:
    obj.hide_set(False)
    obj.hide_viewport=False
repeat=[]
if r.get('native_warmup'):
    offset=r['native_warmup']['pre_roll_frames']
    for info in colliders:
        keys=bpy.data.objects[info['object']].data.shape_keys.key_blocks
        maximum=0.
        for i in range(1,r['end']+1):
            first=keys[f'Input {i:04d}']
            later=keys[f'Input {i+offset:04d}']
            a=np.empty(len(first.data)*3,dtype=np.float32)
            b=np.empty(len(later.data)*3,dtype=np.float32)
            first.data.foreach_get('co',a)
            later.data.foreach_get('co',b)
            maximum=max(maximum,float(np.abs(a-b).max()))
        repeat.append(dict(object=info['object'],maximum_repeat_track_error=maximum))
    assert max(x['maximum_repeat_track_error'] for x in repeat)<2e-6,repeat
rows=[]
for f in np.arange(1,241.01,.5):
    frame(float(f))
    actuals={name:np.array([list(p) for p in fit.evaluated(obj)[0]]) for name,obj in objects.items()}
    for info in colliders:
        actual=actuals[info['source']]
        obj=bpy.data.objects[info['object']]
        points,faces=fit.evaluated(obj)
        tree=BVHTree.FromPolygons(points,faces,all_triangles=True)
        selected=actual[info['selection_indices']]
        distances=[]
        for p in selected:
            point=Vector(p)
            nearest,normal,_,_=tree.find_nearest(point)
            distances.append((point-nearest).dot(normal))
        outside=max(distances)
        volume=sum(points[x].dot(points[y].cross(points[z])) for x,y,z in faces)/6
        edges={}
        for face in faces:
            for x,y in zip(face,face[1:]+face[:1]):
                edge=tuple(sorted((x,y)))
                edges[edge]=edges.get(edge,0)+1
        assert all(v==2 for v in edges.values()) and volume>0
        error=None
        if f==int(f):
            expected=actual[info['source_indices']]
            radial=expected-selected.mean(axis=0)
            expected=expected+info['radial_padding']*radial/np.linalg.norm(radial,axis=1)[:,None]
            error=float(np.abs(np.array([list(p) for p in points])-expected).max())
            assert error<2e-6,(f,obj.name,error)
        rows.append(dict(frame=float(f),object=obj.name,selected_skin_outside=outside,
            signed_volume=volume,maximum_source_track_error=error))
    if f%30==0:
        print('R23 INPUT AUDIT',f,flush=True)
result=dict(source_sha256=sha(source),rows=rows,closed_outward=True,
    settling_input_repeat=repeat,
    maximum_selected_skin_outside=max(x['selected_skin_outside'] for x in rows),
    maximum_exact_integer_source_track_error=max(x['maximum_source_track_error'] or 0 for x in rows),
    coverage_passed=max(x['selected_skin_outside'] for x in rows)<.001,
    scope='Selected source-vertex coverage; not all body triangles or cloth clearance')
dump(out,result)
print({k:v for k,v in result.items() if k!='rows'},flush=True)

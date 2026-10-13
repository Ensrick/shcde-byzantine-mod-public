"""Actual closed-skin/cap and conventional hull inputs at all source half phases."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import fit,frame,sha,dump

source=Path(sys.argv[sys.argv.index('--source')+1])
out=Path(sys.argv[sys.argv.index('--out')+1])
r=json.loads(source.with_name('bake.json').read_text())
assert sha(source)==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
infos=r['mantle_correction']['closed_collision_inputs']
assert infos
for obj in [bpy.data.objects[x[k]] for x in infos for k in ('object','source')]:
    obj.hide_viewport=False
    obj.hide_set(False)
repeat=[]
relative=bool(r.get('run_specific_inputs',{}).get('relative_collision_inputs'))
for info in infos:
    data=bpy.data.objects[info['object']].data.shape_keys
    assert data.use_relative==relative
    keys=data.key_blocks
    step=info.get('phase_step',1.)
    offset=int(r['native_warmup']['pre_roll_frames']/step)
    maximum=0.
    for index in range(1,int((r['end']-1)/step)+2):
        a=keys[f'Input {index:04d}']
        b=keys[f'Input {index+offset:04d}']
        first=np.empty(len(a.data)*3,dtype=np.float32)
        later=np.empty(len(b.data)*3,dtype=np.float32)
        a.data.foreach_get('co',first)
        b.data.foreach_get('co',later)
        maximum=max(maximum,float(np.abs(first-later).max()))
    repeat.append(dict(object=info['object'],maximum_repeat_track_error=maximum,phase_step=step))
assert max(x['maximum_repeat_track_error'] for x in repeat)<2e-6,repeat
rows=[]
for phase in np.arange(1,241.001,.5):
    frame(float(phase))
    actuals={name:np.array([list(p) for p in fit.evaluated(bpy.data.objects[name])[0]])
        for name in {x['source'] for x in infos}}
    for info in infos:
        actual=actuals[info['source']]
        obj=bpy.data.objects[info['object']]
        if relative:
            active={index:key.value for index,key in enumerate(obj.data.shape_keys.key_blocks)
                if index and key.value!=0}
            lower=int(phase)
            expected_weights={lower:1.} if phase==lower else {lower:.5,lower+1:.5}
            assert active==expected_weights,(phase,obj.name,active)
        points,faces=fit.evaluated(obj)
        array=np.array([list(p) for p in points])
        selected=actual[info['selection_indices']]
        expected=actual[info['source_indices']]
        exact=bool(info.get('actual_closed_surface')) or phase==int(phase)
        if info.get('actual_closed_surface'):
            assert len(info['aliases'])==len(actual)
            assert float(np.abs(expected[info['aliases']]-actual).max())<2e-6
            generated=np.array([expected[ids].mean(axis=0) for ids in info['centroid_support']])
            expected=np.concatenate((expected,generated),axis=0)
            assert [list(p.vertices) for p in obj.data.polygons]==info['topology_faces']
        else:
            radial=expected-selected.mean(axis=0)
            expected=expected+info['radial_padding']*radial/np.linalg.norm(radial,axis=1)[:,None]
        error=float(np.abs(array-expected).max()) if exact else None
        tree=BVHTree.FromPolygons(points,faces,all_triangles=True)
        distances=[]
        for p in selected:
            point=Vector(p)
            near,normal,_,_=tree.find_nearest(point)
            distances.append((point-near).dot(normal))
        outside=max(distances)
        volume=sum(points[x].dot(points[y].cross(points[z])) for x,y,z in faces)/6
        edges={}
        for face in faces:
            for x,y in zip(face,face[1:]+face[:1]):
                edge=tuple(sorted((x,y)))
                edges[edge]=edges.get(edge,0)+1
        assert all(v==2 for v in edges.values()) and volume>0,(phase,obj.name,volume)
        rows.append(dict(frame=float(phase),object=obj.name,selected_skin_outside=outside,
            signed_volume=volume,maximum_source_track_error=error))
    if phase%30==0:
        print('R24 INPUT AUDIT',phase,flush=True)
result=dict(source_sha256=sha(source),rows=rows,closed_outward=True,settling_input_repeat=repeat,
    input_clock='relative linear one-hot samples' if relative else 'original absolute key clock',
    exact_active_weights_verified=relative,
    maximum_selected_skin_outside=max(x['selected_skin_outside'] for x in rows),
    maximum_exact_source_track_error=max(x['maximum_source_track_error'] or 0 for x in rows),
    source_tracking_passed=all(x['maximum_source_track_error'] is None or x['maximum_source_track_error']<2e-6 for x in rows),
    coverage_passed=max(x['selected_skin_outside'] for x in rows)<.001,
    scope='Actual capped source-skin aliases/centroids at half phases plus selected hull-source coverage; no global cloth or continuous-time clearance claim')
dump(out,result)
print({k:v for k,v in result.items() if k!='rows'},flush=True)
assert result['source_tracking_passed'] and result['coverage_passed'],'Native source-input gates failed; complete raw rows preserved.'

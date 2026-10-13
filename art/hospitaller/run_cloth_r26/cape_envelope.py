"""Initial rear drape allowance for an invalid front-return cape chart."""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from geometry import contacts
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import dump,fit,frame,sha
sys.path.insert(0,str(HERE.parent/'run_mantle_weight_r25'))
from clean_preflight import surface


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--inputs',type=Path,required=True)
    parser.add_argument('--reference',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    receipt=json.loads(args.inputs.with_name('inputs.json').read_text())
    assert receipt['passed'] and sha(args.inputs)==receipt['candidate_sha256']
    args.out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.inputs),load_ui=False,use_scripts=False)
    for obj in bpy.context.scene.objects:
        for mod in obj.modifiers:
            if mod.type=='CLOTH':
                mod.show_viewport=mod.show_render=False
    frame(1)
    source=bpy.data.objects['R21 | native cloak']
    obj=source.copy()
    obj.data=source.data.copy()
    obj.name='R26 | initial rear-dressed cloak'
    bpy.context.scene.collection.objects.link(obj)
    obj.hide_render=False
    obj.hide_viewport=False
    obj.hide_set(False)
    for mod in obj.modifiers:
        mod.show_viewport=mod.show_render=False
    cloth=next(m for m in obj.modifiers if m.type=='CLOTH')
    original=np.load(args.reference)['r16_visible_reference']
    assert original.shape==(1353,3)
    inverse=obj.matrix_world.inverted()
    points=original.copy()
    collection=bpy.data.collections['R26 | actual equipped native contacts']
    fixtures={o.name:fit.evaluated(o) for o in collection.objects}
    all_triangles=np.concatenate([np.array([[list(p[i]) for i in f] for f in faces])
                                  for p,faces in fixtures.values()])
    low=all_triangles[:,:,[0,2]].min(axis=1)
    high=all_triangles[:,:,[0,2]].max(axis=1)
    back=all_triangles[:,:,1].max(axis=1)
    margin=.0155
    history=[]
    for iteration in range(8):
        obj.data.vertices.foreach_set('co',np.array([list(inverse@Vector(p)) for p in points],dtype=np.float32).ravel())
        obj.data.update()
        obj.data.calc_loop_triangles()
        faces=[tuple(t.vertices) for t in obj.data.loop_triangles]
        before=points.copy()
        for face in faces:
            ids=list(face)
            span=points[ids][:,[0,2]]
            selected=np.all(high>=span.min(0)-margin,axis=1)&np.all(low<=span.max(0)+margin,axis=1)
            if selected.any():
                allowance=float(back[selected].max()+margin)
                points[ids,1]=np.maximum(points[ids,1],allowance)
        maximum=float(np.linalg.norm(points-original,axis=1).max())
        history.append(dict(iteration=iteration,moved=int((np.linalg.norm(points-before,axis=1)>1e-7).sum()),
                            maximum_world_shift=maximum))
        dump(args.out/'tailor.json',dict(initial_fit_only=True,postprojection=False,profile='Initial rear X/Z envelope of actual body and held/stowed gear',
             maximum_initial_allowance=1.,history=history,status='CHECKING; no simulation or approval'))
        assert maximum<=1.,'Initial cape rear allowance exceeds1worldunit; no bake'
        if np.max(np.abs(points-before))<1e-7:
            break
    obj.data.vertices.foreach_set('co',np.array([list(inverse@Vector(p)) for p in points],dtype=np.float32).ravel())
    obj.data.update()
    obj.data.calc_loop_triangles()
    faces=[tuple(t.vertices) for t in obj.data.loop_triangles]
    actual=[obj.matrix_world@v.co for v in obj.data.vertices]
    geometry=surface(obj)
    # True neckline row, not the inherited broad upper-arm support patches.
    hard=set(range(41))
    checks={name:contacts(actual,faces,set(),*mesh,margin=.015) for name,mesh in fixtures.items()}
    pin=obj.vertex_groups.new(name='R26 | narrow neckline sewn support')
    exclusion=obj.vertex_groups.new(name='R26 | true neckline exclusion')
    exclusion.add(sorted(hard),1.,'REPLACE')
    for row,weight in ((0,1.),(1,.35),(2,.10)):
        pin.add(list(range(row*41,(row+1)*41)),weight,'REPLACE')
    cloth.settings.vertex_group_mass=pin.name
    cloth.settings.goal_friction=12.
    cloth.collision_settings.vertex_group_object_collisions=exclusion.name
    cloth.collision_settings.collection=collection
    cloth.collision_settings.distance_min=.012
    cloth.point_cache.frame_start=1
    cloth.point_cache.frame_end=481
    report=dict(input_scene_sha256=sha(args.inputs),reference_sha256=sha(args.reference),history=history,
                initial_fit_only=True,postprojection=False,geometry=geometry,initial_contacts=checks,
                new_hard_pin_ids=sorted(hard),graded_rows={1:.35,2:.10},free_vertices=1230,
                changed='Initial rear drape, narrow sewn neckline and matching collision mask; original rig/gear/materials/headwind retained',
                moved_indices=np.flatnonzero(np.linalg.norm(points-original,axis=1)>1e-7).tolist(),
                maximum_initial_allowance=1.,maximum_world_shift=float(np.linalg.norm(points-original,axis=1).max()),
                status='CHECKED; no full physics or appearance acceptance')
    dump(args.out/'tailor.json',report)
    np.savez_compressed(args.out/'initial_cloak.npz',before_world=original,after_world=np.array(actual),
                        after_local=np.array([list(v.co) for v in obj.data.vertices]),triangles=np.array(faces),hard=np.array(sorted(hard)))
    print('R26 CAPE ENVELOPE',geometry['disjoint_self_crossings'],
          [(name,r['free_crossings'],len(r['shell_deficits'])) for name,r in checks.items() if not r['clear']],flush=True)
    assert geometry['zero_edges']==geometry['degenerate_triangles']==geometry['disjoint_self_crossings']==0
    assert all(r['clear'] for r in checks.values()),'Rear cape initial fit still invalid; no simulation'
    cloth.show_viewport=cloth.show_render=True
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out/'inspection_native.blend'),compress=True)
    report['candidate_sha256']=sha(args.out/'inspection_native.blend')
    dump(args.out/'tailor.json',report)


if __name__=='__main__':
    main()

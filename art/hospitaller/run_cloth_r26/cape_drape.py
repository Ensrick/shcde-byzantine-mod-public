"""Fit a rear cape dressing pattern before physics; never alter baked output."""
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


def cross(a,b):
    return float(a[0]*b[1]-a[1]*b[0])


def intersection(subject,clip):
    sign=1. if cross(clip[1]-clip[0],clip[2]-clip[0])>=0 else -1.
    points=list(subject)
    for a,b in zip(clip,np.roll(clip,-1,axis=0)):
        before=points
        points=[]
        if not before:
            break
        p=before[-1]
        dp=sign*cross(b-a,p-a)
        for q in before:
            dq=sign*cross(b-a,q-a)
            if (dp>=-1e-10)!=(dq>=-1e-10):
                points.append(p+(q-p)*(dp/(dp-dq)))
            if dq>=-1e-10:
                points.append(q)
            p,dp=q,dq
    return points


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--inputs',type=Path,required=True)
    parser.add_argument('--reference',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--maximum-allowance',type=float,default=1.)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    receipt=json.loads(args.inputs.with_name('inputs.json').read_text())
    assert receipt['passed'] and sha(args.inputs)==receipt['candidate_sha256']
    args.out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.inputs),load_ui=False,use_scripts=False)
    for item in bpy.context.scene.objects:
        for mod in item.modifiers:
            if mod.type=='CLOTH':
                mod.show_viewport=mod.show_render=False
    frame(1)
    source=bpy.data.objects['R21 | native cloak']
    obj=source.copy()
    obj.data=source.data.copy()
    obj.name='R26 | native cloak'
    bpy.context.scene.collection.objects.link(obj)
    obj.hide_render=obj.hide_viewport=False
    obj.hide_set(False)
    for mod in obj.modifiers:
        mod.show_viewport=mod.show_render=False
    cloth=next(m for m in obj.modifiers if m.type=='CLOTH')
    original=np.load(args.reference)['r16_visible_reference']
    assert original.shape==(1353,3)
    inverse=obj.matrix_world.inverted()
    points=original.copy()
    obj.data.vertices.foreach_set('co',np.array([list(inverse@Vector(p)) for p in points],dtype=np.float32).ravel())
    obj.data.update()
    obj.data.calc_loop_triangles()
    faces=[tuple(t.vertices) for t in obj.data.loop_triangles]
    collection=bpy.data.collections['R26 | actual equipped native contacts']
    fixtures={o.name:fit.evaluated(o) for o in collection.objects}
    targets=[]
    for name,(vertices,triangles) in fixtures.items():
        for index,face in enumerate(triangles):
            xyz=np.array([list(vertices[i]) for i in face])
            targets.append((name,index,xyz,xyz[:,[0,2]]))
    low=np.array([r[3].min(0) for r in targets])
    high=np.array([r[3].max(0) for r in targets])
    causes={}
    for face in faces:
        ids=list(face)
        span=original[ids][:,[0,2]]
        selected=np.flatnonzero(np.all(high>=span.min(0),axis=1)&np.all(low<=span.max(0),axis=1))
        for index in selected:
            name,other,xyz,projected=targets[index]
            area=cross(projected[1]-projected[0],projected[2]-projected[0])
            if abs(area)<1e-10:
                continue
            overlap=intersection(span,projected)
            if not overlap:
                continue
            matrix=np.column_stack((projected[1]-projected[0],projected[2]-projected[0]))
            uv=np.linalg.solve(matrix,np.array(overlap).T-projected[0,:,None]).T
            back=xyz[0,1]+uv[:,0]*(xyz[1,1]-xyz[0,1])+uv[:,1]*(xyz[2,1]-xyz[0,1])
            allowance=float(back.max()+.030)
            for vertex in ids:
                if allowance>points[vertex,1]:
                    points[vertex,1]=allowance
                    causes[vertex]=dict(object=name,triangle=other,back=float(back.max()))
    shift=np.linalg.norm(points-original,axis=1)
    worst=np.argsort(shift)[-12:][::-1]
    report=dict(input_scene_sha256=sha(args.inputs),reference_sha256=sha(args.reference),
                operation='Pre-physics rear dressing using exact projected triangle intersections; X and Z untouched',
                initial_fit_only=True,postprojection=False,maximum_initial_allowance=args.maximum_allowance,
                maximum_world_shift=float(shift.max()),
                worst=[dict(vertex=int(i),row=int(i)//41,column=int(i)%41,
                            original=original[i].tolist(),fitted=points[i].tolist(),
                            shift=float(shift[i]),cause=causes.get(int(i))) for i in worst],
                status='CHECKING; no physics or appearance approval')
    dump(args.out/'drape.json',report)
    np.savez_compressed(args.out/'initial_drape.npz',before_world=original,after_world=points,shift=shift)
    print('R26 DRAPE FIT',report['maximum_world_shift'],report['worst'][:3],flush=True)
    assert shift.max()<=args.maximum_allowance,'Measured rear dressing exceeds trial allowance; no bake'
    obj.data.vertices.foreach_set('co',np.array([list(inverse@Vector(p)) for p in points],dtype=np.float32).ravel())
    obj.data.update()
    obj.data.calc_loop_triangles()
    faces=[tuple(t.vertices) for t in obj.data.loop_triangles]
    actual=[obj.matrix_world@v.co for v in obj.data.vertices]
    geometry=surface(obj)
    checks={name:contacts(actual,faces,set(),*mesh,margin=.023) for name,mesh in fixtures.items()}
    report.update(geometry=geometry,initial_contacts=checks)
    dump(args.out/'drape.json',report)
    print('R26 DRAPE CONTACTS',geometry['disjoint_self_crossings'],
          [(name,r['free_crossings'],len(r['shell_deficits'])) for name,r in checks.items() if not r['clear']],flush=True)
    assert geometry['zero_edges']==geometry['degenerate_triangles']==geometry['disjoint_self_crossings']==0
    assert all(r['clear'] for r in checks.values()),'Initial dressed cloak still intersects; no simulation'
    pin=obj.vertex_groups.new(name='R26 | narrow sewn neckline')
    exclusion=obj.vertex_groups.new(name='R26 | true sewn neckline collision exclusion')
    hard=list(range(41))
    exclusion.add(hard,1.,'REPLACE')
    for row,weight in ((0,1.),(1,.35),(2,.10)):
        pin.add(list(range(row*41,(row+1)*41)),weight,'REPLACE')
    cloth.settings.vertex_group_mass=pin.name
    cloth.settings.goal_friction=12.
    cloth.settings.quality=24
    cloth.collision_settings.vertex_group_object_collisions=exclusion.name
    cloth.collision_settings.collection=collection
    cloth.collision_settings.distance_min=.020
    cloth.point_cache.frame_start=1
    cloth.point_cache.frame_end=481
    report.update(new_hard_pin_ids=hard,graded_rows={1:.35,2:.10},free_vertices=1230,
                  candidate_role='cloak only; mantle unresolved separately')
    cloth.show_viewport=cloth.show_render=True
    frame(1)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out/'inspection_native.blend'),compress=True)
    report['candidate_sha256']=sha(args.out/'inspection_native.blend')
    report['status']='PREPARED; full native motion and final contact/appearance pending'
    dump(args.out/'drape.json',report)


if __name__=='__main__':
    main()

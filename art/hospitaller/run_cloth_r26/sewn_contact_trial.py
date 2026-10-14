"""Release only infeasible sewing inputs; keep collar and front fastening coverage."""
import argparse
import copy
import json
import shutil
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from feedback import dump,fit,frame,sha
from geometry import bounds_disjoint,contacts,segment_gap,self_clearance


def audit(obj,fixtures,out,*,phases=None):
    phases=list(range(1,482)) if phases is None else list(phases)
    assert phases and phases[0]==1 and all(b>a for a,b in zip(phases,phases[1:]))
    cloth=next(m for m in obj.modifiers if m.type=='CLOTH')
    group=obj.vertex_groups[cloth.settings.vertex_group_mass].index
    hard={v.index for v in obj.data.vertices if any(g.group==group and g.weight>=.999 for g in v.groups)}
    edges=[tuple(e.vertices) for e in obj.data.edges if set(e.vertices)<=hard]
    faces=[tuple(p.vertices) for p in obj.data.polygons if set(p.vertices)<=hard]
    assert hard and edges and faces
    all_except_hard=set(range(len(obj.data.vertices)))-hard
    rows=[]
    implicated=set()
    for phase in phases:
        frame(phase)
        points,_=fit.evaluated(obj)
        row=dict(phase=phase,fixtures={})
        hard_points=[points[i] for i in sorted(hard)]
        for fixture in fixtures:
            target=fit.evaluated(fixture)
            margin=cloth.collision_settings.distance_min+fixture.collision.thickness_outer
            if bounds_disjoint(hard_points,target[0],margin):
                row['fixtures'][fixture.name]=dict(margin=margin,vertex_deficits=0,edge_deficits=0,
                    face_crossings=0,face_deficits=0,contained_vertices=0,implicated_ids=[],
                    disjoint_actual_bounds=True)
                continue
            tree=BVHTree.FromPolygons(*target,all_triangles=True)
            triangles=np.array([[list(target[0][i]) for i in face] for face in target[1]])
            low,high=triangles.min(1),triangles.max(1)
            close=[i for i in hard if tree.find_nearest(points[i])[3]<margin-1e-5]
            bad_edges=[]
            for a,b in edges:
                segment=np.array([list(points[a]),list(points[b])])
                selected=np.flatnonzero(np.all(high>=segment.min(0)-margin,axis=1)&np.all(low<=segment.max(0)+margin,axis=1))
                if any(segment_gap(points[a],points[b],[target[0][i] for i in target[1][other]])<margin-1e-5 for other in selected):
                    bad_edges.append([a,b])
            checked=contacts(points,faces,all_except_hard,*target,margin=margin)
            ids=set(close)|set(checked['contained_free_vertices'])
            ids.update(i for edge in bad_edges for i in edge)
            for item in checked['shell_deficits']:
                ids.update(item['cloth_ids'])
            assert ids<=hard
            implicated.update(ids)
            row['fixtures'][fixture.name]=dict(margin=margin,vertex_deficits=len(close),edge_deficits=len(bad_edges),
                face_crossings=checked['free_crossings'],face_deficits=len(checked['shell_deficits']),
                contained_vertices=len(checked['contained_free_vertices']),implicated_ids=sorted(ids),
                disjoint_actual_bounds=False)
        rows.append(row)
        if phase%60==0:
            print('R26 SEWN BODY/GEAR TARGETS',phase,len(implicated),flush=True)
    dump(out,dict(status='PASS hard body/gear targets' if not implicated else 'FAIL hard body/gear targets',
         frames=len(phases),first_phase=float(phases[0]),last_phase=float(phases[-1]),
         fixtures=len(fixtures),hard_vertices=len(hard),hard_edges=len(edges),hard_faces=len(faces),
         implicated_ids=sorted(implicated),rows=rows,
         actual_bound_rejections=sum(item['disjoint_actual_bounds'] for row in rows for item in row['fixtures'].values()),
         boundary='All actual target geometry evaluated each pose. Strict expanded bounds reject only '
                  'provably separated hard corners/edges/faces; all other checks unchanged. '
                  'Actual fixed targets only; soft springs and native cloth require output checks.'))
    return implicated,hard


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--prior-audit',type=Path)
    parser.add_argument('--replacement-anchor',type=int)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert sha(args.source)=='d2f1a74479c4164f8a35df33d6f7cad14d2f213d99a5ab5e0e723efe29cfe9e9'
    recipe=json.loads(args.source.with_name('prepare.json').read_text())
    args.out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.source),load_ui=False,use_scripts=False)
    for item in bpy.context.scene.objects:
        for mod in item.modifiers:
            if mod.type=='CLOTH':
                mod.show_viewport=mod.show_render=False
    obj=bpy.data.objects['R26 | native mantle']
    source=bpy.data.objects['R23 | native mantle']
    assert obj.data!=source.data
    cloth=next(m for m in obj.modifiers if m.type=='CLOTH')
    assert not any(m.type in ('SUBSURF','SOLIDIFY') for m in obj.modifiers)
    for mod in obj.modifiers:
        mod.show_viewport=mod.show_render=False
    initial=np.array([list(v.co) for v in obj.data.vertices],dtype=np.float32)
    fixtures=list(cloth.collision_settings.collection.objects)
    assert len(fixtures)==17 and all(not any(m.type=='CLOTH' for m in o.modifiers) for o in fixtures)
    if args.prior_audit:
        assert sha(args.prior_audit)=='621de550eed586694f7afa5403ed8bacc6a5bbff4b5b13950e97017cb4c61fa9'
        prior=json.loads(args.prior_audit.read_text())
        assert prior['frames']==481 and prior['fixtures']==17 and prior['hard_vertices']==150
        assert [r['phase'] for r in prior['rows']]==list(range(1,482))
        assert all(set(r['fixtures'])=={o.name for o in fixtures} for r in prior['rows'])
        group_index=obj.vertex_groups[cloth.settings.vertex_group_mass].index
        hard={v.index for v in obj.data.vertices if any(g.group==group_index and g.weight>=.999 for g in v.groups)}
        assert len(hard)==150
        bad=set(prior['implicated_ids'])
        shutil.copy2(args.prior_audit,args.out/'original_hard_targets.json')
    else:
        bad,hard=audit(obj,fixtures,args.out/'original_hard_targets.json')
    assert bad and bad<=hard and len(hard-bad)>=75,'Do not remove most sewing to manufacture clearance'
    right={29,58,377,380,462}
    left={27,28,56,57,85,86,115,144,173,454,456,457,459,460,461,515,517,518,572,574,575,631,632,688,689,1115,1116,1144,1172,1200,1228}
    group_index=obj.vertex_groups[cloth.settings.vertex_group_mass].index
    old={v.index:next((g.weight for g in v.groups if g.group==group_index),0.) for v in obj.data.vertices}
    added=set()
    if args.replacement_anchor is not None:
        index=args.replacement_anchor
        assert index==1145,'Only the independently reviewed adjacent anchor is authorized here'
        assert 0.<old[index]<.999 and index not in bad
        assert any(58 in e.vertices and index in e.vertices for e in obj.data.edges)
        frame(1)
        points,_=fit.evaluated(obj)
        area=(points[462]-points[58]).cross(points[index]-points[58]).length*.5
        altitude=2*area/(points[462]-points[58]).length
        assert area>.001 and .02<altitude<.15
        assert max((points[index]-points[i]).length for i in (58,462))<.15
        added.add(index)
        right.add(index)
    assert len(right-bad)>=3 and len(left-bad)>=5,'Both front fastening patches must remain sewn'
    pin=obj.vertex_groups.new(name='R26 | feasible collar and both front fastening patches')
    for index,weight in old.items():
        if weight>0. and index not in bad:
            pin.add([index],weight,'REPLACE')
    if added:
        pin.add(sorted(added),1.,'REPLACE')
    retained_hard=(hard-bad)|added
    exclusion=obj.vertex_groups.new(name='R26 | actual feasible hard sewing only')
    exclusion.add(sorted(retained_hard),1.,'REPLACE')
    cloth.settings.vertex_group_mass=pin.name
    cloth.collision_settings.vertex_group_object_collisions=exclusion.name
    frame(1)
    points,faces=fit.evaluated(obj)
    radius=self_clearance(points,faces,retained_hard,2*cloth.collision_settings.self_distance_min)
    dump(args.out/'initial_self_radius.json',radius)
    assert radius['clear'],'Newly flexible initial collar violates self radius; no bake'
    remaining,new_hard=audit(obj,fixtures,args.out/'corrected_hard_targets.json')
    assert not remaining and new_hard==retained_hard
    assert np.array_equal(initial,np.array([list(v.co) for v in obj.data.vertices],dtype=np.float32))
    recipe=copy.deepcopy(recipe)
    recipe['parent_candidate_sha256']=sha(args.source)
    recipe['status']='PREPARED; feasible sewing input; native and appearance checks pending'
    recipe['garments'][0]['hard_pins']=len(new_hard)
    recipe['garments'][0]['graded_pins']=sum(0.<w<.999 and i not in bad|added for i,w in old.items())
    recipe['sewing_contact_trial']=dict(released_infeasible_hard_ids=sorted(bad),retained_hard_ids=sorted(new_hard),
         replacement_hard_ids=sorted(added),replacement_old_weights={i:old[i] for i in added},
         retained_right_fastening=sorted(right-bad),retained_left_fastening=sorted(left-bad),
         original_hard_gate_sha256=sha(args.out/'original_hard_targets.json'),
         rest_geometry_unchanged=True,collision_exclusion_matches_actual_hard=True,
         scope='Localized physical sewing correction, no rig/Helmet/output deformation',
         body_hard_gate_sha256=sha(args.out/'corrected_hard_targets.json'))
    bpy.context.preferences.filepaths.save_version=0
    target=args.out/'cloak_0_carrier.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    recipe['candidate_sha256']=sha(target)
    dump(args.out/'prepare.json',recipe)
    parent=args.source.parent
    for name in ('cloak_0_native.npz','bootstrap_bones.npz'):
        shutil.copy2(parent/name,args.out/name)
        assert sha(parent/name)==sha(args.out/name)
    prior=json.loads((parent/'bootstrap.json').read_text())
    dump(args.out/'bootstrap.json',dict(status='PASS reused exact J cape; mantle sewing input validated, output untested',
         prepared_source_sha256=recipe['candidate_sha256'],carrier_scene_sha256=sha(target),
         bank_sha256=sha(args.out/'cloak_0_native.npz'),parent_bootstrap_sha256=sha(parent/'bootstrap.json')))
    for name in ('sewn_contact_trial.py','feedback.py','geometry.py'):
        shutil.copy2(HERE/name,args.out/name)
    print('R26 FEASIBLE SEWING PREPARED',len(hard),len(bad),len(new_hard),recipe['candidate_sha256'],flush=True)


if __name__=='__main__':
    main()

"""Actual native five-frame fixture exposing an integer-only carrier blind spot."""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from feedback import check_goals,check_goals_many,dump,frame,freeze_carrier,prior


def legacy_fields(report):
    added={'closed_goal_containment_checked','contained_positive_vertices','contained_positive_examples',
           'ambiguous_positive_vertices','ambiguous_positive_examples'}
    return {key:value for key,value in report.items() if key not in added}


def fixture(moving):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.render.fps=60
    scene.frame_end=5
    scene.gravity=(0.,0.,0.)
    mesh=bpy.data.meshes.new('Native pinned square')
    mesh.from_pydata([(-.25,-.4,3.),(.25,-.4,3.),(.25,.4,3.),(-.25,.4,3.)],[],[(0,1,2),(0,2,3)])
    obj=bpy.data.objects.new('Actual native pinned square',mesh)
    scene.collection.objects.link(obj)
    group=obj.vertex_groups.new(name='Hard native input')
    group.add(list(range(4)),1.,'REPLACE')
    cloth=obj.modifiers.new('Actual native Cloth','CLOTH')
    cloth.settings.vertex_group_mass=group.name
    cloth.point_cache.frame_start=1
    cloth.point_cache.frame_end=5
    for at in range(1,6):
        obj.location.x=2. if moving and at>1 else -2.
        obj.keyframe_insert(data_path='location',frame=at)
    for curve in prior.ac.channelbag(obj.animation_data.action,obj.animation_data.action_slot).fcurves:
        for point in curve.keyframe_points:
            point.interpolation='LINEAR'
    target_mesh=bpy.data.meshes.new('Actual vertical open obstacle')
    target_mesh.from_pydata([(0.,-2.,2.),(0.,2.,2.),(0.,2.,4.),(0.,-2.,4.)],[],[(0,1,2),(0,2,3)])
    target=bpy.data.objects.new('Actual crossing obstacle',target_mesh)
    scene.collection.objects.link(target)
    target.modifiers.new('Actual Collision','COLLISION')
    target.collision.thickness_outer=.003
    frame(1)
    with bpy.context.temp_override(object=obj,active_object=obj,point_cache=cloth.point_cache):
        bpy.ops.ptcache.bake(bake=True)
    assert cloth.point_cache.is_baked
    bank=[]
    for at in range(1,6):
        frame(at)
        evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        bank.append(np.array([list(v.co) for v in evaluated.data.vertices],dtype=np.float32))
    return obj,np.array(bank),target


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--legacy-feedback',type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.out.mkdir(parents=True,exist_ok=False)
    (args.out/'test_dense_clock.py').write_bytes(Path(__file__).read_bytes())
    obj,bank,target=fixture(False)
    check_goals(obj,target,'safe dense input',args.out/'safe_goals.json',phases=np.arange(1.,5.001,.5))
    equivalence=False
    if args.legacy_feedback:
        spec=importlib.util.spec_from_file_location('old_singleton_goal_reference',args.legacy_feedback)
        legacy=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(legacy)
        second=target.copy()
        second.data=target.data.copy()
        second.name='Second actual target with separate margin'
        bpy.context.scene.collection.objects.link(second)
        second.location.x=1.
        second.collision.thickness_outer=.008
        targets=[(target,'safe first'),(second,'safe second')]
        for index,(item,label) in enumerate(targets):
            legacy.check_goals(obj,item,label,args.out/f'legacy_{index}.json',phases=np.arange(1.,5.001,.5))
        check_goals_many(obj,[(item,label,args.out/f'batch_{index}.json')
            for index,(item,label) in enumerate(targets)],phases=np.arange(1.,5.001,.5))
        for index in range(2):
            assert json.loads((args.out/f'legacy_{index}.json').read_text())==legacy_fields(json.loads((args.out/f'batch_{index}.json').read_text()))
        equivalence=True
    freeze_carrier(obj,bank,'cloak_safe',[target],args.out/'safe_carrier.json',check_step=.5)
    safe=json.loads((args.out/'safe_carrier.json').read_text())
    assert safe['status'].startswith('PASS') and safe['frames']==5 and safe['checked_phases']==9
    obj,bank,target=fixture(True)
    if equivalence:
        second=target.copy()
        second.data=target.data.copy()
        second.name='Second actual clear target'
        bpy.context.scene.collection.objects.link(second)
        second.location.x=1.
        second.collision.thickness_outer=.008
        targets=[(target,'known crossing'),(second,'clear second')]
        for index,(item,label) in enumerate(targets):
            try:
                legacy.check_goals(obj,item,label,args.out/f'legacy_bad_{index}.json',phases=np.arange(1.,5.001,.5))
            except AssertionError:
                assert index==0
        try:
            check_goals_many(obj,[(item,label,args.out/f'batch_bad_{index}.json')
                for index,(item,label) in enumerate(targets)],phases=np.arange(1.,5.001,.5))
        except AssertionError:
            pass
        else:
            raise AssertionError('Batched goals accepted known half crossing')
        for index in range(2):
            assert json.loads((args.out/f'legacy_bad_{index}.json').read_text())==legacy_fields(json.loads((args.out/f'batch_bad_{index}.json').read_text()))
        assert json.loads((args.out/'batch_bad_0.json').read_text())['status']=='FAIL'
        assert json.loads((args.out/'batch_bad_1.json').read_text())['status']=='PASS'
    freeze_carrier(obj,bank,'cloak_old_integer',[target],args.out/'blind_integer.json')
    integer=json.loads((args.out/'blind_integer.json').read_text())
    assert integer['status'].startswith('PASS') and integer['checked_phases']==5
    try:
        freeze_carrier(obj,bank,'cloak_dense_reject',[target],args.out/'dense_reject.json',check_step=.5)
    except AssertionError:
        rejection=json.loads((args.out/'dense_reject.json').read_text())
        assert rejection['status'].startswith('FAIL') and rejection['rows'][-1]['phase']==1.5
        assert rejection['rows'][-1]['body_gear'][target.name]>0
    else:
        raise AssertionError('Dense carrier gate accepted known in-between clipping')
    dump(args.out/'tests.json',dict(status='PASS actual native dense-clock regression',tests=7 if equivalence else 3,
        original_singleton_vs_batch_exact=equivalence,
        safe_samples=5,safe_contact_phases=9,old_integer_blind_spot=True,
        new_gate_rejects_actual_half_crossing=True,
        boundary='Five-frame native fully pinned synthetic surface, not production garment safety or appearance.'))
    print('R26 DENSE CLOCK REGRESSION PASS',flush=True)


if __name__=='__main__':
    main()

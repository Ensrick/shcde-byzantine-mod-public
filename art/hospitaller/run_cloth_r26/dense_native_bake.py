"""One bounded 60fps native pass; invalid surfaces never feed the next garment."""
import argparse
import json
import shutil
import sys
import time
from pathlib import Path

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from bake import compact_assets,dump,fit,frame,sha
from feedback import check_goals,check_goals_many,freeze_carrier
from sewn_contact_trial import audit


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--stage',type=Path,required=True)
    parser.add_argument('--scope',type=Path)
    parser.add_argument('--pass-name',choices=('cloak_0','mantle_0','cloak_1'),required=True)
    parser.add_argument('--previous',type=Path)
    parser.add_argument('--inputs-only',action='store_true')
    parser.add_argument('--goals-dir',type=Path)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    recipe=json.loads(args.stage.with_name('prepare.json').read_text())
    assert recipe['candidate_sha256']==sha(args.stage) and recipe['status'].startswith('PREPARED')
    if args.inputs_only:
        assert args.pass_name=='cloak_0' and not args.scope and not args.goals_dir
    else:
        assert args.scope
        scope=json.loads(args.scope.read_text())
        assert sha(args.stage)==scope['candidate_sha256'] and scope['status'].startswith('PASS')
        assert scope['count']==1921 and scope['domain']['warmup']==960 and scope['domain']['capture']==961
        assert scope['domain']['native_step']==.5 and scope['pointcache_frame_step1']
        assert scope['source_bindings_modifier_rna_physics_equal_except_cache_end']
        assert scope['original_dressing_action_preserved'] and scope['original_r23_action_preserved']
        assert not scope['original_asset_action_deficits'] and not scope['unexpected_structural_diffs']
        assert not scope['phase_failures'] and not scope['wind_diffs']
        assert scope['active_headwind_values_constant']
        assert all(value==0. for value in scope['maximum_garment_input_world_error'].values())
        assert scope['maximum_cloak41_seam_world_error']==scope['maximum_dressing_value_error']==0.
        assert scope['maximum_private_body_reference_error']==scope['maximum_private_canonical_body_error']==0.
        assert scope['maximum_active_wind_world_error']==0.
    sampling=recipe['native_sampling']
    assert sampling['frame_start']==1 and sampling['frame_end']==961 and sampling['fps']==60
    assert sampling['capture_start']==481 and sampling['capture_end']==961
    label=args.pass_name
    role=label.split('_')[0]
    opposite='mantle' if role=='cloak' else 'cloak'
    predecessor={'mantle_0':'cloak_0','cloak_1':'mantle_0'}.get(label)
    opened=args.stage
    prior=None
    if predecessor:
        assert args.previous
        prior=json.loads((args.previous/'pass.json').read_text())
        assert prior['label']==predecessor and prior['status'].startswith('PASS')
        assert prior['prepared_source_sha256']==recipe['candidate_sha256']
        opened=args.previous/(predecessor+'_carrier.blend')
        assert sha(opened)==prior['carrier_scene_sha256']
        assert sha(args.previous/(predecessor+'_native.npz'))==prior['bank_sha256']
        carrier_gate=json.loads((args.previous/(predecessor+'_carrier.json')).read_text())
        assert carrier_gate['status'].startswith('PASS') and carrier_gate['checked_phases']==1921
        assert carrier_gate['contact_step']==.5 and carrier_gate['frames']==961
    else:
        assert not args.previous
    args.out.mkdir(parents=True,exist_ok=False)
    helpers={}
    for name in ('dense_native_bake.py','feedback.py','geometry.py','sewn_contact_trial.py','bake.py'):
        shutil.copy2(HERE/name,args.out/name)
        helpers[name]=sha(HERE/name)
    dump(args.out/'helpers.json',helpers)
    bpy.ops.wm.open_mainfile(filepath=str(opened),load_ui=False,use_scripts=False)
    before=compact_assets()
    scene=bpy.context.scene
    assert scene.render.fps==60 and scene.render.fps_base==1. and scene.frame_end==961
    objects={g['role']:bpy.data.objects[g['object']] for g in recipe['garments']}
    assert set(objects)=={'mantle','cloak'}
    for item in scene.objects:
        for mod in item.modifiers:
            if mod.type=='CLOTH':
                mod.show_viewport=mod.show_render=False
    obj=objects[role]
    cloth=next(m for m in obj.modifiers if m.type=='CLOTH')
    assert cloth.point_cache.frame_start==1 and cloth.point_cache.frame_end==961
    fixtures=[o for o in cloth.collision_settings.collection.objects
              if o not in objects.values() and not o.name.startswith(('R26 | immutable ','R26 | dense immutable '))]
    assert len(fixtures)==17 and len({o.name for o in fixtures})==17
    for fixture in fixtures:
        collisions=[m for m in fixture.modifiers if m.type=='COLLISION']
        assert len(collisions)==1 and collisions[0].show_viewport and fixture.collision.use,fixture.name
    phases=np.arange(1.,961.001,.5)
    assert len(phases)==1921
    dump(args.out/'progress.json',dict(status='INPUT CHECKS',label=label,native_frames=961,
        contact_phases=1921,scope_receipt_sha256=sha(args.scope) if args.scope else None,
        prepared_source_sha256=sha(args.stage)))
    if label=='cloak_0':
        if args.goals_dir:
            validated=json.loads((args.goals_dir/'inputs.json').read_text())
            assert validated['status']=='PASS dense cape positive body/gear inputs'
            assert validated['prepared_source_sha256']==sha(args.stage)
            assert validated['fixtures']==[o.name for o in fixtures] and validated['contact_phases']==1921
            expected_names={f'cloak_0_fixture_{index:02d}_goals.json' for index in range(17)}
            assert set(validated['reports'])==expected_names,'Incomplete cached input coverage'
            for index,fixture in enumerate(fixtures):
                name=f'cloak_0_fixture_{index:02d}_goals.json'
                digest=validated['reports'][name]
                assert sha(args.goals_dir/name)==digest
                report=json.loads((args.goals_dir/name).read_text())
                assert report['status']=='PASS' and report['phases']==1921
                assert report['label']==label+' body/gear '+fixture.name
                assert report['first_phase']==1. and report['last_phase']==961.
                assert report['positive_vertices']==report['hard_vertices']==41
                assert report['positive_edges']==40 and report['positive_triangles']==0
                margin=cloth.collision_settings.distance_min+fixture.collision.thickness_outer
                assert report['required_vertex_gap']==margin and np.isfinite(report['minimum_vertex_gap'])
                assert report['minimum_vertex_gap']>=margin-1e-5
                assert all(report[key]==0 for key in ('vertex_deficits','edge_crossings',
                    'edge_shell_deficits','goal_face_deficits')) and not report['conflicting_positive_ids']
        else:
            check_goals_many(obj,[(fixture,label+' body/gear '+fixture.name,
                args.out/(label+f'_fixture_{index:02d}_goals.json'))
                for index,fixture in enumerate(fixtures)],phases=phases)
    else:
        assert not args.goals_dir
    if args.inputs_only:
        reports={path.name:sha(path) for path in args.out.glob('cloak_0_fixture_*_goals.json')}
        assert len(reports)==17 and compact_assets()==before
        dump(args.out/'inputs.json',dict(status='PASS dense cape positive body/gear inputs',
            prepared_source_sha256=sha(args.stage),fixtures=[o.name for o in fixtures],
            contact_phases=1921,reports=reports,native_physics_run=False,
            boundary='Actual41 hard/positive goal points and40 edges; no positive faces. '
                     'All17 targets and explicit dense input times; saved scope and native output still separate.'))
        print('R26 DENSE INPUTS PASS',flush=True)
        return
    if role=='mantle':
        bad,hard=audit(obj,fixtures,args.out/'mantle_hard_targets.json',phases=phases)
        assert not bad and len(hard)==123
    targets=list(fixtures)
    if predecessor:
        carrier=bpy.data.objects['R26 | dense immutable '+predecessor+' actual surface']
        assert not any(m.type=='CLOTH' for m in carrier.modifiers)
        assert carrier.collision.use and not carrier.collision.use_normal and not carrier.collision.use_culling
        padding=.025 if opposite=='cloak' else .003
        assert abs(carrier.collision.thickness_outer-padding)<1e-7
        check_goals(obj,carrier,label,args.out/(label+'_goals.json'),phases=phases)
        targets.append(carrier)
    collection=bpy.data.collections.new('R26 | dense '+label+' contacts')
    scene.collection.children.link(collection)
    for target in targets:
        collection.objects.link(target)
    cloth.collision_settings.collection=collection
    cloth.show_viewport=cloth.show_render=True
    cloth.point_cache.use_disk_cache=False
    frame(1.)
    started=time.monotonic()
    def handler(current,*_):
        if current.frame_current%120==0:
            print('R26 DENSE NATIVE BAKE',label,current.frame_current,round(time.monotonic()-started,1),flush=True)
    bpy.app.handlers.frame_change_post.append(handler)
    try:
        with bpy.context.temp_override(object=obj,active_object=obj,point_cache=cloth.point_cache):
            bpy.ops.ptcache.free_bake()
            bpy.ops.ptcache.bake(bake=True)
    finally:
        bpy.app.handlers.frame_change_post.remove(handler)
    assert cloth.point_cache.is_baked
    bank=[]
    bones=[]
    rig=bpy.data.objects['Templar']
    for phase in range(1,962):
        frame(phase)
        evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        coords=np.array([list(v.co) for v in evaluated.data.vertices],dtype=np.float32)
        assert coords.shape==(len(obj.data.vertices),3) and np.isfinite(coords).all() and np.abs(coords).max()<12
        bank.append(coords)
        bones.append(np.array([np.array(fit.world(rig,b)) for b in rig.pose.bones]))
    bank=np.array(bank)
    bank_path=args.out/(label+'_native.npz')
    np.savez_compressed(bank_path,local=bank)
    np.savez_compressed(args.out/(label+'_bones.npz'),world=np.array(bones))
    dump(args.out/'progress.json',dict(status='BAKED; CARRIER CHECK PENDING',label=label,native_frames=961,
        contact_phases=1921,seconds=time.monotonic()-started,bank_sha256=sha(bank_path)))
    cache=args.out/(label+'_inspection.blend')
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(cache),compress=True)
    freeze_carrier(obj,bank,label,targets,args.out/(label+'_carrier.json'),check_step=.5,
                   carrier_prefix='R26 | dense immutable ')
    after=compact_assets()
    assert all(after.get(category,{}).get(name)==value for category,items in before.items()
               for name,value in items.items()),'Original geometry, actions, materials and image assets changed'
    saved=args.out/(label+'_carrier.blend')
    bpy.ops.wm.save_as_mainfile(filepath=str(saved),compress=True)
    dump(args.out/'pass.json',dict(status='PASS exact valid dense native carrier; appearance not accepted',label=label,
        prepared_source_sha256=sha(args.stage),scope_receipt_sha256=sha(args.scope),
        carrier_scene_sha256=sha(saved),cache_scene_sha256=sha(cache),bank_sha256=sha(bank_path),
        carrier_gate_sha256=sha(args.out/(label+'_carrier.json')),native_frames=961,contact_phases=1921,
        predecessor_receipt_sha256=sha(args.previous/'pass.json') if args.previous else None,
        original_assets_unchanged=True,native_fps=60,native_duration_seconds=16.,
        boundary='Integer native cache equality; full linear carrier at integer/half native times. '
                 'No filtering, projection, simultaneous coupling, continuous contact or appearance acceptance.'))
    print('R26 DENSE NATIVE CARRIER PASS',label,sha(saved),flush=True)


if __name__=='__main__':
    main()

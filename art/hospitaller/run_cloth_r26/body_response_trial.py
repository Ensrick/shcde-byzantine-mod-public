"""Isolated native body-response test on the exact already-preflighted F input."""
import argparse
import copy
import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from bake import compact_assets,dump,fit,frame,sha
from feedback import freeze_carrier


def settings(obj):
    return {name:getattr(obj.collision,name) for name in ('thickness_outer','thickness_inner',
            'use_normal','use_culling','cloth_friction','use')}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--preflight',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--quality',type=int,choices=(24,32),default=24)
    parser.add_argument('--collision-quality',type=int,choices=(12,24))
    parser.add_argument('--native-surface',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    recipe=json.loads(args.source.with_name('prepare.json').read_text())
    assert sha(args.source)==recipe['candidate_sha256']=='e04f14b73cad497a82a6449066bc5c6be3918f53f09b72ea869d6689923e745a'
    # Only non-deforming collision-response fields change. The exact source,
    # attachment targets, clock, geometry and .055 outer goal radius stay F.
    receipts=sorted(args.preflight.glob('cloak_0_fixture_*_goals.json'))
    assert len(receipts)==17
    preflight=[]
    for path in receipts:
        row=json.loads(path.read_text())
        assert row['status']=='PASS' and row['phases']==481 and row['positive_vertices']==41
        preflight.append(dict(name=path.name,sha256=sha(path),label=row['label']))
    args.out.mkdir(parents=True,exist_ok=False)
    for helper in ('body_response_trial.py','feedback.py','geometry.py'):
        (args.out/helper).write_bytes((HERE/helper).read_bytes())
    bpy.ops.wm.open_mainfile(filepath=str(args.source),load_ui=False,use_scripts=False)
    for obj in bpy.context.scene.objects:
        for mod in obj.modifiers:
            if mod.type=='CLOTH':
                mod.show_viewport=mod.show_render=False
    frame(1)
    before=compact_assets()
    obj=bpy.data.objects['R26 | native cloak']
    cloth=next(m for m in obj.modifiers if m.type=='CLOTH')
    fixtures=[o for o in cloth.collision_settings.collection.objects if o.name!='R26 | native mantle']
    assert len(fixtures)==17
    collider=bpy.data.objects['R26 | cloak-specific actual body contact']
    source=bpy.data.objects['Foot R1 | body']
    original=settings(source)
    old={o.name:settings(o) for o in fixtures}
    geometry=fit.evaluated(collider)
    assert original['use_normal'] is False and abs(original['thickness_inner']-.006)<1e-7
    collider.collision.use_normal=original['use_normal']
    collider.collision.thickness_inner=original['thickness_inner']
    fit.update()
    actual=fit.evaluated(collider)
    assert actual[1]==geometry[1] and np.array_equal(np.array(actual[0]),np.array(geometry[0]))
    assert settings(source)==original,'Original source collider must remain untouched'
    changes=[]
    for fixture in fixtures:
        now=settings(fixture)
        changes.extend((fixture.name,key,old[fixture.name][key],now[key]) for key in now if now[key]!=old[fixture.name][key])
    assert {row[1] for row in changes}=={'use_normal','thickness_inner'} and len(changes)==2
    assert all(row[0]==collider.name for row in changes)
    assert compact_assets()==before,'Response test cannot change source meshes/actions/bindings/materials'
    accuracy_before=dict(quality=cloth.settings.quality,collision_quality=cloth.collision_settings.collision_quality)
    cloth.settings.quality=args.quality
    if args.collision_quality is not None:
        cloth.collision_settings.collision_quality=args.collision_quality
    if args.native_surface:
        for mod in list(obj.modifiers):
            if mod.type=='SUBSURF':
                obj.modifiers.remove(mod)
    accuracy_after=dict(quality=cloth.settings.quality,collision_quality=cloth.collision_settings.collision_quality)
    assert cloth.collision_settings.use_collision and cloth.collision_settings.use_self_collision
    collection=bpy.data.collections.new('R26 | response trial actual body and gear')
    bpy.context.scene.collection.children.link(collection)
    for fixture in fixtures:
        collection.objects.link(fixture)
    cloth.collision_settings.collection=collection
    recipe=copy.deepcopy(recipe)
    recipe['parent_candidate_sha256']=sha(args.source)
    recipe['source_response_changes']=changes
    recipe['solver_accuracy']=dict(before=accuracy_before,after=accuracy_after)
    recipe['garments'][1]['render_subdivision']='NONE' if args.native_surface else 'CATMULL_CLARK'
    recipe['unchanged_input_preflight']=preflight
    recipe['scope']='Non-deforming cloak-specific body response only; exact F geometric goal gates inherited'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out/'inspection_native.blend'),compress=True)
    recipe['candidate_sha256']=sha(args.out/'inspection_native.blend')
    dump(args.out/'prepare.json',recipe)
    cloth.show_viewport=cloth.show_render=True
    cloth.point_cache.use_disk_cache=False
    frame(1)
    started=time.monotonic()
    def handler(scene,*_):
        if scene.frame_current%60==0:
            print('R26 RESPONSE BAKE',scene.frame_current,round(time.monotonic()-started,1),flush=True)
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
    for phase in range(1,482):
        frame(phase)
        coords=np.array([list(v.co) for v in obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices],dtype=np.float32)
        assert coords.shape==(1353,3) and np.isfinite(coords).all()
        bank.append(coords)
        bones.append(np.array([np.array(fit.world(rig,b)) for b in rig.pose.bones]))
    bank=np.array(bank)
    np.savez_compressed(args.out/'cloak_0_native.npz',local=bank)
    np.savez_compressed(args.out/'bootstrap_bones.npz',world=np.array(bones))
    dump(args.out/'feedback_progress.json',[dict(role='cloak',cycle=0,baked=True,seconds=time.monotonic()-started,
              bank_sha256=sha(args.out/'cloak_0_native.npz'))])
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out/'cloak_0_inspection.blend'),compress=True)
    carrier=freeze_carrier(obj,bank,'cloak_0',fixtures,args.out/'cloak_0_carrier.json')
    dump(args.out/'collision_readback.json',dict(status='PASS actual carrier settings',settings=settings(carrier),
         solidify_present=any(m.type=='SOLIDIFY' for m in carrier.modifiers),render_only=True))
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out/'cloak_0_carrier.blend'),compress=True)
    dump(args.out/'bootstrap.json',dict(status='PASS native bootstrap and integer full surface gates; not appearance acceptance',
         prepared_source_sha256=recipe['candidate_sha256'],cache_scene_sha256=sha(args.out/'cloak_0_inspection.blend'),
         carrier_scene_sha256=sha(args.out/'cloak_0_carrier.blend'),bank_sha256=sha(args.out/'cloak_0_native.npz'),
         boundary='Exact F geometric goal proof reused for two non-deforming response changes; half contact coverage pending'))


if __name__=='__main__':
    main()

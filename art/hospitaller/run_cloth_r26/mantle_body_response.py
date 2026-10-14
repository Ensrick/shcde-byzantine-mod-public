"""Isolated native Body-response or collar bending trial on pinned inputs."""
import argparse
import copy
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
from body_response_trial import settings
from feedback import freeze_carrier


def rna_values(value):
    result={}
    for prop in value.bl_rna.properties:
        if prop.type not in ('FLOAT','INT','BOOLEAN','ENUM','STRING') or prop.identifier=='rna_type':
            continue
        field=getattr(value,prop.identifier)
        result[prop.identifier]=list(field) if getattr(prop,'is_array',False) else field
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--preflight',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--bend-resistance',action='store_true')
    parser.add_argument('--higher-accuracy',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert not (args.bend_resistance and args.higher_accuracy)
    expected=('61963a97cf6402a2975e99a20ff10b57decf9187f2565e85cc75ca66ec6e6c7a' if args.higher_accuracy
              else 'ea98aa7fef4ea9ff979c545a2b8f4566691782b1294e349f5014b873e2c0e13f' if args.bend_resistance
              else 'a2c6059014c4a7a9dd07fe483461aa6a31aa0facf224e1898b458bbc6af31ec5')
    assert sha(args.source)==expected
    recipe=json.loads(args.source.with_name('prepare.json').read_text())
    assert recipe['candidate_sha256']==sha(args.source)
    cape_goals=args.preflight/'mantle_0_goals.json'
    response_present=args.bend_resistance or args.higher_accuracy
    body_goals=args.source.with_name('body_hard_targets_inherited.json' if response_present else 'corrected_hard_targets.json')
    assert sha(cape_goals)=='e147f57bc922fe4a19e69b8cdf38afa65c1e1e734e73a15a965f41cc79ba6c19'
    assert sha(body_goals)=='55299baec43e4eec74f35a8c4f686308763dffdd4db005708365f6041756c63e'
    prior=json.loads(cape_goals.read_text())
    hard=json.loads(body_goals.read_text())
    assert prior['status']=='PASS' and prior['phases']==481 and prior['positive_vertices']==294
    assert hard['status'].startswith('PASS') and hard['frames']==481 and hard['hard_vertices']==123
    args.out.mkdir(parents=True,exist_ok=False)
    for name in ('mantle_body_response.py','feedback.py','geometry.py'):
        shutil.copy2(HERE/name,args.out/name)
    bpy.ops.wm.open_mainfile(filepath=str(args.source),load_ui=False,use_scripts=False)
    for item in bpy.context.scene.objects:
        for mod in item.modifiers:
            if mod.type=='CLOTH':
                mod.show_viewport=mod.show_render=False
    before=compact_assets()
    obj=bpy.data.objects['R26 | native mantle']
    cloth=next(m for m in obj.modifiers if m.type=='CLOTH')
    fixtures=list(cloth.collision_settings.collection.objects)
    assert len(fixtures)==17
    collider=bpy.data.objects['R26 | actual contact Foot R1 | body']
    source=bpy.data.objects['Foot R1 | body']
    old={o.name:settings(o) for o in fixtures}
    original=settings(source)
    assert old[collider.name]['use_normal'] is (not response_present) and original['use_normal'] is False
    assert abs(collider.collision.thickness_outer-.003)<1e-7
    reference={}
    for phase in (1,161,401,481):
        frame(phase)
        reference[phase]={o.name:fit.evaluated(o) for o in (obj,collider)}
    physics_before=rna_values(cloth.settings)
    contacts_before=rna_values(cloth.collision_settings)
    if args.higher_accuracy:
        assert cloth.settings.bending_stiffness==2. and cloth.settings.bending_stiffness_max==2.
        assert cloth.settings.quality==32 and cloth.collision_settings.collision_quality==24
        cloth.settings.quality=64
    elif args.bend_resistance:
        assert cloth.settings.bending_stiffness==.5 and cloth.settings.bending_stiffness_max==1.5
        assert not cloth.settings.vertex_group_bending
        # Blender raises the unused maximum alongside the base value. Record
        # that coupled RNA change explicitly; no per-vertex bending group exists.
        cloth.settings.bending_stiffness=2.
    else:
        collider.collision.use_normal=False
    for phase in reference:
        frame(phase)
        for item in (obj,collider):
            actual=fit.evaluated(item)
            assert actual[1]==reference[phase][item.name][1]
            assert np.array_equal(np.array(actual[0]),np.array(reference[phase][item.name][0]))
    changes=[]
    for fixture in fixtures:
        now=settings(fixture)
        changes.extend((fixture.name,key,old[fixture.name][key],now[key]) for key in now if now[key]!=old[fixture.name][key])
    assert changes==([] if response_present else [(collider.name,'use_normal',True,False)])
    physics_after=rna_values(cloth.settings)
    physics_changes=sorted((key,physics_before[key],physics_after[key]) for key in physics_after
                           if physics_after[key]!=physics_before[key])
    assert physics_changes==([('quality',32,64)] if args.higher_accuracy else
                            [('bending_stiffness',.5,2.),('bending_stiffness_max',1.5,2.)]
                            if args.bend_resistance else [])
    assert rna_values(cloth.collision_settings)==contacts_before
    assert settings(source)==original and compact_assets()==before
    # Collision response does not deform inputs or change the unchanged .009
    # Body / .031 cape target margins. Exact P geometric proofs are inherited.
    recipe=copy.deepcopy(recipe)
    recipe['parent_candidate_sha256']=sha(args.source)
    label=('integration quality isolation' if args.higher_accuracy else
           'collar bending resistance' if args.bend_resistance else 'Body normal-response isolation')
    recipe['status']='PREPARED; '+label+'; native and appearance pending'
    trial=dict(changes=changes,physics_changes=physics_changes,geometry_probe_phases=list(reference),
        geometry_probe_exact=True,original_assets_unchanged=True,
        inherited_body_hard_gate_sha256=sha(body_goals),inherited_cape_input_gate_sha256=sha(cape_goals),
        input_geometry_and_margins_unchanged=True,mass_wind_pins_unchanged=True,
        accuracy_unchanged=not args.higher_accuracy,
        inner_thickness_unchanged=True,scope=label+'; no geometry/output correction')
    key=('mantle_accuracy_trial' if args.higher_accuracy else
         'mantle_bending_trial' if args.bend_resistance else 'mantle_body_response')
    recipe[key]=trial
    if args.higher_accuracy:
        next(g for g in recipe['garments'] if g['role']=='mantle')['quality']=64
    frame(1)
    target=args.out/'cloak_0_carrier.blend'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    recipe['candidate_sha256']=sha(target)
    dump(args.out/'prepare.json',recipe)
    for name in ('cloak_0_native.npz','bootstrap_bones.npz'):
        shutil.copy2(args.source.with_name(name),args.out/name)
        assert sha(args.source.with_name(name))==sha(args.out/name)
    dump(args.out/'bootstrap.json',dict(status='PASS reused exact J cape; new mantle response untested',
        prepared_source_sha256=sha(target),carrier_scene_sha256=sha(target),bank_sha256=sha(args.out/'cloak_0_native.npz')))
    shutil.copy2(cape_goals,args.out/'mantle_0_goals_inherited.json')
    shutil.copy2(body_goals,args.out/'body_hard_targets_inherited.json')
    carrier=bpy.data.objects['R26 | immutable cloak_0 actual surface']
    collection=bpy.data.collections.new('R26 | mantle response body gear and C0')
    bpy.context.scene.collection.children.link(collection)
    targets=[*fixtures,carrier]
    for fixture in targets:
        collection.objects.link(fixture)
    cloth.collision_settings.collection=collection
    cloth.show_viewport=cloth.show_render=True
    cloth.point_cache.use_disk_cache=False
    started=time.monotonic()
    def handler(scene,*_):
        if scene.frame_current%60==0:
            print('R26 MANTLE TRIAL BAKE',label,scene.frame_current,round(time.monotonic()-started,1),flush=True)
    bpy.app.handlers.frame_change_post.append(handler)
    try:
        with bpy.context.temp_override(object=obj,active_object=obj,point_cache=cloth.point_cache):
            bpy.ops.ptcache.free_bake()
            bpy.ops.ptcache.bake(bake=True)
    finally:
        bpy.app.handlers.frame_change_post.remove(handler)
    assert cloth.point_cache.is_baked
    bank=[]
    for phase in range(1,482):
        frame(phase)
        coords=np.array([list(v.co) for v in obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices],dtype=np.float32)
        assert coords.shape==(1425,3) and np.isfinite(coords).all() and np.abs(coords).max()<12
        bank.append(coords)
    bank=np.array(bank)
    bank_path=args.out/'mantle_0_native.npz'
    np.savez_compressed(bank_path,local=bank)
    dump(args.out/'feedback_progress.json',[
        dict(role='cloak',cycle=0,baked=True,reused_exact_bank=True,bank_sha256=sha(args.out/'cloak_0_native.npz')),
        dict(role='mantle',cycle=0,baked=True,seconds=time.monotonic()-started,bank_sha256=sha(bank_path))])
    cache=args.out/'mantle_0_inspection.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(cache),compress=True)
    freeze_carrier(obj,bank,'mantle_0',targets,args.out/'mantle_0_carrier.json')
    saved=args.out/'mantle_0_carrier.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(saved),compress=True)
    dump(args.out/'resume.json',dict(status='PASS exact valid native M0 carrier; '+label,physics_rebaked=True,
        prepared_source_sha256=recipe['candidate_sha256'],carrier_scene_sha256=sha(saved),bank_sha256=sha(bank_path),
        parent_cache_sha256=sha(cache),parent_progress_sha256=sha(args.out/'feedback_progress.json'),
        carrier_gate_sha256=sha(args.out/'mantle_0_carrier.json'),original_fail_preserved=True,
        boundary='Complete481 integer native cache equality and actual contacts; final C1/frozen/appearance untested'))
    print('R26 MANTLE RESPONSE CARRIER COMPLETE',sha(saved),flush=True)


if __name__=='__main__':
    main()

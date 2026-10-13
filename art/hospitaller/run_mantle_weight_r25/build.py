"""Replay the exact E native stage, changing mantle vertex mass only."""
import argparse
import copy
import json
import shutil
import sys
from pathlib import Path

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import compact_assets,dump,frame,prior,sha

STAGE_SHA='8d4875719bd726c8647e0e377fd0ae0d7878a2903f3ed024e7b35531b2342d16'
BASE_SHA='7838321c98551a4ece7057c37de07abe23226a48cbb1fa9ad73b81df875df5e8'


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--stage',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--mass-multiplier',type=float,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert 1<=a.mass_multiplier<=8
    assert sha(a.stage)==STAGE_SHA
    r=copy.deepcopy(json.loads(a.stage.with_name('bake.json').read_text()))
    baseline=Path(r['baseline'])
    assert sha(baseline)==BASE_SHA==r['baseline_sha256']
    assert r['native_warmup']['pre_roll_frames']==240 and r['end']==241
    a.out.parent.mkdir(parents=True,exist_ok=True)
    assert shutil.disk_usage(a.out.parent).free>4*1024**3
    a.out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(baseline),load_ui=False,use_scripts=False)
    before=compact_assets()
    bpy.ops.wm.open_mainfile(filepath=str(a.stage),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    obj=bpy.data.objects['R23 | native mantle']
    cloth=next(m for m in obj.modifiers if m.type=='CLOTH')
    assert cloth.show_viewport and cloth.show_render and not cloth.point_cache.is_baked
    assert not obj.hide_viewport and not obj.hide_get()
    assert all(o.collision.use and any(m.type=='COLLISION' and m.show_viewport and m.show_render for m in o.modifiers)
        for o in cloth.collision_settings.collection.objects)
    old_mass=cloth.settings.mass
    cloth.settings.mass=old_mass*a.mass_multiplier
    new_mass=cloth.settings.mass
    assert abs(new_mass-old_mass*a.mass_multiplier)<1e-6
    r['mantle_mass_trial']=dict(native_stage=str(a.stage),native_stage_sha256=STAGE_SHA,
        before=old_mass,after=new_mass,multiplier=a.mass_multiplier,
        mass_description=cloth.settings.bl_rna.properties['mass'].description,
        change='Only mantle ClothSettings.mass; original mass groups, wind, gravity, stiffness, solver and collision setup unchanged',
        script_sha256=sha(Path(__file__)))
    r['correction_round']='R25 mass-only native-stage replay'
    frame(1)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/'inspection_native.blend'),compress=True)
    dump(a.out/'trial.json',dict(baseline=str(baseline),baseline_sha256=BASE_SHA,mass=r['mantle_mass_trial']))

    def progress(s,*_):
        if s.frame_current%30==0:
            print('R25 MASS NATIVE',s.frame_current,new_mass,flush=True)

    bpy.app.handlers.frame_change_post.append(progress)
    with bpy.context.temp_override(object=obj,active_object=obj,point_cache=cloth.point_cache):
        bpy.ops.ptcache.free_bake()
        bpy.ops.ptcache.bake(bake=True)
    bpy.app.handlers.frame_change_post.remove(progress)
    assert cloth.point_cache.is_baked
    states=[]
    for phase in range(241,482):
        frame(phase)
        ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh=ev.to_mesh()
        coords=np.empty(len(mesh.vertices)*3,dtype=np.float32)
        mesh.vertices.foreach_get('co',coords)
        ev.to_mesh_clear()
        coords=coords.reshape(-1,3)
        assert len(coords)==len(obj.data.vertices) and np.isfinite(coords).all() and abs(coords).max()<12
        states.append(coords)
    states=np.array(states)
    np.savez_compressed(a.out/'native_cloth.npz',mantle=states)
    rig=bpy.data.objects['Templar']
    rig.animation_data.action=bpy.data.actions[r['native_warmup']['original_action']]
    frame(1)
    display=obj.copy()
    display.data=obj.data.copy()
    display.name='R23 | frozen native mantle'
    scene.collection.objects.link(display)
    assert display.data.shape_keys is None
    for mod in list(display.modifiers):
        if mod.type in ('CLOTH','COLLISION'):
            display.modifiers.remove(mod)
        else:
            mod.show_viewport=mod.show_render=True
    for index,coords in enumerate([np.array([list(v.co) for v in display.data.vertices]),*states]):
        key=display.shape_key_add(name='Basis' if index==0 else f'Native {index:04d}')
        key.data.foreach_set('co',np.asarray(coords,dtype=np.float32).ravel())
    keys=display.data.shape_keys
    keys.use_relative=True
    for i,key in enumerate(keys.key_blocks[1:],1):
        key.relative_key=keys.key_blocks[0]
        for phase,value in ((i-1,0.),(i,1.),(i+1,0.)):
            key.value=value
            key.keyframe_insert(data_path='value',frame=phase)
    action=keys.animation_data.action
    action.name='Foot R25 | exact native mantle sample weights'
    action.use_fake_user=True
    for curve in prior.ac.channelbag(action,keys.animation_data.action_slot).fcurves:
        curve.extrapolation='CONSTANT'
        for key in curve.keyframe_points:
            key.interpolation='LINEAR'
    for o in scene.objects:
        for mod in o.modifiers:
            if mod.type in ('CLOTH','COLLISION'):
                mod.show_viewport=mod.show_render=False
    obj.hide_render=True
    obj.hide_set(True)
    display.hide_render=display.hide_viewport=False
    display.hide_set(False)
    for item in r['mantle_correction']['colliders']:
        o=bpy.data.objects[item['object']]
        for attribute,field in (('thickness_outer','before_outer'),('cloth_friction','before_friction'),
            ('use_culling','before_culling'),('use_normal','before_normal')):
            setattr(o.collision,attribute,item[field])
    after=compact_assets()
    changes=[(category,name) for category,items in before.items() for name,value in items.items()
        if after[category].get(name)!=value]
    assert not changes,changes
    r['preservation']=dict(original_asset_drift=changes,originals=len(before['meshes']))
    r['native_sample_clock']=dict(representation='relative linear one-hot samples',
        native_stage=str(a.out/'inspection_native.blend'),native_stage_sha256=sha(a.out/'inspection_native.blend'),
        stored_native_coordinates_unchanged=True,serialization_only=False,postfilter=False,postprojection=False,action=action.name)
    r.update(raw_samples_sha256=sha(a.out/'native_cloth.npz'),candidate=str(a.out/'inspection_frozen.blend'),
        postfilter=False,postprojection=False,final_live_physics=0,author_status='PROPOSED',rebaked=True)
    frame(r['start'])
    bpy.ops.wm.save_as_mainfile(filepath=r['candidate'],compress=True)
    r['candidate_sha256']=sha(r['candidate'])
    shutil.copy2(a.stage.with_name('warmup_check.json'),a.out/'warmup_check.json')
    dump(a.out/'bake.json',r)
    print('R25 MASS FROZEN COMPLETE',r['candidate_sha256'],flush=True)


if __name__=='__main__':
    main()

"""Fresh native garments, exact frozen samples and protected-source readback."""
import argparse
import copy
import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import compact_assets,dump,fit,frame,prior,sha


def freeze_displays(objects,raw,*,sample_step=1.):
    assert sample_step in (1.,.5)
    scene=bpy.context.scene
    garments=[]
    for role,obj in objects.items():
        source_keys=obj.data.shape_keys
        display=obj.copy()
        display.data=obj.data.copy()
        display.name='R26 | frozen native '+role
        scene.collection.objects.link(display)
        if display.data.shape_keys is not None:
            assert display.data.shape_keys!=source_keys,'Frozen mesh must own its copied input keys'
            display.shape_key_clear()
            assert obj.data.shape_keys==source_keys,'Clearing display keys changed native input keys'
        assert display.data.shape_keys is None
        for mod in list(display.modifiers):
            if mod.type in ('CLOTH','COLLISION'):
                display.modifiers.remove(mod)
            else:
                mod.show_viewport=mod.show_render=mod.type!='SMOOTH'
        for index,coords in enumerate([np.array([list(v.co) for v in display.data.vertices]),*raw[role]]):
            key=display.shape_key_add(name='Basis' if index==0 else f'Native {index:04d}')
            key.data.foreach_set('co',np.asarray(coords,dtype=np.float32).ravel())
        keys=display.data.shape_keys
        keys.use_relative=True
        for index,key in enumerate(keys.key_blocks[1:]):
            phase=1+index*sample_step
            key.relative_key=keys.key_blocks[0]
            for at,value in ((phase-sample_step,0.),(phase,1.),(phase+sample_step,0.)):
                key.value=value
                key.keyframe_insert(data_path='value',frame=at)
        action=keys.animation_data.action
        action.name='R26 | exact native '+role+' output clock'
        action.use_fake_user=True
        for curve in prior.ac.channelbag(action,keys.animation_data.action_slot).fcurves:
            curve.extrapolation='CONSTANT'
            for key in curve.keyframe_points:
                key.interpolation='LINEAR'
        display.hide_render=display.hide_viewport=False
        display.hide_set(False)
        garments.append(dict(role=role,object=obj.name,display=display.name,vertices=len(obj.data.vertices),
                             raw_frames=len(raw[role]),sample_step=sample_step,sample_action=action.name))
    for obj in scene.objects:
        for mod in obj.modifiers:
            if mod.type in ('CLOTH','COLLISION'):
                mod.show_viewport=mod.show_render=False
        if obj.type=='MESH' and any(word in obj.name.lower() for word in ('mantle','cloak','cape')):
            if not any(obj.name==g['display'] for g in garments):
                if ('cloak' not in objects and obj.name=='R21 | frozen native cloak'):
                    continue
                obj.hide_render=True
    if 'cloak' not in objects:
        garments.append(dict(role='cloak',display='R21 | frozen native cloak',correction='Unchanged/rejected, investigation remains OPEN'))
    return garments


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--stage',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--feedback-passes',type=int,choices=(1,2))
    parser.add_argument('--bootstrap',type=Path)
    parser.add_argument('--resume-mantle',type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    recipe=json.loads(args.stage.with_name('prepare.json').read_text())
    assert sha(args.stage)==recipe['candidate_sha256']
    assert recipe['status'].startswith('PREPARED')
    args.out.mkdir(parents=True,exist_ok=False)
    helpers={}
    for name in ('bake.py','feedback.py','geometry.py'):
        helper=HERE/name
        (args.out/name).write_bytes(helper.read_bytes())
        helpers[name]=sha(helper)
    dump(args.out/'helpers.json',helpers)
    opened=args.stage
    if args.bootstrap:
        assert args.feedback_passes
        bootstrap=json.loads((args.bootstrap/'bootstrap.json').read_text())
        assert bootstrap['status'].startswith('PASS')
        assert bootstrap['prepared_source_sha256']==recipe['candidate_sha256']
        opened=args.bootstrap/'cloak_0_carrier.blend'
        assert sha(opened)==bootstrap['carrier_scene_sha256']
        assert sha(args.bootstrap/'cloak_0_native.npz')==bootstrap['bank_sha256']
    if args.resume_mantle:
        assert args.bootstrap and args.feedback_passes==1
        resumed=json.loads((args.resume_mantle/'resume.json').read_text())
        assert resumed['status'].startswith('PASS') and resumed['prepared_source_sha256']==recipe['candidate_sha256']
        opened=args.resume_mantle/'mantle_0_carrier.blend'
        assert sha(opened)==resumed['carrier_scene_sha256']
        assert sha(args.resume_mantle/'mantle_0_native.npz')==resumed['bank_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(opened),load_ui=False,use_scripts=False)
    before=compact_assets()
    scene=bpy.context.scene
    rig=bpy.data.objects['Templar']
    original=bpy.data.actions[recipe['original_action']]
    objects={g['role']:bpy.data.objects[g['object']] for g in recipe['garments']}
    for obj in objects.values():
        cloth=next(m for m in obj.modifiers if m.type=='CLOTH')
        cloth.show_viewport=cloth.show_render=False
        cloth.point_cache.use_disk_cache=False
    progress=[]
    if args.feedback_passes:
        sys.path.insert(0,str(HERE))
        from feedback import solve
        raw,bones,progress=solve(objects,args.out,args.feedback_passes,args.bootstrap,args.resume_mantle)
    for role,obj in (() if args.feedback_passes else objects.items()):
        cloth=next(m for m in obj.modifiers if m.type=='CLOTH')
        cloth.show_viewport=cloth.show_render=True
        started=time.monotonic()
        def handler(s,*_):
            if s.frame_current%60==0:
                print('R26 NATIVE BAKE',role,s.frame_current,round(time.monotonic()-started,1),flush=True)
        bpy.app.handlers.frame_change_post.append(handler)
        with bpy.context.temp_override(object=obj,active_object=obj,point_cache=cloth.point_cache):
            bpy.ops.ptcache.free_bake()
            bpy.ops.ptcache.bake(bake=True)
        bpy.app.handlers.frame_change_post.remove(handler)
        assert cloth.point_cache.is_baked
        progress.append(dict(role=role,seconds=time.monotonic()-started,baked=True))
        dump(args.out/'progress.json',progress)
    if not args.feedback_passes:
        raw={role:[] for role in objects}
        bones=[]
    for phase in (() if args.feedback_passes else range(241,482)):
        frame(phase)
        bones.append(np.array([np.array(fit.world(rig,b)) for b in rig.pose.bones]))
        for role,obj in objects.items():
            evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            coords=np.array([list(v.co) for v in evaluated.data.vertices],dtype=np.float32)
            assert coords.shape==(len(obj.data.vertices),3) and np.isfinite(coords).all() and np.abs(coords).max()<12
            raw[role].append(coords)
    raw={role:np.array(coords,dtype=np.float32) for role,coords in raw.items()}
    np.savez_compressed(args.out/'native_cloth.npz',**raw)
    np.savez_compressed(args.out/'capture_bones.npz',world=np.array(bones))
    # The source-action audit must not evaluate the cached dressing simulation.
    for obj in scene.objects:
        for mod in obj.modifiers:
            if mod.type in ('CLOTH','COLLISION'):
                mod.show_viewport=mod.show_render=False
    rig.animation_data.action=original
    maximum=0.
    for phase in range(1,242):
        frame(phase)
        actual=np.array([np.array(fit.world(rig,b)) for b in rig.pose.bones])
        maximum=max(maximum,float(np.abs(actual-bones[phase-1]).max()))
    assert maximum<2e-6,maximum
    frame(1)
    garments=freeze_displays(objects,raw)
    after=compact_assets()
    drift=[(category,name) for category,items in before.items() for name,value in items.items()
           if after.get(category,{}).get(name)!=value]
    assert not drift,drift
    report=dict(candidate=str(args.out/'inspection_frozen.blend'),prepared_scene_sha256=sha(args.stage),
                original_action=original.name,start=1,end=241,fps=30,preview_start=121,preview_end=241,
                garments=garments,raw_samples_sha256=sha(args.out/'native_cloth.npz'),
                source_bone_samples=241,maximum_source_world_error=maximum,source_world_threshold=2e-6,
                original_asset_drift=drift,postfilter=False,postprojection=False,final_live_physics=0,
                author_status='UNREVIEWED; source checks are not appearance acceptance',progress=progress,
                source_audit_live_physics=0,
                cloak_rebaked='cloak' in objects,mantle_rebaked='mantle' in objects,
                sequential_feedback_passes=args.feedback_passes,
                reused_bootstrap_sha256=sha(args.bootstrap/'bootstrap.json') if args.bootstrap else None,
                resumed_mantle_sha256=sha(args.resume_mantle/'resume.json') if args.resume_mantle else None,
                limits='Full rendered contact/appearance and author review remain pending; native sampling is not runtime export')
    frame(1)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=report['candidate'],compress=True)
    report['candidate_sha256']=sha(report['candidate'])
    dump(args.out/'bake.json',report)
    print('R26 FROZEN NATIVE COMPLETE',report['candidate_sha256'],flush=True)


if __name__=='__main__':
    main()

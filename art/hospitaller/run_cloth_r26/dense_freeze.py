"""Return valid dense native C1/M0 samples to the original 30fps review clock."""
import argparse
import json
import shutil
import sys
from pathlib import Path

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from bake import compact_assets,dump,fit,frame,freeze_displays,sha
from feedback import checked_carrier


def checked(folder,label,stage_sha):
    return checked_carrier(folder,label,stage_sha)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--stage',type=Path,required=True)
    parser.add_argument('--c0',type=Path,required=True)
    parser.add_argument('--m0',type=Path,required=True)
    parser.add_argument('--c1',type=Path)
    parser.add_argument('--diagnostic-pair',action='store_true')
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    recipe=json.loads(args.stage.with_name('prepare.json').read_text())
    stage_sha=sha(args.stage)
    assert stage_sha==recipe['candidate_sha256']
    pairs=[('cloak_0',args.c0),('mantle_0',args.m0)]
    if args.diagnostic_pair:
        assert not args.c1,'Diagnostic C0/M0 pair must not masquerade as C1'
    else:
        assert args.c1,'Final freeze requires a passed C1'
        pairs.append(('cloak_1',args.c1))
    receipts={name:checked(folder,name,stage_sha) for name,folder in pairs}
    assert receipts['mantle_0']['predecessor_receipt_sha256']==sha(args.c0/'pass.json')
    if not args.diagnostic_pair:
        assert receipts['cloak_1']['predecessor_receipt_sha256']==sha(args.m0/'pass.json')
    args.out.mkdir(parents=True,exist_ok=False)
    for name in ('dense_freeze.py','bake.py','readback.py','frozen_surface_audit.py'):
        shutil.copy2(HERE/name,args.out/name)
    latest=args.m0 if args.diagnostic_pair else args.c1
    latest_label='mantle_0' if args.diagnostic_pair else 'cloak_1'
    bpy.ops.wm.open_mainfile(filepath=str(latest/(latest_label+'_carrier.blend')),load_ui=False,use_scripts=False)
    before=compact_assets()
    raw={}
    cape=(args.c0,'cloak_0') if args.diagnostic_pair else (args.c1,'cloak_1')
    for role,folder,label in (('cloak',*cape),('mantle',args.m0,'mantle_0')):
        bank=np.load(folder/(label+'_native.npz'))['local']
        obj=bpy.data.objects['R26 | native '+role]
        assert bank.shape==(961,len(obj.data.vertices),3) and np.isfinite(bank).all()
        raw[role]=bank[480:]
        assert len(raw[role])==481
    bones=np.load(latest/(latest_label+'_bones.npz'))['world'][480:]
    assert len(bones)==481 and np.isfinite(bones).all()
    np.savez_compressed(args.out/'native_cloth.npz',**raw)
    np.savez_compressed(args.out/'capture_bones.npz',world=bones)
    scene=bpy.context.scene
    for obj in scene.objects:
        for mod in obj.modifiers:
            if mod.type in ('CLOTH','COLLISION'):
                mod.show_viewport=mod.show_render=False
    rig=bpy.data.objects['Templar']
    original=bpy.data.actions[recipe['original_action']]
    rig.animation_data.action=original
    scene.render.fps=30
    scene.render.fps_base=1.
    scene.frame_start=1
    scene.frame_end=241
    maximum=0.
    for index in range(481):
        phase=1+index*.5
        frame(phase)
        actual=np.array([np.array(fit.world(rig,b)) for b in rig.pose.bones])
        maximum=max(maximum,float(np.abs(actual-bones[index]).max()))
    assert maximum<2e-6,maximum
    objects={role:bpy.data.objects['R26 | native '+role] for role in raw}
    garments=freeze_displays(objects,raw,sample_step=.5)
    after=compact_assets()
    drift=[(category,name) for category,items in before.items() for name,value in items.items()
           if after.get(category,{}).get(name)!=value]
    assert not drift,drift
    report=dict(candidate=str(args.out/'inspection_frozen.blend'),prepared_scene_sha256=stage_sha,
        original_action=original.name,start=1,end=241,fps=30,preview_start=121,preview_end=241,
        garments=garments,raw_samples_sha256=sha(args.out/'native_cloth.npz'),
        source_bone_samples=481,maximum_source_world_error=maximum,source_world_threshold=2e-6,
        output_sample_step=.5,output_contact_step=.25,native_fps=60,native_capture_start=481,
        native_capture_end=961,original_asset_drift=drift,postfilter=False,postprojection=False,
        final_live_physics=0,source_audit_live_physics=0,cloak_rebaked=True,mantle_rebaked=True,
        sequential_feedback_passes=0 if args.diagnostic_pair else 1,progress=receipts,
        diagnostic_pair=args.diagnostic_pair,
        author_status=('DIAGNOSTIC C0/M0 pair before C1; not a completed feedback result' if args.diagnostic_pair else
                       'UNREVIEWED; final frozen contacts and appearance still pending'),
        boundary='Original R23 actor clock, actual native60fps samples every original half-frame. '
                 'Linear quarter interpolation; no physics rerun, filtering or projection. '
                 'Separate final surfaces, complete ON/OFF appearance and author verdict required.')
    frame(1)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=report['candidate'],compress=True)
    report['candidate_sha256']=sha(report['candidate'])
    dump(args.out/'bake.json',report)
    print('R26 DENSE FROZEN',report['candidate_sha256'],flush=True)


if __name__=='__main__':
    main()

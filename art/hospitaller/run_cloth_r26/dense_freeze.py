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


def checked(folder,label,stage_sha):
    receipt=json.loads((folder/'pass.json').read_text())
    assert receipt['status'].startswith('PASS') and receipt['label']==label
    assert receipt['prepared_source_sha256']==stage_sha
    assert receipt['contact_phases']==1921 and receipt['native_frames']==961
    assert sha(folder/(label+'_carrier.blend'))==receipt['carrier_scene_sha256']
    assert sha(folder/(label+'_native.npz'))==receipt['bank_sha256']
    gate=json.loads((folder/(label+'_carrier.json')).read_text())
    assert gate['status'].startswith('PASS') and gate['checked_phases']==1921
    return receipt


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--stage',type=Path,required=True)
    parser.add_argument('--c0',type=Path,required=True)
    parser.add_argument('--m0',type=Path,required=True)
    parser.add_argument('--c1',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    recipe=json.loads(args.stage.with_name('prepare.json').read_text())
    stage_sha=sha(args.stage)
    assert stage_sha==recipe['candidate_sha256']
    receipts={name:checked(folder,name,stage_sha) for name,folder in
              (('cloak_0',args.c0),('mantle_0',args.m0),('cloak_1',args.c1))}
    assert receipts['mantle_0']['predecessor_receipt_sha256']==sha(args.c0/'pass.json')
    assert receipts['cloak_1']['predecessor_receipt_sha256']==sha(args.m0/'pass.json')
    args.out.mkdir(parents=True,exist_ok=False)
    for name in ('dense_freeze.py','bake.py','readback.py','frozen_surface_audit.py'):
        shutil.copy2(HERE/name,args.out/name)
    bpy.ops.wm.open_mainfile(filepath=str(args.c1/'cloak_1_carrier.blend'),load_ui=False,use_scripts=False)
    before=compact_assets()
    raw={}
    for role,folder,label in (('cloak',args.c1,'cloak_1'),('mantle',args.m0,'mantle_0')):
        bank=np.load(folder/(label+'_native.npz'))['local']
        obj=bpy.data.objects['R26 | native '+role]
        assert bank.shape==(961,len(obj.data.vertices),3) and np.isfinite(bank).all()
        raw[role]=bank[480:]
        assert len(raw[role])==481
    bones=np.load(args.c1/'cloak_1_bones.npz')['world'][480:]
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
        sequential_feedback_passes=1,progress=receipts,
        author_status='UNREVIEWED; final frozen contacts and appearance still pending',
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

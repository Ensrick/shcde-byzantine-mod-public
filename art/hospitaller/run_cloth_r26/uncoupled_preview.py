"""Exact C0 and earlier mantle playback for explicitly uncoupled visual diagnosis."""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from bake import compact_assets,dump,fit,frame,freeze_displays,sha


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--stage',type=Path,required=True)
    parser.add_argument('--cloak-bank',type=Path,required=True)
    parser.add_argument('--mantle-bank',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    recipe=json.loads(args.stage.with_name('prepare.json').read_text())
    assert sha(args.stage)==recipe['candidate_sha256']
    mantle=json.loads(args.mantle_bank.with_name('bake.json').read_text())
    assert sha(args.mantle_bank)==mantle['raw_samples_sha256']
    assert mantle['prepared_scene_sha256']==recipe['parent_prepare_sha256'] or (
        mantle['prepared_scene_sha256']=='7a20340151e7a6be34953fbd5e9e3023ca323389b8092cc9918e0d5315d04475')
    progress=json.loads(args.cloak_bank.with_name('feedback_progress.json').read_text())
    assert progress[0]['role']=='cloak' and progress[0]['cycle']==0
    assert sha(args.cloak_bank)==progress[0]['bank_sha256']
    raw=dict(mantle=np.load(args.mantle_bank)['mantle'],cloak=np.load(args.cloak_bank)['local'][240:])
    assert raw['mantle'].shape==(241,1425,3) and raw['cloak'].shape==(241,1353,3)
    assert all(np.isfinite(coords).all() for coords in raw.values())
    args.out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.stage),load_ui=False,use_scripts=False)
    before=compact_assets()
    for obj in bpy.context.scene.objects:
        for mod in obj.modifiers:
            if mod.type in ('CLOTH','COLLISION'):
                mod.show_viewport=mod.show_render=False
    rig=bpy.data.objects['Templar']
    bones=[]
    for phase in range(241,482):
        frame(phase)
        bones.append(np.array([np.array(fit.world(rig,b)) for b in rig.pose.bones]))
    rig.animation_data.action=bpy.data.actions[recipe['original_action']]
    maximum=0.
    for phase in range(1,242):
        frame(phase)
        actual=np.array([np.array(fit.world(rig,b)) for b in rig.pose.bones])
        maximum=max(maximum,float(np.abs(actual-bones[phase-1]).max()))
    assert maximum<2e-6
    frame(1)
    objects={g['role']:bpy.data.objects[g['object']] for g in recipe['garments']}
    garments=freeze_displays(objects,raw)
    after=compact_assets()
    drift=[(category,name) for category,items in before.items() for name,value in items.items()
           if after.get(category,{}).get(name)!=value]
    assert not drift,drift
    np.savez_compressed(args.out/'native_cloth.npz',**raw)
    np.savez_compressed(args.out/'capture_bones.npz',world=np.array(bones))
    report=dict(candidate=str(args.out/'inspection_frozen.blend'),prepared_scene_sha256=sha(args.stage),
         original_action=recipe['original_action'],start=1,end=241,fps=30,preview_start=121,preview_end=241,
         garments=garments,source_world_threshold=2e-6,maximum_source_world_error=maximum,
         original_asset_drift=drift,raw_samples_sha256=sha(args.out/'native_cloth.npz'),
         postfilter=False,postprojection=False,final_live_physics=0,author_status='DIAGNOSTIC UNCOUPLED; not corrected',
         inputs=dict(cloak_c0_sha256=sha(args.cloak_bank),earlier_mantle_sha256=sha(args.mantle_bank)),
         limits='Exact C0 native cape and earlier native mantle; no reciprocal layer solve or contact acceptance')
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=report['candidate'],compress=True)
    report['candidate_sha256']=sha(report['candidate'])
    dump(args.out/'bake.json',report)
    print('R26 UNCOUPLED DIAGNOSTIC COMPLETE',report['candidate_sha256'],flush=True)


if __name__=='__main__':
    main()

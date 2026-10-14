"""Freeze a finished M0/C0 checkpoint honestly while its contact gate is unresolved."""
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

AUTHORITIES={
    'P':dict(stage='a2c6059014c4a7a9dd07fe483461aa6a31aa0facf224e1898b458bbc6af31ec5',
        bank='82d0d0c92ddf30bc68f6abbd6b97936ed92ed4e2b1bdf9b4b992e619b11ec44d',
        cache='81e0fc539cc78084ca0496314ff43b2e446c7ccebb2cc1f2b2d9e5898cbb1148'),
    'Q':dict(stage='ea98aa7fef4ea9ff979c545a2b8f4566691782b1294e349f5014b873e2c0e13f',
        bank='55e6a38b0947b39f53ea9b3af9c2e8a3b1b27fd80f19caec6fe6ded7b3ce5d60',
        cache='36013946ea41e062300880972127a95c88d39a8142f551a2a15cebffaae666e9'),
    'R2':dict(stage='61963a97cf6402a2975e99a20ff10b57decf9187f2565e85cc75ca66ec6e6c7a',
        bank='43a9455a0398d1bc97f187e768e9ef0570440aac1d46f10a34af10552db19e36',
        cache='97ea2b7729194ef5c9bd22c480b3049a1e38ad9234095cbbcb04c6c43e7d3c01'),
}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--stage',type=Path,required=True)
    parser.add_argument('--feedback',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--trial',choices=tuple(AUTHORITIES),default='P')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    recipe=json.loads(args.stage.with_name('prepare.json').read_text())
    authority=AUTHORITIES[args.trial]
    assert sha(args.stage)==recipe['candidate_sha256']==authority['stage']
    progress=json.loads((args.feedback/'feedback_progress.json').read_text())
    assert len(progress)==2 and progress[0]['role']=='cloak' and progress[1]['role']=='mantle'
    assert progress[1]['baked'] and progress[1]['cycle']==0
    mantle=args.feedback/'mantle_0_native.npz'
    cloak=args.stage.with_name('cloak_0_native.npz')
    assert sha(mantle)==progress[1]['bank_sha256'] and sha(cloak)==progress[0]['bank_sha256']
    assert sha(mantle)==authority['bank']
    assert sha(args.feedback/'mantle_0_inspection.blend')==authority['cache']
    raw=dict(mantle=np.load(mantle)['local'][240:],cloak=np.load(cloak)['local'][240:])
    assert raw['mantle'].shape==(241,1425,3) and raw['cloak'].shape==(241,1353,3)
    assert all(np.isfinite(coords).all() for coords in raw.values())
    bones=np.load(args.stage.with_name('bootstrap_bones.npz'))['world'][240:]
    args.out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.stage),load_ui=False,use_scripts=False)
    before=compact_assets()
    for obj in bpy.context.scene.objects:
        for mod in obj.modifiers:
            if mod.type in ('CLOTH','COLLISION'):
                mod.show_viewport=mod.show_render=False
    rig=bpy.data.objects['Templar']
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
    np.savez_compressed(args.out/'capture_bones.npz',world=bones)
    report=dict(candidate=str(args.out/'inspection_frozen.blend'),prepared_scene_sha256=sha(args.stage),
        original_action=recipe['original_action'],start=1,end=241,fps=30,preview_start=121,preview_end=241,
        garments=garments,maximum_source_world_error=maximum,original_asset_drift=drift,
        raw_samples_sha256=sha(args.out/'native_cloth.npz'),postfilter=False,postprojection=False,
        final_live_physics=0,author_status=f'DIAGNOSTIC {args.trial} M0/C0; contact QA FAILED; not corrected',
        inputs=dict(mantle_m0_sha256=sha(mantle),cloak_c0_sha256=sha(cloak)),
        contact_gate_sha256=sha(args.feedback/'mantle_0_carrier.json'),
        limits='Actual native one-way cloth pass; complete contact gate rejected and C1 not run. '
               'This is a visual diagnostic, not a contact or appearance acceptance.')
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=report['candidate'],compress=True)
    report['candidate_sha256']=sha(report['candidate'])
    dump(args.out/'bake.json',report)
    shutil.copy2(__file__,args.out/'pair_preview.py')
    print('R26 M0/C0 DIAGNOSTIC COMPLETE',report['candidate_sha256'],flush=True)


if __name__=='__main__':
    main()

"""Recheck a preserved complete native cache without rerunning its physics."""
import argparse
import json
import shutil
import sys
from pathlib import Path

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from feedback import dump,freeze_carrier,sha


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--feedback',type=Path,required=True)
    parser.add_argument('--stage',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert sha(args.stage)=='a2c6059014c4a7a9dd07fe483461aa6a31aa0facf224e1898b458bbc6af31ec5'
    cache=args.feedback/'mantle_0_inspection.blend'
    bank=args.feedback/'mantle_0_native.npz'
    assert sha(cache)=='81e0fc539cc78084ca0496314ff43b2e446c7ccebb2cc1f2b2d9e5898cbb1148'
    assert sha(bank)=='82d0d0c92ddf30bc68f6abbd6b97936ed92ed4e2b1bdf9b4b992e619b11ec44d'
    args.out.mkdir(parents=True,exist_ok=False)
    for name in ('resume_carrier.py','feedback.py','geometry.py'):
        shutil.copy2(HERE/name,args.out/name)
    bpy.ops.wm.open_mainfile(filepath=str(cache),load_ui=False,use_scripts=False)
    obj=bpy.data.objects['R26 | native mantle']
    cloth=next(m for m in obj.modifiers if m.type=='CLOTH')
    assert cloth.point_cache.is_baked,'Saved native cache must remain baked; no implicit rerun'
    assert not any(m.type in ('SUBSURF','SOLIDIFY') for m in obj.modifiers)
    targets=list(cloth.collision_settings.collection.objects)
    assert len(targets)==18
    native=np.load(bank)['local']
    assert native.shape==(481,1425,3)
    carrier=freeze_carrier(obj,native,'mantle_0',targets,args.out/'mantle_0_carrier.json')
    assert carrier.collision.use and not carrier.collision.use_normal and not carrier.collision.use_culling
    bpy.context.preferences.filepaths.save_version=0
    target=args.out/'mantle_0_carrier.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    shutil.copy2(bank,args.out/'mantle_0_native.npz')
    dump(args.out/'resume.json',dict(status='PASS exact valid native M0 carrier; physics unchanged',
        prepared_source_sha256=sha(args.stage),carrier_scene_sha256=sha(target),bank_sha256=sha(bank),
        parent_cache_sha256=sha(cache),parent_progress_sha256=sha(args.feedback/'feedback_progress.json'),
        carrier_gate_sha256=sha(args.out/'mantle_0_carrier.json'),
        original_fail_preserved=True,physics_rebaked=False,
        boundary='Full481 integer actual surfaces and baked-cache equality, not appearance/half-frame/author acceptance'))
    print('R26 RECHECKED M0 CARRIER COMPLETE',sha(target),flush=True)


if __name__=='__main__':
    main()

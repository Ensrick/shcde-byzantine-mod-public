"""Test an exact native cloth bank with non-shrinking render subdivision."""
import argparse
import copy
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from bake import compact_assets,dump,sha
from feedback import freeze_carrier
from body_response_trial import settings


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--bootstrap',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--native-surface',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    recipe=json.loads((args.bootstrap/'prepare.json').read_text())
    progress=json.loads((args.bootstrap/'feedback_progress.json').read_text())
    bank_path=args.bootstrap/'cloak_0_native.npz'
    assert sha(bank_path)==progress[0]['bank_sha256']
    bank=np.load(bank_path)['local']
    assert bank.shape==(481,1353,3) and np.isfinite(bank).all()
    args.out.mkdir(parents=True,exist_ok=False)
    for helper in ('simple_carrier.py','feedback.py','geometry.py'):
        (args.out/helper).write_bytes((HERE/helper).read_bytes())
    source=args.bootstrap/'cloak_0_inspection.blend'
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    before=compact_assets()
    obj=bpy.data.objects['R26 | native cloak']
    cloth=next(m for m in obj.modifiers if m.type=='CLOTH')
    assert cloth.point_cache.is_baked
    assert not any(m.type=='SOLIDIFY' for m in obj.modifiers)
    subdiv=next(m for m in obj.modifiers if m.type=='SUBSURF')
    assert subdiv.subdivision_type=='CATMULL_CLARK'
    if args.native_surface:
        obj.modifiers.remove(subdiv)
    else:
        subdiv.subdivision_type='SIMPLE'
    assert compact_assets()==before,'Render subdivision must not change source data/actions/materials'
    fixtures=list(cloth.collision_settings.collection.objects)
    assert len(fixtures)==17 and all(not any(m.type=='CLOTH' for m in o.modifiers) for o in fixtures)
    recipe=copy.deepcopy(recipe)
    recipe['parent_candidate_sha256']=sha(args.bootstrap/'inspection_native.blend')
    recipe['render_subdivision_change']=('Cloak native surface only, no display subdivision; exact native bank unchanged'
                                        if args.native_surface else 'Cloak only CATMULL_CLARK to SIMPLE; exact native bank unchanged')
    recipe['garments'][1]['render_subdivision']='NONE' if args.native_surface else 'SIMPLE'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out/'inspection_native.blend'),compress=True)
    recipe['candidate_sha256']=sha(args.out/'inspection_native.blend')
    dump(args.out/'prepare.json',recipe)
    carrier=freeze_carrier(obj,bank,'cloak_0',fixtures,args.out/'cloak_0_carrier.json')
    readback=settings(carrier)
    assert readback['use_normal'] is False and readback['use_culling'] is False
    dump(args.out/'collision_readback.json',dict(status='PASS actual carrier settings',settings=readback,
             topology='Open native two-sided padded sheet, no extrusion'))
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out/'cloak_0_carrier.blend'),compress=True)
    dump(args.out/'bootstrap.json',dict(status='PASS integer native/full-surface bootstrap; appearance and half contacts pending',
         prepared_source_sha256=recipe['candidate_sha256'],carrier_scene_sha256=sha(args.out/'cloak_0_carrier.blend'),
         bank=str(bank_path),bank_sha256=sha(bank_path),source_cache_scene_sha256=sha(source),
         carrier=carrier.name,protected_source_drift=[],new_native_bake=False,
         change=recipe['render_subdivision_change']))


if __name__=='__main__':
    main()

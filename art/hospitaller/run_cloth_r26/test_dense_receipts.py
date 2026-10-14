"""A later pass must reject a modified earlier carrier gate, even if it says PASS."""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from bake import dump,sha


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--checker',type=Path,default=HERE/'dense_freeze.py')
    parser.add_argument('--expect-blind-spot',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.out.mkdir(parents=True,exist_ok=False)
    (args.out/'checker.py').write_bytes(args.checker.read_bytes())
    spec=importlib.util.spec_from_file_location('receipt_checker_under_test',args.checker)
    checker=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)
    label='cloak_0'
    stage_sha='synthetic prepared source binding'
    scene=args.out/(label+'_carrier.blend')
    bank=args.out/(label+'_native.npz')
    gate=args.out/(label+'_carrier.json')
    scene.write_bytes(b'synthetic scene digest fixture; not a Blender file')
    bank.write_bytes(b'synthetic bank digest fixture; not native samples')
    original_gate=dict(status='PASS exact valid carrier',checked_phases=1921,
                       frames=961,contact_step=.5)
    dump(gate,original_gate)
    receipt=dict(status='PASS exact valid dense native carrier; appearance not accepted',
        label=label,prepared_source_sha256=stage_sha,native_frames=961,contact_phases=1921,
        carrier_scene_sha256=sha(scene),bank_sha256=sha(bank),carrier_gate_sha256=sha(gate))
    dump(args.out/'pass.json',receipt)
    assert checker.checked(args.out,label,stage_sha)==receipt
    rows=[]
    # Mutated but still superficially valid JSON exposed the missing digest binding.
    for kind in ('gate','scene','bank','stage'):
        dump(gate,original_gate)
        scene.write_bytes(b'synthetic scene digest fixture; not a Blender file')
        bank.write_bytes(b'synthetic bank digest fixture; not native samples')
        actual_stage=stage_sha
        if kind=='gate':
            dump(gate,dict(original_gate,boundary='modified after original receipt'))
        elif kind=='scene':
            scene.write_bytes(b'tampered scene')
        elif kind=='bank':
            bank.write_bytes(b'tampered bank')
        else:
            actual_stage='wrong prepared source'
        rejected=False
        try:
            checker.checked(args.out,label,actual_stage)
        except AssertionError:
            rejected=True
        assert rejected==(kind!='gate' or not args.expect_blind_spot),(kind,rejected)
        rows.append(dict(kind=kind,rejected=rejected))
    dump(args.out/'tests.json',dict(status='BLIND SPOT REPRODUCED' if args.expect_blind_spot else 'PASS',
        checker_sha256=sha(args.checker),valid_original=True,tests=rows,
        boundary='Production receipt validation against controlled synthetic file bytes; '
                 'no scene/native physics or appearance acceptance.'))
    print('R26 CARRIER RECEIPTS', 'BASELINE RED' if args.expect_blind_spot else 'REGRESSION PASS',flush=True)


if __name__=='__main__':
    main()

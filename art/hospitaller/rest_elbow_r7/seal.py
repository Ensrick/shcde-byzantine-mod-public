"""Seal the successful static fit with native limits and negative regressions."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import CONSTRAINT_NAME, P, RestGuard
from build import sha


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.out.mkdir(parents=True,exist_ok=False)
    receipt = json.loads((args.source.parent/'fit.json').read_text())
    assert sha(args.source)==receipt['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(args.source),load_ui=False,use_scripts=False)
    bpy.context.scene.frame_set(270)
    rig = bpy.data.objects['Templar']
    guard = RestGuard(rig)
    guard.check()
    before = {b.name: [tuple(row) for row in b.matrix] for b in rig.pose.bones}
    guard.install_native()
    measured = guard.check()
    maximum = max(abs(a-b) for bone in rig.pose.bones for row,old in zip(bone.matrix,before[bone.name]) for a,b in zip(row,old))
    assert maximum<1e-6, 'Rendered clamping conceals bad authored pose'
    lower = rig.pose.bones[P+'RightForeArm']
    original = lower.rotation_quaternion.copy()
    failures = []
    # Run on the real native channels, including repeated exact pose rollback.
    twist_delta = 100 if measured['forearm_twist']>=0 else -100
    for degrees,label in [(twist_delta,'excessive pronation'),(-160,'reversed elbow flexion')]:
        axis = Vector((0,1,0)) if label=='excessive pronation' else Vector((0,0,-1))
        rejected=0
        for _ in range(8):
            try:
                guard.attempt(lambda: setattr(lower,'rotation_quaternion',original @ Quaternion(axis,math.radians(degrees))))
                raise AssertionError('Bad raw pose passed')
            except (ValueError,AssertionError) as error:
                assert str(error)!='Bad raw pose passed'
                assert tuple(lower.rotation_quaternion)==tuple(original)
                rejected+=1
        failures.append(dict(case=label,rejections=rejected,exact_rollback=True))
    constraint = lower.constraints[CONSTRAINT_NAME]
    old_max = constraint.max_y
    constraint.max_y = 3.0
    try:
        RestGuard(rig).check()
        raise AssertionError('Reinitialization accepted wider native limit')
    except AssertionError as error:
        assert 'Weakened native limit' in str(error)
        failures.append(dict(case='widen limits then reinitialize',rejected=True))
    constraint.max_y = old_max
    guard.check()
    bpy.context.preferences.filepaths.save_version=0
    output = args.out/'rest_guarded_r7.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True)
    receipt.update(candidate_sha256=sha(output),r7_pre_seal_sha256=sha(args.source),
        r7_native_profile=guard.native_profile(),r7_native_clamp_delta=maximum,
        r7_sealed_anatomy=measured,r7_native_negative_tests=failures)
    (args.out/'fit.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(dict(anatomy=measured,native_clamp_delta=maximum,negative_tests=failures)),flush=True)


if __name__=='__main__':
    main()

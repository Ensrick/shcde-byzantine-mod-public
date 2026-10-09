"""Confirm existing native limits and rest-style sword checks were not relaxed."""
import argparse
import json
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from probe import SOURCE, HASH, module
from fit_mantle import sha

native = module('rest_guard_r9', HERE.parent/'rest_wrist_r8/guard.py')
preserve = module('constraint_snapshot_r9', HERE.parents[1]/'reference_workflow/checks/compare_preservation.py')


def limits(rig):
    limitations = []
    return {b.name:dict(rotation_mode=b.rotation_mode,
        constraints=[preserve.rna_payload(c, 'constraints/'+b.name+'/'+c.name, limitations) for c in b.constraints],
        ik={p:getattr(b,p) for p in ('lock_ik_x','lock_ik_y','lock_ik_z','use_ik_limit_x','use_ik_limit_y','use_ik_limit_z',
                                    'ik_min_x','ik_max_x','ik_min_y','ik_max_y','ik_min_z','ik_max_z')})
        for b in rig.pose.bones}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--candidate',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert sha(SOURCE)==HASH
    axis = json.loads(SOURCE.with_name('fit.json').read_text())['r8_sword_axis']
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    bpy.context.scene.frame_set(270)
    rig = bpy.data.objects['Templar']
    original = limits(rig)
    profile = native.RestGuard(rig,axis).native_profile()
    bpy.ops.wm.open_mainfile(filepath=str(args.candidate),load_ui=False,use_scripts=False)
    scene,rig = bpy.context.scene,bpy.data.objects['Templar']
    assert limits(rig)==original, 'Original joint-limit/constraint configuration changed'
    guard = native.RestGuard(rig,axis)
    assert guard.native_profile()==profile
    checks = []
    for frame in (1,60.5,135,269.5,270):
        scene.frame_set(int(frame),subframe=frame%1)
        checks.append(dict(frame=frame,measured=guard.check()))
    result = dict(source_sha256=HASH,candidate_sha256=sha(args.candidate),
        constraint_and_IK_configuration_preserved=True,protected_pose_bones=len(original),
        configuration_sha256=preserve.digest(original),native_elbow_profile=profile,static_rest_checks=checks)
    assert not args.out.exists()
    args.out.write_text(json.dumps(result,indent=2)+'\n')
    print('PASS: all original constraints/IK ranges and five rest guard samples.',flush=True)


if __name__=='__main__':
    main()

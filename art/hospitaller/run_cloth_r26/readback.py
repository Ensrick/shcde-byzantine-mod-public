"""Fresh-file verification of exact frozen samples, without live physics."""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import dump, fit, frame, sha


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    report = json.loads(args.source.with_name('bake.json').read_text())
    assert sha(args.source) == report['candidate_sha256']
    assert not args.out.exists()
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    live = [(obj.name, mod.name) for obj in bpy.context.scene.objects
            for mod in obj.modifiers if mod.type in ('CLOTH', 'COLLISION')
            and (mod.show_viewport or mod.show_render)]
    assert not live, live
    raw = np.load(args.source.with_name('native_cloth.npz'))
    bones = np.load(args.source.with_name('capture_bones.npz'))['world']
    step=report.get('output_sample_step',1.)
    assert step in (1.,.5) and len(bones)==int(240/step)+1
    rig = bpy.data.objects['Templar']
    displays = {g['role']: bpy.data.objects[g['display']] for g in report['garments']}
    for obj in displays.values():
        assert not obj.hide_render and not obj.hide_viewport and not obj.hide_get()
        assert not any(mod.type in ('CLOTH', 'COLLISION') for mod in obj.modifiers)
        for mod in obj.modifiers:
            mod.show_viewport = False
    fit.update()
    errors = {role: 0. for role in displays}
    half_errors = {role: 0. for role in displays}
    bone_error = 0.
    for index in range(len(bones)):
        phase=1+index*step
        frame(phase)
        actual = np.array([np.array(fit.world(rig, bone)) for bone in rig.pose.bones])
        bone_error = max(bone_error, float(np.abs(actual-bones[index]).max()))
        for role, obj in displays.items():
            evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            coords = np.array([list(v.co) for v in evaluated.data.vertices])
            assert raw[role].shape==(len(bones),len(obj.data.vertices),3)
            errors[role] = max(errors[role], float(np.abs(coords-raw[role][index]).max()))
        if phase < 241:
            frame(phase+step*.5)
            for role, obj in displays.items():
                evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
                coords = np.array([list(v.co) for v in evaluated.data.vertices])
                expected = (raw[role][index].astype(float)+raw[role][index+1].astype(float))*.5
                half_errors[role] = max(half_errors[role], float(np.abs(coords-expected).max()))
    assert bone_error < 2e-6, bone_error
    assert max(errors.values()) < 2e-6, errors
    assert max(half_errors.values()) < 2e-6, half_errors
    dump(args.out, dict(candidate_sha256=sha(args.source), status='PASS frozen readback',
         live_physics=live, native_samples=len(bones),intermediate_samples=len(bones)-1,sample_step=step,
         source_world_error=bone_error, raw_sample_error=errors,
         linear_half_sample_error=half_errors,
         boundary='Intermediate frames linearly interpolate exact native samples on the stated output clock; no simulation rerun. '
                  'This does not prove collision clearance or appearance.'))
    print('R26 FRESH READBACK', bone_error, errors, half_errors, flush=True)


if __name__ == '__main__':
    main()

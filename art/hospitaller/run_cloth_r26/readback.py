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
    for phase in range(1, 242):
        frame(phase)
        actual = np.array([np.array(fit.world(rig, bone)) for bone in rig.pose.bones])
        bone_error = max(bone_error, float(np.abs(actual-bones[phase-1]).max()))
        for role, obj in displays.items():
            evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            coords = np.array([list(v.co) for v in evaluated.data.vertices])
            errors[role] = max(errors[role], float(np.abs(coords-raw[role][phase-1]).max()))
        if phase < 241:
            frame(phase+.5)
            for role, obj in displays.items():
                evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
                coords = np.array([list(v.co) for v in evaluated.data.vertices])
                expected = (raw[role][phase-1].astype(float)+raw[role][phase].astype(float))*.5
                half_errors[role] = max(half_errors[role], float(np.abs(coords-expected).max()))
    assert bone_error < 2e-6, bone_error
    assert max(errors.values()) < 2e-6, errors
    assert max(half_errors.values()) < 2e-6, half_errors
    dump(args.out, dict(candidate_sha256=sha(args.source), status='PASS frozen readback',
         live_physics=live, integer_frames=241, half_frames=240,
         source_world_error=bone_error, raw_sample_error=errors,
         linear_half_sample_error=half_errors,
         boundary='Half frames linearly interpolate exact native integer samples; no simulation rerun. '
                  'This does not prove collision clearance or appearance.'))
    print('R26 FRESH READBACK', bone_error, errors, half_errors, flush=True)


if __name__ == '__main__':
    main()

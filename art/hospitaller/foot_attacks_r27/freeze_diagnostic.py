"""Freeze failed output for honest visual diagnosis, never as a valid carrier."""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np

LOCAL = Path(__file__).resolve().parent
sys.path.insert(0, str(LOCAL.parent / 'run_cloth_r26'))
from bake import dump, fit, frame, freeze_displays, sha


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage', type=Path, required=True)
    parser.add_argument('--c0', type=Path, required=True)
    parser.add_argument('--failed-m0', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    recipe = json.loads(args.stage.with_name('prepare.json').read_text())
    assert sha(args.stage) == recipe['candidate_sha256']
    failed_path = args.failed_m0 / 'mantle_0_carrier.json'
    failed = json.loads(failed_path.read_text())
    assert failed['status'] == 'FAIL invalid actual carrier'
    assert not (args.failed_m0 / 'pass.json').exists()
    c0 = json.loads((args.c0 / 'pass.json').read_text())
    assert c0['status'].startswith('PASS') and c0['prepared_source_sha256'] == recipe['candidate_sha256']
    assert c0['bank_sha256'] == sha(args.c0 / 'cloak_0_native.npz')
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / 'freeze_diagnostic.py').write_bytes(Path(__file__).read_bytes())
    source = args.failed_m0 / 'mantle_0_inspection.blend'
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    objects = {role: bpy.data.objects['R26 | native ' + role] for role in ('cloak', 'mantle')}
    raw = {}
    for role, folder, label in (('cloak', args.c0, 'cloak_0'), ('mantle', args.failed_m0, 'mantle_0')):
        bank = np.load(folder / (label + '_native.npz'))['local']
        assert bank.shape == (961, len(objects[role].data.vertices), 3) and np.isfinite(bank).all()
        raw[role] = bank[480:]
    bones = np.load(args.failed_m0 / 'mantle_0_bones.npz')['world'][480:]
    assert len(bones) == 481
    scene = bpy.context.scene
    for obj in scene.objects:
        for mod in obj.modifiers:
            if mod.type in ('CLOTH', 'COLLISION'):
                mod.show_viewport = mod.show_render = False
    rig = bpy.data.objects['Templar']
    rig.animation_data.action = bpy.data.actions[recipe['original_action']]
    scene.render.fps, scene.render.fps_base = 30, 1.
    scene.frame_start, scene.frame_end = 1, 241
    maximum = 0.
    for index, expected in enumerate(bones):
        frame(1. + index * .5)
        actual = np.asarray([np.array(fit.world(rig, b)) for b in rig.pose.bones])
        maximum = max(maximum, float(np.abs(actual - expected).max()))
    assert maximum < 2e-6
    garments = freeze_displays(objects, raw, sample_step=.5)
    assert not any(mod.show_viewport or mod.show_render for obj in scene.objects
                   for mod in obj.modifiers if mod.type in ('CLOTH', 'COLLISION'))
    np.savez_compressed(args.out / 'native_cloth.npz', **raw)
    report = dict(status='FAILED CLOTH DIAGNOSTIC; MOTION REVIEW ONLY; NOT EXPORTABLE',
        candidate=str(args.out / 'inspection_diagnostic.blend'), prepared_scene_sha256=sha(args.stage),
        original_action=recipe['original_action'], start=1, end=241, fps=30,
        preview_start=121, preview_end=201, garments=garments,
        maximum_source_world_error=maximum, source_bone_samples=481,
        source_cache_scene_sha256=sha(source), failed_gate_sha256=sha(failed_path),
        first_failed_native_phase=failed['rows'][-1]['phase'], first_failure=failed['rows'][-1],
        cloak_bank_sha256=sha(args.c0 / 'cloak_0_native.npz'),
        mantle_bank_sha256=sha(args.failed_m0 / 'mantle_0_native.npz'),
        raw_samples_sha256=sha(args.out / 'native_cloth.npz'),
        live_physics=False, postfilter=False, projection=False, completed_feedback_passes=0,
        author_status='MOTION/LOOK FEEDBACK PENDING; KNOWN MANTLE/BODY CONTACT NOT WAIVED',
        installation='NONE', whole_bank='OPEN',
        boundary='Exact failed native C0/M0 output shown for diagnosis only. No carrier PASS, C1, '
                 'final contact/appearance approval, loop/joins, export or in-game claim. '
                 'Original asset bundle not rehashed by this diagnostic freezer; body source worlds checked.')
    frame(121.)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=report['candidate'], compress=True)
    report['candidate_sha256'] = sha(Path(report['candidate']))
    dump(args.out / 'bake.json', report)
    print('R27 FAILED CLOTH DIAGNOSTIC FROZEN; NOT A VALID CARRIER', report['candidate_sha256'], flush=True)


if __name__ == '__main__':
    main()

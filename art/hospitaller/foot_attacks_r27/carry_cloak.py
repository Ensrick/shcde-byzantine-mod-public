"""Carry an already validated attack cloak across an unrelated mantle pin edit."""
import argparse
import copy
import json
import shutil
import sys
from pathlib import Path

import bpy
import numpy as np

LOCAL = Path(__file__).resolve().parent
sys.path.insert(0, str(LOCAL))
from prepare_cloth import core
from release_collar import release, preserved
sys.path.insert(0, str(LOCAL.parent / 'run_cloth_r26'))
from feedback import checked_carrier


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage', type=Path, required=True)
    parser.add_argument('--scope', type=Path, required=True)
    parser.add_argument('--original', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    recipe = json.loads(args.stage.with_name('prepare.json').read_text())
    scope = json.loads(args.scope.read_text())
    stage_sha = core.sha(args.stage)
    assert stage_sha == recipe['candidate_sha256'] == scope['candidate_sha256']
    assert scope['status'].startswith('PASS') and scope['count'] == 1921
    assert not scope['phase_failures'] and not scope['original_asset_action_deficits']
    old = checked_carrier(args.original, 'cloak_0', recipe['parent_candidate_sha256'])
    assert old['prepared_source_sha256'] == recipe['input_sewing_release']['source_stage_sha256']
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / 'carry_cloak.py').write_bytes(Path(__file__).read_bytes())
    bpy.ops.wm.open_mainfile(filepath=str(args.stage), load_ui=False, use_scripts=False)
    expected = core.compact_assets()
    bpy.ops.wm.open_mainfile(filepath=str(args.original / 'cloak_0_carrier.blend'), load_ui=False, use_scripts=False)
    cloak = bpy.data.objects['R26 | native cloak']
    mantle = bpy.data.objects['R26 | native mantle']
    cloth = next(m for m in cloak.modifiers if m.type == 'CLOTH')
    targets = list(cloth.collision_settings.collection.objects)
    assert len(targets) == 17 and mantle not in targets
    assert all(o != mantle and o.type == 'MESH' for o in targets)
    assert not any(m.show_viewport for m in mantle.modifiers if m.type == 'CLOTH')
    carrier = bpy.data.objects['R26 | dense immutable cloak_0 actual surface']
    checkpoints = {}
    for phase in (1, 481, 721, 753, 763, 881, 961):
        core.frame(phase)
        checkpoints[phase] = core.fit.evaluated(carrier)
    before = core.compact_assets()
    assert release(mantle) == set(recipe['input_sewing_release']['retained_hard_ids'])
    after = core.compact_assets()
    preserved(before, after, mantle.data.name)
    deficits = [(category, name) for category, records in expected.items() for name, value in records.items()
                if after.get(category, {}).get(name) != value]
    assert not deficits, deficits
    errors = []
    for phase, (expected_points, expected_faces) in checkpoints.items():
        core.frame(phase)
        actual, faces = core.fit.evaluated(carrier)
        assert faces == expected_faces
        error = float(np.abs(np.asarray(actual) - np.asarray(expected_points)).max())
        assert error < 2e-6, (phase, error)
        errors.append(dict(phase=phase, maximum_world_error=error))
    for name in ('cloak_0_native.npz', 'cloak_0_bones.npz', 'cloak_0_carrier.json'):
        shutil.copy2(args.original / name, args.out / name)
        assert core.sha(args.original / name) == core.sha(args.out / name)
    target = args.out / 'cloak_0_carrier.blend'
    core.frame(1.)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
    record = copy.deepcopy(old)
    record.update(prepared_source_sha256=stage_sha, scope_receipt_sha256=core.sha(args.scope),
        carrier_scene_sha256=core.sha(target), original_native_bake_reused=True,
        original_native_pass=str(args.original), original_native_pass_sha256=core.sha(args.original / 'pass.json'),
        original_cache_scene_unchanged=True,
        carry_proof=dict(only_edit='11 mantle mass/collision exclusion group entries removed',
            mantle_not_a_cloak_target=True, all_candidate_original_assets_match=True,
            bank_bones_carrier_gate_byte_identical=True, smoke_readback=errors,
            full_output_gate='Inherited unchanged1921-phase K actual carrier proof; not rerun',
            full_input_scope='Fresh1921-phase L input verification'))
    core.dump(args.out / 'pass.json', record)
    print('R27 EXACT PRIOR ATTACK CLOAK CARRIED; MANTLE OUTPUT NOT YET BAKED', flush=True)


if __name__ == '__main__':
    main()

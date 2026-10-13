"""Freeze diagnostic recipes now; native completion is bound separately later."""
from pathlib import Path
import ast
import datetime
import shutil
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import media_common as c


def main():
    dependencies = c.check_dependencies()
    runtime = c.check_package_runtime()
    c.check_executables(blender=True)
    provenance = c.read_json(c.OWN / 'PORT_PROVENANCE.json')
    upstream_freeze = Path(provenance['upstream_freeze']['path'])
    c.require(c.sha(upstream_freeze) == provenance['upstream_freeze']['sha256'], 'Frozen upstream receipt changed')
    for name, digest in provenance['upstream_production_recipes'].items():
        c.require(c.sha(upstream_freeze.parent / name) == digest, 'Frozen upstream bytes changed: ' + name)
    for path in c.OWN.glob('*.py'):
        ast.parse(path.read_text(), filename=str(path))
    c.require(c.sha(c.NATIVE_FREEZE) == c.NATIVE_FREEZE_SHA256, 'Fold002 native freeze changed')
    native = c.read_json(c.NATIVE_FREEZE)
    for path, digest in native['dependencies'].items():
        c.require(c.sha(path) == digest, 'Native dependency changed before media freeze')
    c.require(c.sha(native['source']) == c.ACTOR_SHA256 == native['source_sha256'], 'Arm V2 source changed')
    c.require(c.sha(native['input']) == native['input_sha256'] and c.sha(native['input_gate']) == native['input_gate_sha256'], 'Actual pattern/gate changed')
    c.require(native['mass_scale'] == 4 and native['warmup'] == 120 and native['final_step'] == 600, 'Wrong bounded trial')
    c.require(c.sha(c.BASELINE_SETUP) == c.BASELINE_SETUP_SHA256, 'Frozen mass4 baseline setup changed')
    sys.path.insert(0, str(c.OWN.parent))
    import mass_recipe_guard
    baseline_dependencies = mass_recipe_guard.dependencies(c.OWN.parent)
    c.require(all(native['dependencies'].get(path) == digest for path, digest in baseline_dependencies.items()), 'Restored baseline proof dependency omitted')
    native_recipe = (c.OWN.parent / 'build_pattern_fold_trial.py').read_text()
    c.require(native_recipe.count('cs.bending_damping=.002;') == 1 and
              native_recipe.replace('cs.bending_damping=.002;', 'cs.bending_damping=.02;') ==
              (c.OWN.parent / 'build_pattern_mass_trial.py').read_text(), 'Fold-only inverse recipe parity failed')
    c.owned_root(c.BANK_ROOT).mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(c.BANK_ROOT).free
    c.require(free > 100_000_000, 'Insufficient owned D: space for three stills')
    record = {'schema': 'R38 fold002 diagnostic-only media recipe freeze v1',
              'created_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'status': 'RECIPE FROZEN BEFORE PIXELS; ACTUAL COMPLETED NATIVE BINDING REQUIRED',
              'production_recipes': c.recipe_hashes(), 'dependencies': dependencies, 'package_runtime': runtime,
              'readme_sha256': c.sha(c.OWN / 'README.md'),
              'preparation_helpers_sha256': {name: c.sha(c.OWN / name) for name in ('prepare_port.py', 'freeze_recipe.py')},
              'upstream_provenance_sha256': c.sha(c.OWN / 'PORT_PROVENANCE.json'),
              'native_dispatch_freeze': str(c.NATIVE_FREEZE), 'native_dispatch_freeze_sha256': c.NATIVE_FREEZE_SHA256,
              'intended_candidate': str(c.CANDIDATE), 'native_binding_before_pixels': str(c.NATIVE_BINDING),
              'actor_source_sha256': c.ACTOR_SHA256, 'pattern_input_sha256': native['input_sha256'],
              'baseline_setup_sha256': c.BASELINE_SETUP_SHA256,
              'changed_solver_parameter': {'parent': 'mass4_v1', 'bending_damping_old': .02, 'bending_damping_new': .002},
              'baseline_proof_dependencies_restored': len(baseline_dependencies),
              'inverse_exact_native_recipe_parity_verified': True,
              'runtime_executable_sha256': {'Blender4.4': c.BLENDER_SHA256},
              'diagnostics': {'rear': 240, 'right_side': 240, 'rear_quarter': 300,
                              'dimensions': list(c.STILL_SIZE), 'cycles_samples': 16, 'full_bank_allowed': False},
              'saved_scene_opening_observation_required': ['use_gravity', 'gravity', 'render.frame_map_old', 'render.frame_map_new'],
              'pixel_guard_sha256': c.sha(c.OWN / 'pixel_guard.py'),
              'preimage_check_coverage': 'Actual runtime/dependencies/source/input/gate/native freeze and baseline setup hashes; unchanged upstream modules; Python AST syntax. Completed native data binding and actual saved actor/replay/UV/material/pixel checks are pending until candidate exists.',
              'storage': {'estimated_three_stills_receipts_upper_bound_bytes': 20_000_000, 'D_free_bytes': free},
              'limits': 'Three diagnostic stills only. No complete motion, contact, loop/naturalness/author acceptance or physical mass calibration claim. No native solve/save, model/source changes, Downloads scratch or game/Desktop.'}
    c.write_new_json(c.OWN / 'FREEZE.json', record)
    print('Fold002 diagnostic recipe FINAL FREEZE', c.sha(c.OWN / 'FREEZE.json'), flush=True)
    print('Production modules', c.recipe_hashes(), flush=True)


if __name__ == '__main__':
    main()

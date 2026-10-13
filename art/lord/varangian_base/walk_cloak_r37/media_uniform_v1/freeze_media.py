"""One-time explicit selected uniform media freeze; no native save/render/solve."""
from datetime import datetime, timezone
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import media_common as c

EXPECTED = {
    'Lord_R37_Cloaked_Walk.blend': 'cf2dbb7905a9c83be2d3a02f9ea6a91116cf0ad6ae6500388718d7589be1a092',
    'build.json': 'ecd9888f7fd4eed44d1c4b08278473429d6be72492cc7a520edc583c3f07465e',
    'setup.json': '5675f443c21de5058e3b81f863e6a95a4a545a2026f07ead7c49d61c8aab3e26',
    'native_samples.npz': '941a2ce7ea8dca850310ffb74b31c27b3d4b35c77ea88e38699ed40baae2a2a6',
}
for name, digest in EXPECTED.items():
    c.require(c.sha(c.CANDIDATE.parent / name) == digest, 'Selected native input changed: ' + name)
native_recipe = c.OWN.parent / 'build_native_uniform.py'
c.require(c.sha(native_recipe) == 'bbe1db7f4c82cd44397ca56c88ae2bb93d26de38d2d5ee2a646aeb177adcdd96',
          'Selected uniform native recipe changed')
input_freeze = c.OWN.parent / 'uniform_input_v1/INPUT_FREEZE.json'
c.require(c.sha(input_freeze) == '2614e0f867bf41c0396fae75ea2409347f316c8e158c7eb1d3c82265180cc0c4',
          'Frozen uniform input authority changed')
inputs = c.candidate_inputs(c.CANDIDATE)
c.require(inputs['native_steps'] == 961 and inputs['native_review_frames'] == [840, 960],
          'Selected raw uniform review window differs')
c.require(inputs['native_profile']['physical_grid'] == [88, 37]
          and inputs['native_profile']['physical_upper_intervals'] == 18
          and inputs['native_profile']['physical_lower_intervals'] == 69
          and inputs['native_profile']['recipe_sha256'] == c.sha(native_recipe),
          'Wrong actual selected physical sampling/native recipe')
c.require(inputs['native_profile']['input_sha256'] == 'ec0f9e65202df47ae39ec071723ed5028d44d6b8747189948f1838469979913f',
          'Frozen same-surface input changed')
dependencies, runtime = c.check_dependencies(), c.check_package_runtime()
c.check_executables(blender=True)
c.check_executables()
old = c.OWN.parent.parent / 'walk_cloak_r36/media_bilinear_fixed_v1'
old_freeze = c.read_json(old / 'FREEZE.json')
for name, digest in old_freeze['production_recipes'].items():
    c.require(c.sha(old / name) == digest, 'Old R36 frozen production changed: ' + name)
pixel_proof = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r36/pixel_guard_dense18_v1/BLENDER_PIXEL_GUARD.json')
c.require(c.sha(pixel_proof) == '00839b3e186c3f51b028d2b2ecd25b1950f00f0502c532435e4b6fb0fd6b41cb',
          'Unchanged actual Blender pixel guard evidence changed')
for name in ('pixel_guard.py', 'video_io.py'):
    c.require(c.sha(c.OWN / name) == c.sha(old / name), 'Inherited invariant module changed: ' + name)
freeze = {
    'schema': 'R37 uniform selected media FINAL FREEZE v1',
    'created_utc': datetime.now(timezone.utc).isoformat(),
    'status': 'FINAL FREEZE: no production/comparison recipe edits after this receipt or dispatch',
    'production_recipe_count': 8, 'production_recipes': c.recipe_hashes(),
    'comparison_recipe': {'path': str(c.OWN / 'compare_side.py'), 'sha256': c.sha(c.OWN / 'compare_side.py')},
    'freeze_script_sha256': c.sha(Path(__file__)), 'readme_sha256': c.sha(c.OWN / 'README.md'),
    'upstream_R36_freeze_sha256': c.sha(old / 'FREEZE.json'),
    'native_recipe': {'path': str(native_recipe), 'sha256': c.sha(native_recipe)},
    'uniform_input_freeze': {'path': str(input_freeze), 'sha256': c.sha(input_freeze)},
    'native_inputs': inputs, 'dependencies': dependencies, 'package_runtime': runtime,
    'runtime_executables': {'Blender': c.BLENDER_SHA256, 'ffmpeg': c.FF_SHA256, 'ffprobe': c.PROBE_SHA256},
    'unchanged_actual_Blender_pixel_guard_proof': {'path': str(pixel_proof), 'sha256': c.sha(pixel_proof)},
    'unchanged_modules': ['pixel_guard.py', 'video_io.py'],
    'defaults': {'source_root': str(c.ROOT), 'bank_root': str(c.owned_root(c.BANK_ROOT)),
                 'out': str(c.owned_out(c.OUT)), 'candidate': str(c.CANDIDATE),
                 'full_bank': 'media_uniform_v1', 'diagnostic_bank': 'media_uniform_v1_diagnostics',
                 'vertices': c.NATIVE_VERTICES, 'quads': c.NATIVE_QUADS,
                 'fixed_triangles': c.NATIVE_QUADS * 2, 'pins': c.NATIVE_PINS,
                 'frame_count_per_view': c.FRAME_COUNT, 'fps': c.FPS,
                 'duration_seconds': c.SECONDS, 'size': list(c.SIZE), 'still_size': list(c.STILL_SIZE),
                 'frame_samples': 8, 'still_samples': 16},
    'dispatch_scope': 'Root initially authorized only matched rear/side scene330 and rear-quarter scene282 diagnostics. Full bank requires separate root visual-review dispatch.',
    'actual_preflight': 'Selected candidate/build/setup/raw/actor/input hashes verified; exact finite961 raw samples and840..960 slice, all961 recorded fixed connectivity digests and loop receipt validated; frozen checker and all dependency/runtime hashes pass. No native save/render/simulation performed by this freeze.',
    'limits': 'Saved integer121/half120 replay connectivity and appearance render checks still pending. Independent original preservation/static/shell contacts and motion review are separate. Raw wrap48.217826mm remains OPEN; no synthetic closure, sprites/install or author acceptance.',
}
c.write_new_json(c.OWN / 'FREEZE.json', freeze)
print('FINAL MEDIA FREEZE', c.sha(c.OWN / 'FREEZE.json'), flush=True)
print('COMPLETE ACTUAL SELECTED INPUT PREFLIGHT; R36 FROZEN BYTES INTACT; DIAGNOSTICS ONLY AUTHORIZED', flush=True)

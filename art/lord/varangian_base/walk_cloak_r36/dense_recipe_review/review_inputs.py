"""Pure recorded-array review; never invokes Blender or alters source recipes."""
import hashlib
import json
from pathlib import Path
import numpy as np

OWN = Path(__file__).parent
RECIPES = OWN.parent
EXTERNAL = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r36')
SOURCE_SHA = '5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4'
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
source_root = EXTERNAL/'input_v2'
source_fit = json.loads((source_root/'fit.json').read_text())
assert source_fit['source_sha256'] == SOURCE_SHA
assert source_fit['input_sha256'] == sha(source_root/'input.npz')
with np.load(source_root/'input.npz') as source:
    old = source['uv'].copy().reshape(28, 36, 4, 2)
assert np.array_equal(old[:-1, :, 3], old[1:, :, 0])
assert np.array_equal(old[:-1, :, 2], old[1:, :, 1])
assert np.array_equal(old[:, :-1, 1], old[:, 1:, 0])
assert np.array_equal(old[:, :-1, 2], old[:, 1:, 3])
# Independent edge-node sampling of original per-face four-corner UVs.
edges = np.concatenate([old[:1, :, 0:2, :], old[:, :, [3, 2], :]], axis=0)
def sample(row, right):
    cell = min(int(np.floor(row)), 27)
    weight = row - cell
    return ((1-weight)*edges[cell, :, int(right), :]
            + weight*edges[cell+1, :, int(right), :])

observations = []
for intervals, name, suffix in [(12, 'input_dense_v1', 'dense'), (18, 'input_dense18_v1', 'dense18')]:
    root = EXTERNAL/name
    fit = json.loads((root/'fit.json').read_text())
    assert fit['source_sha256'] == SOURCE_SHA
    assert sha(root/'input.npz') == fit['input_sha256']
    with np.load(root/'input.npz') as data:
        shapes = {name: list(data[name].shape) for name in ['positions', 'faces', 'triangles', 'uv']}
        rows = intervals + 23 + 1
        assert data['positions'].shape == (rows*37, 3)
        assert data['faces'].shape == ((rows-1)*36, 4)
        assert data['triangles'].shape == ((rows-1)*36*2, 3)
        assert data['uv'].shape == ((rows-1)*36*4, 2)
        assert data['pins'].tolist() == [0, 1, 17, 18, 19, 20, 35, 36]
        actual = data['uv'].copy().reshape(rows-1, 36, 4, 2)
    expected_upper = np.stack([
        np.stack([sample(5*r/intervals, False), sample(5*r/intervals, True),
                  sample(5*(r+1)/intervals, True), sample(5*(r+1)/intervals, False)], axis=1)
        for r in range(intervals)])
    lower_exact = np.array_equal(actual[intervals:], old[5:])
    upper_native_exact = np.array_equal(actual[:intervals].astype(np.float32), expected_upper.astype(np.float32))
    assert lower_exact and upper_native_exact
    observations.append({
        'input': str(root), 'upper_intervals': intervals, 'lower_intervals': 23,
        'source_sha256': fit['source_sha256'], 'input_sha256': fit['input_sha256'],
        'fit_receipt_sha256': sha(root/'fit.json'), 'array_shapes': shapes,
        'lower23_original_four_corner_UV': 'EXACT',
        'lower23_maximum_UV_error': float(np.abs(actual[intervals:]-old[5:]).max()),
        'upper_independent_piecewise_sampling_native_float32': 'EXACT',
        'upper_maximum_float64_UV_error': float(np.abs(actual[:intervals]-expected_upper).max()),
        'executed_prepare_recipe_sha256': fit['recipe_sha256'],
        'executed_fit_recipe_sha256': fit['fit_recipe_sha256'],
        'current_recipe_sha256': {name: sha(RECIPES/name) for name in [
            'prepare_input_'+suffix+'.py', 'fit_pattern_'+suffix+'.py', 'build_native_'+suffix+'.py']}})

build_state = {}
for name in ['build_native_dense.py', 'build_native_dense18.py']:
    text = (RECIPES/name).read_text()
    cap_index = text.index('if time.monotonic()-start>=1200:')
    pin_index = text.index('pin_error=float(')
    cycle_index = text.index('if f and f%120==0:')
    build_state[name] = {
        'recipe_sha256': sha(RECIPES/name),
        'cap_after_pin_verification': cap_index > pin_index,
        'cap_after_completed_cycle_bookkeeping': cap_index > cycle_index,
        'observed_source_restore': 'Reopens immutable R34 source and compares all121 integer actor phase hashes before replay save',
        'observed_replay_fidelity': 'Selected121 raw native coordinates saved unchanged; no projected, filtered or invented closure samples',
        'normal_cap_selection': 'Latest complete multiple120 cycle retained; incomplete trailing samples excluded from replay',
        'review_limits': 'Static recipe inspection only; no new solver, saved native, contacts or visual acceptance tested'}

report = {
    'status': 'PASS ACTUAL DENSE12/DENSE18 UV ARRAY REVIEW; NATIVE/PHYSICS/CONTACT/VISUAL ACCEPTANCE PENDING',
    'source_sha256': SOURCE_SHA, 'source_uv_capture': str(source_root/'input.npz'),
    'source_uv_capture_sha256': sha(source_root/'input.npz'),
    'original_rows_columns': [29, 37],
    'original_row_and_column_UV_edges': 'EXACT COINCIDENCE; NO ACTUAL SOURCE SEAM SMEARED',
    'observations': observations, 'native_build_observations': build_state,
    'initial_build_gap': 'Cap branch previously preceded periodic pin verification/checkpoint and completed-cycle bookkeeping. Exact-cycle-boundary cap retained samples but omitted endpoint check/diagnostic row.',
    'root_stated_correction': 'Move cap after pin/cycle/periodic checkpoint; verify all8 pins every frame before cap. Current recipe state is recorded above without presuming planned changes are complete.',
    'recovery_scope': 'Frozen recover_recorded.py is explicitly unsupported for dense inputs: old native_v1/input_v2 paths and361x1073x3 assumption. Root will add generic recorded recovery if needed; normal bounded-stop save does not use that old recovery.',
    'native_runs': 0, 'model_changes': 0, 'root_recipe_edits': 0,
    'no_acceptance_claim': 'UV and static-save checks do not establish physical drape, cloth loop closure, collision clearance or author acceptance.'}
target = OWN/'REVIEW.json'
assert not target.exists(), 'Preserve previous review receipt'
target.write_text(json.dumps(report, indent=2), encoding='utf-8')
mirror = EXTERNAL/'dense_recipe_review'
mirror.mkdir(exist_ok=True)
assert not (mirror/target.name).exists()
(mirror/target.name).write_bytes(target.read_bytes())
print(json.dumps(report, indent=2))

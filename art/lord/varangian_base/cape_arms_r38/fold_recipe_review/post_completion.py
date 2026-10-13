"""Bind actual completed fold evidence; no Blender, native writes or filtering."""
from pathlib import Path
import datetime
import hashlib
import json
import numpy as np

OWN = Path(__file__).resolve().parent
ROOT = Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38')
NATIVE = ROOT / 'pattern_fold002_v1'
PARENT = ROOT / 'pattern_mass4_v1'
DISPATCH = ROOT / 'dispatch_fold002_v1'


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def main():
    output = OWN / 'POST_COMPLETION_SUPPLEMENT.json'
    assert not output.exists(), 'Receipts are immutable'
    during = read(OWN / 'DURING_REVIEW.json')
    after = read(OWN / 'AFTER_REVIEW.json')
    assert sha(OWN / 'DURING_REVIEW.json') == '233f97d8760b1cf31b2278fce15eb5e0f58ec407763df60903cd0cdb683fb23d'
    assert sha(OWN / 'AFTER_REVIEW.json') == 'f248f54c89b60880b2f18f7a335e259157ba6b71d06698dafcffdbb6da4bc4d1'
    assert during['before_signatures'] == after['before_signatures']
    assert during['current_fold_dependencies_exact'] == after['current_fold_dependencies_exact']
    assert during['actual_setup'] == after['actual_setup']
    assert after['inverse_single_substitution_text_exact'] and after['inverse_AST_exact']
    checked = dict(after['after_signatures'])
    checked.update(after['current_fold_dependencies_exact'])
    for path, expected in checked.items():
        assert sha(path) == expected, ('Evidence drift', path)
    build = read(NATIVE / 'build.json')
    setup = read(NATIVE / 'setup.json')
    completed = read(DISPATCH / 'COMPLETED.json')
    freeze = read(DISPATCH / 'FREEZE.json')
    assert completed['pid'] == 8672 and completed['exit_code'] == 0
    assert build['recipe_sha256'] == '6ff963adeccbdd221057876f7689df7e32e8e9877974d55555e260c35cd8167f'
    assert build['freeze_sha256'] == completed['freeze_sha256'] == '9cf3841209426dc788ffff1bc6950eaeb748ca01177b74d2f2758b6891a2bd43'
    assert sha(build['candidate']) == build['candidate_sha256'] == 'e19f0566d7da387d71f833be6d0397e2ab82d3190130e52480dd9702efaf5b53'
    assert sha(NATIVE / 'native_samples.npz') == build['native_samples_sha256'] == '7008361136f0c5975f4727f6a64ee9afe861becd0c3fa51b7abbbaf1afdb632a'
    assert sha(build['source']) == build['source_sha256'] == freeze['source_sha256']
    assert build['native_steps'] == 481 and build['selected'] == [360, 480]
    assert build['synthetic_closure'] is False
    assert sha(NATIVE / 'source_actor_phases.json') == build['actor_source_sha256']
    assert sha(NATIVE / 'source_actor_phases.json') == sha(PARENT / 'source_actor_phases.json')
    actor = read(NATIVE / 'source_actor_phases.json')
    assert actor['source_sha256'] == build['source_sha256']
    assert actor['frames'] == list(range(240, 361)) and len(actor['hashes']) == 121
    assert actor['maximum_surface_cycle_seam_m'] < actor['limit_m'] == 1e-5
    raw_hash_before = sha(NATIVE / 'native_samples.npz')
    with np.load(NATIVE / 'native_samples.npz', allow_pickle=False) as raw:
        assert raw['positions'].shape == (481, 1413, 3)
        assert np.isfinite(raw['positions']).all()
        assert np.array_equal(raw['frames'], np.arange(481))
        assert np.array_equal(raw['binding_phase'], np.array(setup['binding_clock'])[:481])
        assert np.array_equal(raw['review_positions'], raw['positions'][360:481])
        assert len(raw['pins']) == 8 and np.array_equal(raw['pins'], setup['pins'])
        assert len(raw['triangle_connectivity_sha256']) == 481
        assert all(str(x) == build['exact_fixed_triangle_sha256'] for x in raw['triangle_connectivity_sha256'])
        with np.load(freeze['input'], allow_pickle=False) as pattern:
            assert np.array_equal(raw['faces'], pattern['faces'])
            assert np.array_equal(raw['triangles'], pattern['triangles'])
            assert np.array_equal(raw['pins'], pattern['pins'])
            phases = raw['binding_phase']
            pin_error = np.linalg.norm(raw['positions'][:, raw['pins']] - pattern['targets'][phases], axis=2)
            assert pin_error.max() < .0001
        seam = np.linalg.norm(raw['positions'][360] - raw['positions'][480], axis=1)
        max_seam = float(seam.max())
        rms_seam = float(np.sqrt(np.mean(seam ** 2)))
        assert max_seam == build['loop_max_m'] and rms_seam == build['loop_rms_m']
        assert max_seam < .012 and rms_seam < .004
        step_max = float(np.linalg.norm(np.diff(raw['positions'], axis=0), axis=2).max())
        assert step_max < .15
        raw_result = {'actual_samples': 481, 'actual_selected': [360, 480],
                      'review_samples': 121, 'exact_actual_contiguous_frames': True,
                      'review_equals_actual_raw_slice': True,
                      'actual_binding_clock_matches_setup_prefix': True,
                      'original_eight_bindings_max_error_m': float(pin_error.max()),
                      'native_faces_triangles_and_pins_equal_input': True,
                      'all_481_actual_oriented_triangle_proofs_match': True,
                      'loop_max_m': max_seam, 'loop_rms_m': rms_seam,
                      'existing_12mm_4mm_selection_limits_met': True,
                      'loop_seam_closed': False, 'synthetic_closure': False,
                      'max_actual_adjacent_step_m': step_max}
    assert sha(NATIVE / 'native_samples.npz') == raw_hash_before
    for path, expected in checked.items():
        assert sha(path) == expected
    receipt = {
        'status': 'PASS_COMPLETED_FOLD_DERIVATION_AND_ACTUAL_EVIDENCE_BINDING',
        'collection_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'consumer_sha256': sha(__file__), 'during_review_sha256': sha(OWN / 'DURING_REVIEW.json'),
        'after_review_sha256': sha(OWN / 'AFTER_REVIEW.json'),
        'source_recipe_dependency_and_recorded_setup_during_after_exact': True,
        'original_mass_guard_omission_remains_historical': True,
        'restored_fit_evidence_hashes_exact_after_completion': True,
        'rechecked_dependency_and_record_signatures': checked,
        'output_signatures': {str(p): sha(p) for p in [NATIVE / 'build.json', NATIVE / 'setup.json',
                              NATIVE / 'source_actor_phases.json', NATIVE / 'native_samples.npz',
                              Path(build['candidate']), DISPATCH / 'COMPLETED.json']},
        'source_actor_phase_receipt_byte_exact_parent': True,
        'actual_source_actor_frames': [240, 360], 'native': raw_result,
        'completion': completed,
        'coverage_limit': 'Read-only recipe, frozen evidence, saved bytes, actual raw clock/bindings/connectivity and source-phase receipts. Does not inspect saved Blender actor geometry or establish equipped contacts, natural cloth motion, pixel quality or author acceptance. No raw duplication/filtering, source/native modification, Blender job or process control.'}
    output.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': receipt['status'], 'receipt': str(output), 'sha256': sha(output),
                      'native': raw_result, 'exit_code': completed['exit_code']}, indent=2))


if __name__ == '__main__':
    main()

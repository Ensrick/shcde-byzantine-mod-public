"""Report-only aggregation of completed immutable saved audit receipts."""
import hashlib
import json
from pathlib import Path

OWN = Path(__file__).resolve().parent.parent
EXTERNAL = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r37/attachment_review')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    focused_path = EXTERNAL / 'uniform_saved_v1/audit.json'
    static_path = EXTERNAL / 'uniform_static_v1/STATIC_AUDIT.json'
    focused, static = json.loads(focused_path.read_text()), json.loads(static_path.read_text())
    expected = 'cf2dbb7905a9c83be2d3a02f9ea6a91116cf0ad6ae6500388718d7589be1a092'
    assert focused['candidate_sha256'] == static['candidate_sha256'] == expected
    assert focused['contacts']['status'] == 'PASS' and focused['contacts']['total_pairs'] == 0
    assert static['status'] == 'ALL ORIGINAL CAPTURED STATIC FIELDS EXACT'
    freeze = json.loads((OWN / 'AUDIT_FREEZE.json').read_text())
    assert all(sha(OWN / name) == expected_sha for name, expected_sha in freeze['files'].items())
    assert all(sha(path) == expected_sha for path, expected_sha in freeze['immutable_dependencies'].items())
    assert all(sha(path) == expected_sha for path, expected_sha in freeze['original_authorities'].items())
    assert sha(focused['candidate']) == expected
    native = Path(focused['candidate']).parent
    assert sha(native / 'build.json') == freeze['build_sha256']
    assert sha(native / 'setup.json') == freeze['setup_sha256']
    assert sha(native / 'native_samples.npz') == freeze['native_samples_sha256']
    result = {
        'status': 'ORIGINAL MOTION/RAW REPLAY/ACTUAL SAMPLED SHELL/FULL CAPTURED ORIGINAL STATIC PASS; LOOP OPEN; AUTHOR PENDING',
        'candidate': focused['candidate'], 'candidate_sha256': expected,
        'source_sha256': focused['source_sha256'], 'build_sha256': focused['build_sha256'],
        'setup_sha256': focused['setup_sha256'], 'input_sha256': focused['input_sha256'],
        'native_samples_sha256': freeze['native_samples_sha256'],
        'audit_freeze_sha256': sha(OWN / 'AUDIT_FREEZE.json'),
        'frozen_drivers_dependencies_and_native_bundle_unchanged_after_jobs': True,
        'jobs': {
            'focused': {'process_id': focused['process_id'], 'exec_session': 91171, 'exit_code': 0,
                        'elapsed_seconds': focused['elapsed_seconds'], 'threads': 2,
                        'external_cap_seconds': 600, 'log_tag': 'lord-r37-uniform-focused-v1'},
            'static': {'process_id': static['process_id'], 'exec_session': 8240, 'exit_code': 0,
                       'elapsed_seconds': static['elapsed_seconds'], 'threads': 2,
                       'external_cap_seconds': 600, 'log_tag': 'lord-r37-uniform-static-v1'}},
        'original_actor': focused['actor_motion'], 'fitted_rest': focused['fitted_rest_preservation'],
        'fixed_triangulation': focused['fixed_triangulation'], 'replay': focused['replay'],
        'contacts': {'integer_phases': 121, 'targets': 34, 'actual_vertices': 6512,
                     'actual_triangles': 13020, 'fixed_sheet_triangles': 12528,
                     'rim_triangles': 492, 'solidify_thickness_m': .002,
                     'total_crossing_pairs': 0, 'contact_exemptions': [],
                     'limits': 'Integer sampled equipped triangle crossings only; no half/continuous/self-contact, coplanar or containment certificate.'},
        'original_static': {
            'status': static['status'],
            'native_typed_digest': static['original_native_state']['actual_typed_digest'],
            'supplemental_typed_digest': static['original_supplemental_controls']['actual_typed_digest'],
            'native_coverage': static['source_native_coverage'],
            'supplemental_coverage': static['source_compact_coverage'],
            'new_garment_ids_excluded': static['addition'],
            'scene_restored_in_memory': static['scene_restored_in_memory'], 'limits': static['limits']},
        'receipts': {str(path): sha(path) for path in (
            focused_path, static_path, EXTERNAL / 'uniform_saved_v1/contacts_actual121.jsonl',
            EXTERNAL / 'uniform_saved_v1/preservation_replay.json')},
        'native_solves': 0, 'native_saves': 0, 'source_recaptures': 0,
        'render_jobs': 0, 'game_operations': 0,
        'aggregation_recipe_sha256': sha(__file__),
        'limits': 'Numerical captured preservation/replay/contact evidence only. Perceived weight/naturalness, author acceptance, loop closure, all possible Blender fields, half/continuous body contacts, self-contact, coplanar/inside-volume containment and other actions unproved.'}
    with (OWN / 'RESULTS.json').open('x', encoding='utf-8', newline='\n') as output:
        output.write(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'status': result['status'], 'results_sha256': sha(OWN / 'RESULTS.json'),
                      'findings_sha256': sha(OWN / 'RESULTS.md')}, indent=2))


if __name__ == '__main__':
    main()

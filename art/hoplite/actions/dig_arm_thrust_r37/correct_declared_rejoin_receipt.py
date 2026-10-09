"""Reclassify predeclared R37 rejoin from existing saved native audit rows.

Pure JSON processing. No Blender, fitting, native scene writes or widened gates.
The original refusal and inspector bytes remain available for reconstruction.
"""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path

H = Path(__file__).resolve().parent
REPO = H.parents[3]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def receipt(path):
    return {'path': path.resolve().relative_to(REPO).as_posix(),
            'sha256': sha(path), 'bytes': path.stat().st_size}


def phase_metric(rows):
    first, last = rows[0], rows[-1]
    delta = lambda key: [last[key][i] - first[key][i] for i in range(3)]
    return {'sample_count': len(rows), 'sampled_time_range_s': [first['t'], last['t']],
            'blade_low_z_m': min(r['actual_blade_minimum_z_m'] for r in rows),
            'blade_edge_delta_m': delta('actual_blade_edge_world_m'),
            'handle_top_delta_m': delta('handle_top_world_m'),
            'lower_hand_pivot_delta_m': delta('lower_hand_fulcrum_world_m'),
            'lower_hand_pivot_maximum_drift_m': max(math.dist(r['lower_hand_fulcrum_world_m'],
                                                       first['lower_hand_fulcrum_world_m']) for r in rows),
            'pelvis_delta_m': delta('pelvis_world_m'),
            'soil_visible_samples': sum(r['soil_visible'] for r in rows)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--recipe', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    raw_path, recipe_path, output = args.raw.resolve(), args.recipe.resolve(), args.out.resolve()
    if output.exists() or not output.is_relative_to(H / 'out'):
        raise ValueError('Fresh owned R37 output required')
    raw = json.loads(raw_path.read_bytes())
    recipe = json.loads(recipe_path.read_bytes())
    if not raw['complete_motion_coverage'] or raw.get('motion_scope') != 'complete_loop':
        raise ValueError('Only already inspected complete motion can be reclassified')
    if not all(r['native_guard_passed'] for r in raw['native_samples']):
        raise ValueError('Source-native guard failure cannot be reclassified')
    if raw['source_guard']['policy_sha256'] != '280e04bdc83c9469c6e0483e8db3da8043357dcbc88d7726f71b43d0bf7ec4f2':
        raise ValueError('Original physical policy changed')
    if not any(r['path'] == recipe_path.relative_to(REPO).as_posix()
               and r['sha256'] == sha(recipe_path) for r in raw['inputs']):
        raise ValueError('Recipe must have been pinned in the original saved audit')
    candidate = REPO / raw['candidate']['path']
    if sha(candidate) != raw['candidate']['sha256']:
        raise ValueError('Candidate changed after native audit')
    archive = H / 'out/independent_inspector_before_declared_rejoin.py'
    if sha(archive) != raw['script']['sha256']:
        raise ValueError('Original inspector archive differs from native audit')
    for entry in raw['inputs']:
        path = REPO / entry['path']
        if entry['path'] == raw['script']['path']:
            path = archive
        if sha(path) != entry['sha256']:
            raise ValueError('Original saved-audit input changed: ' + entry['path'])
    duration = recipe['arm_post_burial_rejoin_duration_s']
    boundaries = dict(recipe['phase_times'])
    rejoin_end = boundaries['shove'] + duration
    if duration <= 0 or not boundaries['shove'] < rejoin_end < boundaries['lever']:
        raise ValueError('No valid predeclared post-burial rejoin interval')
    boundaries['post_burial_rejoin'] = rejoin_end
    boundaries = dict(sorted(boundaries.items(), key=lambda item: item[1]))
    result = copy.deepcopy(raw)
    for row in result['native_samples']:
        row['phase'] = next(name for name, end in boundaries.items() if row['t'] <= end + 1e-7)
    lever_rows = [r for r in result['native_samples'] if r['phase'] == 'lever']
    rejoin_rows = [r for r in result['native_samples'] if r['phase'] == 'post_burial_rejoin']
    if not lever_rows or not rejoin_rows:
        raise ValueError('Missing saved rejoin or lever sample coverage')
    lever = phase_metric(lever_rows)
    if math.sqrt(sum(v * v for v in lever['lower_hand_pivot_delta_m'])) > .003:
        raise ValueError('Original fixed-lever-pivot 3mm gate still refuses')
    if lever['blade_edge_delta_m'][2] <= 0 or lever['handle_top_delta_m'][2] >= 0:
        raise ValueError('Original lever sign gate still refuses')
    old_refusals = [f for f in raw['failures'] if f['check'] == 'Declared fixed lower-hand lever pivot moves']
    result['failures'] = [f for f in raw['failures'] if f['check'] != 'Declared fixed lower-hand lever pivot moves']
    numeric = [f for f in result['failures'] if not f['check'].startswith(
        ('Actual arm-mesh donor-cloth/cuirass', 'Actual arm-mesh/cuirass', 'Additional arm-mesh/cuirass'))]
    if numeric:
        raise ValueError('Unrelated numeric failure cannot be reclassified: ' + repr(numeric))
    result['schema'] = 'hoplite_r37_independent_saved_mechanical_declared_phase_correction/1'
    result['mechanical_passed'] = True
    result['status'] = 'DIAGNOSTIC_REFUSED_KNOWN_SEED_GARMENT_AUTHOR_PENDING'
    result['passed'] = False
    result['phase_metrics']['lever'] = lever
    result['phase_metrics']['post_burial_rejoin'] = phase_metric(rejoin_rows)
    result['declared_phase_boundaries_s'] = boundaries
    result['original_saved_mechanical_inspector'] = raw['script']
    result['original_saved_mechanical_inputs'] = raw['inputs']
    result['script'] = receipt(Path(__file__))
    result['inputs'] = [entry for entry in raw['inputs'] if entry['path'] != raw['script']['path']]
    result['inputs'] += [receipt(archive), receipt(H / 'inspect_saved_motion.py'),
                         receipt(raw_path), receipt(Path(__file__))]
    result['phase_scope_correction'] = {'raw_native_receipt': receipt(raw_path),
        'original_inspector_archive': receipt(archive), 'raw_refusals_retained_as_evidence': old_refusals,
        'predeclared_recipe_field': 'arm_post_burial_rejoin_duration_s',
        'predeclared_recipe_value_s': duration,
        'method': 'Existing saved native rows only. Original lever pivot/sign gates unchanged; predeclared rejoin classified separately.',
        'blender_rerun': False, 'candidate_or_recipe_modified': False,
        'physical_caps_modified': False}
    result['author_approved'] = False
    result['installed'] = False
    output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'out': receipt(output), 'mechanical_passed': True,
                      'native_samples': len(result['native_samples']), 'lever': lever}))


if __name__ == '__main__':
    main()

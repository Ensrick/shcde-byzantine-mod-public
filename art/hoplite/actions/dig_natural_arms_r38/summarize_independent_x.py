"""Compact read-only classification of the two frozen final-X audit receipts.

This does not open Blender, change a scene, rerun a guard, or waive a refusal.
The original detailed receipts remain the authority for every sampled frame.
"""
import hashlib
import json
from pathlib import Path

H = Path(__file__).resolve().parent
REPO = H.parents[3]
OUT = H / 'out'
KINDS = ('crossing', 'coplanar_overlap', 'touching', 'degenerate')


def receipt(path):
    return {'path': path.relative_to(REPO).as_posix(),
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'bytes': path.stat().st_size}


def ranges(frames):
    frames = sorted(set(frames))
    out = []
    for frame in frames:
        if out and frame == out[-1][1] + 1:
            out[-1][1] = frame
        else:
            out.append([frame, frame])
    return out


def series(rows, get):
    data = [(r['frame'], get(r)) for r in rows]
    present = [f for f, value in data if value]
    worst = max(data, key=lambda x: x[1])
    return {'nonzero_frame_count': len(present), 'ranges': ranges(present),
            'maximum': worst[1], 'first_worst_frame': worst[0]}


def main():
    mechanical_path = OUT / 'independent_x_mechanical.json'
    geometry_path = OUT / 'independent_x_geometry.json'
    output_path = OUT / 'independent_x_summary.json'
    if output_path.exists():
        raise FileExistsError('Independent final summary must not overwrite an existing receipt.')
    m = json.loads(mechanical_path.read_text())
    g = json.loads(geometry_path.read_text())
    if m['candidate'] != g['candidate'] or m['script'] != g['script']:
        raise ValueError('Mechanical and surface receipts must inspect the identical frozen scene and code.')
    rows = g['actual_equipped_geometry_samples']
    native = m['native_samples']
    if [r['frame'] for r in rows] != list(range(1, 296)) or len(native) != 589:
        raise ValueError('Final X requires every native half frame and every full-frame actual surface.')
    if m['inputs'] != g['inputs'] or not m['mechanical_passed'] or not m['complete_motion_coverage']:
        raise ValueError('Frozen input pins and complete independent mechanical acceptance are required.')
    inputs_by_path = {r['path']: r for r in m['inputs']}
    recipe_path = H / 'recipe_full_x.json'
    recipe = json.loads(recipe_path.read_text())
    recipe_receipt = receipt(recipe_path)
    if recipe_receipt != inputs_by_path[recipe_receipt['path']]:
        raise ValueError('Recipe changed after the saved audits.')
    speed_key, speed = max(((k, v) for k, v in m['maxima'].items()
                           if k.startswith('native_rotation_speed_deg_s/')),
                          key=lambda kv: kv[1]['value'])
    surfaces = {}
    for s in 'lr':
        select = rows[0]['geometry'][s]['full_arm_shield_selection']
        if select['distal_filter'] or not select['selected_triangles'] or not select['selected_vertices']:
            raise ValueError('FULL-arm nonempty scope is required, not a distal-only substitute.')
        if any(r['geometry'][s]['full_arm_shield_selection'] != select for r in rows):
            raise ValueError('Saved evaluated arm selection changed during the surface sweep.')
        surfaces[s] = {
            'armcoat_source_new_triangle_identities': series(rows, lambda r: len(r['geometry'][s]['new_skin_faces_vs_original'])),
            'armcoat_triangle_identities_beyond_refused_seed': series(rows, lambda r: len(r['geometry'][s]['new_skin_faces_vs_refused_seed'])),
            'distal_armcoat_crossing_pairs': series(rows, lambda r: r['geometry'][s]['coat']['crossing']),
            'distal_arm_shield': {kind: series(rows, lambda r, kind=kind: r['geometry'][s]['shield'][kind]) for kind in KINDS},
            'full_arm_shield': {kind: series(rows, lambda r, kind=kind: r['geometry'][s]['full_arm_shield'][kind]) for kind in KINDS},
            'full_arm_shield_selection': select,
            'conservative_forearm_new_inside_vertex_count': series(rows, lambda r: len(r['forearm_containment'][s]['new_inside_forearm_skin_vertex_ids'])),
            'conservative_forearm_new_inside_centerline_count': series(rows, lambda r: len(r['forearm_containment'][s]['new_inside_centerline_sample_ids'])),
        }
    shieldcoat = {kind: series(rows, lambda r, kind=kind: r['geometry']['shield_cuirass']['narrow_phase'][kind]) for kind in KINDS}
    summaries = [{'check': f['check'], 'sample_count': f['frame_count'],
                  'ranges': ranges(f['frames']), 'first_frame': f['first']['frame']}
                 for f in g['failures']]
    blade_samples = []
    for row in g['blade_left_leg_phase_samples']:
        pairs = row.get('pairs', {})
        blade_samples.append({'frame': row['frame'],
                              'pairs': {name: {k: v for k, v in pair.items() if k != 'selection'}
                                        for name, pair in pairs.items()}})
    phase = m['phase_metrics']
    seam = m['loop_seam']
    summary = {
        'schema': 'hoplite_r38_independent_final_x_summary/1',
        'candidate': m['candidate'], 'recipe': recipe_receipt,
        'reports': {'mechanics': receipt(mechanical_path), 'actual_full_frame_surfaces': receipt(geometry_path),
                    'summary_script': receipt(Path(__file__).resolve()),
                    'prop_only_rebind_proof': receipt(OUT / 'rebind_shield_x.json')},
        'source_guard_policy_sha256': m['source_guard']['policy_sha256'],
        'saved_native': {'fps': m['fps'], 'duration_s': m['duration_s'], 'frame_range': m['saved_frame_range'],
                         'native_full_and_half_samples': len(native), 'native_guard_all_passed': all(r['native_guard_passed'] for r in native),
                         'actual_full_frame_surface_samples': len(rows), 'mechanical_passed': m['mechanical_passed'],
                         'complete_motion_coverage': m['complete_motion_coverage'], 'actual_geometry_passed': g['passed'],
                         'geometry_receipt_mechanical_passed': g['mechanical_passed'],
                         'source_joint_grip_continuity_and_soil_mechanics_passed': g['source_joint_grip_continuity_and_soil_mechanics_passed'],
                         'native_rotation_speed_max_deg_s': speed['value'], 'native_rotation_speed_worst_bone': speed_key.rsplit('/', 1)[1],
                         'native_rotation_speed_worst_frame': speed['frame'], 'native_speed_review_limit_deg_s': 240.001},
        'references': m['reference_roles'],
        'reconstruction_input_manifest': m['inputs'],
        'literal_p14_contact_equivalence_passed': m['literal_p14_contact_equivalence_passed'],
        'literal_p14_contact_discrepancy_diagnostic': m['literal_p14_contact_discrepancy_diagnostic'],
        'role_frame_reference': m['role_frame_reference'],
        'whole_G_matrix_error_max': {s: m['maxima']['complete_' + s + '_grasp_matrix_error'] for s in 'lr'},
        'original_source_foot_matrix_error_max': {s: m['maxima']['source_' + s + '_foot_matrix_error'] for s in 'lr'},
        'knees': {s: {'minimum_flexion_deg': m['minima'][s + '_knee_flexion_deg'],
                       'maximum_flexion_deg': m['maxima'][s + '_knee_flexion_deg'],
                       'minimum_original_signed_plane_alignment': m['minima'][s + '_source_knee_plane_alignment']} for s in 'lr'},
        'shield_stow': {'reference': m['shield_stow_reference'], 'source_validation': m['shield_stow_source_validation'],
                        'declared_fixed_mount_error_max': m['maxima']['declared_shield_mount_matrix_error'],
                        'original_p14_mount_deviation_max_DIAGNOSTIC': m['maxima']['shield_mount_matrix_error'],
                        'original_mount_preserved': m['original_shield_mount_preserved'],
                        'declared_mount_preserved': m['declared_shield_mount_preserved'],
                        'actual_shield_cuirass': shieldcoat},
        'pelvis_z_range_m': [min(r['pelvis_world_m'][2] for r in native), max(r['pelvis_world_m'][2] for r in native)],
        'shove': phase['shove'], 'contact_to_burial_arm_and_body': m['ground_press_metrics'],
        'lever': phase['lever'], 'loaded_lift': phase['lift'],
        'soil': m['soil_metrics'],
        'empty_loop': {'native_maximum_matrix_error': seam['native_maximum_matrix_error'], 'tool_error': seam['tool_error'],
                       'old_first_basis_identity_applied': m['old_first_basis_identity_applied'],
                       'first_soil_visible': native[0]['soil_visible'], 'last_soil_visible': native[-1]['soil_visible'],
                       'maximum_native_seam_rotation_speed_deg_s': max(seam['native_seam_rotation_speed_deg_s'].values())},
        'surfaces': surfaces, 'blade_left_boot_leg_phase_samples': blade_samples,
        'actual_geometry_refusals': summaries,
        'protected_seed_geometry_refusal': m['protected_seed_geometry_refusal'],
        'geometry_material_classification': 'Nine protected-seed added arm-mesh triangle identities are MI_Peasant donor cloth. Additional X contacts remain unclassified; no blanket donor-cloth-only or bare-skin claim. Conservative hull enclosure is retained as a refusal, but alone does not prove a broken joint.',
        'source_caps_or_locked_G_changed': False, 'native_modified_or_saved_by_inspection': False,
        'author_approved': False, 'installed': False,
        'limits': [
            'Numeric mechanical acceptance is separate from natural motion and author approval.',
            'Actual geometry remains refused wherever the detailed original receipt reports contacts; the protected seed is not rebased as clear.',
            'FULL arm/shield scope includes nonempty side-dominant upperarm/lowerarm/hand and padded sleeves without a proximal crop. All three vertices require side-arm summed weight >0.8; mixed-weight torso attachment boundaries remain excluded.',
            'Every full-frame actual surface was checked. Half-frame joint/grip/soil mechanics were checked; half-frame surfaces were not.',
            'Conservative forearm hull enclosure can include concavities. Proximal arm/coat intentional joins and unsampled continuous geometry are not certified.',
            'Shield translation is a separately pinned unapproved prop mount. It does not preserve the literal original p14 mount, nor recalibrate anatomy, rest, fingers or grips.',
            'Literal p14 grasp discrepancy is retained. Locked historical R36 corrected-seed G is the declared contact authority.',
            'Soil and shovel trajectories are measurements; contact-force physics is not asserted.'
        ]
    }
    output_path.write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps({'summary': receipt(output_path), 'mechanical_passed': m['mechanical_passed'],
                      'actual_geometry_passed': g['passed'], 'geometry_refusals': summaries,
                      'full_arm_shield': {s: surfaces[s]['full_arm_shield'] for s in 'lr'},
                      'shield_cuirass': shieldcoat}))


if __name__ == '__main__':
    main()

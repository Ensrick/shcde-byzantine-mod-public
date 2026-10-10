"""Bind the actual R13 native audit and paired publication, keep debt explicit."""
import argparse
import hashlib
import json
from pathlib import Path


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def validate(bake, audit, media):
    expected = bake['candidate_sha256']
    assert audit['candidate_sha256'] == media['candidate_sha256'] == expected
    assert audit['source_assets_preserved'] and audit['native_limits_preserved']
    assert audit['source_actions_preserved'] == 107
    assert audit['joint_samples'] and len(audit['joint_samples']) == 481
    assert audit['maximum_mount_error'] < 3e-5
    assert audit['body_loop_endpoint_degrees'] < .01
    assert audit['r13_original_motion_max_error_degrees'] < .001
    assert audit['r13_face_regression']['baseline_error_degrees'] > 40
    assert audit['r13_held_face_max_error_degrees'] < 40
    assert len(audit['r13_saved_face_samples']) == 97
    for phase in audit['geometry_samples']:
        assert all(count == 0 for count in phase['glove_metal'].values())
        assert phase['forearm_torso'] == 0
        assert phase['blade_min_z'] > 0
        for name, surfaces in phase['sword'].items():
            assert surfaces['helmet'] == surfaces['shield'] == 0
            if not name.endswith('Hild_low'):
                assert surfaces['body'] == 0
    assert bake['final_live_physics'] == 0 and bake['deterministic']
    assert not bake['postfilter'] and not bake['postprojection']
    assert all(g['raw_frames'] == 301 for g in bake['garments'])
    assert media['states'] == ['clothed', 'bare']
    assert len(media['views']) == 6 and len(media['frames']) == 121
    assert media['source_duration_ms'] == 8000 and media['encoded_duration_ms'] == 8120
    assert len(media['panels']) == 1452
    assert all(p['margin'] >= 5 and p['helmet']['black_fraction'] < .5 for p in media['panels'])
    assert all(f.get('decoded_pixels_verified', True) for f in media['files'])


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    bake = json.loads((a.root/'cloth_a/bake.json').read_text())
    audit = json.loads((a.root/'audit_b.json').read_text())
    media = json.loads((a.root/'media_a/media.json').read_text())
    validate(bake, audit, media)
    candidate = Path(bake['candidate'])
    assert sha(candidate) == bake['candidate_sha256']
    assert sha(candidate.with_name('native_cloth.npz')) == bake['raw_samples_sha256']
    for file in media['files']:
        assert sha(file['path']) == sha(file['published']) == file['sha256']
    original = json.loads((Path(__file__).resolve().parent.parent/'sword_inspection_idle_r12/manifest.json').read_text())
    assert sha(original['candidate']['path']) == original['candidate']['sha256']
    compact = json.loads((a.root/'media_a/compact.json').read_text())
    assert len(compact) == 2
    for file in compact:
        assert sha(file['path']) == sha(file['published']) == file['sha256']
        assert file['frames'] == 121 and file['duration_ms'] == 8120 and file['decoded_pixels_verified']
    geometry = audit['geometry_samples']
    contacts = {role: max(g['garment_body'][role] for g in geometry) for role in ('mantle', 'cloak')}
    sword_cloth = {role: max(sum(part.get(role, 0) for part in g['sword'].values()) for g in geometry)
                   for role in ('mantle', 'cloak')}
    report = dict(issue='X-ORDERS-03', status='PROPOSED; author wrist/idle verdict pending',
        author_request='Not bad, but he needs to turn his wrist inward, so he can see the flat of the blade',
        source_commit='aced34a282', source_body_sha256=audit['r13_source_body_sha256'],
        reference=original['reference'],
        candidate=str(candidate), candidate_sha256=bake['candidate_sha256'],
        evidence={name: dict(path=str(a.root/path), sha256=sha(a.root/path)) for name, path in
            [('build', 'body_d/build.json'), ('bake', 'cloth_a/bake.json'), ('audit', 'audit_b.json'),
             ('render', 'views_a/render.json'), ('media', 'media_a/media.json')]},
        physical=dict(joint_phases=481, surface_phases=len(geometry), held_face_phases=97,
            face_baseline_degrees=audit['r13_face_regression']['baseline_error_degrees'],
            face_candidate_max_degrees=audit['r13_held_face_max_error_degrees'],
            visible_width_fraction=audit['r13_width_fraction_minimum'],
            source_body_path_error_degrees=audit['r13_original_motion_max_error_degrees'],
            hand_mount_max_error=audit['maximum_mount_error'],
            native_rejection_rollback_tests=audit['negative_tests'],
            actual_saved_gaze_error_degrees=audit['r13_saved_gaze_max_error_degrees']),
        gaze_scope='Approximate saved helmet-forward observation, not exact ocular tracking or a clinical criterion',
        protected=audit['protected_counts'], original_action_sets=audit['source_actions_preserved'],
        garment_samples_sha256=bake['raw_samples_sha256'], cloth_final_live_physics=0,
        cloth_contact_debt=dict(sampled_body_pairs=contacts, sampled_sword_pairs=sword_cloth,
            loop_max_local_delta=audit['garment_loop_max_delta'], status='OPEN; not a collision-free or seamless-loop claim'),
        media=media['files'], compact_media=compact, panel_count=len(media['panels']),
        previous_frozen_scene_preserved=True,
        review='Self-audit; actual decoded chronology inspection recorded separately. Native guard/surface sampling are not clinical anatomy, containment or author approval.',
        installation='NONE; no sprites/runtime/config/game/desktop changes',
        remaining=['Author complete idle approval', 'Lower cloth contacts/loop drift',
                   'Other shield motion', 'Full one-handed bank', 'Source-rights clearance', 'Export/runtime/game'])
    a.out.write_text(json.dumps(report, indent=2)+'\n')
    print('R13 ACTUAL RECEIPT VALIDATED', bake['candidate_sha256'])


if __name__ == '__main__':
    main()

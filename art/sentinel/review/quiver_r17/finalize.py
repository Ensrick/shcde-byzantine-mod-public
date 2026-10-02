"""Validate review artifacts and update gear scope without changing approvals."""
import hashlib, json
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
UNIT = HERE.parents[1]
REPO = HERE.parents[3]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


audit = json.loads((HERE / 'audit.json').read_text())
candidate = json.loads((HERE / 'candidate.json').read_text())
assert audit['clean_source_preserved'] and len(audit['phases']) == 17
assert audit['stored_arrow_case_triangle_pairs'] == 0
assert audit['stored_arrow_uv_preserved'] and audit['protected_pose_max_error'] < 1e-5
assert candidate['candidate_sha256'] == audit['candidate_sha256']
for path, digest in audit['inputs_sha256'].items():
    assert sha(REPO / path) == digest, f'Audited input changed: {path}'
approval_path = UNIT / 'shield_patterns_r15/APPROVED_PATTERNS.json'
approval_sha = sha(approval_path)
approved = json.loads(approval_path.read_text())
assert len(approved['patterns']) == 7
for pattern in approved['patterns']:
    assert pattern['status'] == 'approved current shield pattern'
    assert sha(UNIT / pattern['candidate']) == pattern['candidate_sha256']

encoding = json.loads((HERE / 'encoding.json').read_text())
decoded = json.loads((HERE / 'media_check.json').read_text())
media = {}
for view, spec in encoding.items():
    gif = HERE / f'sentinel_quiver_shoot_{view}_r17.gif'
    mp4 = Path(spec['output'])
    im = Image.open(gif)
    duration = 0
    for i in range(im.n_frames):
        im.seek(i)
        duration += im.info['duration']
    assert duration == spec['gif_duration_ms'] == 3220
    assert gif.stat().st_size < 5_000_000 and mp4.stat().st_size > 1000
    assert decoded[view]['frames'] == 129 and decoded[view]['fps'] == 40
    assert decoded[view]['size'] == spec['size']
    media[view] = {'gif_sha256': sha(gif), 'gif_frames': im.n_frames,
                   'gif_ms': duration, 'gif_bytes': gif.stat().st_size,
                   'mp4_sha256': sha(mp4), 'mp4_bytes': mp4.stat().st_size,
                   'actual_decoded_video': decoded[view]}

status = 'quiver_and_diagonal_strap_refinement_pending_author_review'
contract_path = HERE / 'contract.json'
contract = json.loads(contract_path.read_text())
contract['status'] = status
contract_path.write_text(json.dumps(contract, indent=2) + '\n')
manifest = {'date': '2026-10-02', 'status': status, 'baseline': contract['baseline'],
            'source_sha256': candidate['source_sha256'], 'candidate_sha256': candidate['candidate_sha256'],
            'controls': candidate['controls'], 'audit_sha256': sha(HERE / 'audit.json'),
            'review_inputs_sha256': audit['inputs_sha256'],
            'approved_shield_registry_sha256': approval_sha,
            'all_seven_pattern_approvals_retained': True, 'unique_level_phases': 17,
            'media': media, 'changed_clean_meshes': candidate['changed_meshes'],
            'saved_actions_changed': [], 'changed_review_pose_bones': ['upperarm_r', 'lowerarm_r', 'hand_r'],
            'changed_review_phases': ['draw 1', 'draw 2', 'release 8'],
            'strap_clearance': 'Raw contacts recorded; penetration depth and continuous clearance not certified',
            'known_shot_issue': audit['known_shot_issue'], 'other_actions': audit['other_actions'],
            'local_adapter_required': True, 'borrowed_geometry_saved': False,
            'local_review_files_sha256': {p.name: sha(p) for p in sorted(HERE.iterdir())
                if p.is_file() and p.suffix in ('.py', '.md', '.json') and p.name != 'manifest.json'},
            'rendered_png_sha256': {p.name: sha(p) for p in sorted((HERE / 'out').glob('*.png'))
                if not p.name.startswith('encode_')},
            'sprites_exported': False, 'installed': False, 'live_game_tested': False}
(HERE / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')

tracker_path = UNIT / 'CURRENT_REVIEW.json'
tracker = json.loads(tracker_path.read_text())
old_approvals = {k: tracker[k] for k in ('pattern_selection', 'shield_author_feedback', 'last_author_verdict')}
tracker.setdefault('source_idle_r6_timing', tracker['timing'])
tracker.setdefault('source_idle_r6_remaining_fit', tracker['remaining_fit'])
tracker.setdefault('source_idle_r6_preserved', tracker['preserved'])
tracker.setdefault('shield_pattern_preview', tracker['preview'])
tracker.setdefault('shield_side_preview', tracker['side_preview'])
tracker.setdefault('shield_whole_figure', tracker['whole_figure'])
tracker.update(current_candidate='review/quiver_r17/Sentinel_Oval_Quiver_R17.blend',
               current_candidate_note='R17 smaller oval quiver and diagonal strap candidate; local adapter required. Diamond shield used as a sample; all seven pattern approvals retained.',
               request=contract['request'], active_review='review/quiver_r17', status=status,
               preview='review/quiver_r17/out/before_after.png',
               side_preview='review/quiver_r17/out/after_side_draw_01.png',
               whole_figure='review/quiver_r17/out/after_threequarter_draw_01.png',
               before_after='review/quiver_r17/out/before_after.png',
               geometry_preview='review/quiver_r17/out/case_comparison.png',
               mouth_preview='review/quiver_r17/out/oval_mouth_comparison.png',
               animation_preview='review/quiver_r17/sentinel_quiver_shoot_close_r17.gif',
               animation_game_preview='review/quiver_r17/sentinel_quiver_shoot_game_r17.gif',
               preserved='R17 fresh-reopen preservation: all non-quiver clean geometry/materials/UVs/weights, rig rest and saved actions; all seven accepted shield patterns. R16 original fingers, body/legs/head/left-arm and all poses except right upperarm/lowerarm/hand in draw 1/2 and release 8. Waist belt/buckle and borrowed arrow shape/UVs retained. Local review adapter required.',
               timing='R17 level-shot preview retains R16 Archer-table cadence, 129 frames at 40 fps. Other animations not reviewed here.',
               remaining_fit='Raw strap/body contacts require review; inherited R16 string/armor intersections remain. Case/body/shield clear at 17 sampled level phases except mounted strap connection. No continuous or other-action certification.')
tracker['latest_gear_feedback'] = {'date': '2026-10-02', 'author_words':
    'The belt and quiver need to be refined. The quiver is too big. Make it have an ovular opening',
    'scope': 'Quiver and diagonal strap; waist belt/buckle preserved after unanswered optional clarification',
    'previous_review': 'review/shot_r16', 'candidate': tracker['current_candidate'],
    'candidate_sha256': candidate['candidate_sha256'], 'status': 'candidate_pending_author_review'}
tracker['quiver_refinement'] = {'review': 'review/quiver_r17', 'controls': candidate['controls'],
    'strap_width_m': .025, 'strap_thickness_m': .003, 'saved_actions_changed': [],
    'dependent_pose_changes': manifest['changed_review_phases'], 'original_fingers_preserved': True,
    'coverage': 'Fresh reopen; opening/arrow geometry; 17 level poses and four retrieval views',
    'limits': manifest['strap_clearance'], 'local_adapter_required': True}
tracker['motion_reviews'] = [r for r in tracker.get('motion_reviews', []) if r.get('review') != 'review/quiver_r17']
tracker['motion_reviews'].append({'action': 'level_shooting_with_smaller_quiver',
    'review': 'review/quiver_r17', 'status': 'draft_pending_author_review',
    'scope': 'Three dependent right retrieval poses; remaining R16 body/finger/phase channels preserved',
    'unique_phases': 17, 'known_issue': audit['known_shot_issue'],
    'up_down': 'Current-look review pending; R17 does not establish shooting approval'})
assert all(tracker[k] == value for k, value in old_approvals.items())
tracker_path.write_text(json.dumps(tracker, indent=2) + '\n')
assert sha(approval_path) == approval_sha
print(json.dumps({'status': status, 'shield_approvals_retained': 7, 'media': media}, indent=2))

"""Validate R18 evidence and retain each existing approval's exact scope."""
import hashlib, json
from pathlib import Path
from PIL import Image
HERE = Path(__file__).resolve().parent
UNIT = HERE.parents[1]
REPO = HERE.parents[3]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


audit = json.loads((HERE/'audit.json').read_text())
candidate = json.loads((HERE/'candidate.json').read_text())
assert audit['clean_source_preserved'] and audit['dressed_non_strap_preserved']
assert audit['pose_and_prop_transforms_identical']
assert len(audit['phases']) == 17 and len(audit['half_phases']) == 16
assert all(r['nonadjacent_strap_self_pairs'] == 0 for r in audit['phases']+audit['half_phases'])
assert candidate['candidate_sha256'] == audit['candidate_sha256']
for path,digest in audit['inputs_sha256'].items():
    assert sha(REPO/path) == digest, f'Audited input changed: {path}'
old_manifest = json.loads((HERE.parent/'quiver_r17/manifest.json').read_text())
assert sha(UNIT/'review/quiver_r17/Sentinel_Oval_Quiver_R17.blend') == old_manifest['candidate_sha256']
for name,digest in old_manifest['local_review_files_sha256'].items():
    assert sha(HERE.parent/'quiver_r17'/name) == digest
approval_path = UNIT/'shield_patterns_r15/APPROVED_PATTERNS.json'
approval_sha = sha(approval_path)
assert approval_sha == old_manifest['approved_shield_registry_sha256']
patterns = json.loads(approval_path.read_text())['patterns']
assert len(patterns) == 7
for pattern in patterns:
    assert pattern['status'] == 'approved current shield pattern'
    assert sha(UNIT/pattern['candidate']) == pattern['candidate_sha256']

encoding = json.loads((HERE/'encoding.json').read_text())
decoded = json.loads((HERE/'media_check.json').read_text())
media = {}
for view, spec in encoding.items():
    gif = HERE/f'sentinel_strap_shoot_{view}_r18.gif'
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
    media[view] = {'gif_sha256':sha(gif),'gif_frames':im.n_frames,'gif_ms':duration,
                   'gif_bytes':gif.stat().st_size,'mp4_sha256':sha(mp4),
                   'mp4_bytes':mp4.stat().st_size,'actual_decoded_video':decoded[view]}

status = 'smooth_thicker_dark_brown_shoulder_strap_pending_author_review'
manifest = {'date':'2026-10-02','status':status,'source_sha256':candidate['source_sha256'],
            'candidate_sha256':candidate['candidate_sha256'],'controls':candidate['controls'],
            'audit_sha256':sha(HERE/'audit.json'),'review_inputs_sha256':audit['inputs_sha256'],
            'source_r17_package_preserved':True,'approved_shield_registry_sha256':approval_sha,
            'all_seven_pattern_approvals_retained':True,'media':media,
            'pose_and_prop_transforms_identical':True,'saved_actions_changed':[],
            'strap_samples':33,'sampled_nonadjacent_self_pairs':0,
            'remaining_contacts':'Raw body/head/sleeve/back-shield contacts remain; not a complete fit pass',
            'known_shooting_issue':'Inherited R16 bowstring/armor contacts remain',
            'local_adapter_required':True,'borrowed_geometry_saved':False,
            'local_review_files_sha256':{p.name:sha(p) for p in sorted(HERE.iterdir())
                if p.is_file() and p.suffix in ('.py','.md','.json') and p.name != 'manifest.json'},
            'rendered_png_sha256':{p.name:sha(p) for p in sorted((HERE/'out').glob('*.png'))
                if not p.name.startswith('encode_')},
            'sprites_exported':False,'installed':False,'live_game_tested':False}
(HERE/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')

tracker_path = UNIT/'CURRENT_REVIEW.json'
tracker = json.loads(tracker_path.read_text())
approvals = {k:tracker[k] for k in ('pattern_selection','shield_author_feedback','last_author_verdict')}
tracker.update(current_candidate='review/strap_r18/Sentinel_Smooth_Strap_R18.blend',
               current_candidate_note='R18 smooth, thicker dark-brown strap candidate; R17 oval quiver retained. Equipped preview requires local adapter. All seven shield-pattern approvals retained.',
               request=json.loads((HERE/'contract.json').read_text())['request'],
               active_review='review/strap_r18',status=status,
               preview='review/strap_r18/out/strap_comparison.png',
               before_after='review/strap_r18/out/before_after.png',
               geometry_preview='review/strap_r18/out/strap_comparison.png',
               side_preview='review/strap_r18/out/after_view_90_draw_01.png',
               whole_figure='review/strap_r18/out/after_view_45_draw_01.png',
               animation_preview='review/strap_r18/sentinel_strap_shoot_close_r18.gif',
               animation_game_preview='review/strap_r18/sentinel_strap_shoot_game_r18.gif',
               preserved='R18 clean and dressed non-strap mesh/UV/weight/material-index/mount fingerprints, rest rig and saved actions preserved. Every R17 shooting pose and held-prop transform is identical, including original fingers. All seven shield patterns retained.',
               remaining_fit=manifest['remaining_contacts']+'; '+manifest['known_shooting_issue'])
tracker['quiver_author_feedback'] = {'date':'2026-10-02','candidate':'review/quiver_r17/Sentinel_Oval_Quiver_R17.blend',
    'candidate_sha256':candidate['source_sha256'],'author_words':'Much improved.',
    'scope':'Favorable R17 quiver response; further shoulder-strap refinement requested',
    'status':'Quiver retained; no general animation/complete-unit approval inferred'}
tracker['latest_gear_feedback'] = {'date':'2026-10-02','author_words':tracker['request'],
    'scope':'Over-shoulder quiver strap shape, thickness and brown tone',
    'previous_review':'review/quiver_r17','candidate':tracker['current_candidate'],
    'candidate_sha256':candidate['candidate_sha256'],'status':'candidate_pending_author_review'}
tracker['shoulder_strap_refinement'] = {'review':'review/strap_r18','controls':candidate['controls'],
    'clean_mesh_added':'Hip_Quiver_Strap','source_quiver_preserved':True,
    'full_level_motion_preserved':True,'sampled_self_pairs':0,'strap_samples':33,
    'coverage':'Fresh reopen; 17 poses and 16 half phases; calibrated four-angle Cycles proof; native camera',
    'remaining_contacts':manifest['remaining_contacts'],'local_adapter_required':True}
tracker['motion_reviews'] = [r for r in tracker.get('motion_reviews',[]) if r.get('review') != 'review/strap_r18']
tracker['motion_reviews'].append({'action':'level_shooting_with_refined_strap','review':'review/strap_r18',
    'status':'draft_pending_author_review','scope':'Strap-only geometry/material correction; complete R17 motion retained',
    'unique_phases':17,'strap_samples':33,'known_issue':manifest['known_shooting_issue'],
    'up_down':'Current-look review pending; other actions not audited in R18'})
assert all(tracker[k] == value for k,value in approvals.items())
tracker_path.write_text(json.dumps(tracker,indent=2)+'\n')
assert sha(approval_path) == approval_sha
print(json.dumps({'status':status,'shield_approvals_retained':7,'strap_samples':33,
                  'nonadjacent_self_pairs':0,'media':media},indent=2))

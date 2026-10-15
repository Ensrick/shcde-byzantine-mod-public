"""Run after all native banks and all eight proof images have actually been viewed."""
import datetime, json
from common import *
require_sources()
p = read('manifest.json')
c = read('native_checks.json')
i = read('inspection_progress.json')
m = read('media_receipt.json')
v = read('video_receipt.json')
proof = read('proof_receipt.json')
assert sha(O / p['candidate']) == p['candidate_sha256'] == c['candidate_sha256'] == i['candidate_sha256'] == proof['candidate_sha256']
assert c['ready_for_visual'] and not c['hard_failures'] and not c['contacts']
assert set(i['views']) == set(m) == set(v) == {'game', 'quarter', 'side'}
for view in i['views'].values():
    assert view['frames'] == 163 and len(view['opened_banks']) == 7
    for bank in view['opened_banks']:
        assert sha(O / bank['file']) == bank['sha256']
assert len(proof['images']) == 8
for name, digest in proof['images'].items():
    assert sha(O / 'proof' / name) == digest
for video in v.values():
    assert video['frames'] == 163 and video['fps'] == 30
    assert sha(O / video['file']) == video['sha256']
visual = {'state': 'COMPLETE_NATIVE_SELF_REVIEW_AUTHOR_PENDING',
          'candidate_sha256': p['candidate_sha256'], 'native_frames_inspected': 489,
          'views': i['views'], 'opened_native_proofs': proof['images'],
          'observations': ['Approved weighted axe fall, normal hand/fingers, fitted forearm band, separate axe release and connected native cloak retained.',
                           'Original arrow geometry remains embedded at the same torso entry, with a declared arrow-only angle fit to clear the dropped axe; early readability and later body/shield occlusion reviewed in all three views.',
                           'No melee blood. Complete fall, settle and corpse hold retained.',
                           'Inherited fast landing shield roll remains visible; no change to approved body/gear motion.'],
          'limits': c['limits'] + ['Same-agent image-tool review of every native frame in chronological banks; overview transport may scale the images slightly. No real-time video playback or independent review.'],
          'author_approved': False}
(H / 'VISUAL_REVIEW.json').write_text(json.dumps(visual, indent=2) + '\n')
files = {f.relative_to(R).as_posix(): sha(f) for f in O.rglob('*')
         if f.is_file() and 'failures' not in f.relative_to(O).parts
         and f.suffix in ['.blend', '.npz', '.json', '.png', '.jpg', '.mp4', '.log', '.err']}
failures = {f.relative_to(R).as_posix(): sha(f) for f in (O / 'failures').rglob('*') if f.is_file()}
receipt = {'state': 'COMPLETE_AXE_SHIELD_ARROW_DEATH_PREVIEW_AUTHOR_PENDING',
           'utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
           'candidate': (O / p['candidate']).relative_to(R).as_posix(), 'candidate_sha256': p['candidate_sha256'],
           'source_pins': json.loads((H / 'SOURCES.json').read_text())['files'],
           'source_body_error': p['source_body_error'], 'original_arrow_geometry_unchanged': p['arrow_geometry_unchanged'],
           'protected_half_frame_samples': 325, 'protected_pose_mismatch_frames': c['protected_pose_mismatch_frames'],
           'declared_arrow_world_error': c['declared_arrow_world_error'],
           'source_arrow_world_matrix_delta': c['source_arrow_world_matrix_delta'],
           'arrow_fit_degrees_xyz': p.get('arrow_fit_degrees_xyz', [0, 0, 0]),
           'arrow_fit_delta': p.get('arrow_fit_delta'), 'arrow_surface_half_frame_samples': 321,
           'minimum_arrow_z': c['minimum_arrow_z'], 'maximum_entry_surface_distance': c['maximum_entry_surface_distance'],
           'visual_native_frames': 489, 'views': i['views'], 'videos': v, 'files': files,
           'preserved_failure_files': failures,
           'current_helpers': {f.relative_to(R).as_posix(): sha(f) for f in H.glob('*.py')},
           'limits': visual['limits'], 'author_approved': False,
           'approval_tracking': 'Sword9/9 and axe6/9 displayed required motion approvals retained; arrow death pending.',
           'deployment': 'None. No sprite/export/install/runtime/game/desktop/Downloads changes.'}
(H / 'REVIEW_RECEIPT.json').write_text(json.dumps(receipt, indent=2) + '\n')
write('progress.json', {'state': receipt['state'], 'candidate_sha256': p['candidate_sha256'], 'author_approved': False})
print('AXE_ARROW_PACKAGE_READY', p['candidate_sha256'], 489)

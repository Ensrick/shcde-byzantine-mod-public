"""Freeze receipts after Sol inspected all 21 native rendered frame banks.

This records a completed self-review, not author approval or runtime acceptance.
Run with bundled Python after package.py, encode_video.py and check_video.py.
"""
import hashlib
import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).absolute().parents[4]
OUT = ROOT / 'art/varangian/review/sword_disease_r1'
HERE = Path(__file__).absolute().parent
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
manifest = json.loads((OUT / 'manifest.json').read_text())
candidate = manifest['candidate_sha256']
assert sha(OUT / manifest['candidate']) == candidate
for key, hash_key in [('source_body_r7', 'source_body_r7_sha256'),
                      ('ragdoll_checkpoint', 'ragdoll_checkpoint_sha256')]:
    assert sha(ROOT / manifest[key]) == manifest[hash_key]
for name in ['released_body_checks.json', 'final_body_checks.json',
             'arms_floor_checks.json', 'asset_checks.json']:
    assert json.loads((OUT / name).read_text())['all_passed']
render = json.loads((OUT / 'render_receipt.json').read_text())
assert render['candidate_sha256'] == candidate and render['dependencies_unchanged']
for path, digest in render['renderer_dependencies'].items():
    assert sha(ROOT / path) == digest
views = {}
videos = json.loads((OUT / 'video_checks.json').read_text())
for view in ['quarter', 'side', 'game']:
    paths = sorted((OUT / 'frames' / view).glob('*.png'))
    assert len(paths) == 163
    bounds = []
    for path in paths:
        with Image.open(path) as im:
            assert im.size == (400, 400) and im.mode == 'RGBA'
            bbox = im.getchannel('A').point(lambda a: 255 if a >= 128 else 0).getbbox()
            assert bbox and bbox[0] > 0 and bbox[1] > 0 and bbox[2] < 400 and bbox[3] < 400
            bounds.append(bbox)
    banks = [f'{view}_phases_{i:02}.jpg' for i in range(1, 8)]
    assert all((OUT / name).is_file() for name in banks)
    assert videos[view]['decoded_timing_table_sample_count'] == 163
    assert videos[view]['constant_fps'] == 30
    assert sha(OUT / f'varangian_sword_disease_{view}_r1.mp4') == videos[view]['video_sha256']
    views[view] = {
        'native_frames_inspected': 163,
        'sheet_banks': {name: sha(OUT / name) for name in banks},
        'native_frame_hashes': {p.name: sha(p) for p in paths},
        'opaque_bounds_union': [min(b[0] for b in bounds), min(b[1] for b in bounds),
                                max(b[2] for b in bounds), max(b[3] for b in bounds)],
        'phases': 'All 0-162: onset, release19, knee/torso impact36-50, limb settling, shield rest72-90, corpse hold132-162.'
    }
review = {
    'state': 'PROPOSED', 'date': '2026-10-08', 'candidate_sha256': candidate,
    'reviewer': 'Sol (ChatGPT Codex), self-review; not independent review',
    'views': views,
    'observations': [
        'Current R7 sword/shield appearance, original grasp and attached cloak neckline remain recognizable.',
        'Body loses support and falls forward through the knees, then rolls onto its right side and settles. Original approved Bullet body replay retained except the authored shield arm and explicit surface floor fit.',
        'Sword leaves the hand and tumbles/skids away; fresh Bullet trajectory is separate from the shield, which stays mounted to the forearm.',
        'Fresh native cloak follows the shoulder/neck through onset, impact and settling. No obvious neckline detachment in the full inspected three-view integer sequence.',
        'Entire actor, shield and dropped sword stay in view; game frame162 additionally inspected at native400px, sword tip close to the lower edge but uncropped.',
        'Final left arm stays bent with the shield angled above it. This is a current-loadout adaptation requiring the author verdict, not an unmodified or freshly simulated full-body ragdoll.'
    ],
    'coverage': '325 half-frame body/grip/length samples and 163 integer actual equipped surface samples before cloth; additional163 actual arms/torso/BG floor samples. Final saved cloth scene15 phase equipment checks and full original asset preservation. All489 native rendered integer frames inspected in21 banks.',
    'limits': [
        'No continuous contact or containment proof; cloth contacts and joint appearance visually reviewed only. No clinically calibrated anatomy certificate.',
        'Actual sword/torso/head/weighted-leg and shield surface checks exclude the sword grip-region arm skin. Original closed fingers retained after release.',
        'Existing body simulation replay with authored shield arm; fresh sword and Cloth simulations only. No new complete equipped-body ragdoll.',
        'MP4 sample/timing verification and native rendered-frame review; real-time playback not independently inspected.',
        'Author verdict, sprite export, installation and runtime timing/acceptance pending.'
    ],
    'author_review': 'pending', 'runtime_acceptance': 'not tested; no export or installation'
}
(OUT / 'self_review.json').write_text(json.dumps(review, indent=2) + '\n')
receipts = ['manifest.json', 'released_body_checks.json', 'final_body_checks.json',
            'arms_floor_checks.json', 'asset_checks.json', 'cameras.json',
            'render_receipt.json', 'media_receipt.json', 'video_receipt.json',
            'video_checks.json', 'pipeline_status.json', 'self_review.json',
            'shield_guard_fit.json', 'late_shield_fit.json']
for name in receipts:
    (HERE / name).write_bytes((OUT / name).read_bytes())
inventory = {'candidate_sha256': candidate, 'generated_directory': str(OUT.resolve()),
             'helpers': {p.name: sha(p) for p in sorted(HERE.glob('*.py'))},
             'receipts': {name: sha(OUT / name) for name in receipts},
             'generated_physics_inputs': {name: sha(OUT / name) for name in
                 ['donor_motion.json', 'trajectory_fit.json', 'sword_physics.json']},
             'failed_receipts': {p.name: sha(p) for p in sorted(OUT.glob('failed_*.json'))}}
(HERE / 'evidence_inventory.json').write_text(json.dumps(inventory, indent=2) + '\n')
case = json.loads((HERE / 'case.json').read_text())
case.update(state='PROPOSED', candidate_sha256=candidate,
            self_review='complete all163 frames/three views; author verdict pending',
            actual_checks=review['coverage'])
case['allowed_changes'] += ' Authored left shoulder fit with original guard elbow/wrist; explicit current-surface floor lifts. These adaptations are excluded from unmodified body replay claims.'
(HERE / 'case.json').write_text(json.dumps(case, indent=2) + '\n')
print('FROZEN_PROPOSED', candidate, {v: d['opaque_bounds_union'] for v, d in views.items()})

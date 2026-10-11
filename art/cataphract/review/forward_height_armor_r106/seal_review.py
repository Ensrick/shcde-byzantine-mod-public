"""Seal completed manual visual review; verify inputs, not automate art judgment."""
from pathlib import Path
import hashlib
import json
from PIL import Image

H = Path(__file__).resolve().parent
R = H.parents[3]
read = lambda p: json.loads(p.read_text(encoding='utf8'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
scene = read(H / 'scene_receipt.json')
checks = read(H / 'saved_checks.json')
assert not checks['faults']
assert sha(R / scene['source']) == scene['source_sha256']
assert sha(R / scene['scene']) == scene['scene_sha256']
receipts = {}
count = 0
for name, expected in [('action_render_receipt.json', 160),
                       ('comparison_receipt.json', 8),
                       ('arm_detail_receipt.json', 4)]:
    data = read(H / name)
    assert len(data['rows']) == expected, name
    for row in data['rows']:
        assert sha(R / row['path']) == row['sha256'], row['path']
    count += expected
    receipts[name] = sha(H / name)
media = read(H / 'media_receipt.json')
assert sha(H / 'raised_forward_thrust.mp4') == media['mp4_sha256']
with Image.open(H / 'raised_forward_thrust.gif') as clip:
    frames = clip.n_frames
    duration = 0
    for i in range(frames):
        clip.seek(i)
        duration += clip.info['duration']
assert (frames, duration) == (50, 2500)

# These observations were recorded after inspecting the actual native renders,
# complete phase sheets and close-up proofs. They are not computed by this script.
review = {
    'status': 'PROPOSED',
    'author_review': 'PENDING',
    'source_sha256': scene['source_sha256'],
    'candidate_sha256': scene['scene_sha256'],
    'native_images_inspected': count,
    'method': 'Manual inspection of complete native action phase sheets, matched proof pairs, four actual weapon-arm close-ups, and four paired armor views. No real-time playback or independent reviewer claim.',
    'coverage': {
        'quarter_frames': list(range(100)),
        'side_frames': list(range(0, 101, 4)),
        'rear_frames': list(range(0, 101, 4)),
        'matched_delivery_grip_arm_proofs': 8,
        'actual_weapon_side_and_arm_cutaway_proofs': 4,
        'matched_armor_views': 8
    },
    'observations': [
        'Forward delivery is slightly higher while the original complete body drive and recovery remain visible.',
        'Rest and end poses retain the original source pose. Motion and equipment stay consistent across the inspected quarter, side and rear phases.',
        'Actual right-arm close-ups show the shoulder, sleeve/bracer, wrist, original fist and mounted lance moving together. Original grip shape and wrist/hinge motion are retained.',
        'The R105 shield fitting, horse, cape and plume are retained; this is not approval of all shields or all other actions.',
        'Matched lamellar and scale views preserve native texture detail. The identical original helmet is visibly darker and less reflective than both body armor sets.'
    ],
    'receipt_sha256': receipts,
    'checks_sha256': sha(H / 'saved_checks.json'),
    'media_sha256': sha(H / 'media_receipt.json'),
    'gif_decoded_frames': frames,
    'gif_duration_ms': duration,
    'helmet_material_changed': False,
    'limitations': 'Finite integer/half-frame geometry checks and manual native image review. No continuous-time collision or clinical anatomical certification. Helmet tone adjustment, author approval, variant coverage and sprite/game acceptance remain separate.',
    'sprite_exported': False,
    'installed': False
}
(H / 'self_review.json').write_text(json.dumps(review, indent=2) + '\n', encoding='utf8')
print('Manual review sealed; 172 native image hashes and decoded media verified.')

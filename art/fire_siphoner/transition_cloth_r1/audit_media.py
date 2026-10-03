"""Verify final authentic render coverage/timing; never invent author approval."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
args = argparse.ArgumentParser()
args.add_argument('--record-agent-review', action='store_true',
                  help='Only after actually inspecting the rendered proof sheets.')
args = args.parse_args()
receipt = json.loads((HERE / 'final_receipt.json').read_text())
fresh = json.loads((HERE / 'fresh_checks.json').read_text())
sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()
assert fresh['complete'] and fresh['source_sha256_verified']
assert sha(receipt['candidate']) == receipt['candidate_sha256']
assert sha(receipt['source']) == receipt['source_sha256']

clips = ('rest_to_ready', 'ready_to_rest', 'rest_to_aim', 'aim_to_rest', 'walk', 'run')
joins = ('rest_to_ready', 'rest_to_aim', 'ready_to_aim', 'rest_to_walk',
         'walk_to_run', 'rest_to_run', 'ready_to_vertical',
         'ready_to_diagonal', 'rest_to_cheer')
coverage = {}

def verify_pngs(folder, frames, size):
    expected = [f'{frame:03d}.png' for frame in frames]
    paths = sorted(folder.glob('*.png'))
    assert [p.name for p in paths] == expected, ('coverage', folder)
    for path in paths:
        with Image.open(path) as im:
            assert im.size == size and im.mode == 'RGBA', path
            im.verify()
    coverage[str(folder.relative_to(HERE))] = len(paths)

for label in clips:
    end = receipt['pairs'][label]['range'][1]
    for view in ('three_quarter', 'side'):
        verify_pngs(HERE / 'final_frames' / label / view, range(1, end + 1, 2), (336, 368))
verify_pngs(HERE / 'final_frames/plume_detail/side', range(1, 122, 2), (360, 400))
for label in joins:
    end = receipt['pairs'][label]['range'][1]
    for view in ('three_quarter', 'side'):
        verify_pngs(HERE / 'join_proof' / label / view, (1, (end + 1)//2, end), (336, 368))
for label in ('rest_to_aim', 'walk', 'run'):
    end = receipt['pairs'][label]['range'][1]
    for view in ('front', 'side', 'back', 'three_quarter'):
        verify_pngs(HERE / 'final_proof' / label / view, (1, (end + 1)//2, end), (336, 368))

seconds = lambda label: (receipt['pairs'][label]['range'][1] - 1) / receipt['pairs'][label]['fps']
gif_seconds = {'walk': seconds('walk'), 'run': seconds('run'),
               'rest_ready_cycle': seconds('rest_to_ready') + seconds('ready_to_rest'),
               'hipfire_cycle': seconds('rest_to_aim') + seconds('aim_to_rest'),
               'plume_detail': seconds('inspection')}
media = {}
for label, expected_seconds in gif_seconds.items():
    path = HERE / (label + '.gif')
    with Image.open(path) as im:
        durations = []
        for i in range(im.n_frames):
            im.seek(i)
            durations.append(im.info['duration'])
        elapsed = sum(durations) / 1000
        assert abs(elapsed - expected_seconds) <= .01, ('GIF timing', label, elapsed, expected_seconds)
        media[path.name] = {'sha256': sha(path), 'size': list(im.size),
                            'frames': im.n_frames, 'seconds': elapsed,
                            'expected_seconds': expected_seconds}

sheets = [label + '_motion.png' for label in clips]
sheets += [label + '_join_proof.png' for label in joins]
sheets += [label + '_four_angles.png' for label in ('rest_to_aim', 'walk', 'run')]
sheets += ['plume_detail_motion.png']
for name in sheets:
    path = HERE / name
    with Image.open(path) as im:
        im.verify()
    media[name] = {'sha256': sha(path)}

result = {'candidate': receipt['candidate'], 'candidate_sha256': receipt['candidate_sha256'],
          'complete': True, 'rendered_pngs': sum(coverage.values()),
          'coverage': coverage, 'media': media,
          'agent_visual_review': {
              'recorded_after_direct_inspection': args.record_agent_review,
              'sheets': sheets if args.record_agent_review else [],
              'coverage': 'Rendered key samples and six-sample motion sheets; numerical subframe checks remain separate. This is not a claim of live playback inspection or author approval.',
              'assessment': 'No obvious disconnected grips, flipped wrists or detached plume roots in reviewed samples.' if args.record_agent_review else 'Not recorded'},
          'author_review': 'Pending review of timed previews', 'installed': False,
          'death_scenes': 'Approved separate R2 scenes untouched; not part of this living-action cloth bank'}
(HERE / 'review_receipt.json').write_text(json.dumps(result, indent=2))
print('Final media verified:', result['rendered_pngs'], 'PNGs; original model intact; author review pending.')

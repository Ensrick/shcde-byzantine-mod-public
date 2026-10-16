"""Validate the completed native review against an explicit visual signoff."""
from pathlib import Path
import hashlib
import json
from PIL import Image

H = Path(__file__).parent
ROOT = Path('C:/CodexArtReviews/shcde-mameluke-r117')
KINDS = ['ordinary_saber', 'arrow_saber', 'ordinary_lance', 'arrow_lance',
         'cheer_saber', 'cheer_lance']


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


signoff = json.loads((H / 'VISUAL_SIGNOFF.json').read_text())
assert signoff['reviewer'] == 'Sol (ChatGPT Codex)'
assert signoff['actual_contact_review'] is True
expected = {str(ROOT / f'{style}_{kind}' / f'{view}_chronology.webp')
            for style in ['scale', 'lamellar'] for kind in KINDS
            for view in ['game', 'quarter']}
assert expected == {row['path'] for row in signoff['files']}
for row in signoff['files']:
    assert sha(row['path']) == row['sha256'], 'Changed image needs fresh review'

cases, clips = [], []
for style in ['scale', 'lamellar']:
    for kind in KINDS:
        stem = f'{style}_{kind}'
        native = json.loads((H / f'{stem}_native_palette.json').read_text())
        delivery = json.loads((H / f'{stem}_delivery.json').read_text())
        assert sha(native['scene']) == native['sha256']
        assert sha(native['source']['scene']) == native['source']['sha256']
        assert sha(native['appearance']['scene']) == native['appearance']['sha256']
        for row in native['native_pose_readbacks']:
            assert row['original_non_head_pose_error'] < 2e-6
            assert row['forty_finger_basis_error'] < 2e-6
        for row in delivery['source']['pose_checks']:
            assert row['non_head_source_pose_max_error'] < 2e-6
        for row in delivery['deliverables']:
            assert sha(row['path']) == row['sha256']
            if 'lossless_pixel_verified' not in row:
                continue
            assert row['lossless_pixel_verified']
            with Image.open(row['path']) as im:
                elapsed = 0
                for i in range(im.n_frames):
                    im.seek(i)
                    im.load()
                    elapsed += im.info.get('duration', 0)
                assert elapsed == row['duration_ms']
            assert elapsed == (4500 if kind.startswith('cheer') else 5825)
            clips.append(row)
        cases.append({'style': style, 'kind': kind, 'scene': native['scene'],
                      'sha256': native['sha256'],
                      'native_pose_checks': len(native['native_pose_readbacks']),
                      'delivery_receipt': str(H / f'{stem}_delivery.json')})

assert len(cases) == 12 and len(clips) == 24
result = {
    'status': 'ready-for-author-native-review',
    'review_url': 'http://127.0.0.1:8780/actions/review.html',
    'review': str(ROOT / 'review.html'),
    'native_cases': cases, 'full_action_clips': clips,
    'inspected_contacts': sorted(expected),
    'visual_findings': 'Both current outfits carry the original complete falls, dropped kit, arrow/blood timing and final corpse holds. Saber/lance cheers retain their complete source action and recovery. Two-view chronology checks show the current outfit and retained props within the fixed full-action camera. No appearance repair or new author approval inferred.',
    'limits': [
        'Chronological contact inspection, not a claim of real-time playback or continuous collision clearance.',
        'Two material views per action, not all eight final game facings.',
        'Native adoption only. Final atlases, shadows, masks, events, runtime and in-game acceptance remain separate.'
    ],
    'author_review': 'pending', 'game_export_or_install': False
}
(H / 'CURRENT_REVIEW.json').write_text(json.dumps(result, indent=2) + '\n')
(H / 'SELF_REVIEW.json').write_text(json.dumps({
    'reviewer': signoff['reviewer'], 'images': sorted(expected),
    'findings': result['visual_findings'], 'limits': result['limits'],
    'author_review': 'pending'
}, indent=2) + '\n')
print('R117:12 native cases /24 complete clips /24 inspected contacts verified')

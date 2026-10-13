"""Prevalidate exact owned R35 PNGs; deletion requires --execute and full review."""
from pathlib import Path
import argparse
import json
from media_common import (OWN, ROOT, OUT, VIEWS, FRAME_COUNT, FRAMES, sha,
                          read_json, frame_names, validate_manifest, ensure_owned_frame_folder)

parser = argparse.ArgumentParser()
parser.add_argument('--execute', action='store_true', help='Remove only individually prevalidated R35 PNG frames')
parser.add_argument('--visual-review', type=Path, default=OWN.parent / 'VISUAL_REVIEW.json')
args = parser.parse_args()
review_path = args.visual_review.resolve()
assert review_path.is_relative_to(OWN.parent.resolve()), 'R35-owned visual verdict required'
review = read_json(review_path)
media_path = OUT / 'MEDIA.json'
media = read_json(media_path)
assert review['status'] == 'SELF-REVIEW COMPLETE; AUTHOR PENDING'
assert review['candidate_sha256'] == media['native_sha256']
assert review['decoded_frames_inspected'] == len(VIEWS) * FRAME_COUNT == 240
assert review['views_inspected'] == len(VIEWS) == 4 and review['sheets_inspected'] == 12
assert review['native_frames'] == {'first': FRAMES[0], 'last': FRAMES[-1], 'step': 2}
assert set(media['views']) == set(VIEWS) and media['decoded_frames'] == 240
expected_stills = {view + '.png' for view in VIEWS} | {'rear_blue.png'}
expected_sheets = {f'{view}_frames_{page}.jpg' for view in VIEWS for page in range(1, 4)}
expected_videos = {view + '_walk.mp4' for view in VIEWS}
assert set(media['stills']) == expected_stills and set(media['sheets']) == expected_sheets
assert set(media['files']) == expected_stills | expected_sheets | expected_videos
assert set(media['videos']) == set(VIEWS)
for name, digest in media['files'].items():
    assert Path(name).name == name and sha(OUT / name) == digest, ('Retained media changed', name)
for name in media['stills'] + media['sheets']:
    assert review['inspected_file_sha256'].get(name) == media['files'][name], ('Media not actually recorded as inspected', name)

targets = []
for view in VIEWS:
    folder = ensure_owned_frame_folder(ROOT, ROOT / ('review__' + view) / (view + '_walk'), view)
    record = read_json(folder.parent / 'render.json')
    validate_manifest(record, view)
    assert media['native_sha256'] == record['source_sha256']
    assert sha(record['source']) == media['native_sha256'], 'Retained native candidate changed'
    video = media['videos'][view]
    assert video['all_frames_decoded'] and video['all_frames_contact_sheeted']
    assert video['decoded_frames'] == FRAME_COUNT and video['source_png_hashes'] == record['frames']
    assert sha(folder.parent / 'render.json') == video['source_render_receipt_sha256']
    actual = list(folder.iterdir())
    assert len(actual) == FRAME_COUNT and {p.name for p in actual} == set(frame_names())
    for p in actual:
        assert p.resolve().parent == folder and p.is_file() and not p.is_symlink() and p.suffix == '.png'
        assert sha(p) == record['frames'][p.name]
        targets.append({'path': str(p.resolve()), 'sha256': sha(p), 'bytes': p.stat().st_size})

# All 240 contained targets and every retained review artifact are checked before
# the first unlink. There is no recursive deletion or shell-built file command.
receipt = {
    'status': 'PREVALIDATED ONLY', 'deletions_performed': 0,
    'scope': 'Only R35 generated 60-frame PNG sequence per each of four declared views',
    'targets': targets, 'reclaimable_bytes': sum(p['bytes'] for p in targets),
    'retained_media_sha256': sha(media_path), 'visual_review_sha256': sha(review_path),
    'protected': 'Native source/candidate, raw native samples, sources/recipes/logs/receipts, MP4s, stills and contact sheets untouched'}
destination = ROOT / ('CLEANUP.json' if args.execute else 'PRUNE_PLAN.json')
assert not destination.exists(), 'Preserve earlier cleanup evidence'
destination.write_text(json.dumps(receipt, indent=2), encoding='utf-8')
if args.execute:
    for row in targets:
        Path(row['path']).unlink()
    assert all(not Path(row['path']).exists() for row in targets)
    receipt.update(status='COMPLETE VERIFIED', deletions_performed=len(targets), reclaimed_bytes=receipt['reclaimable_bytes'])
    destination.write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    (OWN / 'CLEANUP.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
print('## R35 frame storage', receipt['status'], receipt['reclaimable_bytes'], 'bytes', flush=True)

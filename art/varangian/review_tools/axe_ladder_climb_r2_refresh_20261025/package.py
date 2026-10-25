"""Freeze the refreshed review after actual image-bank inspection; clean frames."""
import datetime
import json
import shutil
import struct
from refresh import R, H, BASE, ORIGINAL, S, M, EXPECTED, sha, initialize

old = initialize()
render = json.loads((S / 'selected_render_receipt.json').read_text())
media = json.loads((S / 'media_inputs.json').read_text())
videos = json.loads((S / 'video_receipt.json').read_text())
proof = json.loads((S / 'proof_receipt.json').read_text())
assert all(q['candidate_sha256'] == EXPECTED for q in [render, media, proof])
assert len(media['banks']) == 24 and media['all_native_frames'] == 435
assert set(videos) == {'game', 'quarter', 'side'}
for bank in media['banks']:
    assert sha(bank['path']) == bank['sha256']
containers = {}
for view, video in videos.items():
    assert video['candidate_sha256'] == EXPECTED
    assert video['frames'] == 145 and video['fps'] == 30
    assert sha(video['path']) == video['sha256']
    data = (M / f'axe_climb_{view}.mp4').read_bytes()
    i = data.index(b'mdhd')
    assert data[i + 4] == 0
    timescale, duration = struct.unpack_from('>II', data, i + 16)
    samples = struct.unpack_from('>I', data, data.index(b'stsz') + 12)[0]
    assert samples == 145 and abs(duration / timescale - 145 / 30) < 1e-6
    containers[view] = dict(samples=samples, seconds=duration/timescale)
for view, hashes in proof['files'].items():
    for name, digest in hashes.items():
        assert sha(M / 'proofs' / view / name) == digest

# This file is authored only after the agent actually opens all recorded images.
inspection = json.loads((H / 'VISUAL_REVIEW.json').read_text())
assert inspection['candidate_sha256'] == EXPECTED
assert inspection['inspected_native_frames'] == 435
assert inspection['inspected_banks'] == media['banks']
assert inspection['inspected_proofs'] == proof['files']
cleanup = []
for leaf in ['frames', 'rgb']:
    p = M / leaf
    resolved = p.resolve()
    assert resolved.parent == M.resolve() and not p.is_symlink()
    files = [f for f in p.rglob('*') if f.is_file()]
    cleanup.append(dict(path=str(resolved), files=len(files), logical_bytes=sum(f.stat().st_size for f in files)))
    shutil.rmtree(p)
receipt = dict(
    utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    state='REFRESHED_UNCHANGED_R2_PREVIEW_AUTHOR_PENDING',
    candidate=old['candidate'], candidate_sha256=EXPECTED,
    original_receipt_sha256=sha(BASE / 'REVIEW_RECEIPT.json'),
    source_checks={str(ORIGINAL / name): sha(ORIGINAL / name) for name in ['native_checks.json', 'asset_checks.json']},
    refresh_helpers={str(p.relative_to(R)):sha(p) for p in H.glob('*.py')},
    check_coverage='Same frozen R2 candidate and recorded289 half-frame checks reverified by hash; no new mesh/motion edit or claim of rerunning contacts.',
    media={str(p):sha(p) for p in M.rglob('*') if p.is_file()},
    videos=videos, containers=containers, removed_reproducible=cleanup,
    current_render_receipt_sha256=sha(S / 'selected_render_receipt.json'),
    visual_review_sha256=sha(H / 'VISUAL_REVIEW.json'),
    limits=old['limits'], author_approved=False, deployment='None',
    generated_media_expiry='24h; editable scene/frozen recipes/evidence preserved outside disposable review root')
(H / 'REVIEW_RECEIPT.json').write_text(json.dumps(receipt, indent=2) + '\n')
print('REFRESH_PACKAGED', len(receipt['media']), 'compact media files; author pending')

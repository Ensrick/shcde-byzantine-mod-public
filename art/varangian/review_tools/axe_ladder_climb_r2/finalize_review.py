"""Record completed same-agent native-image inspection and MP4 container checks.

Run only after opening all 24 chronological banks, all nine native carry proofs,
and all four matched before/after stills. This records human-visible review work;
numeric results alone do not establish visual acceptance.
"""
import datetime
import json
import struct
from PIL import Image, ImageDraw
from common import H, M, S, record, sha

x = json.loads((S / 'manifest.json').read_text())
media = json.loads((S / 'media_inputs.json').read_text())
videos = json.loads((S / 'video_receipt.json').read_text())
assert sha(x['candidate']) == media['candidate_sha256'] == x['candidate_sha256']
assert len(media['banks']) == 24
for bank in media['banks']:
    assert sha(bank['path']) == bank['sha256']

containers = {}
for view, video in videos.items():
    data = (M / f'axe_climb_{view}.mp4').read_bytes()
    i = data.index(b'mdhd')
    version = data[i + 4]
    if version == 0:
        timescale, duration = struct.unpack_from('>II', data, i + 16)
    else:
        assert version == 1
        timescale = struct.unpack_from('>I', data, i + 24)[0]
        duration = struct.unpack_from('>Q', data, i + 28)[0]
    count = struct.unpack_from('>I', data, data.index(b'stsz') + 12)[0]
    assert count == 145 and abs(duration / timescale - 145 / 30) < 1e-6
    assert sha(video['path']) == video['sha256']
    containers[view] = dict(path=video['path'], sha256=video['sha256'],
                            samples=count, timescale=timescale,
                            duration_ticks=duration, seconds=duration / timescale)
record('container_checks.json', containers)

proof = json.loads((S / 'proof_receipt.json').read_text())
assert proof['candidate_sha256'] == x['candidate_sha256']
proofs = []
for view, hashes in proof['files'].items():
    for name, digest in hashes.items():
        p = M / 'proofs' / view / name
        assert sha(p) == digest
        proofs.append(dict(path=str(p), sha256=digest))
comparison = json.loads((S / 'comparison_receipt.json').read_text())
assert len(proofs) == 9 and len(comparison) == 4
for row in comparison:
    assert sha(row['path']) == row['sha256']

sheet = Image.new('RGB', (960, 1008), (183, 190, 196))
draw = ImageDraw.Draw(sheet)
for row in comparison:
    col = int(row['label'] == 'after')
    line = int(row['view'] == 'right')
    im = Image.open(row['path']).convert('RGBA')
    assert im.size == (480, 480)
    bg = Image.new('RGBA', im.size, (183, 190, 196, 255))
    bg.alpha_composite(im)
    sheet.paste(bg.convert('RGB'), (col * 480, line * 504))
    draw.text((col * 480 + 8, line * 504 + 484),
              f"{row['label'].upper()} / {row['view']} / native frame 000", fill=(15, 15, 15))
sheet.save(M / 'before_after.jpg', quality=95, subsampling=0)

visual = dict(
    utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    candidate_sha256=x['candidate_sha256'], source_sha256=x['source_sha256'],
    inspected_native_frames=435, inspected_banks=media['banks'],
    inspected_native_proofs=proofs, inspected_matched_stills=comparison,
    method='Same-agent direct view_image original-detail inspection of every native320px frame in chronological banks, all nine native480px proofs and all four matched native480px stills.',
    findings=[
        'Right-hip carry confirmed on the character, with blade facing body-forward. Side proofs show the broad head aligned along the body; front proofs show a narrow edge profile.',
        'Complete game and right-side banks show stable head/haft carry with no observed new penetration or lateral head spike through the climb.',
        'Opposite-quarter bank mostly hides the far-side axe; it supports body/cloak/shield continuity, not direct blade-direction proof.',
        'Top proofs partly occlude the head under cloak/shield; direct direction evidence comes from right/front native views and body-frame measurements.',
        'Body, normal fingers, cloak, shield, lean and visible ascent retain the source appearance; no ground shadow or gross new pose/cloth pop observed.',
        'Matched before/after captures verify the side change and reduced lateral projection with identical body pose/camera settings.'
    ],
    limits=[
        'No real-time playback or independent reviewer; all clips still require author visual/feel acceptance.',
        'Native320px banks can miss subpixel defects. Closeups cover three poses, not the entire timeline at480px.',
        'R1/R25 source palm/sole/rung and fitted-cloak limits retained, including the inherited2.641mm/frame mantle rendered-shell velocity diagnostic.',
        'Numeric sampled surface clearance does not establish continuous collision, containment, grasp-force or clinical joint limits.'
    ], author_approved=False)
(H / 'VISUAL_REVIEW.json').write_text(json.dumps(visual, indent=2) + '\n', encoding='utf-8')
print('VISUAL_REVIEW_RECORDED 435 frames,9 proofs,4 matched stills; author pending')

"""Verify clips and retain one side-view contact strip before removing generated frames."""
import json
import shutil
import struct

from PIL import Image, ImageDraw

from common import *

manifest = json.loads((WORK / 'manifest.json').read_text())
videos = json.loads((WORK / 'video_receipt.json').read_text())
assert set(videos) == {'game', 'side'}
assert sha(manifest['candidate']) == manifest['candidate_sha256']
for video in videos.values():
    path = Path(video['path'])
    assert path.resolve().parent == MEDIA.resolve()
    assert sha(path) == video['sha256'] and video['candidate_sha256'] == manifest['candidate_sha256']
    data = path.read_bytes()
    header = data.index(b'mdhd')
    assert data[header + 4] == 0
    scale, duration = struct.unpack_from('>II', data, header + 16)
    assert duration * 30 == scale * 145
    assert struct.unpack_from('>I', data, data.index(b'stsz') + 12)[0] == 145

strip = Image.new('RGB', (1280, 346), (221,225,230))
labels = ImageDraw.Draw(strip)
for column, frame in enumerate((0, 48, 96, 144)):
    source = MEDIA / 'rgb' / 'side' / f'{frame:03d}.png'
    with Image.open(source) as image:
        assert image.size == (320, 320)
        strip.paste(image, (column * 320, 0))
    labels.text((column * 320 + 8, 327), f'{frame / 30:.1f} s', fill=(22,22,22))
image_path = MEDIA / 'side_contact_strip.jpg'
strip.save(image_path, quality=94, subsampling=0)
with Image.open(image_path) as reopened:
    assert reopened.size == strip.size
    reopened.verify()

review = MEDIA.resolve(strict=True)
assert review.parent == Path('C:/CodexArtReviews').resolve(strict=True) and not MEDIA.is_symlink()
removed = 0
for name in ('frames', 'rgb', 'banks'):
    folder = MEDIA / name
    assert folder.resolve(strict=True).parent == review and not folder.is_symlink()
    descendants = list(folder.rglob('*'))
    assert all(path.resolve().is_relative_to(folder.resolve()) and not path.is_symlink() for path in descendants)
    removed += sum(path.is_file() for path in descendants)
    shutil.rmtree(folder)
write('delivery.json', dict(candidate_sha256=manifest['candidate_sha256'], videos=videos,
                           side_strip={'path': str(image_path), 'sha256': sha(image_path)},
                           removed_intermediates=removed, author_review='pending'))
print('Packaged two complete 145-frame climbs and removed', removed, 'intermediate files.')

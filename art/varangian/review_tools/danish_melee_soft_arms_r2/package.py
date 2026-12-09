"""Verify both finished clips and remove only their generated frames and banks."""
import shutil
import struct

from common import *

receipt = read(WORK/'video_receipt.json')
checks = read(WORK/'checks.json')
visual = read(WORK/'visual.json')
assert receipt['candidate_sha256'] == checks['candidate_sha256'] == visual['candidate_sha256'] == sha(CANDIDATE)
assert visual['inspected_images']==164
assert set(receipt['videos'])=={'game','side'}
for clip in receipt['videos'].values():
    path=Path(clip['path'])
    assert path.resolve().parent==MEDIA.resolve() and sha(path)==clip['sha256']
    data=path.read_bytes()
    index=data.index(b'mdhd')
    assert data[index+4]==0
    scale,duration=struct.unpack_from('>II',data,index+16)
    assert duration*30==scale*163
    assert struct.unpack_from('>I',data,data.index(b'stsz')+12)[0]==163

root=MEDIA.resolve(strict=True)
assert root.parent==Path('C:/CodexArtReviews').resolve(strict=True) and not MEDIA.is_symlink()
removed=0
for name in ('frames','rgb','banks'):
    folder=MEDIA/name
    assert folder.resolve(strict=True).parent==root and not folder.is_symlink()
    paths=list(folder.rglob('*'))
    assert all(path.resolve().is_relative_to(folder.resolve()) and not path.is_symlink() for path in paths)
    removed+=sum(path.is_file() for path in paths)
    shutil.rmtree(folder)
write('delivery.json',dict(**receipt,visual_sha256=sha(WORK/'visual.json'),removed_intermediates=removed,
      author_review='pending'))

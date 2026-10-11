"""Deliver dark comparison sheets without changing native art or old evidence."""
from pathlib import Path
import hashlib, json, shutil

HERE = Path(__file__).resolve().parent
source = json.loads((HERE/'scene_receipt.json').read_text())
media = json.loads((HERE/'media_dark_receipt.json').read_text())
render = json.loads((HERE/'render_receipt.json').read_text())


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


assert sha(source['scene']) == source['scene_sha256'] == media['scene_sha256']
assert sha(source['source_scene']) == source['source_sha256']
root = Path('C:/Users/danjo/Downloads/Mameluke_R94_Color_Review')
target = root/'review_dark'
assert not target.exists()
for row in render['images']:
    assert sha(row['path']) == row['sha256'] == sha(root/'native_palettes'/Path(row['path']).name)
for row in media['outputs']:
    assert sha(row['path']) == row['sha256']
shutil.copytree(Path(source['scene']).parent/'review_dark', target)
for row in media['outputs']:
    assert sha(target/Path(row['path']).name) == row['sha256']
receipt = dict(gallery=str(target/'index.html'), scene_sha256=source['scene_sha256'],
    all36_native_png_hashes_unchanged=True, source_native_disk_hashes_unchanged=True,
    background_rgb=media['background_rgb'], copied_outputs=media['outputs'],
    method='Same original transparent PNGs composited on dark neutral grey with light labels; gallery CSS changed. No rerender or image tinting.',
    previous_gallery_and_backup_unchanged=True, author_review='pending', installed=False)
path = HERE/'gallery_dark_receipt.json'
assert not path.exists()
path.write_text(json.dumps(receipt, indent=2)+'\n')
print('Dark gallery ready:', target/'index.html')

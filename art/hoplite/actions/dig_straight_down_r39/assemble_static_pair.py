"""Compare two saved static poses using unchanged native image pixels."""
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw

H = Path(__file__).resolve().parent
ROOT = H.parents[3]

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

manifests = [H / 'out/review_start_r2/render_manifest.json',
             H / 'out/review_end_proposal/render_manifest.json']
sources = []
panels = {}
for column, path in enumerate(manifests):
    m = json.loads(path.read_bytes())
    assert len(m['records']) == 1 and len(m['frames']) == 1
    assert sha(ROOT / m['source_scene']) == m['source_sha256']
    sources.append({'path': path.relative_to(ROOT).as_posix(), 'sha256': sha(path),
                    'scene': m['source_scene'], 'scene_sha256': m['source_sha256']})
    for view in ('front', 'right', 'left', 'back'):
        r = m['records'][0]['views'][view]
        p = path.parent / r['image']
        assert sha(p) == r['sha256']
        im = Image.open(p).convert('RGB')
        assert im.size == (480, 480)
        panels[(column, view)] = im
out = H / 'out/start_and_shove_4view.png'
assert not out.exists() and not out.with_suffix('.json').exists()
board = Image.new('RGB', (960, 2084), (225, 224, 215))
draw = ImageDraw.Draw(board)
draw.text((10, 12), 'START: corrected initial stance', fill=(20,20,20))
draw.text((490, 12), 'SHOVE: proposed static pose', fill=(20,20,20))
for row, view in enumerate(('front', 'right', 'left', 'back')):
    y = 44 + row * 510
    for column in (0, 1):
        x = column * 480
        draw.text((x + 8, y + 8), view, fill=(20,20,20))
        board.paste(panels[(column, view)], (x, y + 30))
board.save(out)
out.with_suffix('.json').write_text(json.dumps({
    'schema': 'hoplite_r39_static_pair_native_pixels/1',
    'scope': 'Eight unscaled native images with label margins; two static poses, no connecting animation.',
    'sources': sources, 'output': out.relative_to(ROOT).as_posix(),
    'output_sha256': sha(out), 'author_approved': False,
    'left_grip': 'End restores p14 orientation/radial position at the unchanged M36 shaft station; underhand role retained. Exact M36 orientation is deliberately changed.'
}, indent=2) + '\n', encoding='utf-8')
print(out)

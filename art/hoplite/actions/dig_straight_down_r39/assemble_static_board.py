"""Four unscaled native views with labels; never changes source pixels."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw

H = Path(__file__).resolve().parent
ROOT = H.parents[3]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--manifest', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--label', required=True)
a = p.parse_args()
manifest = a.manifest.resolve()
out = a.out.resolve()
if out.exists() or out.with_suffix('.json').exists():
    raise ValueError('Fresh outputs required')
m = json.loads(manifest.read_bytes())
if len(m['frames']) != 1 or len(m['records']) != 1:
    raise ValueError('One static frame required')
row = m['records'][0]
images = {}
pins = []
for view in ('front', 'back', 'left', 'right'):
    r = row['views'][view]
    source = manifest.parent / r['image']
    if sha(source) != r['sha256']:
        raise ValueError('Native image differs: ' + view)
    im = Image.open(source).convert('RGB')
    images[view] = im
    pins.append({'view': view, 'path': source.relative_to(ROOT).as_posix(),
                 'sha256': r['sha256'], 'size': list(im.size)})
if len({im.size for im in images.values()}) != 1:
    raise ValueError('Equal native view dimensions required')
w, h = images['front'].size
label_h = 30
board = Image.new('RGB', (2*w, 2*(h+label_h)), (225, 224, 215))
draw = ImageDraw.Draw(board)
for i, (view, im) in enumerate(images.items()):
    x, y = (i % 2)*w, (i // 2)*(h+label_h)
    draw.text((x+8, y+8), view + ' | ' + a.label, fill=(20,20,20))
    board.paste(im, (x, y+label_h))
out.parent.mkdir(parents=True, exist_ok=True)
board.save(out)
receipt = {'schema': 'hoplite_native_static_board/1',
           'scope': 'Unscaled native image copies with label margins only; no motion or approval claim.',
           'render_manifest': manifest.relative_to(ROOT).as_posix(),
           'render_manifest_sha256': sha(manifest), 'source_scene': m['source_scene'],
           'source_sha256': m['source_sha256'], 'native_images': pins,
           'output': out.relative_to(ROOT).as_posix(), 'output_sha256': sha(out)}
out.with_suffix('.json').write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf-8')
print(json.dumps({'board': str(out), 'sha256': sha(out)}))

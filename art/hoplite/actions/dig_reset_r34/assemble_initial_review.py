"""Assemble native static initial-pose renders without altering their pixels."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
from PIL import Image, ImageDraw, ImageFont

H = Path(__file__).resolve().parent
R = H.parents[3]
V = R / 'art/hoplite/review/dig_reset_r34'
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--scene', type=Path, required=True)
parser.add_argument('--raw', type=Path, required=True)
parser.add_argument('--review', type=Path, required=True)
args = parser.parse_args()
SCENE = args.scene.resolve()
RAW = args.raw.resolve()
V = args.review.resolve()
if not SCENE.is_relative_to(H / 'out') or not RAW.is_relative_to(H / 'out'):
    raise ValueError('Use an owned saved static scene and fresh native render directory')
if not V.is_relative_to(R / 'art/hoplite/review/dig_reset_r34'):
    raise ValueError('Use the owned R34 review directory')
if (V / 'composite_manifest.json').exists():
    raise ValueError('Preserve prior pixel evidence; select a fresh review directory')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rec(path):
    return {'path': path.relative_to(R).as_posix(), 'sha256': sha(path)}


def font(size):
    return ImageFont.truetype('C:/Windows/Fonts/arial.ttf', size)


receipt = json.loads((RAW / 'render_manifest.json').read_text(encoding='utf-8'))
assert receipt['source_sha256'] == sha(SCENE)
assert receipt['static_case_sha256'] == sha(H / 'case.json')
assert receipt['frames'] == [1]
new = {}
for view, row in receipt['records'][0]['views'].items():
    source = RAW / row['image']
    assert sha(source) == row['sha256']
    target = V / 'initial' / view / 'f00001.png'
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    new[view] = target

labels = [('right', 'Side: shield hidden for arm review'),
          ('front34', 'Oblique: equipped'),
          ('left', 'Opposite side: equipped'),
          ('game', 'Raised game angle: equipped')]
board = Image.new('RGB', (960, 1090), '#edeae4')
draw = ImageDraw.Draw(board)
draw.text((18, 12), 'Initial digging stance: blade aimed beside the left foot', font=font(24), fill='#292824')
for i, (view, label) in enumerate(labels):
    x = (i % 2) * 480
    y = 58 + (i // 2) * 514
    draw.text((x + 14, y), label, font=font(17), fill='#292824')
    with Image.open(new[view]) as source:
        assert source.size == (480, 480)
        board.paste(source.convert('RGB'), (x, y + 26))
preview = V / 'initial_hold_four_views.png'
board.save(preview)

manifest = {
    'schema': 'hoplite_near_body_initial_review_r34/1',
    'scope': 'ONE initial static hold only. Native rendered pixels; no connecting action or author approval.',
    'native_initial': rec(SCENE),
    'native_images': [rec(p) for p in new.values()],
    'comparison_included': False,
    'boards': [rec(preview)],
    'render_manifest': rec(RAW / 'render_manifest.json'),
    'right_shield_hidden_diagnostic': True,
    'author_approved': False,
    'installed': False,
}
(V / 'composite_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8', newline='\n')
print('R34_INITIAL_BOARDS', json.dumps(manifest['boards']))

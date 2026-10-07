"""Matched production-material storage proof with native post-render team tint."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
p = argparse.ArgumentParser()
p.add_argument('--before', type=Path, required=True)
p.add_argument('--after', type=Path, required=True)
p.add_argument('--palette', type=Path, required=True)
p.add_argument('--font', required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args()
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
team = np.array(json.loads(a.palette.read_text())['colours'][1]['rgb'])
report = json.loads((a.after / 'render.json').read_text())
font = ImageFont.truetype(a.font, 17)
checks = []

def panel(root, view):
    rgb = np.array(Image.open(root / f'neutral_{view}_001.png').convert('RGBA'))
    mask = np.array(Image.open(root / f'mask_{view}_001.png').convert('RGBA'))
    assert np.array_equal(rgb[:, :, 3], mask[:, :, 3])
    coverage = mask[:, :, :1].astype(float) / 255
    tinted = rgb.copy()
    tinted[:, :, :3] = np.rint(rgb[:, :, :3] * (1 - coverage + coverage * team)).clip(0, 255).astype(np.uint8)
    assert np.array_equal(tinted[coverage[:, :, 0] == 0], rgb[coverage[:, :, 0] == 0])
    y, x = np.where(tinted[:, :, 3] > 0)
    checks.append(dict(view=view, image_pixels=len(x), minimum_margin=int(min(x.min(), y.min(), 399-x.max(), 439-y.max()))))
    canvas = Image.new('RGBA', (400, 440), (214, 222, 226, 255))
    canvas.alpha_composite(Image.fromarray(tinted))
    return canvas.convert('RGB')

views = report['views']
sheet = Image.new('RGB', (800, 478 * len(views)), (243, 246, 247))
draw = ImageDraw.Draw(sheet)
for row, view in enumerate(views):
    for col, root in enumerate((a.before, a.after)):
        sheet.paste(panel(root, view), (400 * col, 478 * row + 32))
        label = ('R27 floating' if col == 0 else 'R28 flank-supported') + ' | ' + view.replace('_', ' ')
        draw.text((400 * col + 10, 478 * row + 7), label, font=font, fill=(26, 34, 38))
a.out.parent.mkdir(parents=True, exist_ok=True)
sheet.save(a.out)
assert all(row['image_pixels'] > 1500 and row['minimum_margin'] >= 2 for row in checks)
a.out.with_suffix('.json').write_text(json.dumps(dict(state='PROPOSED storage fit only',
    candidate_sha256=report['candidate_sha256'], palette_sha256=sha(a.palette), image_sha256=sha(a.out),
    views=views, frame=1, checks=checks, pickup_approval=False), indent=2))
print(a.out, flush=True)

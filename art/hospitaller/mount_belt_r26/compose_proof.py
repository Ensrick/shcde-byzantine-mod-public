"""Compose the diagnostic renders without altering geometry or material appearance."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

p = argparse.ArgumentParser()
p.add_argument('--raw', type=Path, required=True)
p.add_argument('--palette', type=Path, required=True)
p.add_argument('--font', required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args()
font = ImageFont.truetype(a.font, 17)
team = np.array(json.loads(a.palette.read_text())['colours'][1]['rgb'])
canvas = Image.new('RGB', (1920, 600), (243, 246, 247))
draw = ImageDraw.Draw(canvas)
for i, (name, view) in enumerate((('standing', 'side'), ('mounted', 'side'), ('standing', 'threequarter'), ('mounted', 'threequarter'))):
    neutral = np.array(Image.open(a.raw / f'{name}_{view}_neutral.png').convert('RGBA'))
    mask = np.array(Image.open(a.raw / f'{name}_{view}_mask.png').convert('RGBA'))
    coverage = mask[:, :, :1].astype(float) / 255
    result = neutral.copy()
    result[:, :, :3] = np.rint(neutral[:, :, :3] * (1 - coverage + coverage * team)).clip(0, 255).astype(np.uint8)
    assert np.array_equal(result[:, :, 3], neutral[:, :, 3])
    assert np.count_nonzero(result[:, :, 3]) > 5000
    panel = Image.new('RGBA', (480, 540), (214, 222, 226, 255))
    panel.alpha_composite(Image.fromarray(result))
    canvas.paste(panel.convert('RGB'), (480 * i, 32))
    draw.text((480 * i + 12, 8), ('Original standing' if name == 'standing' else 'Riding endpoint trial') + ' | ' + view, font=font, fill=(26, 34, 38))
draw.text((12, 578), 'Attachment diagnostic only. Cloak, shield and horse hidden. Full mounting clearance remains unresolved.', font=font, fill=(26, 34, 38))
a.out.parent.mkdir(parents=True, exist_ok=True)
canvas.save(a.out)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
print(json.dumps(dict(file=a.out.name, sha256=sha(a.out), bytes=a.out.stat().st_size, palette_sha256=sha(a.palette))))

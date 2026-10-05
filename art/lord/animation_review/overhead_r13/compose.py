"""Arrange actual Blender review pixels; do not alter the rendered model."""
from pathlib import Path
import hashlib
import json
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parent
selected = root / 'raised'
receipt = json.loads((selected / 'render.json').read_text())
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
assert sha(selected / 'Lord_R13_Overhead_Preparation.blend') == receipt['scene_sha256']
assert sha(root / 'render.py') == receipt['script_sha256']
try:
    font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 23)
except OSError:
    font = ImageFont.load_default()
canvas = Image.new('RGB', (1800, 800), (30, 34, 40))
draw = ImageDraw.Draw(canvas)
for column, (key, label) in enumerate((('front', 'Front'), ('quarter', 'Three-quarter'), ('right', 'Side'))):
    source = selected / 'frames' / f'{key}.png'
    assert sha(source) == receipt['images'][key]
    with Image.open(source) as im:
        assert im.size == (600, 750)
        canvas.paste(im.convert('RGB'), (600 * column, 50))
    draw.text((column * 600 + 20, 11), label, font=font, fill=(235, 237, 240))
out = selected / 'overhead_review.png'
canvas.save(out)
(selected / 'composition.json').write_text(json.dumps({
    'scene_sha256': receipt['scene_sha256'],
    'composition_script_sha256': sha(Path(__file__)),
    'output_sha256': sha(out),
    'operations': 'Unscaled front, quarter and right PNGs arranged with labels only',
}, indent=2) + '\n')
print(out)

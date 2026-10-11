"""Matched native pixels on neutral grey; no image tinting or retouching."""
from pathlib import Path
import hashlib, json
from PIL import Image, ImageDraw, ImageFont

H = Path(__file__).resolve().parent
scene = json.loads((H/'scene_receipt.json').read_text())
root = Path(scene['scene']).parent
source = root/'proof_v2'
out = root/'proof_review'
assert not out.exists(), 'Preserve the earlier review output'
out.mkdir()
bg = (75, 78, 82)
font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 28)
rows = []
for view in ['upper', 'mounted', 'front', 'side']:
    canvas = Image.new('RGB', (1800, 948), bg)
    for column, label in enumerate(['before', 'after']):
        path = source/(label+'_'+view+'.png')
        image = Image.open(path).convert('RGBA')
        assert image.size == (900, 900)
        canvas.paste(image, (column*900, 48), image)
        text = 'Before (R94)' if label == 'before' else 'Corrected candidate (R95)'
        ImageDraw.Draw(canvas).text((column*900+16, 10), text, font=font, fill=(239,240,242))
    dest = out/(view+'_before_after.jpg')
    canvas.save(dest, quality=96)
    rows.append(dict(path=str(dest), sha256=hashlib.sha256(dest.read_bytes()).hexdigest(), view=view))
(H/'proof_media_receipt.json').write_text(json.dumps(dict(outputs=rows, background_rgb=bg,
    method='Original native alpha over neutral grey; labels and arrangement only, no resizing, tinting or retouching.',
    author_review='pending'), indent=2))
print('Prepared four exact-pixel before/after sheets on dark grey.')

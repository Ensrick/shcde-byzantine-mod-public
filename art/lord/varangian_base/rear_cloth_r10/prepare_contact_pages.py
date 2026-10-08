"""Review all numbered PNG samples as untouched tiles, layout only.

Usage: python prepare_contact_pages.py INPUT_DIR FRESH_OUTPUT_DIR
"""
from pathlib import Path
from PIL import Image, ImageDraw
import sys, json, hashlib

source, out = map(Path, sys.argv[-2:])
assert source.is_dir() and not out.exists()
files = sorted(source.glob('*.png'))
assert files
out.mkdir(parents=True)
width, height = Image.open(files[0]).size
rows = []
for offset in range(0, len(files), 20):
    batch = files[offset:offset+20]
    page = Image.new('RGB', (width*4, (height+18)*5), (28,28,28))
    draw = ImageDraw.Draw(page)
    for index, path in enumerate(batch):
        tile = Image.open(path).convert('RGB')
        assert tile.size == (width, height)
        x, y = index%4*width, index//4*(height+18)
        draw.text((x+4,y+2), path.name, fill=(230,230,230))
        page.paste(tile, (x,y+18))
    dest = out/f'page_{offset//20+1:02d}.png'
    page.save(dest)
    rows.append(dict(page=str(dest), inputs=[str(p) for p in batch],
                     sha256=hashlib.sha256(dest.read_bytes()).hexdigest()))
(out/'coverage.json').write_text(json.dumps(dict(source=str(source),
    frames=len(files),pages=rows,scope='All source PNGs tiled without asset edits; not playback or author acceptance.'),indent=2))
print('Review tiles',len(files),'on',len(rows),'pages:',out)

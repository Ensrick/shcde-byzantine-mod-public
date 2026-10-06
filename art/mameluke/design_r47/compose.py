"""R47 boards from a render receipt: per ornament and state, all eight palettes; plus the red mounted views.
Usage: py -3 compose.py [receipt name, default render_receipt.json]"""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

H = Path(__file__).resolve().parent
r = json.loads((H / (sys.argv[1] if len(sys.argv) > 1 else 'render_receipt.json')).read_text())
out = Path(r['renders'][0]['path']).parent.parent
font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 20)
LABELS = {'A_swallowtail': 'A: swallow-tailed pennon', 'B_streamer': 'B: long streamer', 'C_tassel': 'C: silk tassel'}
STATE = {'standing': 'standing, still air', 'riding': 'riding, canter headwind'}


def tile(path):
    im = Image.open(path).convert('RGBA'); bg = Image.new('RGBA', im.size, (0, 0, 0, 255)); bg.alpha_composite(im)
    return bg.convert('RGB')


groups = sorted({(x['variant'], x['state']) for x in r['renders']})
for key, state in groups:
    tiles = [x for x in r['renders'] if (x['variant'], x['state'], x['view']) == (key, state, 'closeup')]
    w, h = Image.open(tiles[0]['path']).size
    board = Image.new('RGB', (4 * w, 2 * (h + 32) + 40), '#25272d'); d = ImageDraw.Draw(board)
    d.text((10, 8), f'{LABELS[key]}, {STATE[state]} (cloth physics)', font=font, fill='white')
    for k, t in enumerate(tiles):
        x, y = (k % 4) * w, 40 + (k // 4) * (h + 32)
        board.paste(tile(t['path']), (x, y + 32)); d.text((x + 8, y + 6), f"{t['name']} (palette {t['palette']})", font=font, fill='white')
    dest = out / f'{key}_{state}_all_palettes.jpg'; board.save(dest, quality=93); print(dest)

mounted = [x for x in r['renders'] if x['view'] == 'mounted']
w, h = Image.open(mounted[0]['path']).size
board = Image.new('RGB', (len(mounted) * w, h + 36), '#25272d'); d = ImageDraw.Draw(board)
for k, t in enumerate(mounted):
    board.paste(tile(t['path']), (k * w, 36)); d.text((k * w + 8, 8), f"{LABELS[t['variant']]}, {t['state']}", font=font, fill='white')
dest = out / ('mounted_red_' + '_'.join(sorted({x['variant'] for x in mounted})) + '.jpg'); board.save(dest, quality=93); print(dest)

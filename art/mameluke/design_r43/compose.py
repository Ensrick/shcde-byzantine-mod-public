"""Two 4x2 boards (mounted, upper body) of the R43 team-colour preview, one tile per game palette."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

H = Path(__file__).resolve().parent
r = json.loads((H / 'render_receipt.json').read_text())
out = Path(r['renders'][0]['path']).parent
font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 22)
for view in ('mounted', 'upper'):
    tiles = [x for x in r['renders'] if x['view'] == view]
    w, h = Image.open(tiles[0]['path']).size
    board = Image.new('RGB', (4 * w, 2 * (h + 36)), '#25272d'); d = ImageDraw.Draw(board)
    for k, t in enumerate(tiles):
        im = Image.open(t['path']).convert('RGBA'); bg = Image.new('RGBA', im.size, (0, 0, 0, 255)); bg.alpha_composite(im)
        x, y = (k % 4) * w, (k // 4) * (h + 36)
        board.paste(bg.convert('RGB'), (x, y + 36))
        d.text((x + 10, y + 7), f"{t['name']} (palette {t['palette']})", font=font, fill='white')
    dest = out.parent / f'team_colours_{view}.jpg'; board.save(dest, quality=93); print(dest)

"""Eight-colour team board: the stock Crusader Lord beside ours, with the game's own tint (Claude, 2026-10-06).

System Python with Pillow:
  py -3 team_board.py <out.png> <stock_dir> <stock slots, comma list> <our_dir> <our views, comma list>

The game tints a sprite as colour x ((1 - m) + m x palette): m is the team mask's red channel,
palette the player colour from spriteLoader.defaultColours (runtime/preview/tools/
preview_hoplite_team_colour.py). Our passes come from team_preview.py (mask red = 1). Stock
sprites (stock_lord_<slot>.png and _m.png, read-only from the game) hold Firefly pixels: the board
is a local review image only and is never committed or shipped. Also prints the mean brightness
of the team pixels of each row.
"""
import sys
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'runtime/preview/tools'))
from preview_hoplite_team_colour import PALETTE      # noqa: E402
NAMES = ['red', 'blue', 'orange', 'yellow', 'purple', 'grey', 'light blue', 'green']   # palette entries 1-8
out = Path(sys.argv[1]); stock_dir, our_dir = Path(sys.argv[2]), Path(sys.argv[4])
rows = [('stock Lord', stock_dir / f'stock_lord_{s}.png', stock_dir / f'stock_lord_{s}_m.png') for s in sys.argv[3].split(',')]
rows += [('our Lord', our_dir / f'{v}_colour.png', our_dir / f'{v}_mask.png') for v in sys.argv[5].split(',')]
SCALE, CELL = 3, 128
def tile(colour, mask, team):
    c = np.asarray(Image.open(colour).convert('RGBA'), float); m = np.asarray(Image.open(mask).convert('RGBA'), float)[:, :, :1] / 255
    t = c.copy(); t[:, :, :3] = np.clip(np.rint(c[:, :, :3] * ((1 - m) + m * np.array(team))), 0, 255)
    im = Image.fromarray(t.astype(np.uint8), 'RGBA'); box = im.getchannel('A').getbbox()
    cx, cy = (box[0] + box[2]) // 2, (box[1] + box[3]) // 2
    im = im.crop((cx - CELL // 2, cy - CELL // 2 - 6, cx + CELL // 2, cy + CELL // 2 - 6))
    bg = Image.new('RGBA', im.size, (103, 95, 83, 255)); bg.alpha_composite(im)
    return bg.convert('RGB').resize((CELL * SCALE, CELL * SCALE), Image.NEAREST)
W = CELL * SCALE; board = Image.new('RGB', (W * 8 + 120, W * len(rows) + 24), (44, 42, 39)); d = ImageDraw.Draw(board)
for j, name in enumerate(NAMES): d.text((120 + j * W + 6, 6), name, fill='white')
for i, (label, colour, mask) in enumerate(rows):
    d.text((6, 24 + i * W + W // 2), label, fill='white')
    for j in range(8): board.paste(tile(colour, mask, PALETTE[j + 1]), (120 + j * W, 24 + i * W))
    c = np.asarray(Image.open(colour).convert('RGBA'), float) / 255; m = np.asarray(Image.open(mask).convert('RGBA'), float) / 255
    sel = (c[:, :, 3] > .9) & (m[:, :, 0] > .5)
    print(label, Path(colour).name, 'team pixels', int(sel.sum()), 'mean brightness', round(float((c[sel][:, :3] @ [.2126, .7152, .0722]).mean()), 3))
board.save(out); print('board ->', out)

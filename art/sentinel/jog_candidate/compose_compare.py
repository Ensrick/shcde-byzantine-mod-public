"""Make a before/after contact sheet from native-size game-camera renders."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
SRC = HERE / 'review'
KEYS = (1, 5, 9, 13, 17, 21, 25, 29)
FONT = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 17)
LABEL = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 15)
with Image.open(SRC / 'before_f1_01.png') as probe:
    width, height = probe.size
scale = 2
cell_w, cell_h = width * scale + 8, height * scale + 24
sheet = Image.new('RGB', (cell_w * len(KEYS) + 20, cell_h * 4 + 22), (30, 33, 38))
d = ImageDraw.Draw(sheet)
for row, (facing, label) in enumerate(((1, 'BEFORE'), (1, 'GROUNDED'), (3, 'BEFORE'), (3, 'GROUNDED'))):
    key = 'before' if label == 'BEFORE' else 'after'
    y = 10 + row * cell_h
    d.text((12, y), f'FACING {facing}  {label}  (57.37 px/m shown 2x)', font=FONT, fill=(245, 239, 224))
    for col, frame in enumerate(KEYS):
        with Image.open(SRC / f'{key}_f{facing}_{frame:02d}.png') as src:
            im = src.convert('RGB').resize((width * scale, height * scale), Image.Resampling.NEAREST)
        x = 10 + col * cell_w
        sheet.paste(im, (x, y + 20))
        d.text((x + 4, y + height * scale + 21), f'{frame:02d}', font=LABEL, fill=(220, 216, 203))
out = SRC / 'sentinel_jog_before_after.png'
sheet.save(out)
print(out, sheet.size)

"""Compare first half of the carrier cycle at the same game-camera scale."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
KEYS = (1, 3, 5, 7, 9, 11, 13, 15)
VARIANTS = (('current', 'INSTALLED GROUNDED'),
            ('long', 'ORIGINAL LONG LEG PATH, LOWERED'),
            ('double', 'TWO GROUNDED STRIDES / RUN CYCLE'))
FONT = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 17)
SMALL = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 15)
with Image.open(HERE / 'review/current/f1_01.png') as test:
    w, h = test.size
scale = 2
cell_w, cell_h = w * scale + 8, h * scale + 28
sheet = Image.new('RGB', (cell_w * len(KEYS) + 20,
                          cell_h * len(VARIANTS) * 2 + 24), (31, 34, 39))
draw = ImageDraw.Draw(sheet)
for fi, facing in enumerate((1, 3)):
    for vi, (folder, title) in enumerate(VARIANTS):
        row = fi * len(VARIANTS) + vi
        y = 9 + row * cell_h
        draw.text((12, y), f'FACING {facing} · {title} · 57.37 px/m, shown 2×',
                  font=FONT, fill=(245, 240, 225))
        for i, frame in enumerate(KEYS):
            with Image.open(HERE / f'review/{folder}/f{facing}_{frame:02d}.png') as src:
                im = src.convert('RGB').resize((w*scale, h*scale), Image.Resampling.NEAREST)
            x = 10 + i*cell_w
            sheet.paste(im, (x, y+22))
            draw.text((x+4, y+h*scale+23), f'{frame:02d}', font=SMALL, fill=(220, 215, 202))
out = HERE / 'review/sentinel_jog_three_way.png'
sheet.save(out)
print(out, sheet.size)

"""One labelled review sheet: game facings 1/3 and a readable 3/4 lineup."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
WORK, REVIEW = HERE / '_work', HERE / 'review'
REVIEW.mkdir(exist_ok=True)
views = (
    ('GAME CAMERA · FACING 1 · 57.37 PX/M · 3×', WORK / 'lineup_g1.png', 3),
    ('GAME CAMERA · FACING 3 · 57.37 PX/M · 3×', WORK / 'lineup_g3.png', 3),
    ('THREE QUARTER · OUTFIT DETAIL', WORK / 'lineup_3q.png', 1),
)
units = ('HOPLITE', 'VANGUARD', 'SENTINEL', 'CATAPHRACT', 'VARANGIAN',
         'FIRE SIPHONER', 'ICON BEARER', 'BORDER RIDER')
font_path = 'C:/Windows/Fonts/arial.ttf'
font = ImageFont.truetype(font_path, 22)
small = ImageFont.truetype(font_path, 15)
imgs = [(name, Image.open(path).convert('RGB').resize(
    (Image.open(path).width * scale, Image.open(path).height * scale), Image.Resampling.NEAREST))
    for name, path, scale in views]
width = max(im.width for _, im in imgs) + 36
height = sum(im.height + 70 for _, im in imgs) + 40
sheet = Image.new('RGB', (width, height), (35, 38, 43))
d = ImageDraw.Draw(sheet)
y = 18
for label, im in imgs:
    d.text((18, y), label, font=font, fill=(232, 229, 218))
    y += 34
    sheet.paste(im, ((width - im.width) // 2, y))
    y += im.height + 5
    cell = im.width / 8
    for i, unit in enumerate(units):
        text_width = d.textlength(unit, font=small)
        d.text(((width - im.width) // 2 + cell * (i+0.5) - text_width/2, y), unit,
               font=small, fill=(217, 211, 197))
    y += 31
output = REVIEW / 'lineup_sheet.png'
if output.exists():
    i = 1
    while (REVIEW / f'lineup_sheet.png.bak.v{i}').exists():
        i += 1
    output.rename(REVIEW / f'lineup_sheet.png.bak.v{i}')
sheet.save(output)
print(output, sheet.size)

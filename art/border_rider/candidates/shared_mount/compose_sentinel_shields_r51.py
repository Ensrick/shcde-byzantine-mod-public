"""Label actual native renders; no shield image alterations."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
OUT = REPO / 'art/border_rider/review/sentinel_shields_r51'
rows = json.loads((OUT / 'receipt.json').read_text())['patterns']
labels = ['Chi-Rho', 'Flower border', 'Crescent and star', 'Tetragrammatic cross',
          'Cross with four discs', 'Eight-point star', 'Diamond ring']
font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 24)
for kind, filename in [('shield', 'seven_sentinel_shields_red.jpg'), ('rider', 'seven_rider_shields_red.jpg')]:
    sheet = Image.new('RGB', (2080, 1128), (38, 40, 42))
    draw = ImageDraw.Draw(sheet)
    for index, (row, label) in enumerate(zip(rows, labels)):
        path = OUT / (row['key'] + '_' + kind + '.png')
        with Image.open(path) as src:
            src.load()
            assert src.size == ((520, 520) if kind == 'shield' else (640, 640))
            rgba = src.convert('RGBA')
        if rgba.size != (520, 520):
            rgba = rgba.resize((520, 520), Image.Resampling.LANCZOS)
        x, y = (index % 4) * 520, (index // 4) * 564
        sheet.paste(rgba, (x, y), rgba)
        draw.text((x + 18, y + 523), f'{index + 1}. {label}', fill=(235, 232, 220), font=font)
    sheet.save(OUT / filename, quality=93)
    print(OUT / filename)

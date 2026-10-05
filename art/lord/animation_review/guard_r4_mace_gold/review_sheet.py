"""Compose rendered evidence only; no retouching of model pixels."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parent
font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 26)
small = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 19)

sheet = Image.new('RGB', (1200, 650), '#202026')
draw = ImageDraw.Draw(sheet)
for x, role, title in [(0, 'before', 'Before'), (600, 'after', 'Muted gold')]:
    img = Image.open(root / 'frames' / (role + '_detail.png')).convert('RGBA')
    img.thumbnail((600, 600), Image.Resampling.LANCZOS)
    sheet.paste(img, (x + (600 - img.width)//2, 48), img)
    draw.text((x + 20, 10), title, fill='#eeeeee', font=font)
sheet.save(root / 'mace_gold_comparison.jpg', quality=94)

native = Image.new('RGB', (840, 400), '#202026')
draw = ImageDraw.Draw(native)
for x, role, title in [(0, 'before', 'Before'), (420, 'after', 'Muted gold')]:
    img = Image.open(root / 'frames' / (role + '_native.png')).convert('RGBA')
    bounds = img.getbbox()
    assert bounds
    crop = img.crop(bounds)
    big = crop.resize((crop.width * 2, crop.height * 2), Image.Resampling.NEAREST)
    native.paste(crop, (x + 12, 80), crop)
    native.paste(big, (x + 150, 55), big)
    draw.text((x + 12, 12), title, fill='#eeeeee', font=font)
    draw.text((x + 12, 350), '1x (72px/m) and 2x', fill='#cccccc', font=small)
native.save(root / 'native_proof.png')
print('Rendered comparison sheets saved.')

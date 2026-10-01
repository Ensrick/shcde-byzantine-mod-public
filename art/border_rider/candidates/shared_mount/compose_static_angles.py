"""Label actual R2 renders; no generated or painted model details."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2] / 'review' / 'arm_shield_r2' / 'static_angles'
font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 22)
bg = (54, 57, 62, 255)
manifest = json.loads((ROOT / 'manifest.json').read_text())

def tile(file, label, size):
    source = Image.open(ROOT / file).convert('RGBA')
    source.thumbnail((size, size), Image.Resampling.LANCZOS)
    image = Image.new('RGBA', (size, size + 44), bg)
    image.alpha_composite(source, ((size-source.width)//2, 0))
    ImageDraw.Draw(image).text((14, size+8), label, fill='white', font=font)
    return image

sheet = Image.new('RGBA', (1920, 1048), bg)
for i, label in enumerate(manifest['views']):
    sheet.alpha_composite(tile(f'{i+1:02d}.png', label, 480), ((i%4)*480, (i//4)*524))
sheet.convert('RGB').save(ROOT / 'eight_angles.jpg', quality=95)
detail = Image.new('RGBA', (1440, 764), bg)
for i, (file, label) in enumerate([
        ('shield_face.png', 'Shield face'),
        ('forearm_and_straps.png', 'Forearm / back of shield')]):
    detail.alpha_composite(tile(file, label, 720), (i*720, 0))
detail.convert('RGB').save(ROOT / 'shield_attachment.jpg', quality=95)
print(ROOT)

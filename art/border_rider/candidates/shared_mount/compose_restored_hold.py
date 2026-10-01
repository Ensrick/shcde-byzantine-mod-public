"""Compose unchanged R1 hold stills for R3 anatomy review."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2] / 'review' / 'restored_hold_r3'
font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 22)
bg = (54, 57, 62, 255)

def sheet(filename, names, size, cols):
    rows = (len(names) + cols - 1) // cols
    dest = Image.new('RGBA', (cols*size, rows*(size+44)), bg)
    for i, (file, title) in enumerate(names):
        tile = Image.new('RGBA', (size, size+44), bg)
        im = Image.open(ROOT / file).convert('RGBA')
        im.thumbnail((size, size), Image.Resampling.LANCZOS)
        tile.alpha_composite(im, ((size-im.width)//2, 0))
        ImageDraw.Draw(tile).text((12, size+8), title, fill='white', font=font)
        dest.alpha_composite(tile, ((i%cols)*size, (i//cols)*(size+44)))
    dest.convert('RGB').save(ROOT / filename, quality=95)

sheet('arm_review.jpg', [('arm_front.png','Front — shield hidden'),
                        ('arm_left.png','True left side — shield hidden'),
                        ('arm_front_right.png','Front-right — shield hidden')], 640, 3)
sheet('mounted_hold.jpg', [('front.png','Front'),('left.png','Left side'),
                          ('front_left.png','Front-left'),('front_right.png','Front-right')], 480, 4)
(ROOT / 'changes.md').write_text(
    'R2 bow-arm alterations removed; existing R1 mounted hold restored.\n'
    'Shield hidden for arm diagnostic; its final carry is deferred.\n'
    'Four whole-unit views plus three arm views, idle phase 1 only.\n'
    'Source hashes unchanged; numeric wrist check is not anatomical approval.\n'
    'Original textures missing, awaiting download; no sprites or install.\n')

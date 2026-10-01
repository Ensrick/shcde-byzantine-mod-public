"""Label actual texture review renders, without painting any model details."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2] / 'review' / 'textured_hold_r4'
font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
bg = (54,57,62,255)

def sheet(file, frames, size):
    result = Image.new('RGBA',(size*len(frames),size+44),bg)
    for i,(name,title) in enumerate(frames):
        tile = Image.new('RGBA',(size,size+44),bg)
        im = Image.open(ROOT/name).convert('RGBA')
        im.thumbnail((size,size),Image.Resampling.LANCZOS)
        tile.alpha_composite(im,((size-im.width)//2,0))
        ImageDraw.Draw(tile).text((12,size+8),title,fill='white',font=font)
        result.alpha_composite(tile,(i*size,0))
    result.convert('RGB').save(ROOT/file,quality=95)

sheet('texture_before_after.jpg',[('before_close.png','Before: flat placeholders'),
                                ('after_close.png','After: original texture maps')],640)
sheet('textured_turnaround.jpg',[('front.png','Front'),('left.png','Left'),
                                ('front_left.png','Front-left'),('back.png','Back')],480)
sheet('team_color_and_back.jpg',[('after_close.png','Red team'),('blue_close.png','Blue team'),
                                ('back_close.png','Back / original fabric details')],640)
(ROOT/'changes.md').write_text(
    'Original 4K Warrior albedo, tangent normal and RMAO maps applied on retained UVs.\n'
    'Team tint keeps source red-cloth folds and gold trim; black beard retained.\n'
    'Geometry, UVs, pose and attachments fingerprint unchanged before/after.\n'
    'Idle phase 1: four whole-unit views; before/after, back and red/blue closeups.\n'
    'Shield fit and animation review pending; no atlas or game installation.\n')

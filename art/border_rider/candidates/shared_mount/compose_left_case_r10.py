"""Arrange real R10 stills with the preserved R9 baseline."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2]/'review'/'remove_left_case_r10'
OLD=ROOT.parent/'forearms_r9'
repo=ROOT.parents[3]
report=json.loads((ROOT/'manifest.json').read_text())
for rel,expected in report['source_sha256'].items():
    assert hashlib.sha256((repo/rel).read_bytes()).hexdigest()==expected,f'Stale review: {rel}'
old_hashes=json.loads((OLD/'package_check.json').read_text())['rendered_file_sha256']
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
BG=(54,57,62,255)
views=[('front','Front'),('left','Left side'),('front_left','Front-left'),('back_left','Back-left')]
sheet=Image.new('RGBA',(2560,1368),BG)
for row,prefix in enumerate(('before','after')):
    for col,(view,label) in enumerate(views):
        filename=f'after_{view}.png'
        path=(OLD if prefix=='before' else ROOT)/filename
        if prefix=='before':assert hashlib.sha256(path.read_bytes()).hexdigest()==old_hashes[filename]
        tile=Image.new('RGBA',(640,684),BG)
        tile.alpha_composite(Image.open(path).convert('RGBA'))
        ImageDraw.Draw(tile).text((12,648),f'{prefix.capitalize()} — {label}',fill='white',font=FONT)
        sheet.alpha_composite(tile,(col*640,row*684))
sheet.convert('RGB').save(ROOT/'before_after.jpg',quality=95)
sheet.crop((0,684,2560,1368)).convert('RGB').save(ROOT/'four_angles.jpg',quality=95)
(ROOT/'package_check.json').write_text(json.dumps({'r9_baseline_hashes_verified':True,
    'rendered_file_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in ROOT.glob('*.png')}},indent=2))

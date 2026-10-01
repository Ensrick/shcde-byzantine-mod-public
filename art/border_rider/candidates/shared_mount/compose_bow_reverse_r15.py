"""Static facing comparison only; no new playback before direction review."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2]/'review'/'bow_reverse_r15'
REPO=ROOT.parents[3]
report=json.loads((ROOT/'manifest.json').read_text())
for rel,expected in report['source_sha256'].items():
    assert hashlib.sha256((REPO/rel).read_bytes()).hexdigest()==expected,rel
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
bg=(54,57,62,255)
views=('front','left','front_left')
def sheet(rows,path):
    result=Image.new('RGBA',(1920,684*len(rows)),bg)
    for row,(prefix,label) in enumerate(rows):
        for col,view in enumerate(views):
            tile=Image.new('RGBA',(640,684),bg)
            tile.alpha_composite(Image.open(ROOT/f'{prefix}_{view}.png').convert('RGBA'))
            ImageDraw.Draw(tile).text((12,648),f'{label} — {view.replace("_"," ")}',fill='white',font=font)
            result.alpha_composite(tile,(col*640,row*684))
    result.convert('RGB').save(ROOT/path,quality=95)
sheet([('gentle','A: gentle reverse'),('further','B: further reverse')],'opposite_turns.jpg')
sheet([('rejected','Rejected direction'),('gentle','A: gentle reverse'),('further','B: further reverse')],'rejected_vs_reverse.jpg')
print('R15 static review:',ROOT/'opposite_turns.jpg')

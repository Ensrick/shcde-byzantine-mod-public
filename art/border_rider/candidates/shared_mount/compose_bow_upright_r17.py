"""Matched review layout for the genuine R17 renders."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
REPO=Path(__file__).resolve().parents[4]
OUT=REPO/'art/border_rider/review/bow_upright_r17'
report=json.loads((OUT/'manifest.json').read_text())
for rel,sha in report['source_sha256'].items():assert hashlib.sha256((REPO/rel).read_bytes()).hexdigest()==sha,rel
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',23)
for view in ('front','left','front_left','whole'):
    im=Image.new('RGBA',(1280,686),(45,48,52,255))
    for col,prefix in enumerate(('before','after')):
        im.alpha_composite(Image.open(OUT/f'{prefix}_{view}.png').convert('RGBA'),(640*col,0))
        ImageDraw.Draw(im).text((640*col+15,645),'Before' if col==0 else 'Bow upright; same hand pose',font=font,fill='white')
    im.convert('RGB').save(OUT/f'{view}_comparison.jpg',quality=95)
report['review_files_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.glob('*.jpg'))}
report['compositor_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
(Path(__file__).parent/'bow_upright_r17_receipt.json').write_text(json.dumps(report,indent=2))
print(OUT/'front_comparison.jpg')

"""Close comparison layout; unit pixels come from the actual Cycles scene."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
REPO=Path(__file__).resolve().parents[4];OUT=REPO/'art/border_rider/review/bow_grip_r18'
report=json.loads((OUT/'proof.json').read_text())
for rel,sha in report['source_sha256'].items():assert hashlib.sha256((REPO/rel).read_bytes()).hexdigest()==sha,rel
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',24)
for kind in ('grip_front','grip_left','grip_front_left','hand_only','arm'):
    im=Image.new('RGBA',(1440,770),(45,48,52,255))
    for col,prefix in enumerate(('previous','corrected')):
        im.alpha_composite(Image.open(OUT/f'{prefix}_{kind}.png').convert('RGBA'),(col*720,0))
        text=('Previous fit' if col==0 else 'Corrected fit; original finger shape') if kind!='hand_only' else ('Original fist before' if col==0 else 'Same fist after forearm rotation')
        ImageDraw.Draw(im).text((col*720+15,728),text,fill='white',font=font)
    im.convert('RGB').save(OUT/f'{kind}_comparison.jpg',quality=95)
report['review_files_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.glob('*.jpg'))}
report['compositor_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
report['r16_r17_audit']=json.loads((OUT/'fit.json').read_text())['hand_audit']
(Path(__file__).parent/'bow_grip_r18_receipt.json').write_text(json.dumps(report,indent=2))
print(OUT/'grip_front_left_comparison.jpg')

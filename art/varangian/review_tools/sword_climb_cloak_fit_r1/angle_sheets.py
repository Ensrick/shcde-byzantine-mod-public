"""Label current-hash native stills without changing the model images."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from PIL import Image,ImageDraw
r=json.loads((OUT/'manifest.json').read_text());receipt=json.loads((OUT/'angles_receipt.json').read_text())
assert r['candidate_sha256']==receipt['candidate_sha256']
assert all(sha(x['file'])==x['sha256'] for x in receipt['samples'])
def sheet(name,views,frame=0):
 cols=3;size=600;header=40;im=Image.new('RGB',(cols*size,((len(views)+cols-1)//cols)*(size+header)),(42,45,48));d=ImageDraw.Draw(im)
 for i,(view,label) in enumerate(views):
  p=OUT/'angles'/view/f'{frame:03}.png';source=Image.open(p).convert('RGBA');bg=Image.new('RGBA',source.size,(42,45,48,255));bg.alpha_composite(source)
  x=i%cols*size;y=i//cols*(size+header);im.paste(bg.convert('RGB'),(x,y+header));d.text((x+12,y+12),label+' | frame '+str(frame),fill='white')
 im.save(OUT/name,quality=94)
sheet('outfit_multiple_angles.jpg',[('front','Front'),('left','Sword/sheath side'),('rear','Back shield'),('left_quarter','Front quarter'),('right','Opposite side'),('rear_cloak_diagnostic','CLOAK DIAGNOSTIC: shield hidden')])
views=[('sheath_left','Leather sheath: profile'),('sheath_quarter','Sheath: front quarter'),('sheath_rear_quarter','Sheath: rear quarter')]
if (OUT/'hilt_receipt.json').exists():
 hilt=json.loads((OUT/'hilt_receipt.json').read_text());assert hilt['candidate_sha256']==r['candidate_sha256'] and all(sha(x['file'])==x['sha256'] for x in hilt['samples']);views.insert(0,('sheath_hilt','Exposed sword hilt at left hip'))
sheet('sword_sheath_closeups.jpg',views,72)
record('angle_sheets_receipt.json',dict(candidate_sha256=r['candidate_sha256'],outputs={n:sha(OUT/n) for n in ('outfit_multiple_angles.jpg','sword_sheath_closeups.jpg')},author_review='pending',shield_hidden_only_in_labeled_diagnostic=True))

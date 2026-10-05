"""Layout actual combat-review render pixels, with exact input receipts."""
from pathlib import Path
import hashlib,json,sys
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent;HERE=ROOT/sys.argv[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def checked(folder):
 receipt=json.loads((folder/'render.json').read_text())
 for name,h in receipt['images'].items():assert sha(folder/'frames'/(name+'.png'))==h
 assert sha(ROOT/'render.py')==receipt['script_sha256']
 return receipt
before=checked(ROOT/'before');after=checked(HERE);meta=json.loads((HERE/'manifest.json').read_text());verified=json.loads((HERE/'verification.json').read_text())
assert after['scene_sha256']==meta['candidate_sha256']==verified['candidate_sha256']
assert before['scene_sha256']==meta['previous_r10_sha256']
assert sha(HERE/'Lord_R11_Combat_Stance.blend')==meta['candidate_sha256']
assert sha(ROOT/'verify.py')==verified['verification_script_sha256']
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22)
canvas=Image.new('RGB',(1620,723),(39,42,43));draw=ImageDraw.Draw(canvas)
for i,(view,label) in enumerate([('front','Combat — front'),('quarter','Combat — three-quarter'),('left','Combat — side')]):
 draw.text((i*540+18,12),label,font=font,fill=(237,232,220));img=Image.open(HERE/'frames'/(view+'.png')).convert('RGBA')
 assert img.size==(540,675);canvas.paste(img,(i*540,48),img)
canvas.save(HERE/'combat_angles.png')
comparison=Image.new('RGB',(1080,723),(39,42,43));draw=ImageDraw.Draw(comparison)
for i,(folder,label) in enumerate([(ROOT/'before','Previous combat'),(HERE,'Combat stance')]):
 draw.text((i*540+18,12),label,font=font,fill=(237,232,220));img=Image.open(folder/'frames/front.png').convert('RGBA');comparison.paste(img,(i*540,48),img)
comparison.save(HERE/'combat_comparison.png')
proof={'candidate_sha256':meta['candidate_sha256'],'source_sha256':meta['source_sha256'],'recipe_sha256':sha(Path(__file__)),
 'render_receipts':[before,after],'verification_sha256':sha(HERE/'verification.json'),
 'outputs':{n:sha(HERE/n) for n in ['combat_angles.png','combat_comparison.png']},
 'method':'labels/layout only; actual saved Cycles render pixels unmodified'}
(HERE/'review.json').write_text(json.dumps(proof,indent=2));print('## Combat review images',str(HERE/'combat_angles.png'),str(HERE/'combat_comparison.png'))

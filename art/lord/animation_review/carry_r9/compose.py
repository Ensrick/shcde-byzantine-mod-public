"""Arrange unmodified Cycles renders and verify exact review-image inputs."""
from pathlib import Path
import hashlib,json,sys
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent;variant=sys.argv[1];HERE=ROOT/variant
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def checked(folder):
 receipt=json.loads((folder/'render.json').read_text())
 for name,h in receipt['images'].items():assert sha(folder/'frames'/(name+'.png'))==h
 return receipt
before=checked(ROOT/'before');after=checked(HERE)
meta=json.loads((HERE/'manifest.json').read_text());verified=json.loads((HERE/'verification.json').read_text())
assert after['scene_sha256']==meta['candidate_sha256']==verified['candidate_sha256']
assert before['scene_sha256']==meta['source_sha256']
assert sha(HERE/'Lord_R9_Lowered_Carry.blend')==meta['candidate_sha256']
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22)
canvas=Image.new('RGB',(1080,1446),(39,42,43));draw=ImageDraw.Draw(canvas)
for row,view in enumerate(['front','left']):
 for col,(folder,label) in enumerate([(ROOT/'before','Before'),(HERE,'Lower carry')]):
  x=col*540;y=row*723;draw.text((x+18,y+12),label+' — '+('front' if view=='front' else 'side'),font=font,fill=(237,232,220))
  img=Image.open(folder/'frames'/(view+'.png')).convert('RGBA');assert img.size==(540,675)
  canvas.paste(img,(x,y+48),img)
canvas.save(HERE/'before_after.png')
angles=Image.new('RGB',(1620,723),(39,42,43));draw=ImageDraw.Draw(angles)
for col,view in enumerate(['front','quarter','right']):
 draw.text((col*540+18,12),{'front':'Front','quarter':'Three-quarter','right':'Opposite side'}[view],font=font,fill=(237,232,220))
 img=Image.open(HERE/'frames'/(view+'.png')).convert('RGBA');assert img.size==(540,675)
 angles.paste(img,(col*540,48),img)
angles.save(HERE/'angles.png')
proof={'candidate_sha256':meta['candidate_sha256'],'source_sha256':meta['source_sha256'],
 'recipe_sha256':sha(Path(__file__)),'render_receipts':[before,after],
 'verification_sha256':sha(HERE/'verification.json'),
 'outputs':{n:sha(HERE/n) for n in ['before_after.png','angles.png']},
 'method':'labels and layout only; actual saved Cycles render pixels remain unmodified'}
(HERE/'review.json').write_text(json.dumps(proof,indent=2))
print('## Review images',str(HERE/'before_after.png'),str(HERE/'angles.png'))

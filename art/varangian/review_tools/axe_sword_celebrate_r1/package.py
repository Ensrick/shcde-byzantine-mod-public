"""Complete native frame banks, no skipped/resampled animation frames."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/axe_sword_celebrate_r1';sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();b=json.loads((O/'build_receipt.json').read_text());r=json.loads((O/'render_receipt.json').read_text());records=json.loads((O/'media_receipt.json').read_text()) if (O/'media_receipt.json').exists() else {};assert sha(O/b['candidate'])==b['candidate_sha256']
for view in ['game','quarter','side']:
 if view not in r or view in records:continue
 paths=sorted((O/'frames'/view).glob('*.png'));assert len(paths)==131;dest=O/'video_inputs'/view;dest.mkdir(parents=True,exist_ok=False);banks=[]
 for p in paths:
  assert sha(p)==r[view]['frames'][p.name];im=Image.open(p).convert('RGBA');assert im.size==(320,384);bg=Image.new('RGB',im.size,(25,27,31));bg.paste(im,mask=im.getchannel('A'));bg.save(dest/p.name)
 for a in range(0,131,24):
  canvas=Image.new('RGB',(1920,1616),(25,27,31));draw=ImageDraw.Draw(canvas)
  for i,p in enumerate(paths[a:a+24]):
   x=i%6*320;y=i//6*404;canvas.paste(Image.open(dest/p.name),(x,y+20));draw.text((x+4,y+4),f'{view} source frame{p.stem}/155',fill='white')
  p=O/f'{view}_bank_{a//24+1:02d}.jpg';canvas.save(p,quality=94);banks.append({'file':p.name,'sha256':sha(p),'frames':[a+25,min(a+48,155)]})
 records[view]={'candidate_sha256':b['candidate_sha256'],'video_input_hashes':{p.name:sha(p) for p in sorted(dest.glob('*.png'))},'banks':banks}
proof=sorted((O/'proof').glob('*.png'))
if len(proof)==12:
 canvas=Image.new('RGB',(1920,1788),(25,27,31));draw=ImageDraw.Draw(canvas)
 for i,p in enumerate(proof):
  im=Image.open(p).convert('RGBA');assert im.size==(480,576);bg=Image.new('RGB',im.size,(25,27,31));bg.paste(im,mask=im.getchannel('A'));x=i%4*480;y=i//4*596;canvas.paste(bg,(x,y+20));draw.text((x+4,y+4),p.stem,fill='white')
 canvas.save(O/'arm_proof.jpg',quality=95);records['proof']={p.name:sha(p) for p in proof}
(O/'media_receipt.json').write_text(json.dumps(records,indent=2));print('CELEBRATION_BANKS_READY',list(records))

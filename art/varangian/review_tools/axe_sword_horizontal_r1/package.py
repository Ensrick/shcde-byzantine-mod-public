import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/axe_sword_horizontal_r1';sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();b=json.loads((O/'build_receipt.json').read_text());r=json.loads((O/'render_receipt.json').read_text());records=json.loads((O/'media_receipt.json').read_text()) if (O/'media_receipt.json').exists() else {};assert sha(O/b['candidate'])==b['candidate_sha256']
for view in ['game','quarter','side']:
 if view not in r or view in records:continue
 paths=sorted((O/'frames'/view).glob('*.png'));assert len(paths)==46;dest=O/'video_inputs'/view;dest.mkdir(parents=True,exist_ok=False);banks=[]
 for p in paths:
  assert sha(p)==r[view]['frames'][p.name];im=Image.open(p).convert('RGBA');bg=Image.new('RGB',im.size,(25,27,31));bg.paste(im,mask=im.getchannel('A'));bg.save(dest/p.name)
 for a in range(0,46,12):
  canvas=Image.new('RGB',(1680,1500),(25,27,31));draw=ImageDraw.Draw(canvas)
  for i,p in enumerate(paths[a:a+12]):
   x=i%4*420;y=i//4*500;canvas.paste(Image.open(dest/p.name),(x,y+20));draw.text((x+5,y+4),f'{view} source frame {p.stem}/070',fill='white')
  p=O/f'{view}_bank_{a//12+1:02d}.jpg';canvas.save(p,quality=94);banks.append({'file':p.name,'sha256':sha(p),'frames':[a+25,min(a+36,70)]})
 records[view]={'candidate_sha256':b['candidate_sha256'],'video_input_hashes':{p.name:sha(p) for p in sorted(dest.glob('*.png'))},'banks':banks}
proof=sorted((O/'proof').glob('*.png'));canvas=Image.new('RGB',(1680,1000),(25,27,31));draw=ImageDraw.Draw(canvas)
for i,p in enumerate(proof):
 im=Image.open(p).convert('RGBA');bg=Image.new('RGB',im.size,(25,27,31));bg.paste(im,mask=im.getchannel('A'));x=i%4*420;y=i//4*500;canvas.paste(bg,(x,y+20));draw.text((x+4,y+4),p.stem,fill='white')
if len(proof)==8:
 canvas.save(O/'arm_proof.jpg',quality=95);records['proof']={p.name:sha(p) for p in proof}
(O/'media_receipt.json').write_text(json.dumps(records,indent=2));print('SOURCE_REPLAY_BANKS_READY',list(records))

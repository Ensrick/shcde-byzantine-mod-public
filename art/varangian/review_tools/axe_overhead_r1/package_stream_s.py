"""Complete native chronological banks and compact exact-frame MP4 inputs."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/axe_overhead_r1';sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();r=json.loads((O/'render_receipt_s.json').read_text());b=json.loads((O/'build_receipt_s.json').read_text());records=json.loads((O/'media_receipt_s.json').read_text()) if (O/'media_receipt_s.json').exists() else {};assert sha(O/b['candidate'])==b['candidate_sha256']
for view in ['game','quarter','side']:
 if view not in r or view in records:continue
 paths=sorted((O/'frames_s'/view).glob('*.png'));assert len(paths)==65;dest=O/'video_inputs_s'/view;dest.mkdir(parents=True,exist_ok=False);banks=[]
 for p in paths:
  assert sha(p)==r[view]['frames'][p.name];im=Image.open(p).convert('RGBA');bg=Image.new('RGB',im.size,(25,27,31));bg.paste(im,mask=im.getchannel('A'));bg.save(dest/p.name)
 for a in range(0,65,12):
  canvas=Image.new('RGB',(1680,1500),(25,27,31));draw=ImageDraw.Draw(canvas)
  for i,p in enumerate(paths[a:a+12]):
   x=i%4*420;y=i//4*500;canvas.paste(Image.open(dest/p.name),(x,y+20));draw.text((x+5,y+4),f'{view} frame {p.stem}/064',fill='white')
  p=O/f'{view}_s_bank_{a//12+1:02d}.jpg';canvas.save(p,quality=94);banks.append({'file':p.name,'sha256':sha(p),'frames':[a,min(a+11,64)]})
 records[view]={'candidate_sha256':b['candidate_sha256'],'video_input_hashes':{p.name:sha(p) for p in sorted(dest.glob('*.png'))},'banks':banks}
(O/'media_receipt_s.json').write_text(json.dumps(records,indent=2)+'\n');print('COMPLETE_CHOP_BANKS_READY')

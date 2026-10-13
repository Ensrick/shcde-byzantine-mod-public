"""Compact MP4 inputs and chronological native banks; deliberately no GIF."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/sword_alert_natural_guard_r4';sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();r=json.loads((O/'manifest_c.json').read_text());render=json.loads((O/'render_receipt_c.json').read_text());records={}
assert sha(O/r['candidate'])==r['candidate_sha256'] and not r['failures']
for view in ['game','quarter','side']:
 paths=sorted((O/'frames_c'/view).glob('*.png'));assert len(paths)==90;dest=O/'video_inputs_c'/view;dest.mkdir(parents=True,exist_ok=False);banks=[]
 for p in paths:
  assert sha(p)==render[view]['frames'][p.name];im=Image.open(p).convert('RGBA');bg=Image.new('RGB',im.size,(25,27,31));bg.paste(im,mask=im.getchannel('A'));bg.save(dest/p.name)
 for a in range(0,90,12):
  canvas=Image.new('RGB',(420*4,500*3),(25,27,31));draw=ImageDraw.Draw(canvas)
  for i,p in enumerate(paths[a:a+12]):
   x=i%4*420;y=i//4*500;im=Image.open(dest/p.name);canvas.paste(im,(x,y+20));draw.text((x+5,y+4),f'{view} frame {int(p.stem):03d} / 90',fill='white')
  p=O/f'{view}_c_bank_{a//12+1:02d}.jpg';canvas.save(p,quality=94);banks.append({'file':p.name,'sha256':sha(p),'frames':[a,min(a+11,89)]})
 records[view]={'candidate_sha256':r['candidate_sha256'],'native_frame_count':90,'video_input_hashes':{p.name:sha(p) for p in sorted(dest.glob('*.png'))},'banks':banks}
(O/'media_receipt_c.json').write_text(json.dumps(records,indent=2)+'\n');print('ALERT_BANKS_MP4_INPUTS_READY',flush=True)

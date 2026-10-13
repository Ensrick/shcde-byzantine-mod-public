"""Inspect a completed native view while later views render; exact final packaging layout."""
import sys,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/sword_alert_natural_guard_r4';view=sys.argv[1];sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();r=json.loads((O/'manifest_c.json').read_text());rr=json.loads((O/'render_receipt_c.json').read_text())[view];assert not r['failures'] and sha(O/r['candidate'])==r['candidate_sha256']==rr['candidate_sha256'];paths=sorted((O/'frames_c'/view).glob('*.png'));assert len(paths)==90
for a in range(0,90,12):
 canvas=Image.new('RGB',(1680,1500),(25,27,31));draw=ImageDraw.Draw(canvas)
 for i,p in enumerate(paths[a:a+12]):
  assert sha(p)==rr['frames'][p.name];im=Image.open(p).convert('RGBA');bg=Image.new('RGB',im.size,(25,27,31));bg.paste(im,mask=im.getchannel('A'));x=i%4*420;y=i//4*500;canvas.paste(bg,(x,y+20));draw.text((x+5,y+4),f'{view} frame {int(p.stem):03d} / 90',fill='white')
 canvas.save(O/f'{view}_c_bank_{a//12+1:02d}.jpg',quality=94)
print('COMPLETED_NATIVE_VIEW_BANKS',view,flush=True)

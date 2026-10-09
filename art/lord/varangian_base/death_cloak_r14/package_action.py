"""Combine unchanged complete death render frames with labels, not art edits."""
from pathlib import Path
from PIL import Image,ImageDraw
import json,sys,hashlib
folder=Path(sys.argv[-2]);out=Path(sys.argv[-1]);assert not out.exists();out.mkdir(parents=True)
r=json.loads((folder/'report.json').read_text());lo,hi=r['review_frames'];N=hi-lo+1;assert N==325
target=out/'overview';target.mkdir();rows=[]
views=[('game_rear','Game angle, rear'),('quarter','Three quarter')]
for view,label in views:
 receipt=json.loads((folder/f'cycles_{view}'/'receipt.json').read_text())
 assert receipt['engine']=='CYCLES' and receipt['candidate_sha256']==r['candidate_sha256'] and receipt['frames']==[lo,hi]
 assert len(list((folder/f'cycles_{view}').glob('*.png')))==N
for ordinal,f in enumerate(range(lo,hi+1),1):
 page=Image.new('RGB',(480,348),(39,41,42));draw=ImageDraw.Draw(page)
 for j,(view,label) in enumerate(views):
  im=Image.open(folder/f'cycles_{view}'/f'{view}_{f:03d}.png').convert('RGB');assert im.size==(240,320)
  page.paste(im,(j*240,28));draw.text((j*240+5,4),label,fill=(230,230,230))
  draw.text((j*240+5,15),f'Death {(f-lo)/r["fps"]:.2f}s | Cycles',fill=(230,230,230))
 dest=target/f'frame_{ordinal:03d}.png';page.save(dest)
 rows.append(dict(video_frame=ordinal,native_frame=f,sha256=hashlib.sha256(dest.read_bytes()).hexdigest()))
(out/'receipt.json').write_text(json.dumps(dict(fps=r['fps'],native_frames=[lo,hi],frames=N,candidate=r['candidate'],candidate_sha256=r['candidate_sha256'],groups={'overview':rows},engine='CYCLES',scope='Full death and corpse hold, unconditioned native replay plus new continuous seam; labels/layout only. No timing or image changes.'),indent=2))
print('Complete death montage',N,out)

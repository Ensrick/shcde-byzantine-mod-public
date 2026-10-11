"""Native chronological inspection banks and opaque MP4 inputs; no GIF."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/sword_rear_cloak_review_r1'
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
r=json.loads((O/'render_receipt.json').read_text());files=sorted((O/'frames').glob('*.png'));assert len(files)==84
flat=O/'video_frames';flat.mkdir(exist_ok=False);banks=[]
for p in files:
 assert sha(p)==r['frames'][p.name];im=Image.open(p).convert('RGBA');bg=Image.new('RGB',im.size,(25,27,31));bg.paste(im,mask=im.getchannel('A'));bg.save(flat/p.name)
for start in range(0,84,12):
 sheet=Image.new('RGB',(1680,1500),(25,27,31));d=ImageDraw.Draw(sheet)
 for j,p in enumerate(files[start:start+12]):
  x=(j%4)*420;y=(j//4)*500;sheet.paste(Image.open(flat/p.name),(x,y));d.text((x+5,y+482),f'REAR native frame {p.stem}',fill=(245,245,245))
 dest=O/f'rear_bank_{start//12+1:02d}.jpg';sheet.save(dest,quality=93);banks.append({'file':dest.name,'sha256':sha(dest),'first':start,'last':start+11})
(O/'package_receipt.json').write_text(json.dumps({'candidate_sha256':r['candidate_sha256'],'banks':banks,'flattened_frame_hashes':{p.name:sha(p) for p in sorted(flat.glob('*.png'))},'gif_generated':False},indent=2)+'\n');print('REAR_BANKS_COMPLETE')

"""Fresh full descending original B/Rec human banks, kept separate from upward A."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_overhead_r1';S=O/'human_b_native';x=json.loads((S/'worker_result.json').read_text());r=json.loads((S/'receipt.json').read_text());sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();assert r['source_sha256']==sha(R/'art/shared_humanoid/assets/UAL2_Standard.glb') and r['status']=='complete';rows=[(a['name'],s) for a in x['actions'] for s in a['samples']];paths=[];folder=O/'human_reference_c';folder.mkdir(exist_ok=False);banks=[]
for view in ['front','right','quarter']:
 for start in range(0,len(rows),16):
  im=Image.new('RGB',(1280,1376),(22,25,30));d=ImageDraw.Draw(im)
  for j,(name,s) in enumerate(rows[start:start+16]):
   p=S/s['images'][view];paths.append(p);tile=Image.open(p).convert('RGB');assert tile.size==(320,320);u=j%4*320;v=j//4*344;im.paste(tile,(u,v+24));d.text((u+3,v+3),name.replace('Sword_Regular_','')+' '+view+' f'+str(s['source_frame']),fill='white')
  p=folder/f'{view}_{start//16+1:02d}.jpg';im.save(p,quality=94);banks.append(p)
(H/'REFERENCE_INPUTS_B.json').write_text(json.dumps({'source':'Quaternius CC0 UAL2 original Sword_Regular_B + Rec','source_sha256':r['source_sha256'],'actual_native_samples':len(rows),'views':['front','right','quarter'],'original_no_weapon_limitation':True,'opened_review_pending':True,'input_files':{p.relative_to(R).as_posix():sha(p) for p in set(paths)},'banks':{p.relative_to(R).as_posix():sha(p) for p in banks}},indent=2)+'\n');print('ORIGINAL_B_BANKS',len(rows),len(banks),flush=True)

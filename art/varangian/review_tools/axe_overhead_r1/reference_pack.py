"""Reinspect existing untouched human-native full attack/recovery, no new source render."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_overhead_r1';S=R/'art/reference_workflow/renderer/output/ual2_sword_a_full';x=json.loads((S/'worker_result.json').read_text());r=json.loads((S/'receipt.json').read_text());sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();assert r['source_sha256']==sha(R/'art/shared_humanoid/assets/UAL2_Standard.glb') and r['status']=='complete';paths=[];rows=[]
for a in x['actions']:
 for sample in a['samples']:rows.append((a['name'],sample))
assert len(rows)==44;folder=O/'human_reference';folder.mkdir(exist_ok=False);banks=[]
for view in ['front','right','quarter']:
 for start in range(0,44,16):
  im=Image.new('RGB',(1280,1376),(22,25,30));d=ImageDraw.Draw(im)
  for j,(name,s) in enumerate(rows[start:start+16]):
   p=S/s['images'][view];paths.append(p);tile=Image.open(p).convert('RGB');assert tile.size==(320,320);u=j%4*320;v=j//4*344;im.paste(tile,(u,v+24));d.text((u+3,v+3),name.replace('Sword_Regular_','')+' '+view+' f'+str(s['source_frame']),fill='white')
  p=folder/f'{view}_{start//16+1:02d}.jpg';im.save(p,quality=94);banks.append(p)
(H/'REFERENCE_INPUTS.json').write_text(json.dumps({'source':'Quaternius CC0 UAL2 original Sword_Regular_A + Rec','source_sha256':r['source_sha256'],'actual_native_samples':44,'views':['front','right','quarter'],'original_no_weapon_limitation':True,'original_frame_times_preserved':True,'opened_review_pending':True,'input_files':{p.relative_to(R).as_posix():sha(p) for p in set(paths)}|{(S/'receipt.json').relative_to(R).as_posix():sha(S/'receipt.json')},'banks':{p.relative_to(R).as_posix():sha(p) for p in banks},'approved_sword_checkpoint_sheets_opened':['side_phases.jpg','quarter_phases.jpg','game_phases.jpg'],'checkpoint_sheet_display':'Original2000px sheets resized by tool to1600px;25 phases perview, not full native continuous frame review.'},indent=2)+'\n');print('HUMAN_REFERENCE_PACK',len(banks),len(rows),flush=True)

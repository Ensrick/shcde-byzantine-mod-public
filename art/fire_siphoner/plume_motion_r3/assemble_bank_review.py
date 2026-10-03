"""Combine authentic saved-bank renders; no resynthesis or retouching."""
import json,hashlib,sys
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent
receipt=json.loads((HERE/'final_receipt.json').read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(receipt['candidate'])==receipt['candidate_sha256']
rows=[];media={}
for label in ('inspection','walk','run','vertical','diagonal'):
 folder=HERE/'bank_review'/label
 if label=='inspection':
  seqs=[sorted((folder/side).glob('*.png')) for side in ('before','after')]
  assert all(len(seq)==61 for seq in seqs)
  assert [p.name for p in seqs[0]]==[p.name for p in seqs[1]]
  reused={}
  for index,path in enumerate(seqs[0]):
   original=HERE/'frames_head_locked_v2'/'before'/f'{1+index*2:03d}.png';assert sha(path)==sha(original)
   reused[path.name]={'source':str(original),'sha256':sha(original)}
  (folder/'reused_before.json').write_text(json.dumps({'same_unchanged_body_prop_camera_lighting':True,'files':reused},indent=2))
  frames=[]
  for pair in zip(*seqs):
   canvas=Image.new('RGB',(720,430),(58,62,65));draw=ImageDraw.Draw(canvas)
   for column,path in enumerate(pair):
    im=Image.open(path).convert('RGBA');canvas.paste(im,(360*column,30),im)
    draw.text((360*column+8,8),('Before','After')[column]+' / final saved model / '+path.stem,fill='white')
   frames.append(canvas)
  path=HERE/'plume_final_before_after.gif'
  frames[0].save(path,save_all=True,append_images=frames[1:-1],duration=100,loop=0,disposal=2)
  media[path.name]=sha(path)
  sheet=Image.new('RGB',(720,430*6),(58,62,65))
  for y,index in enumerate((0,12,24,36,48,60)):sheet.paste(frames[index],(0,430*y))
  path=HERE/'plume_final_comparison_sheet.png';sheet.save(path);media[path.name]=sha(path)
 else:
  paths=sorted(folder.glob('*.png'));assert len(paths)==7
  sheet=Image.new('RGB',(360*7,430),(58,62,65));draw=ImageDraw.Draw(sheet)
  for column,path in enumerate(paths):
   im=Image.open(path).convert('RGBA');sheet.paste(im,(360*column,30),im)
   draw.text((360*column+8,8),label+' / '+path.stem,fill='white')
  rows.append(sheet)
sheet=Image.new('RGB',(360*7,430*len(rows)),(58,62,65))
for y,row in enumerate(rows):sheet.paste(row,(0,430*y))
path=HERE/'plume_final_motion_sheet.png';sheet.save(path);media[path.name]=sha(path)
output={'candidate_sha256':receipt['candidate_sha256'],'media':media,'inspection_duration_seconds':6,'inspection_gif_frames':60,'head_relative_camera':True,'provenance':'Real Cycles renders of saved body/prop/plume tracks; only frame assembly. Camera, lighting and display team material are matched.','author_review':'Pending','installed':False}
if '--record-agent-review' in sys.argv:
 output['local_visual_review']='Final matched inspection and seven-phase gait/bash sheets inspected. This is a sampled appearance review, not an exhaustive motion/contact certificate.'
(HERE/'review_receipt.json').write_text(json.dumps(output,indent=2))
print('Final saved-model plume comparison assembled.')

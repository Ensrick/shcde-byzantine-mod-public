"""Native walk pilot finishing and review media; no bank/atlas/game writes."""
from pathlib import Path
from types import SimpleNamespace
import json,sys,hashlib
import numpy as np
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path.insert(0,str(R/'art/hoplite/sprites'));import finish_sprites as fs
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rec=json.loads((H/'render_receipt.json').read_text(encoding='utf8'));raw=(R/rec['raw_manifest']).parent;assert sha(raw/'frames.json')==rec['manifest_sha256'];man=json.loads((raw/'frames.json').read_text(encoding='utf8'));assert len(man['frames'])==256
for f in man['frames']:
 for k,s in [('image','beauty'),('raw_mask','mask')]:assert sha(raw/f[k])==f[s+'_sha256']
args=SimpleNamespace(raw=raw.parent,out=W/'frames',body_finish=False);clipped=fs.finish_group(args,'walk');assert not clipped
out=W/'frames'/'walk';finished=json.loads((out/'frames.json').read_text(encoding='utf8'));records=finished['frames'];assert len(records)==256
# R98 emits native phase-major labels directly: base + phase*8 + facing.
# Verify all primary/x labels; retain raw labels as a readback reference.
# The one-gait secondary-motion seam remains a separate production blocker.
old_labels=[(f['slot'],f['x_slot']) for f in records]
expected=[((f['phase']//2)*8+f['facing']) for f in records]
red_mismatches=sum((a if a is not None else int(b[:-1]))!=e for (a,b),e in zip(old_labels,expected))
assert red_mismatches==0,('R98 renderer must emit native phase-major labels',red_mismatches)
for f,e,(a,b) in zip(records,expected,old_labels):
 f['raw_pilot_labels']={'slot':a,'x_slot':b}
 f['slot']=e if f['phase']%2==0 else None;f['x_slot']=str(e)+'x' if f['phase']%2 else None
assert sorted(f['slot'] for f in records if f['slot'] is not None)==list(range(128))
assert sorted(int(f['x_slot'][:-1]) for f in records if f['x_slot'] is not None)==list(range(128))
carrier_paths=['art/hoplite/CARRIER_KNIGHT.md','runtime/units/src/UnitCatalog.cs','runtime/units/src/UnitSprites.cs','runtime/shared/HorseCoatState.cs','runtime/shared/CataphractVariantState.cs']
finished['routing_audit']={'raw_face_major_mismatches':red_mismatches,'corrected_formula':'(phase // 2) * 8 + facing','source_hashes':{p:sha(R/p) for p in carrier_paths},'current_runtime_axes':'Four coats, steel/gold, mace/lance; current code has no scale or shield axis. Read-only audit only.','scope':'Offline mace walk candidate labels only; no native bank assigned or installed.'}
(out/'frames.json').write_text(json.dumps(finished,indent=1)+'\n',encoding='utf8')
(H/'routing_audit.json').write_text(json.dumps(finished['routing_audit'],indent=2)+'\n',encoding='utf8')
assert all(f['team_on_shadow_only']==0 for f in records),'team color leaked onto ground shadow'
assert all(f['shadow_only_pixels']>0 for f in records),'missing projected horse/rider shadow'
assert all(f['raw_mask_alpha_max_diff']<=1 for f in records),('mask alpha differs',max(f['raw_mask_alpha_max_diff'] for f in records))
bounds=[Image.open(out/f['image']).getchannel('A').getbbox() for f in records];crop=(max(0,min(b[0] for b in bounds)-4),max(0,min(b[1] for b in bounds)-4),min(384,max(b[2] for b in bounds)+4),min(384,max(b[3] for b in bounds)+4));cw,ch=crop[2]-crop[0],crop[3]-crop[1]
names=['right-back','right','right-front','front','left-front','left','left-back','back'];frames=[];audit=[]
def colored(f,color):
 im=Image.open(out/f['image']).convert('RGBA').crop(crop);m=np.asarray(Image.open(out/(f['key']+'_m.png')).convert('RGBA').crop(crop))[:,:,0:1].astype(float)/255;px=np.asarray(im).copy();rgb=px[:,:,:3].astype(float);rgb*=1-m+m*np.array(color)[None,None,:];px[:,:,:3]=np.rint(np.clip(rgb,0,255)).astype('uint8');return Image.fromarray(px)
for phase in range(32):
 tile=Image.new('RGB',(cw*4,ch*2+48),(56,57,60));d=ImageDraw.Draw(tile)
 for face in range(8):
  f=next(x for x in records if x['phase']==phase and x['facing']==face);im=colored(f,(.78,.10,.08));x=(face%4)*cw;y=(face//4)*(ch+24);tile.paste(im,(x,y+20),im);d.text((x+4,y+3),str(face)+' '+names[face],fill='white')
 frames.append(tile)
frames[0].save(H/'walk_all_facings.png');frames[0].save(H/'walk_all_facings.gif',save_all=True,append_images=frames[1:],duration=[20,30]*16,loop=0,optimize=False)
for first in range(0,32,8):
 sheet=Image.new('RGB',(cw*8,(ch+22)*8),(56,57,60));d=ImageDraw.Draw(sheet)
 for row,phase in enumerate(range(first,first+8)):
  for face in range(8):
   f=next(x for x in records if x['phase']==phase and x['facing']==face);im=colored(f,(.78,.10,.08));x=face*cw;y=row*(ch+22);sheet.paste(im,(x,y+20),im);d.text((x+3,y+3),f['key'],fill='white')
 dest=W/'audit'/f'walk_{first:02d}.jpg';dest.parent.mkdir(parents=True,exist_ok=True);sheet.save(dest,quality=92);audit.append(str(dest))
# A separate mask/color diagnostic is an appearance check, not another animation.
diag=Image.new('RGB',(cw*4,ch+24),(56,57,60));d=ImageDraw.Draw(diag);f=next(x for x in records if x['phase']==0 and x['facing']==4)
for i,(title,col) in enumerate([('red',(.78,.10,.08)),('blue',(.10,.25,.82)),('green',(.15,.65,.15))]):
 im=colored(f,col);diag.paste(im,(i*cw,24),im);d.text((i*cw+3,3),title,fill='white')
mask=Image.open(out/(f['key']+'_m.png')).convert('RGBA').crop(crop);diag.paste(mask,(3*cw,24),mask);d.text((3*cw+3,3),'3D team mask',fill='white');diag.save(H/'team_mask_check.png')
result={'status':'DIAGNOSTIC one-gait walk; seam review pending, no production promotion','frames':256,'primary_frames':128,'x_frames':128,'facings':8,'source_cycle_seconds':0.8,'fixed_crop_for_review_only':crop,'mask_alpha_max_difference':max(f['raw_mask_alpha_max_diff'] for f in records),'team_on_shadow_only':0,'minimum_shadow_only_pixels':min(f['shadow_only_pixels'] for f in records),'maximum_shadow_only_pixels':max(f['shadow_only_pixels'] for f in records),'files':[{'path':(out/f['image']).relative_to(R).as_posix(),'sha256':sha(out/f['image']),'mask_sha256':sha(out/(f['key']+'_m.png'))} for f in records],'audit_sheets':audit,'review_media':{n:sha(H/n) for n in ['walk_all_facings.png','walk_all_facings.gif','team_mask_check.png']},'limits':'Eight-face walk pilot only; source timing separate from native movement cadence. Complete sources, variants/atlas/native route and game QA still open. No install.'}
(H/'finish_receipt.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');p=H/'progress.json';d=json.loads(p.read_text());d['stage']='pilot_ready_for_visual_self_review';d['completed'].append('256 walking sprites with native 3D-derived team masks and projected shadows');d['pending']=[x for x in d['pending'] if x!='complete beauty/mask render'];p.write_text(json.dumps(d,indent=2)+'\n');print('Finished eight-facing walk pilot; complete visual sheets await inspection')

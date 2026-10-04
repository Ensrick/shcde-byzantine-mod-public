"""Package pose review and complete action evidence; no deployment."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib
HERE=Path(__file__).resolve().parent
load=lambda p:json.loads(Path(p).read_text())
write=lambda p,v:Path(p).write_text(json.dumps(v,indent=2)+'\n')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=load(HERE/'manifest.json');a=load(HERE/'audit.json');c=load(HERE/'contact_checks.json');s=load(HERE/'shoulder_verification.json')
assert sha(m['scene'])==m['sha256']==a['sha256']==c['sha256']==s['scene_sha256']
assert not any(r['weapon_surface_overlaps'] for r in c['rows'])
assert not any(r['equipment_surface_hits'] for r in a['rows'])
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
board=Image.new('RGB',(1536,1080),(35,35,35));d=ImageDraw.Draw(board)
for y,view in enumerate(('grip','grip_front')):
 for x,f in enumerate((30,40,57)):
  im=Image.open(HERE/'frames'/view/f'p{f:03d}.png').convert('RGBA');rgb=Image.new('RGB',im.size,(35,35,35));rgb.paste(im,mask=im.getchannel('A'));board.paste(rgb,(x*512,y*540+28))
  d.text((x*512+8,y*540+3),f'R77 / {"throwing side" if y==0 else "front"} / frame {f}',font=font,fill='white')
board.save(HERE/'loaded_arm_review.jpg',quality=96)
comparison=Image.new('RGB',(1024,540),(35,35,35));d=ImageDraw.Draw(comparison)
for x,path,label in ((0,HERE.parent/'javelin_overhand_r76/frames/grip/p040.png','Rejected shoulder / R76 frame 40'),(1,HERE/'frames/grip/p040.png','Revised shoulder / R77 frame 40')):
 im=Image.open(path).convert('RGBA');rgb=Image.new('RGB',im.size,(35,35,35));rgb.paste(im,mask=im.getchannel('A'));comparison.paste(rgb,(x*512,28));d.text((x*512+8,3),label,font=font,fill='white')
comparison.save(HERE/'shoulder_comparison.jpg',quality=96)
media={}
for view in ('quarter','throw_side'):
 p=HERE/f'vanguard_backstep_throw_{view}.gif';im=Image.open(p);assert im.n_frames==48;duration=0
 for f in range(im.n_frames):im.seek(f);duration+=im.info['duration']
 assert duration==2400
 media[view]={'file':str(p),'sha256':sha(p),'scene_sha256':m['sha256'],'frames':48,'duration_ms':duration,'decoded_pixels_checked_by':'compose.py','agent_review':'Complete phase sheets inspected; author review pending'}
checks={'preserved_meshes':a['preserved_meshes'],'preserved_materials':a['preserved_materials'],'preserved_native_bind_bones':a['preserved_native_bind_bones'],'held_weapon_samples':len(c['rows']),'body_gear_samples':len(a['rows']),'sampled_named_contact_hits':0,'loop_pose_error_degrees':max(a['loop_joint_error_deg'].values()),'max_actual_loaded_shoulder_axial_delta_deg':max(abs(r['actual_shoulder_axial_delta_deg']) for r in s['rows']),'min_actual_loaded_wrist_above_elbow_m':min(r['actual_wrist_above_elbow_m'] for r in s['rows']),'max_actual_wrist_deviation_deg':max(r['right_wrist_deviation_deg'] for r in a['rows']),'sources_unchanged':a['sources_unchanged'],'scope':'Sampled mesh contacts, actual saved pose measurements and outfit preservation; not clinical or artistic certification'}
m.update(status='Offline shoulder-constrained pose candidate with complete preview coverage; original hands and outfit preserved; author review pending; throw drive unfinished',author_review='pending',media=media,checks=checks,pending=['Author review of loaded shoulder/elbow/hand poses','Further forward arm drive and release-timing pass; current loaded arm stays near reference shape','Native-control migration and eight-facing sprite export only after motion acceptance'])
write(HERE/'manifest.json',m)
before=HERE.parent/'javelin_overhand_r76/manifest.json';b=load(before);b.update(status='Author rejected: whole-arm twisting at shoulder; only frame 57 looked close',author_review='rejected',superseded_by=str(HERE/'manifest.json'));write(before,b)
pointer=HERE.parent/'CURRENT_REVIEW.json';p=load(pointer)
if 'javelin_overhand_review_r76' in p:p['javelin_overhand_review_r76'].update(status=b['status'],author_review='rejected',next='R77 shoulder-constrained candidate for pose review')
p['javelin_forearm_review_r77']={k:m[k] for k in ('scene','sha256','action','status','author_review','installed_in_game','media','checks')}
p['javelin_forearm_review_r77'].update(manifest=str(HERE/'manifest.json'),review_notes=str(HERE/'README.md'),loaded_arm_review=str(HERE/'loaded_arm_review.jpg'),native_export_migration_done=False,next='Author reviews loaded arm and full action; no export or install yet')
write(pointer,p)
print('R77 review recorded; previous shoulder motion marked rejected; no game writes')

"""Package outward elbow review without game changes."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib,sys
HERE=Path(__file__).resolve().parent
load=lambda p:json.loads(Path(p).read_text())
write=lambda p,v:Path(p).write_text(json.dumps(v,indent=2)+'\n')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=load(HERE/'manifest.json');a=load(HERE/'audit.json');c=load(HERE/'contact_checks.json');s=load(HERE/'elbow_verification.json')
assert sha(m['scene'])==m['sha256']==a['sha256']==c['sha256']==s['scene_sha256']
assert not any(r['weapon_surface_overlaps'] for r in c['rows'])
assert not any(r['equipment_surface_hits'] for r in a['rows'])
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
board=Image.new('RGB',(1536,1080),(35,35,35));d=ImageDraw.Draw(board)
for y,view in enumerate(('grip','grip_front')):
 for x,f in enumerate((30,40,57)):
  im=Image.open(HERE/'frames'/view/f'p{f:03d}.png').convert('RGBA');rgb=Image.new('RGB',im.size,(35,35,35));rgb.paste(im,mask=im.getchannel('A'));board.paste(rgb,(x*512,y*540+28))
  d.text((x*512+8,y*540+3),f'R78 / {"throwing side" if y==0 else "front"} / frame {f}',font=font,fill='white')
board.save(HERE/'loaded_arm_review.jpg',quality=96)
comparison=Image.new('RGB',(1024,1080),(35,35,35));d=ImageDraw.Draw(comparison)
for y,view in enumerate(('grip','grip_front')):
 for x,path,label in ((0,HERE.parent/'javelin_forearm_r77/frames'/view/'p040.png','Before / R77 frame 40'),(1,HERE/'frames'/view/'p040.png','Elbow outward / R78 frame 40')):
  im=Image.open(path).convert('RGBA');rgb=Image.new('RGB',im.size,(35,35,35));rgb.paste(im,mask=im.getchannel('A'));comparison.paste(rgb,(x*512,y*540+28));d.text((x*512+8,y*540+3),label,font=font,fill='white')
comparison.save(HERE/'elbow_comparison.jpg',quality=96)
if '--poses-only' in sys.argv:
 print('Exact saved-file pose boards ready; full media/status packaging still pending')
 sys.exit(0)
media={}
for view in ('quarter','throw_side'):
 p=HERE/f'vanguard_backstep_throw_{view}.gif';im=Image.open(p);assert im.n_frames==48;duration=0
 for f in range(im.n_frames):im.seek(f);duration+=im.info['duration']
 assert duration==2400
 media[view]={'file':str(p),'sha256':sha(p),'scene_sha256':m['sha256'],'frames':48,'duration_ms':duration,'decoded_pixels_checked_by':'compose.py','agent_review':'Complete phase sheets inspected; author review pending'}
checks={'preserved_meshes':a['preserved_meshes'],'preserved_materials':a['preserved_materials'],'preserved_native_bind_bones':a['preserved_native_bind_bones'],'held_weapon_samples':len(c['rows']),'body_gear_samples':len(a['rows']),'sampled_named_contact_hits':0,'loop_pose_error_degrees':max(a['loop_joint_error_deg'].values()),'min_actual_loaded_elbow_outward_gain_m':min(r['actual_elbow_outward_gain_m'] for r in s['rows']),'max_actual_loaded_elbow_outward_gain_m':max(r['actual_elbow_outward_gain_m'] for r in s['rows']),'max_actual_extra_shoulder_axial_turn_deg':max(abs(r['actual_extra_shoulder_roll_deg']) for r in s['rows']),'actual_elbow_bend_direction_turns_outward_all_loaded_samples':all(r['elbow_bend_outward_dot_after']>r['elbow_bend_outward_dot_before'] for r in s['rows']),'max_actual_wrist_deviation_deg':max(r['right_wrist_deviation_deg'] for r in a['rows']),'non_right_arm_pose_samples':s['non_right_arm_pose_samples'],'scope':'Sampled mesh contacts, actual saved pose movement and appearance preservation; not anatomical or artistic certification'}
checks['protected_animation_channels_exact']=s['protected_animation_channels_exact']
m.update(status='Offline outward-elbow pose candidate with complete two-view preview coverage; author review pending; forward throw drive still unfinished',author_review='pending',media=media,checks=checks)
write(HERE/'manifest.json',m)
before=HERE.parent/'javelin_forearm_r77/manifest.json';b=load(before);b.update(status='Author requests further outward elbow orientation',author_review='changes_requested',superseded_by=str(HERE/'manifest.json'));write(before,b)
pointer=HERE.parent/'CURRENT_REVIEW.json';p=load(pointer)
if 'javelin_forearm_review_r77' in p:p['javelin_forearm_review_r77'].update(status=b['status'],author_review='changes_requested',next='R78 outward elbow pose review')
p['javelin_elbow_out_review_r78']={k:m[k] for k in ('scene','sha256','action','status','author_review','installed_in_game','media','checks')}
p['javelin_elbow_out_review_r78'].update(manifest=str(HERE/'manifest.json'),review_notes=str(HERE/'README.md'),loaded_arm_review=str(HERE/'loaded_arm_review.jpg'),elbow_comparison=str(HERE/'elbow_comparison.jpg'),native_export_migration_done=False,next='Author reviews elbow/hand pose; forward throw drive and export remain pending')
write(pointer,p)
print('R78 review packaged; no game changes')

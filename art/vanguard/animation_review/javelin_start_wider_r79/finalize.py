"""Package R79 opening elbow comparison and complete review loops; no game writes."""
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
def tile(path):
 im=Image.open(path).convert('RGBA');rgb=Image.new('RGB',im.size,(35,35,35));rgb.paste(im,mask=im.getchannel('A'));return rgb
board=Image.new('RGB',(1536,1080),(35,35,35));d=ImageDraw.Draw(board)
comparison=Image.new('RGB',(1024,1080),(35,35,35));dc=ImageDraw.Draw(comparison)
for y,view in enumerate(('grip','grip_front')):
 receipt=load(HERE/f'{view}_camera_receipt.json');assert receipt['scene_sha256']==m['sha256']
 receipt=load(HERE/f'{view}_before_camera_receipt.json');assert receipt['scene_sha256']==m['source_sha256']
 for x,f in enumerate((18,30,40)):
  board.paste(tile(HERE/'frames'/view/f'p{f:03d}.png'),(x*512,y*540+28))
  d.text((x*512+8,y*540+3),f'R79 / {"throwing side" if y==0 else "front"} / frame {f}',font=font,fill='white')
 for x,folder,label in ((0,view+'_before','Before / R78 opening'),(1,view,'Wider elbow / R79 opening')):
  comparison.paste(tile(HERE/'frames'/folder/'p018.png'),(x*512,y*540+28));dc.text((x*512+8,y*540+3),label,font=font,fill='white')
board.save(HERE/'opening_arm_review.jpg',quality=96)
comparison.save(HERE/'opening_elbow_comparison.jpg',quality=96)
if '--poses-only' in sys.argv:
 print('Exact saved-file opening boards ready; complete media packaging pending');sys.exit(0)
media={}
for view in ('quarter','throw_side'):
 receipt=load(HERE/f'{view}_camera_receipt.json');assert receipt['scene_sha256']==m['sha256']
 p=HERE/f'vanguard_backstep_throw_{view}.gif';im=Image.open(p);assert im.n_frames==48;duration=0
 for f in range(im.n_frames):im.seek(f);duration+=im.info['duration']
 assert duration==2400
 media[view]={'file':str(p),'sha256':sha(p),'scene_sha256':m['sha256'],'frames':48,'duration_ms':duration,'decoded_pixels_checked_by':'compose.py','agent_review':'Complete phase sheets inspected; author review pending'}
checks={'preserved_meshes':a['preserved_meshes'],'preserved_materials':a['preserved_materials'],'preserved_native_bind_bones':a['preserved_native_bind_bones'],'held_weapon_samples':len(c['rows']),'body_gear_samples':len(a['rows']),'sampled_named_contact_hits':0,'loop_pose_error_degrees':max(a['loop_joint_error_deg'].values()),'opening_elbow_outward_gain_m':s['rows'][0]['actual_elbow_outward_gain_m'],'max_extra_shoulder_axial_turn_deg':max(abs(r['actual_extra_shoulder_roll_deg']) for r in s['rows']),'max_actual_wrist_deviation_deg':max(r['right_wrist_deviation_deg'] for r in a['rows']),'non_right_arm_pose_samples':s['non_right_arm_pose_samples'],'protected_animation_channels_exact':s['protected_animation_channels_exact'],'entire_pose_preserved_samples':s['entire_pose_preserved_samples'],'scope':'Sampled named mesh contacts, measured phase-limited pose change and appearance preservation; not anatomical or artistic certification'}
m.update(status='Offline wider-opening elbow candidate with complete two-view preview coverage; author review pending; forward throw drive still unfinished',author_review='pending',media=media,checks=checks)
write(HERE/'manifest.json',m)
before=HERE.parent/'javelin_elbow_out_r78/manifest.json';b=load(before)
b.update(status='Author finds elbow correction better; slightly wider opening requested',author_review='opening_refinement_requested',author_feedback="That's better, you can bring the right elbow out a little wider from his body for the start",superseded_by=str(HERE/'manifest.json'));write(before,b)
pointer=HERE.parent/'CURRENT_REVIEW.json';p=load(pointer)
if 'javelin_elbow_out_review_r78' in p:p['javelin_elbow_out_review_r78'].update(status=b['status'],author_review=b['author_review'],next='R79 wider opening elbow review')
p['javelin_start_wider_review_r79']={k:m[k] for k in ('scene','sha256','action','status','author_review','installed_in_game','media','checks')}
p['javelin_start_wider_review_r79'].update(manifest=str(HERE/'manifest.json'),review_notes=str(HERE/'README.md'),opening_arm_review=str(HERE/'opening_arm_review.jpg'),opening_elbow_comparison=str(HERE/'opening_elbow_comparison.jpg'),native_export_migration_done=False,next='Author reviews opening elbow spacing; forward throw drive and export remain pending')
write(pointer,p)
print('R79 review packaged; no game changes')

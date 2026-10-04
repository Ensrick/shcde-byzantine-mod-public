"""Record complete preview evidence and rejection, without game writes."""
from pathlib import Path
import json, hashlib
from PIL import Image, ImageDraw, ImageFont
HERE=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load=lambda p:json.loads(Path(p).read_text())
write=lambda p,v:Path(p).write_text(json.dumps(v,indent=2)+'\n')
m=load(HERE/'manifest.json'); a=load(HERE/'audit.json'); c=load(HERE/'contact_checks.json')
assert sha(m['scene'])==m['sha256']==a['sha256']==c['sha256']
for row in m['rows'][:57]:
 assert row['shaft_axis_error_deg']<.05
 assert row['hand_channel_axis_dot_rejected']<-.999
 assert row['hand_transverse_axis_dot_rejected']<-.999
assert not any(r['weapon_surface_overlaps'] for r in c['rows'])
assert not any(r['equipment_surface_hits'] for r in a['rows'])
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',20)
comparison=Image.new('RGB',(1024,1080),(35,35,35));d=ImageDraw.Draw(comparison)
for y,f in enumerate((40,57)):
 for x,folder,title in ((0,'grip_before','R75 / rejected grip'),(1,'grip','R76 / hand turned 180 degrees')):
  p=HERE/'frames'/folder/f'p{f:03d}.png';im=Image.open(p).convert('RGBA')
  rgb=Image.new('RGB',im.size,(35,35,35));rgb.paste(im,mask=im.getchannel('A'))
  comparison.paste(rgb,(x*512,y*540+28));d.text((x*512+8,y*540+3),f'{title} / frame {f}',font=font,fill='white')
comparison.save(HERE/'grip_comparison.jpg',quality=96)
media={}
for view in ('quarter','throw_side'):
 p=HERE/f'vanguard_backstep_throw_{view}.gif';im=Image.open(p);assert im.n_frames==48
 duration=0
 for f in range(im.n_frames):im.seek(f);duration+=im.info['duration']
 assert duration==2400
 media[view]={'file':str(p),'sha256':sha(p),'scene_sha256':m['sha256'],'frames':48,'duration_ms':duration,'decoded_pixels_checked_by':'compose.py','agent_review':'Complete phase sheets inspected; author review pending'}
checks={'mesh_signatures':a['preserved_meshes'],'material_signatures':a['preserved_materials'],'native_bind_bones':a['preserved_native_bind_bones'],'unchanged_finger_poses':len(m['fingers']),'held_weapon_samples':len(c['rows']),'body_gear_samples':len(a['rows']),'sampled_named_contact_hits':0,'loop_joint_error_deg':a['loop_joint_error_deg'],'directed_grip_polarity_checks':57,'sources_unchanged':a['sources_unchanged'],'scope':a['scope']}
m.update(status='Complete offline grip-turn candidate with fresh checks and multi-angle review; author review pending; not exported or installed',author_review='pending',media=media,checks=checks,agent_visual_review='Complete two-view phase sheets and matched throwing-hand close-ups inspected; author approval pending')
write(HERE/'manifest.json',m)
before=HERE.parent/'javelin_backswing_r75/manifest.json';b=load(before)
b.update(status='Author rejected: throwing grip is underhand, requires 180-degree turn',author_review='rejected',superseded_by=str(HERE/'manifest.json'));write(before,b)
pointer=HERE.parent/'CURRENT_REVIEW.json';p=load(pointer)
if 'javelin_backswing_review_r75' in p:
 p['javelin_backswing_review_r75'].update(status=b['status'],author_review='rejected',next='R76 overhand grip correction for author review')
p['javelin_overhand_review_r76']={k:m[k] for k in ('scene','sha256','action','status','author_review','installed_in_game','media','checks','agent_visual_review')}
p['javelin_overhand_review_r76'].update(manifest=str(HERE/'manifest.json'),review_notes=str(HERE/'README.md'),grip_comparison=str(HERE/'grip_comparison.jpg'),native_export_migration_done=False,next='Author reviews grip and complete throw; only then migrate/export separately')
write(pointer,p)
failed=HERE/'failed_target.json'
if failed.exists():failed.rename(HERE/'rejected_release_target.json')
print('R76 full evidence recorded; R75 grip marked author-rejected; no game writes')

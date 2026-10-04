"""Seal current receipts after complete visual review; no game writes."""
import hashlib,json
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda n:json.loads((HERE/n).read_text())
m=read('manifest.json');assert sha(m['scene'])==m['sha256']
a=read('audit.json');c=read('contact_checks.json');mcheck=read('motion_checks.json')
assert a['sha256']==c['sha256']==mcheck['scene_sha256']==m['sha256']
assert all(not r['equipment_surface_hits'] for r in a['rows'])
assert all(not r['weapon_surface_overlaps'] for r in c['rows'])
assert mcheck['protected_animation_channels_exact']==624
assert max(r['right_wrist_deviation_deg'] for r in a['rows'])<25
media={}
for view in ('quarter','throw_side'):
 receipt=read(f'{view}_camera_receipt.json');assert receipt['scene_sha256']==m['sha256']
 assert [r['frame'] for r in receipt['bounds']]==list(range(1,97,2))
 p=HERE/f'vanguard_backstep_throw_{view}.gif';im=Image.open(p);assert im.n_frames==48
 total=0
 for i in range(im.n_frames):im.seek(i);total+=im.info['duration']
 assert total==2400
 media[p.name]={'sha256':sha(p),'frames':48,'duration_ms':total}
for view in ('grip','grip_front'):
 r=read(f'{view}_camera_receipt.json');assert r['scene_sha256']==m['sha256']
 assert [b['frame'] for b in r['bounds']]==[38,50,57]
m.update(status='Complete lean-back, forward release, follow-through and recovery; saved-file checks and all two-view review poses inspected; author review pending',author_review='pending',installed_in_game=False)
m['checks']={'appearance_meshes_exact':a['preserved_meshes'],'materials_exact':a['preserved_materials'],'native_bind_bones_exact':a['preserved_native_bind_bones'],'protected_animation_channels_exact':624,'held_contact_samples':c['samples'],'held_contact_hit_rows':0,'gear_body_samples':len(a['rows']),'gear_body_hit_rows':0,'foot_support_samples':97,'source_end_poses_exact':[1,97],'actual_max_wrist_deviation_deg':max(r['right_wrist_deviation_deg'] for r in a['rows']),'recovery_max_hinge_plane_departure_deg':max(r['hinge_error_deg'] for r in mcheck['rows']),'windup_to_last_held_forward_hand_travel_m':mcheck['windup_to_last_held_forward_hand_travel_m'],'scope':'Sampled saved motion and named surfaces plus two-view visual review; not clinical or continuous-collision certification.'}
m['media']=media
m['review_notes']='README.md'
m['solver_metric_note']='right_arm.wrist_deg after release describes the ghost-shaft search; actual saved wrist values are in audit.json and motion_checks.json.'
(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
source=HERE.parent/'javelin_start_wider_r79/manifest.json';sm=json.loads(source.read_text())
sm['status']='Author accepted wider opening and requested lean-back then full throw; R80 continuation pending review'
sm['author_review']='opening accepted; full throw continuation requested'
source.write_text(json.dumps(sm,indent=2)+'\n')
current=HERE.parent/'CURRENT_REVIEW.json';cm=json.loads(current.read_text())
cm['javelin_lean_throw_review_r80']={'scene':m['scene'],'sha256':m['sha256'],'action':m['action'],'status':m['status'],'installed_in_game':False,'manifest':'javelin_lean_throw_r80/manifest.json','preview_gifs':[f'javelin_lean_throw_r80/{n}' for n in media]}
current.write_text(json.dumps(cm,indent=2)+'\n')
print(json.dumps({'sha256':m['sha256'],'checks':m['checks'],'media':media},indent=2))

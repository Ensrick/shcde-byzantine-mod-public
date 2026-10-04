"""Seal R81 after complete visual review; no sprite or runtime writes."""
import json,hashlib
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent
read=lambda n:json.loads((HERE/n).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=read('manifest.json');a=read('audit.json');c=read('contact_checks.json');mcheck=read('motion_checks.json');arm=read('arm_contact_checks.json')
assert sha(m['scene'])==m['sha256']==a['sha256']==c['sha256']==mcheck['sha256']==arm['sha256']
assert all(not r['equipment_surface_hits'] for r in a['rows'])
assert all(not r['weapon_surface_overlaps'] for r in c['rows'])
assert all(not r['surface_hits'] for r in arm['rows']) and sum(arm['coverage_forearm_triangles'].values())>0 and sum(arm['coverage_hand_triangles'].values())>0
assert mcheck['protected_animation_channels_exact']==m['protected_curve_count']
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
 assert [b['frame'] for b in r['bounds']]==[58,63,69,75]
m.update(status='Forward throwing step and continuous hinged follow-through; current saved checks and complete two-view renders inspected; author review pending',author_review='pending',installed_in_game=False)
m['checks']={'appearance_meshes_exact':a['preserved_meshes'],'materials_exact':a['preserved_materials'],'native_bind_bones_exact':a['preserved_native_bind_bones'],'protected_animation_channels_exact':m['protected_curve_count'],'windup_exact_frames':[1,38],'source_end_pose_exact':97,'forward_step_m':mcheck['right_forward_step_m'],'landing_frame':56,'release_frame':58,'held_contact_samples':c['samples'],'held_contact_hit_rows':0,'gear_body_hit_rows':0,'visible_forearm_contact_samples':arm['samples'],'visible_forearm_triangles':arm['coverage_forearm_triangles'],'visible_forearm_hit_rows':0,'postrelease_max_upperarm_step_deg':max(r['body_relative_upperarm_step_deg'] for r in mcheck['rows'][58:]),'postrelease_max_hinge_error_deg':max(r['hinge_error_deg'] for r in mcheck['rows'][58:]),'max_actual_wrist_deviation_deg':max(r['right_wrist_deviation_deg'] for r in a['rows']),'scope':'Saved pose/curve, sampled named surface and two-view visual checks; not clinical or continuous collision certification.'}
m['checks']['visible_right_hand_triangles']=arm['coverage_hand_triangles']
m['media']=media;m['review_notes']='README.md'
(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
source=HERE.parent/'javelin_lean_throw_r80/manifest.json';sm=json.loads(source.read_text());sm['status']='Author rejected shoulder lowering and missing forward throwing step; R81 correction pending review';sm['author_review']='changes requested';source.write_text(json.dumps(sm,indent=2)+'\n')
current=HERE.parent/'CURRENT_REVIEW.json';cm=json.loads(current.read_text());cm['javelin_step_followthrough_review_r81']={'scene':m['scene'],'sha256':m['sha256'],'action':m['action'],'status':m['status'],'installed_in_game':False,'manifest':'javelin_step_followthrough_r81/manifest.json','preview_gifs':[f'javelin_step_followthrough_r81/{n}' for n in media]}
if 'javelin_lean_throw_review_r80' in cm:cm['javelin_lean_throw_review_r80']['status']=sm['status']
current.write_text(json.dumps(cm,indent=2)+'\n')
print(json.dumps({'sha256':m['sha256'],'checks':m['checks']},indent=2))

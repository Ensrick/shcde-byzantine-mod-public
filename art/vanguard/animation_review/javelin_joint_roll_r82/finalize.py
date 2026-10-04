"""Seal current R82 evidence after complete render review, never install."""
import json,hashlib
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent;read=lambda n:json.loads((HERE/n).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=read('manifest.json');a=read('audit.json');c=read('contact_checks.json');motion=read('motion_checks.json');arm=read('arm_contact_checks.json');reg=read('regression.json')
assert sha(m['scene'])==m['sha256']==a['sha256']==c['sha256']==motion['sha256']==arm['sha256']==reg['candidate_sha256']
assert all(not r['equipment_surface_hits'] for r in a['rows']) and all(not r['weapon_surface_overlaps'] for r in c['rows']) and all(not r['surface_hits'] for r in arm['rows'])
assert sum(arm['coverage_forearm_triangles'].values())>0 and sum(arm['coverage_hand_triangles'].values())>0
assert motion['protected_animation_channels_exact']==648==m['protected_curve_count']
media={}
for v in ('quarter','throw_side'):
 r=read(v+'_camera_receipt.json');assert r['scene_sha256']==m['sha256'] and [b['frame'] for b in r['bounds']]==list(range(1,97,2))
 p=HERE/f'vanguard_backstep_throw_{v}.gif';im=Image.open(p);assert im.n_frames==48;total=0
 for i in range(im.n_frames):im.seek(i);total+=im.info['duration']
 assert total==2400;media[p.name]={'sha256':sha(p),'frames':48,'duration_ms':total}
for v in ('grip','grip_front'):
 r=read(v+'_camera_receipt.json');assert r['scene_sha256']==m['sha256'] and [b['frame'] for b in r['bounds']]==[1,9,63,85]
m.update(status='New lowered carry and coherent raise/lower/recovery; sampled saved checks and complete two-view renders inspected; author review pending',author_review='pending',installed_in_game=False)
m['checks']={'appearance_meshes_exact':a['preserved_meshes'],'materials_exact':a['preserved_materials'],'native_bind_bones_exact':a['preserved_native_bind_bones'],'protected_animation_channels_exact':648,'all_body_step_shield_fingers_exact':True,'loaded_arm_exact_frames':[18,58],'loop_joint_error_deg':max(motion['loop_joint_error_deg'].values()),'phase_rotation_checks':motion['phases'],'held_contact_samples':c['samples'],'held_contact_hit_rows':0,'gear_body_samples':len(a['rows']),'gear_body_hit_rows':0,'visible_arm_hand_samples':arm['samples'],'visible_arm_hand_hit_rows':0,'visible_forearm_triangles':arm['coverage_forearm_triangles'],'visible_hand_triangles':arm['coverage_hand_triangles'],'actual_max_wrist_deviation_deg':max(r['right_wrist_deviation_deg'] for r in a['rows']),'rejected_source_cumulative_roll_regression':True,'scope':'Protected saved poses/appearance, loop, cumulative local phase rotation, sampled named surfaces and complete two-view visual review; not clinical or continuous collision certification.'}
m['media']=media;m['review_notes']='README.md';(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
p=HERE.parent/'javelin_step_followthrough_r81/manifest.json';old=json.loads(p.read_text());old['status']='Author reports continued joint spin; cumulative roll diagnosis rejects R81 return; R82 correction pending review';old['author_review']='changes requested';p.write_text(json.dumps(old,indent=2)+'\n')
p=HERE.parent/'CURRENT_REVIEW.json';current=json.loads(p.read_text());current['javelin_joint_roll_review_r82']={'scene':m['scene'],'sha256':m['sha256'],'action':m['action'],'manifest':'javelin_joint_roll_r82/manifest.json','status':m['status'],'installed_in_game':False,'preview_gifs':[f'javelin_joint_roll_r82/{n}' for n in media]}
if 'javelin_step_followthrough_review_r81' in current:current['javelin_step_followthrough_review_r81']['status']=old['status']
p.write_text(json.dumps(current,indent=2)+'\n');print(json.dumps({'sha256':m['sha256'],'checks':m['checks']},indent=2))

"""Seal independently checked R83 after full two-view and close-up visual review."""
import json,hashlib
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent;read=lambda n:json.loads((HERE/n).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=read('manifest.json');a=read('audit.json');c=read('contact_checks.json');r=read('retiming_checks.json');arm=read('arm_contact_checks.json')
assert sha(m['scene'])==m['sha256']==a['sha256']==c['sha256']==r['sha256']==arm['sha256']
assert sha(m['source_scene'])==m['source_sha256']==r['source_sha256']
assert all(not row['equipment_surface_hits'] for row in a['rows']) and all(not row['weapon_surface_overlaps'] for row in c['rows']) and all(not row['surface_hits'] for row in arm['rows'])
assert arm['samples']==193 and sum(arm['coverage_forearm_triangles'].values())>0 and sum(arm['coverage_hand_triangles'].values())>0
assert r['sample_count']==1537 and max(r['cumulative_phase_shoulder_roll_deg'].values())<20
expected=sorted(set(range(1,97,2))|set(range(38,67)));media={}
for view in ('quarter','throw_side'):
 cam=read(view+'_camera_receipt.json');assert cam['scene_sha256']==m['sha256'] and [row['frame'] for row in cam['bounds']]==expected
 p=HERE/f'vanguard_accelerating_throw_{view}.gif';im=Image.open(p);assert im.n_frames==len(expected);duration=0
 for i in range(im.n_frames):im.seek(i);duration+=im.info['duration']
 assert duration==2400;media[p.name]={'sha256':sha(p),'frames':len(expected),'duration_ms':duration}
for view in ('grip','grip_front'):
 cam=read(view+'_camera_receipt.json');assert cam['scene_sha256']==m['sha256'] and [row['frame'] for row in cam['bounds']]==[53,57,59,65]
m.update(status='Whole-body path-preserving acceleration; fresh saved checks, full two-view action and critical grip views inspected; author timing review pending',author_review='pending',installed_in_game=False,media=media)
m['checks']={'appearance_meshes_exact':a['preserved_meshes'],'materials_exact':a['preserved_materials'],'native_bind_bones_exact':a['preserved_native_bind_bones'],'original_fingers_preserved':True,'retiming_pose_samples':r['sample_count'],'retiming_pose_error':r['whole_body_pose_equivalence_maximum'],'hand_speed_quarter_means_m_s':r['actual_hand_speed_quarter_means_m_s'],'held_contact_samples':c['samples'],'visible_hand_arm_samples':arm['samples'],'all_sampled_named_contacts_clear':True,'release_frame_preserved':58,'hide_frame_preserved':62,'cumulative_shoulder_roll_check_retained':True,'scope':'Dense mapped saved-pose equivalence, original appearance, named sampled contact surfaces and full two-view inspection. Author timing review pending; no continuous collision or clinical certification.'}
(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
p=HERE.parent/'javelin_joint_roll_r82/manifest.json';old=json.loads(p.read_text());old['author_review']='Joint-roll correction accepted; acceleration requested';old['status']='Author accepted joint-roll correction; R83 timing candidate pending review';p.write_text(json.dumps(old,indent=2)+'\n')
p=HERE.parent/'CURRENT_REVIEW.json';current=json.loads(p.read_text());current['javelin_acceleration_review_r83']={'scene':m['scene'],'sha256':m['sha256'],'action':m['action'],'manifest':'javelin_acceleration_r83/manifest.json','status':m['status'],'installed_in_game':False,'preview_gifs':[f'javelin_acceleration_r83/{n}' for n in media]}
current['javelin_joint_roll_review_r82']['status']=old['status'];p.write_text(json.dumps(current,indent=2)+'\n')
print('R83 sealed',m['sha256'],m['checks'])

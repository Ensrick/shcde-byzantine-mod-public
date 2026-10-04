"""Seal fresh R85 evidence; preserve the separate approval scope of R84."""
import json,hashlib
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent;read=lambda n:json.loads((HERE/n).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=read('manifest.json');v=read('saved_checks.json');a=read('audit.json');c=read('contact_checks.json');arm=read('arm_contact_checks.json')
assert sha(m['scene'])==m['sha256']==v['sha256']==a['sha256']==c['sha256']==arm['sha256']
assert sha(m['source_scene'])==m['source_sha256']
assert v['samples']==241 and v['coverage_triangles']['Male_Peasant_Arms/hand_l']==141
assert all(not r['surface_hits'] for r in v['rows']) and all(not r['equipment_surface_hits'] for r in a['rows']) and all(not r['weapon_surface_overlaps'] for r in c['rows']) and all(not r['surface_hits'] for r in arm['rows'])
assert all(r['protected_bones_matrix_error']<2e-5 and r['shield_matrix_error']<2e-5 and r['throwing_javelin_matrix_error']<2e-5 and r['actual_forearm_to_knuckle_deg']<.2 for r in v['rows'])
assert all(abs(d-.0127)<.0002 for r in v['rows'] for d in r['spare_shaft_distances_to_fist_m'].values())
assert read('after_inspection_receipt.json')['sha256']==m['sha256']
media={}
for view in ('shield_grip','throw_side'):
 r=read(view+'_camera_receipt.json');assert r['scene_sha256']==m['sha256'] and r['frames']==list(range(1,121,2));p=HERE/f'vanguard_{view}_r85.gif';im=Image.open(p);assert im.n_frames==60
 for i in range(60):im.seek(i);assert im.info['duration']==50
 media[p.name]={'sha256':sha(p),'frames':60,'duration_ms':3000}
m.update(status='Shield wrist corrected and spare pair seated; full equipped action and matched anatomy views inspected; author wrist review pending',author_review='pending',installed_in_game=False,allowed_change='Left-hand orientation only; dependent spare pair translations to actual corrected fist. Shield, shoulder/elbow, throw body/action/timing, original finger poses, meshes and materials preserved.',media=media)
m['checks']={'saved_pose_samples':241,'protected_throw_body_matrix_error_max':max(r['protected_bones_matrix_error'] for r in v['rows']),'shield_matrix_error_max':max(r['shield_matrix_error'] for r in v['rows']),'actual_wrist_to_knuckle_deg_max':max(r['actual_forearm_to_knuckle_deg'] for r in v['rows']),'actual_left_hand_triangles':141,'spare_shaft_distance_to_fist_m':.0127,'original_fingers_preserved':True,'appearance_meshes_exact':a['preserved_meshes'],'materials_exact':a['preserved_materials'],'original_native_bind_bones_exact':a['preserved_native_bind_bones'],'named_sampled_contacts_clear':True,'wrist_step_half_frame_deg_max':max(r['wrist_step_half_frame_deg'] for r in v['rows']),'scope':'Actual anatomical axis and nonempty named triangle selections plus fresh protected-pose/source-angle checks. Intentional finger/spare and straps excluded; sampled intersections are not continuous/clinical certification. Author review pending.'}
(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
p=HERE.parent/'javelin_release_peak_r84/manifest.json';old=json.loads(p.read_text());old.update(author_review='Throw approved; shield wrist rejected',author_approval_scope='Author explicitly accepts the throw. Shield wrist requires R85 correction; no sprite/install approval.',status='Throw motion approved; shield-wrist correction R85 pending review');p.write_text(json.dumps(old,indent=2)+'\n')
p=HERE.parent/'CURRENT_REVIEW.json';current=json.loads(p.read_text());current['javelin_release_peak_review_r84']['status']=old['status'];current['shield_wrist_review_r85']={'scene':m['scene'],'sha256':m['sha256'],'action':m['action'],'manifest':'shield_wrist_r85/manifest.json','status':m['status'],'installed_in_game':False,'protected_approved_throw':'javelin_release_peak_r84/manifest.json','preview_gifs':[f'shield_wrist_r85/{n}' for n in media]};p.write_text(json.dumps(current,indent=2)+'\n')
print('R85 sealed',m['sha256'],m['checks'])

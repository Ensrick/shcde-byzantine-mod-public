"""Seal checked and visually reviewed complete R84; no game writes."""
import json,hashlib
from pathlib import Path
from PIL import Image
import timing
HERE=Path(__file__).resolve().parent;read=lambda n:json.loads((HERE/n).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=read('manifest.json');a=read('audit.json');c=read('contact_checks.json');r=read('retiming_checks.json');arm=read('arm_contact_checks.json')
assert sha(m['scene'])==m['sha256']==a['sha256']==c['sha256']==r['sha256']==arm['sha256']
assert sha(m['source_scene'])==m['source_sha256']==r['source_sha256']
assert all(not row['equipment_surface_hits'] for row in a['rows']) and all(not row['weapon_surface_overlaps'] for row in c['rows']) and all(not row['surface_hits'] for row in arm['rows'])
assert arm['samples']==241 and sum(arm['coverage_forearm_triangles'].values())>0 and sum(arm['coverage_hand_triangles'].values())>0
assert r['sample_count']==3841 and max(r['cumulative_phase_shoulder_roll_deg'].values())<20
assert all(p['frame']==58 for p in r['global_speed_peaks'].values())
assert all(r['post_release_speed_peaks'][key][key]<.85*peak[key] for key,peak in r['global_speed_peaks'].items())
media={}
for view in ('quarter','throw_side'):
 cam=read(view+'_camera_receipt.json');assert cam['scene_sha256']==m['sha256'] and [row['frame'] for row in cam['bounds']]==timing.RENDER_FRAMES
 p=HERE/f'vanguard_release_peak_{view}.gif';im=Image.open(p);assert im.n_frames==len(timing.RENDER_FRAMES);duration=0
 for i in range(im.n_frames):im.seek(i);duration+=im.info['duration']
 assert duration==3000;media[p.name]={'sha256':sha(p),'frames':len(timing.RENDER_FRAMES),'duration_ms':duration}
for view in ('grip','grip_front'):
 cam=read(view+'_camera_receipt.json');assert cam['scene_sha256']==m['sha256'] and [row['frame'] for row in cam['bounds']]==[53,57,59,65]
m.update(status='Peak-at-release timing; fresh complete saved checks, full two-view action and critical grip views inspected; author review pending',author_review='pending',installed_in_game=False,media=media)
m['checks']={'appearance_meshes_exact':a['preserved_meshes'],'materials_exact':a['preserved_materials'],'native_bind_bones_exact':a['preserved_native_bind_bones'],'retiming_pose_samples':r['sample_count'],'retiming_pose_error':r['whole_body_pose_equivalence_maximum'],'global_speed_peaks':r['global_speed_peaks'],'post_release_speed_peaks':r['post_release_speed_peaks'],'held_contact_samples':c['samples'],'visible_hand_arm_samples':arm['samples'],'all_sampled_named_contacts_clear':True,'fingers_unchanged':True,'cumulative_shoulder_roll_retained':True,'release_frame':58,'hide_frame':62,'scope':'Dense mapped saved-pose equivalence, original appearance, actual full-cycle release speed peak and named sampled contacts; author review pending, not continuous/clinical certification.'}
(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
p=HERE.parent/'javelin_acceleration_r83/manifest.json';old=json.loads(p.read_text());old['author_review']='Timing correction requested';old['status']='Author observes end deceleration; full-cycle checks find later speed peaks; R84 peak-at-release timing pending review';p.write_text(json.dumps(old,indent=2)+'\n')
p=HERE.parent/'CURRENT_REVIEW.json';current=json.loads(p.read_text());current['javelin_release_peak_review_r84']={'scene':m['scene'],'sha256':m['sha256'],'action':m['action'],'manifest':'javelin_release_peak_r84/manifest.json','status':m['status'],'installed_in_game':False,'preview_gifs':[f'javelin_release_peak_r84/{n}' for n in media]};current['javelin_acceleration_review_r83']['status']=old['status'];p.write_text(json.dumps(current,indent=2)+'\n')
print('R84 sealed',m['sha256'],m['checks'])

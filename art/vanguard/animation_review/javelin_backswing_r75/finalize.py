"""Record the frozen author-review candidate and verified complete media."""
from pathlib import Path
from PIL import Image
import json,hashlib
HERE=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((HERE/'manifest.json').read_text());a=json.loads((HERE/'audit.json').read_text());c=json.loads((HERE/'contact_checks.json').read_text())
assert sha(m['scene'])==m['sha256'];assert a['sha256']==c['sha256']==m['sha256']
assert len(c['rows'])==193 and not any(r['weapon_surface_overlaps'] for r in c['rows'])
assert len(a['rows'])==97 and not any(r['equipment_surface_hits'] for r in a['rows'])
assert max(a['loop_joint_error_deg'].values())<.1
assert max(r['right_wrist_deviation_deg'] for r in a['rows'])<25.01
receipt={}
for view in ['quarter','throw_side','side']:
 p=HERE/f'vanguard_backstep_throw_{view}.gif';im=Image.open(p);assert im.n_frames==48;total=0
 for i in range(48):im.seek(i);assert im.info['duration']==50;total+=im.info['duration']
 camera=json.loads((HERE/f'{view}_camera_receipt.json').read_text());assert camera['scene_sha256']==m['sha256'] and len(camera['bounds'])==48
 receipt[view]={'file':str(p),'sha256':sha(p),'scene_sha256':m['sha256'],'frames':48,'duration_ms':total,'source_frames':list(range(1,97,2)),'decoded_pixels_checked_by':'compose.py','agent_review':'All decoded phase sheets inspected; not author approval'}
(HERE/'media_receipt.json').write_text(json.dumps(receipt,indent=2))
m['status']='Complete offline backward-step/backswing throw candidate with fresh preservation and sampled contact checks; complete multi-angle media inspected; author review pending; not exported or installed'
m['checks']={'sampled_held_weapon_contacts':0,'sampled_spare_shield_helmet_body_contacts':0,'held_weapon_samples':193,'body_gear_samples':97,'loop_pose_error_degrees':max(a['loop_joint_error_deg'].values()),'max_actual_right_wrist_deviation_deg':max(r['right_wrist_deviation_deg'] for r in a['rows']),'unchanged_mesh_signatures':a['preserved_meshes'],'unchanged_material_node_signatures':a['preserved_materials'],'unchanged_native_bind_bones':a['preserved_native_bind_bones'],'source_files_unchanged':a['sources_unchanged'],'scope':'Named evaluated triangle samples and actual pose measurements; not continuous collision freedom or anatomical certification'}
m['media']=receipt;m['visual_review']='Complete three-view phase sheets and front/rear key poses inspected; author verdict pending';m['installed_in_game']=False
(HERE/'manifest.json').write_text(json.dumps(m,indent=2))
p=HERE.parent/'CURRENT_REVIEW.json';current=json.loads(p.read_text());r=current['javelin_backswing_review_r75'];r['status']=m['status'];r['checks']=m['checks'];r['media']=receipt;r['agent_visual_review']=m['visual_review'];p.write_text(json.dumps(current,indent=2))
print('R75 finalized: three complete 2400ms loops, original appearance preserved, zero named sampled contact intersections; author review pending.')

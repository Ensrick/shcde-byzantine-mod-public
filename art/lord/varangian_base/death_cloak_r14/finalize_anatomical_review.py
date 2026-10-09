"""Record a complete, saved and visually inspected death-cloak proposal only."""
import json,sys,hashlib
from pathlib import Path
from datetime import datetime,timezone
here=Path(__file__).parent;root=Path(sys.argv[-2]);video=Path(sys.argv[-1])
assert not (here/'REJECTED_COLLAR_V1.json').exists(),'Collar V1 is rejected on native garment contacts'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load=lambda p:json.loads(Path(p).read_text())
assert not (here/'PROPOSED_REVIEW.json').exists()
folder=root/'unified_collar_v1';r=load(folder/'report.json')
assert sha(r['candidate'])==r['candidate_sha256'] and sha(r['source'])==r['source_sha256'] and sha(folder/'raw_cloth.npz')==r['raw_sha256']
completion=load(folder/'process_completion.json');assert completion['state']=='Complete' and completion['exitCode']==0
effective=folder/'effective_recipe.py';assert hashlib.sha256(effective.read_text().encode()).hexdigest()==r['effective_recipe_sha256']
parent=load(Path(r['source']).parent/'report.json');native=load(Path(parent['source']).parent/'report.json')
assert sha(parent['source'])==parent['source_sha256']==native['candidate_sha256']
assert sha(native['source'])==native['source_sha256']==r['original_death_source_sha256']=='f7462cde5504027d50479d076e160069e9922a8d3d23d730f46e98447c31cde9'
old_body=load(Path(r['source']).parent/'seam_audit.json');old_original=load(Path(parent['source']).parent/'reopened_audit.json')
assert not any(old_body['protected_asset_changes'].values()) and not any(old_original['protected_asset_changes'].values())
assert old_body['body_error_m']<1e-5 and old_original['maximum_body_weapon_error_m']<1e-5
audit=load(folder/'reopened_audit.json');floor=load(folder/'floor_audit.json');structure=load(folder/'structure_audit.json')
assert audit['candidate_sha256']==r['candidate_sha256'] and audit['all_display_samples_clear'] and audit['half_frame_observations']==649
assert not any(audit['protected_asset_changes'].values()) and audit['maximum_body_weapon_error_m']<1e-5 and audit['maximum_raw_replay_error_m']<1e-5
assert floor['candidate_sha256']==r['candidate_sha256'] and floor['pass_floor'] and floor['samples']==649
assert structure['candidate_sha256']==r['candidate_sha256'] and structure['pass_structure'] and structure['samples']==649 and structure['seam_faces']==65
targets=load(folder/'anatomical_target_audit.json');guard=load(folder/'saved_guard_audit.json')
assert targets['pass_targets'] and guard['pass_guard'] and targets['samples']==guard['samples']==649
assert targets['setup_sha256']==guard['setup_sha256']==r['setup_sha256'] and targets['pins']==guard['pins']==116
assert not targets['unsafe'] and not guard['unsafe'] and targets['minimum_actual_distance_m']>=.005 and targets['minimum_actual_z_m']>=.005 and guard['minimum_distance_m']>=.005
preflight=root/'unified_guard_v1/anatomical_collar_preflight_v2.json';collar=load(preflight)
assert sha(preflight)==targets['preflight_sha256']==r['anatomical_neckline']['preflight_sha256']
assert targets['neck_indices']==r['anatomical_neckline']['indices']==collar['safe_indices']['neck_01'] and len(targets['neck_indices'])==77
assert r['anatomical_neckline']['bone']=='neck_01' and r['anatomical_neckline']['source_points_unchanged']
sockets=load(root/'front_socket_preflight_v2.json');assert sockets['pass_socket_margin'] and sockets['samples']==649
assert set(targets['chest_indices'])==set(range(1491,1524))|set(sockets['front_pins']) and len(sockets['front_pins'])==6
assert r['actual_pin_weight_count']==r['pins']==116 and r['review_frames']==[120,444] and not r['wind_noise'] and r['headwind']['strength']==0
assert r['physics_padding']==dict(body_outer=.002,cloth_distance=.002,floor_outer=.002,display_shell=.002)
assert sha(here/'solid_helmet_guard.py')==r['helmet_guard_helper_sha256']=='c8228d3ac22c108434dd6a1a918d6d4be9a35033e361212e6d179c8900497959'
montage=load(root/'montage_collar_v1/receipt.json');coverage=load(root/'contact_pages_collar_v1/coverage.json')
assert montage['frames']==325 and montage['candidate_sha256']==r['candidate_sha256'] and coverage['frames']==325 and len(coverage['pages'])==17
for page in coverage['pages']:assert sha(page['page'])==page['sha256']
for row in montage['groups']['overview']:assert sha(root/'montage_collar_v1/overview'/f"frame_{row['video_frame']:03d}.png")==row['sha256']
transport=load(video.with_suffix('.json'));pixels=load(root/'decode_collar_v1/pixel_audit.json')
assert transport['frames']==325 and transport['fps']==60 and transport['candidate_sha256']==r['candidate_sha256'] and pixels['pass_transport']
record=dict(recorded_at_utc=datetime.now(timezone.utc).isoformat(),status='PROPOSED',author_approved=False,exported=False,installed=False,
 original_approved_death_source=native['source'],original_death_source_sha256=native['source_sha256'],construction_source=r['source'],construction_source_sha256=r['source_sha256'],
 candidate=r['candidate'],candidate_sha256=r['candidate_sha256'],native_raw_sha256=r['raw_sha256'],selected_native_directory='unified_collar_v1',source_frames=[0,162],review_frames=[120,444],fps=60,
 native_process_completion=completion,effective_recipe_file_sha256=sha(effective),effective_recipe_normalized_code_sha256=r['effective_recipe_sha256'],
 construction='Connected native mantle/seam/cape with fixed fitted rest;77 original actual neckline points follow neck_01,33 rear sockets and6 clasp supports follow the original chest. Actual unchanged body/equipment plus private closed2mm helmet walls and floor; gravity only. No raw projection, smoothing, wind/noise or loop closure.',
 original_approval_preservation_chain=dict(original_body_error_m=old_original['maximum_body_weapon_error_m'],construction_body_error_m=old_body['body_error_m'],current_body_error_m=audit['maximum_body_weapon_error_m'],earlier_cloak_failures_remain_rejected=True),
 native_reopened_audit=audit,floor_audit=floor,structure_audit=structure,anatomical_target_audit=targets,saved_guard_audit=guard,physics_padding=r['physics_padding'],private_helmet_guard=r['helmet_guard'],
 review_video_filename=video.name,review_video_sha256=sha(video),transport=transport,pixel_check=pixels,recipes={p.name:sha(p) for p in here.iterdir() if p.suffix in ['.py','.ps1']},
 review_scope='Complete325-frame death and corpse hold, two Cycles views; all17 contact pages inspected as still sequences by authoring agent. Not real-time playback or independent review. No generated/interpolated video frames.',
 limitations=['649 sample times do not certify continuous collision or universal garment self-contact.','New cloth supersedes original garment trajectories only in this candidate; archived garment, body/fists/weapon/outfit/materials/actions are retained.','Fixed fitted rest and numerical mass setting are recipe choices, not a calibrated garment weight.','Author review remains required; no sprites, runtime changes, export, installation or in-game acceptance.'])
def sanitize(value):
 if isinstance(value,dict):return {k:sanitize(v) for k,v in value.items()}
 if isinstance(value,list):return [sanitize(v) for v in value]
 if isinstance(value,str) and '/Users/' in value.replace(chr(92),'/'):return Path(value.replace(chr(92),'/')).name
 return value
(here/'PROPOSED_REVIEW.json').write_text(json.dumps(sanitize(record),indent=2)+'\n')
print('Proposed complete anatomical-neckline death recorded',r['candidate_sha256'])

"""Freeze only a fully checked, fully reviewed unified cloth death candidate."""
import json,sys,hashlib
from pathlib import Path
from datetime import datetime,timezone
here=Path(__file__).parent;root=Path(sys.argv[-2]);video=Path(sys.argv[-1]);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();load=lambda p:json.loads(Path(p).read_text())
assert not (here/'REJECTED_UNIFIED_V4.json').exists(),'V4 is visually rejected; numeric checks cannot promote it'
r=load(root/'unified_v4/report.json');candidate=Path(r['candidate']);assert sha(candidate)==r['candidate_sha256']
assert sha(r['source'])==r['source_sha256'] and sha(root/'unified_v4/raw_cloth.npz')==r['raw_sha256']
native_exit=load(root/'unified_v4/process_waiter.json');assert native_exit['state']=='Complete' and native_exit['exitCode']==0
effective=root/'unified_v4/effective_recipe.py'
assert hashlib.sha256(effective.read_text().encode()).hexdigest()==r['effective_recipe_sha256']
parent=load(Path(r['source']).parent/'report.json');native=load(Path(parent['source']).parent/'report.json')
assert sha(parent['source'])==parent['source_sha256']==native['candidate_sha256']
assert sha(native['source'])==native['source_sha256']==r['original_death_source_sha256']=='f7462cde5504027d50479d076e160069e9922a8d3d23d730f46e98447c31cde9'
old_body=load(Path(r['source']).parent/'seam_audit.json');old_original=load(Path(parent['source']).parent/'reopened_audit.json')
for a in [old_body,old_original]:assert not any(a['protected_asset_changes'].values())
assert old_body['body_error_m']<1e-5 and old_original['maximum_body_weapon_error_m']<1e-5
a=load(root/'unified_v4/reopened_audit.json');floor=load(root/'unified_v4/floor_audit.json');topo=load(root/'unified_v4/structure_audit.json');pins=load(root/'unified_v4/pin_weight_audit.json')
assert a['candidate_sha256']==r['candidate_sha256'] and a['all_display_samples_clear'] and a['half_frame_observations']==649
assert not any(a['protected_asset_changes'].values()) and a['maximum_body_weapon_error_m']<1e-5 and a['maximum_raw_replay_error_m']<1e-5
assert floor['candidate_sha256']==r['candidate_sha256'] and floor['pass_floor'] and floor['samples']==649
assert topo['candidate_sha256']==r['candidate_sha256'] and topo['pass_structure'] and topo['samples']==649 and topo['seam_faces']==65
assert pins['pass_neckline_only'] and pins['positive_weights']==33 and set(pins['pins'])==set(range(1491,1491+33)) and pins['setup_sha256']==r['setup_sha256']
assert r['actual_pin_weight_count']==33 and r['review_frames']==[120,444] and not r['wind_noise'] and r['headwind']['strength']==0
montage=load(root/'montage_unified_v4/receipt.json');coverage=load(root/'contact_pages_unified_v4/coverage.json')
assert montage['frames']==325 and montage['candidate_sha256']==r['candidate_sha256'] and coverage['frames']==325 and len(coverage['pages'])==17
for page in coverage['pages']:assert sha(page['page'])==page['sha256']
for row in montage['groups']['overview']:assert sha(root/'montage_unified_v4/overview'/f"frame_{row['video_frame']:03d}.png")==row['sha256']
transport=load(video.with_suffix('.json'));pixels=load(root/'decode_unified_v4/pixel_audit.json')
assert transport['frames']==325 and transport['fps']==60 and transport['candidate_sha256']==r['candidate_sha256'] and pixels['pass_transport']
record=dict(recorded_at_utc=datetime.now(timezone.utc).isoformat(),status='PROPOSED',author_approved=False,exported=False,installed=False,
 original_approved_death_source=native['source'],original_death_source_sha256=native['source_sha256'],construction_source=r['source'],construction_source_sha256=r['source_sha256'],
 candidate=str(candidate),candidate_sha256=r['candidate_sha256'],native_raw_sha256=r['raw_sha256'],selected_native_directory='unified_v4',source_frames=[0,162],review_frames=[120,444],fps=60,
 native_process_completion=native_exit,effective_recipe_file_sha256=sha(effective),effective_recipe_normalized_code_sha256=r['effective_recipe_sha256'],
 construction='One connected native-simulated mantle/seam/cape with fixed fitted3D rest,33 actual chest-driven previously audited rear collar pins, gravity-only, actual body/equipment/floor collisions. Front mantle physically free. Source cloak layers archived; body/assets/actions unchanged.',
 original_approval_preservation_chain=dict(original_body_error_m=old_original['maximum_body_weapon_error_m'],construction_body_error_m=old_body['body_error_m'],current_body_error_m=a['maximum_body_weapon_error_m'],old_cloak_failures_remain_rejected=True),
 native_reopened_audit=a,floor_audit=floor,structure_audit=topo,pin_weight_audit=pins,review_video_filename=video.name,review_video_sha256=sha(video),transport=transport,pixel_check=pixels,
 recipes={p.name:sha(p) for p in here.iterdir() if p.suffix in ['.py','.ps1']},
 review_scope='Complete325-frame death with corpse hold, two Cycles views; all17 contact pages inspected as still sequences by authoring agent. Not real-time playback or independent review. No generated/interpolated video frames.',
 limitations=['Half-native/quarter-original samples do not certify continuous collision or universal garment self-contact.',
 'New full cloak is simulated; original mantle and lower cape trajectories are superseded only in this candidate. Body/fists/weapon/outfit/materials and archived source assets/actions remain unchanged.',
 'Fixed connected fitted3D rest is a different fabric construction from the earlier flat lower sheet. Mass value is a Blender recipe setting, not a calibrated garment weight.',
 'Original donor body/gear remain approved only to their recorded scope; new cloak needs author review.',
 'No sprites, runtime changes, export, installation or in-game acceptance. Other Lord actions remain separate.'])
def sanitize(value):
 if isinstance(value,dict):return {k:sanitize(v) for k,v in value.items()}
 if isinstance(value,list):return [sanitize(v) for v in value]
 if isinstance(value,str) and ':\\Users\\' in value:return Path(value).name
 return value
(here/'PROPOSED_REVIEW.json').write_text(json.dumps(sanitize(record),indent=2)+'\n');print('Proposed complete unified death recorded',r['candidate_sha256'])

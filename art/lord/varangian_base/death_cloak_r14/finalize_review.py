"""Freeze the complete reviewed death candidate; author approval remains separate."""
import json,sys,hashlib
from pathlib import Path
from datetime import datetime,timezone
here=Path(__file__).parent;root=Path(sys.argv[-2]);video=Path(sys.argv[-1])
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load=lambda p:json.loads(Path(p).read_text())
r=load(root/'sewn_v3/report.json');candidate=Path(r['candidate'])
assert sha(candidate)==r['candidate_sha256']
parent=Path(r['source']);native=load(parent.parent/'report.json');a=load(parent.parent/'reopened_audit.json')
assert sha(parent)==r['source_sha256']==native['candidate_sha256']
assert a['all_display_samples_clear'] and a['half_frame_observations']==649
assert not any(a['protected_asset_changes'].values()) and a['maximum_body_weapon_error_m']<1e-5
assert sha(native['source'])==native['source_sha256']=='f7462cde5504027d50479d076e160069e9922a8d3d23d730f46e98447c31cde9'
assert sha(parent.parent/'raw_cloth.npz')==native['raw_sha256']
assert native['review_frames']==[120,444] and not native['wind_noise'] and native['headwind']['strength']==0
assert 'loop_closure' not in native
seam=load(root/'sewn_v3/seam_audit.json');thick=load(root/'sewn_v3/thick_bridge_audit.json')
assert seam['samples']==649 and seam['candidate_sha256']==r['candidate_sha256']
assert not any(seam['protected_asset_changes'].values())
assert not seam['new_bridge_body_crossings'] and seam['minimum_bridge_area_m2']>1e-10
assert seam['body_error_m']<1e-5 and seam['display_error_m']<1e-5
for k in ['unsewn_shared_edges','nonmanifold_edges','inconsistent_orientation_edges']:assert not seam['topology'][k]
assert seam['topology']['bridge_faces']==65
assert sum(x['baseline_aperture_rays'] for x in seam['aperture_rays'])>0
assert all(not x['unfilled_rays'] for x in seam['aperture_rays'])
assert thick['clear'] and thick['samples']==649 and thick['shell_faces']==130
fit=load(root/'sewn_v3/mantle_fit_audit.json')
assert fit['pass_fit'] and fit['samples']==649 and fit['changed_vertices']==50
assert fit['candidate_sha256']==r['candidate_sha256'] and fit['maximum_mantle_fit_m']<=.03001
assert fit['original_cape_error_m']<1e-5 and fit['unaffected_mantle_error_m']<1e-5
for p in [parent.parent/'floor_audit.json',root/'sewn_v3/floor_audit.json']:
 floor=load(p);assert floor['pass_floor'] and floor['samples']==649
montage=load(root/'montage_v3/receipt.json');coverage=load(root/'contact_pages_v3/coverage.json')
assert montage['frames']==325 and montage['candidate_sha256']==r['candidate_sha256']
assert coverage['frames']==325 and len(coverage['pages'])==17
for page in coverage['pages']:assert sha(page['page'])==page['sha256']
for row in montage['groups']['overview']:
 assert sha(root/'montage_v3/overview'/f"frame_{row['video_frame']:03d}.png")==row['sha256']
transport=load(video.with_suffix('.json'));pixels=load(root/'decode_v3/pixel_audit.json')
assert video.is_file() and transport['frames']==325 and transport['fps']==60
assert transport['candidate_sha256']==r['candidate_sha256'] and pixels['pass_transport']
record=dict(recorded_at_utc=datetime.now(timezone.utc).isoformat(),status='PROPOSED',author_approved=False,exported=False,installed=False,
 source=native['source'],source_sha256=native['source_sha256'],candidate=str(candidate),candidate_sha256=r['candidate_sha256'],
 native_raw_sha256=native['raw_sha256'],source_frames=[0,162],review_frames=[120,444],fps=60,
 selected_native_directory=parent.parent.name,selected_sewn_directory='sewn_v3',attachment=native['attachment'],mantle=native['displayed_mantle'],mace_collision_margin_m=native['mace_collision_margin_m'],
 mantle_fit=r['mantle_fit'],mantle_fit_audit=fit,
 replaced_cloak_layer=native.get('replaced_cloak_layer'),fitted_mantle_source=native.get('fitted_mantle_source'),
 original_assets_changed=a['protected_asset_changes'],body_weapon_error_vs_original_m=a['maximum_body_weapon_error_m'],seam_body_error_m=seam['body_error_m'],
 native_reopened_audit=a,joined_seam_audit=seam,thick_seam_audit=thick,floor_audit=floor,
 cloth_parameters=load(parent.parent/'native_fabric_audit.json'),review_video_filename=video.name,review_video_sha256=sha(video),transport=transport,pixel_check=pixels,
 recipes={p.name:sha(p) for p in here.iterdir() if p.suffix in ['.py','.ps1']},
 review_scope='Complete325-frame death with corpse hold, two Cycles views; all17 contact pages inspected as still sequences by authoring agent. Not real-time playback or independent review. No generated/interpolated video frames.',
 limitations=['Quarter-original-frame contact samples do not certify continuous collision or universal cloth self-contact.',
 'Unmodified mantle/body and two short seam sidewalls are excluded from the lower-cape floor and thick-seam gates; the changed mantle patch has its own649-sample shell/body/cape/floor gate.',
 'Unmodified original mantle regions have some below-floor vertices in the corpse pose; this pass does not certify those source parts.',
 'Original donor body/gear remain approved only to their recorded scope; new cloak needs author review.',
 'No sprites, runtime changes, export, installation or in-game acceptance. Other Lord actions remain separate.'])
# Personal output paths belong in local transport receipts, not committed art.
def sanitize(value):
 if isinstance(value,dict):return {k:sanitize(v) for k,v in value.items()}
 if isinstance(value,list):return [sanitize(v) for v in value]
 if isinstance(value,str) and ':\\Users\\' in value:return Path(value).name
 return value
(here/'PROPOSED_REVIEW.json').write_text(json.dumps(sanitize(record),indent=2)+'\n')
print('Proposed complete death recorded',r['candidate_sha256'])

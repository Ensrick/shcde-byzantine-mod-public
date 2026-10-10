"""Promote only a complete saved, fully inspected outer-envelope death proposal."""
from pathlib import Path
import json,sys,hashlib
from datetime import datetime,timezone
here=Path(__file__).parent;root=Path(sys.argv[-2]);video=Path(sys.argv[-1]);folder=root/'outer_guard_v1'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load=lambda p:json.loads(Path(p).read_text())
assert not (folder/'rejection.json').exists()
assert not (here/'PROPOSED_OUTER_GUARD_REVIEW.json').exists()
r=load(folder/'report.json')
for path,expected in [(r['candidate'],r['candidate_sha256']),(r['setup'],r['setup_sha256']),
 (r['source'],r['source_sha256']),(folder/'raw_cloth.npz',r['raw_sha256'])]:assert sha(path)==expected
completion=load(folder/'process_completion.json');assert completion['state']=='Complete' and completion['exitCode']==0
effective=folder/'effective_recipe.py';assert hashlib.sha256(effective.read_text().encode()).hexdigest()==r['effective_recipe_sha256']
assert r['review_frames']==[120,444] and r['fps']==60 and r['actual_pin_weight_count']==r['pins']==120
assert not r['wind_noise'] and r['headwind']['strength']==0 and r['native_quality_steps']==48
assert r['selected_starting_fit']=='rest_guard_fit_v5'
parent=load(Path(r['source']).parent/'report.json');native=load(Path(parent['source']).parent/'report.json')
assert sha(parent['source'])==parent['source_sha256']==native['candidate_sha256']
assert sha(native['source'])==native['source_sha256']==r['original_death_source_sha256']=='f7462cde5504027d50479d076e160069e9922a8d3d23d730f46e98447c31cde9'
old_body=load(Path(r['source']).parent/'seam_audit.json');old_original=load(Path(parent['source']).parent/'reopened_audit.json')
assert not any(old_body['protected_asset_changes'].values()) and not any(old_original['protected_asset_changes'].values())
assert old_body['body_error_m']<1e-5 and old_original['maximum_body_weapon_error_m']<1e-5
protected=load(root/'resumed_protected_sources.json');assert protected['all_original_hashes_unchanged']
for source in protected['sources']:assert sha(source['path'])==source['sha256']
a=load(folder/'reopened_audit.json');floor=load(folder/'floor_audit.json');topology=load(folder/'structure_audit.json')
assert a['candidate_sha256']==r['candidate_sha256'] and a['half_frame_observations']==649 and a['all_display_samples_clear']
assert not any(a['protected_asset_changes'].values()) and a['maximum_body_weapon_error_m']<1e-5 and a['maximum_raw_replay_error_m']<1e-5
assert floor['candidate_sha256']==r['candidate_sha256'] and floor['samples']==649 and floor['pass_floor']
assert topology['candidate_sha256']==r['candidate_sha256'] and topology['samples']==649 and topology['pass_structure'] and topology['seam_faces']==65
targets=load(folder/'shoulder_target_audit.json');guard=load(folder/'guard_only_scene_audit.json');geometry=load(folder/'outer_guard_saved_audit.json')
assert targets['setup_sha256']==guard['setup_sha256']==geometry['setup_sha256']==r['setup_sha256']
assert targets['pass_targets'] and targets['pins']==120 and targets['target_frames']==444
assert targets['actual_goal_weight']==.999 and not targets['physical_pins_exact'] and targets['targets_world_controller_bitwise_equal']
assert guard['pass_ownership'] and guard['guard_vertices']==810 and guard['guard_faces']==1616 and guard['active_colliders_including_floor']==28
assert geometry['pass_geometry'] and geometry['one_connected_component'] and geometry['exact_archived_outer_component'] and len(geometry['coverage_rows'])==9
preflight=root/'guard_only_v1/outer_guard_preflight.json';gate=load(preflight)
assert sha(preflight)==r['outer_guard_preflight_sha256'] and gate['pass_targets'] and gate['samples']==649 and gate['pins']==120 and not gate['unsafe']
drift=load(folder/'physical_attachment_drift.json');assert drift['candidate_sha256']==r['candidate_sha256'] and drift['frames']==325 and drift['attachments']==120
montage=load(root/'montage_outer_guard_v1/receipt.json');coverage=load(root/'contact_pages_outer_guard_v1/coverage.json')
assert montage['candidate_sha256']==r['candidate_sha256'] and montage['frames']==coverage['frames']==325 and len(coverage['pages'])==17
for page in coverage['pages']:assert sha(page['page'])==page['sha256']
for row in montage['groups']['overview']:assert sha(root/'montage_outer_guard_v1/overview'/f"frame_{row['video_frame']:03d}.png")==row['sha256']
inspection=load(root/'outer_guard_v1/visual_review.json')
assert inspection['candidate_sha256']==r['candidate_sha256'] and inspection['reviewer']=='Sol (authoring agent)'
assert inspection['all17_pages_inspected'] and inspection['full_action_and_corpse_hold'] and inspection['closeups_inspected'] and inspection['accepted_for_author_review']
assert not inspection['unresolved_visible_defects']
assert inspection['coverage_sha256']==sha(root/'contact_pages_outer_guard_v1/coverage.json')
transport=load(video.with_suffix('.json'));pixels=load(root/'decode_outer_guard_v1/pixel_audit.json')
assert transport['frames']==325 and transport['fps']==60 and transport['candidate_sha256']==r['candidate_sha256'] and pixels['pass_transport']
record=dict(recorded_at_utc=datetime.now(timezone.utc).isoformat(),status='PROPOSED',author_approved=False,exported=False,installed=False,
 selected_native_directory='outer_guard_v1',candidate=r['candidate'],candidate_sha256=r['candidate_sha256'],
 original_approved_death_source=native['source'],original_death_source_sha256=native['source_sha256'],
 construction_source=r['source'],construction_source_sha256=r['source_sha256'],native_raw_sha256=r['raw_sha256'],review_frames=[120,444],fps=60,
 process_completion=completion,effective_recipe_file_sha256=sha(effective),effective_recipe_normalized_code_sha256=r['effective_recipe_sha256'],
 construction='Connected native2580-vertex mantle/seam/cape with V5 clear initial3D rest,120 elastic .999 nominal goals,48 steps. Exact source-covering outer helmet envelope only; redundant nested private surface removed. Actual protected body/gear/floor and2mm displayed-shell contact gates retained. Gravity only; no exclusions, raw/display projection or smoothing.',
 protected_approved_sources=protected['sources'],native_reopened_audit=a,floor_audit=floor,structure_audit=topology,
 targets=targets,guard_ownership=guard,guard_geometry=geometry,physical_attachment_drift=drift,visual_review=inspection,
 review_video_filename=video.name,review_video_sha256=sha(video),transport=transport,pixel_check=pixels,
 recipes={p.name:sha(p) for p in here.iterdir() if p.suffix in ['.py','.ps1']},
 review_scope='Complete325-frame death/corpse hold from two Cycles views; all17 contact pages and closeups inspected by authoring agent. Not real-time playback or independent review.',
 limitations=['Sampled649-time gates do not prove continuous collision or universal cloth self-contact.',
 'Elastic attachments have measured physical drift; nominal target equality is not rigid pinning.',
 'Initial rest was fitted in3D; no native output frame is projected or edited.',
 'Blender numeric mass is not a calibrated garment weight.',
 'Author review pending; no sprites/export/install or whole-Lord/in-game acceptance. Earlier rejected cloaks remain rejected.'])
def sanitize(value):
 if isinstance(value,dict):return {k:sanitize(v) for k,v in value.items()}
 if isinstance(value,list):return [sanitize(v) for v in value]
 if isinstance(value,str) and '/Users/' in value.replace(chr(92),'/'):return Path(value.replace(chr(92),'/')).name
 return value
(here/'PROPOSED_OUTER_GUARD_REVIEW.json').write_text(json.dumps(sanitize(record),indent=2)+'\n')
print('Complete death-cloak proposal frozen',r['candidate_sha256'])

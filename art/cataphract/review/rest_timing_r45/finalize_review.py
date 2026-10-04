"""Summarize actual review coverage; preserve the compacted probe authority."""
import json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;W=H/'_work'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads((H/'manifest.json').read_text())
# The historical restart cache is optional. A clean rerender need not reproduce
# the old job's raw receipt or have its local archived recipe/log files.
cache_path=H/'cache_receipt.json'
if cache_path.exists() and (W/'cpu_full_recipe.py').exists() and (W/'cpu_full_completed.log').exists():
 cache=json.loads(cache_path.read_text());probe=json.loads((H/'probe.json').read_text())
 probe['motion']=json.loads((W/'source_motion.json').read_text())
 probe['observations']=json.loads((W/'probe_observations.json').read_text())
 raw=json.dumps(probe,indent=2)
 if hashlib.sha256(raw.encode()).hexdigest()==cache['original_probe_sha256']:
  restored=W/'corrected_probe_original.json';restored.write_text(raw)
  cache['original_probe_authority']=str(restored.relative_to(H))
  stale=[k for k,v in cache['images'].items() if not (H/k).exists() or sha(H/k)!=v['sha256']]
  for k in stale:del cache['images'][k]
  cache['dropped_changed_image_keys']=stale
  cache['source_motion_sha256']=sha(W/'source_motion.json')
  cache['lighting_config_sha256']=sha(H.parents[3]/'art/hoplite/sprites/sprite_config.json')
  cache['motion_parameters']={'rider_period':3.6,'horse_period':1.8,'fps':20,'head_start':.7,'head_onset':.2,'head_recovery':.4,'head_gain':1.65,'pose_adapter':'R45_native_freeze_v1'}
  cache_path.write_text(json.dumps(cache,indent=2))
checks=manifest['checks'];fresh=[x for x in manifest['post_render_checks'] if 'post_render_pose_max_error' in x]
reused=[x for x in manifest['post_render_checks'] if 'reused_guarded_image_sha256' in x]
out={'status':'PROPOSED; author visual verdict pending; not deployed',
 'motion_check_samples':len(checks),'rendered_review_samples':len(manifest['review_phases']),
 'period_ms':manifest['period_ms'],'fresh_post_render_checks':len(fresh),'reused_guarded_images':len(reused),
 'max_fresh_render_pose_drift':max(x['post_render_pose_max_error'] for x in fresh),
 'max_protected_rider_basis_drift':max(x['protected_limb_basis_error'] for x in checks),
 'max_native_horse_body_basis_drift':max(x['horse_body_basis_error'] for x in checks),
 'max_horse_head_local_angle_deg':max(x['horse_head_local_angles_deg']['Head'] for x in checks),
 'max_cape_torso_triangle_pairs':max(x['cape_surface_triangle_pairs']['Cataphract_Varangian_Torso_R1'] for x in checks),
 'max_cape_horse_triangle_pairs':max(x['cape_surface_triangle_pairs']['Kenchoo_Body_CC0_Gaits_PROOF'] for x in checks),
 'max_cape_hind_barding_triangle_pairs':max(x['cape_surface_triangle_pairs']['Cataphract_R7_Hind_Quarter_Armor'] for x in checks),
 'max_cape_shield_triangle_pairs':max(x['cape_shield_pairs'] for x in checks),
 'inspection':'All 33 rendered phases inspected in front-quarter, side and full-mount timeline sheets, plus all eight initial full-horse views. Duration and complete clock endpoints verified; not a claim of exhaustive continuous collision freedom or fresh physics.',
 'remaining':'Inherited cape contacts/raw loop seam, fresh cloth/barding physics, other loadouts, carrier integration and author timing verdict.',
 'gif_receipt': 'media_receipt.json','manifest_sha256':sha(H/'manifest.json')}
(H/'review_receipt.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out,indent=2))

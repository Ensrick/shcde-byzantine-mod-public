"""Seal exactly the review shown; this is not author approval or deployment."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent;W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/fitted_walk_barding_r59')
load=lambda n:json.loads((H/n).read_text(encoding='utf-8'))
b=load('build_walk.json');g=load('gate_receipt.json');m=load('media_receipt.json');v=load('verify_walk_candidate.json');r=json.loads((W/'stills/walk/render_receipt_gif_candidate.json').read_text(encoding='utf-8'))
assert not g['errors'];assert len(r['images'])==128
assert hashlib.sha256(Path(b['scene']).read_bytes()).hexdigest()==b['sha256']
for row in m.values():assert hashlib.sha256(Path(row['path']).read_bytes()).hexdigest()==row['sha256']
receipt={'date':'2026-10-07','state':'PROPOSED, author review pending','shown_assembly':'steel, mace, small round white floral shield, Black horse','scene':b['scene'],'scene_sha256':b['sha256'],'armor_loop_sha256':b['loop_sha256'],'cape_and_original_plume_cache_sha256':b['cape_cache_sha256'],'native_armor_window':load('window_selection.json')['selected'],'cape_processing':load('loop_receipt.json'),'gate':g,'media':m,'production_render_count':len(r['images']),'production_render_source_sha256':r['sha256'],'protected_visible_objects':b['protected_objects'],'protected_geometry_and_pose_samples':b['protected_frames_checked'],'protected_changes':b['protected_changed'],'armor_analysis_reuse':v.get('armor_measurement_reuse'),'review_limits':'Author movement/style verdict pending; actual integer samples and shown equipment only, not subframes/all variants/canter/melee/sprite export/runtime. Complete timeline sheets and critical PNG neighborhoods must be visually inspected before presentation.','deployed':False}
(H/'review_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8');print(receipt['scene_sha256'],receipt['production_render_count'],'frames sealed')

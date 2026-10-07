"""Fail closed on checked completed-surface contacts; report fitting heuristic separately."""
from pathlib import Path
import json,numpy as np
H=Path(__file__).resolve().parent;W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/rear_attachment_rollback_r63')
b=json.loads((H/'verify_walk_candidate_blender.json').read_text(encoding='utf-8'));a=json.loads((H/'verify_walk_candidate.json').read_text(encoding='utf-8'))['summary'];build=json.loads((H/'build_walk.json').read_text(encoding='utf-8'))
errors=[]
if b['native_guard_failures_129_frames']:errors.append('native right-arm guard failures')
if b['saved_cape_error_m']>1e-5 or b['saved_original_plume_error_m']>1e-5:errors.append('saved cloth does not match selected cache')
if build['protected_changed']:errors.append('protected source geometry/poses changed')
for label in ['R6','R7']:
    if a[label]['leg_gate_triangle_pairs']:errors.append(label+' armor/leg triangles cross')
    if a[label]['inside_rigid_points_all_phases'] or a[label]['inside_hanging_points_all_phases']:errors.append(label+' armor point inside horse')
    if a[label+'_edges']['inside_points_all_phases']:errors.append(label+' leather edges inside horse')
for label,row in a['cape_vs_barding'].items():
    if row['triangle_pairs_total'] or row['frames_with_cape_under_lamellar_top']:errors.append('cape contacts '+label)
z=np.load(W/'cloth_loop.npz');original=np.load(W.parent/'soft_cloth_r52/cloth_loop.npz');assert np.array_equal(z['Cataphract_Plume'],original['Cataphract_Plume'])
report={'status':'PASS for stated coverage' if not errors else 'REJECTED completed-contact gate','errors':errors,'leg_samples':33,'cape_samples':128,'native_guard_samples':129,'protected_geometry_samples':129,'original_plume_exact':True,'fit_heuristics':{n:{'max_mm':a[n]['lift_off_rigid_interior_max_mm'],'limit_mm':a[n]['lift_off_limit_mm'],'pass':a[n]['lift_off_pass']} for n in ['R6','R7']},'limits':'Integer source samples and listed surfaces only. Fitting distance is an independent heuristic retained without threshold relaxation; author inspection required. Not all-body/subframe proof, all variants or runtime.'}
(H/'gate_receipt.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report));assert not errors,errors

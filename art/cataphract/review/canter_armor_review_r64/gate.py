"""R64: fail on sampled contacts or protected motion changes; retain independent fit flags."""
from pathlib import Path
import hashlib,json,numpy as np
H=Path(__file__).resolve().parent
W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_armor_review_r64')
read=lambda name:json.loads((H/name).read_text(encoding='utf-8'))
build=read('build_canter.json');b=read('verify_canter_candidate_blender.json');a=read('verify_canter_candidate.json')['summary'];half=read('half_sample_contacts.json')
sha=lambda path:hashlib.sha256(Path(path).read_bytes()).hexdigest()
assert sha(build['scene'])==build['sha256']==b['sha256']==a['sha256']==half['scene_sha256']
assert sha(build['source']['scene'])==build['source']['sha256']
errors=[]
if build['protected_changed'] or build['protected_objects']!=37 or build['protected_frames_checked']!=129:errors.append('protected source surfaces/poses changed or coverage incomplete')
if b['native_guard_failures_129_frames']:errors.append('native right-arm guard failures')
if sum(p['head_horse_triangle_pairs'] for p in b['phases']):errors.append('integer head/horse triangle crossing')
if b['saved_cape_error_m']>1e-5 or b['saved_original_plume_error_m']>1e-5:errors.append('cloth differs from original R54 cache')
if a['saved_barding_vs_loop_cache_max_m']>1e-5:errors.append('armor differs from original native canter cache')
for label in ['R6','R7']:
    if a[label]['leg_gate_triangle_pairs']:errors.append(label+' armor/leg crossing')
    if a[label]['inside_rigid_points_all_phases'] or a[label]['inside_hanging_points_all_phases']:errors.append(label+' inside horse')
    if a[label+'_edges']['inside_points_all_phases']:errors.append(label+' trim inside horse')
for label in ['R8','R9']:
    if a[label]['inside_points_all_phases']:errors.append(label+' inside horse')
for label,row in a['cape_vs_barding'].items():
    if row['triangle_pairs_total'] or row['frames_with_cape_under_lamellar_top']:errors.append('cape contacts '+label)
for key in ['cape_pairs','head_horse_pairs']:
    if half[key]:errors.append('half-frame '+key)
base_probe=read('half_contact_probe_approved.json')['rows'];candidate_probe=read('half_contact_probe_candidate.json')['rows']
assert base_probe[:2]==candidate_probe[:2], 'native rear diagnostic changed'
native_rear={4.5:6,6.5:78}
rear_found={r['frame']:sum(r['legs'].values()) for r in half['samples'] if sum(r['legs'].values())}
if rear_found!=native_rear:errors.append('new or changed rear interpolation contacts')
assert half['cape_half_samples']==128 and half['leg_half_samples']==32 and half['head_half_samples']==32
cloth=np.load(W/'cloth_loop.npz');original=np.load(W.parent/'canter_headwind_r54/cloth_loop.npz')
assert set(cloth.files)==set(original.files)
assert all(np.array_equal(cloth[n],original[n]) for n in cloth.files)
report={'status':'REVIEW READY at original sprite samples; native fractional rear contacts remain' if not errors else 'REJECTED','scene_sha256':build['sha256'],'errors':errors,'horse_containment_samples':33,'leg_integer_samples':33,'cape_integer_samples':128,'native_guard_samples':129,'protected_surfaces':37,'protected_geometry_samples':129,'head_half_samples':32,'leg_half_samples':32,'cape_half_samples':128,'native_rear_half_frame_contacts':rear_found,'rear_half_frame_pass':False,'original_R54_cloth_exact':True,'original_R53_armor_max_error_m':a['saved_barding_vs_loop_cache_max_m'],'fit_heuristics':{n:{'max_mm':a[n]['lift_off_rigid_interior_max_mm'],'limit_mm':a[n]['lift_off_limit_mm'],'pass':a[n]['lift_off_pass']} for n in ['R6','R7']},'limits':'Listed rendered surfaces at sampled integer/half frames only. Original rear armor contacts at two half frames remain; future interpolated export requires correction. Independent 46mm fitting heuristic remains flagged on unchanged original canter panels; no tolerance was increased. Appearance review required. No all-body continuous collision proof, other variants, sprite export or runtime certification.'}
(H/'gate_receipt.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report,indent=2));assert not errors,errors

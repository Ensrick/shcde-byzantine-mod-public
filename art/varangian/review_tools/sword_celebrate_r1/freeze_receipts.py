"""Bind complete saved-scene checks and all three native MP4s to one candidate."""
import hashlib,json,shutil
from pathlib import Path
HERE=Path(__file__).absolute().parent;ROOT=HERE.parents[3];OUT=ROOT/'art/varangian/review/sword_celebrate_r1'
r=json.loads((OUT/'manifest.json').read_text());candidate=OUT/r['candidate'];h=hashlib.sha256(candidate.read_bytes()).hexdigest();assert h==r['candidate_sha256'] and r['state']=='PROPOSED'
assert json.loads((OUT/'worker_status.json').read_text())['state']=='complete'
assert json.loads((OUT/'body_equipment_checks.json').read_text())['all_passed']
for name in ('body_checks','plant_regression','saved_checks','asset_checks'):
 rec=json.loads((OUT/(name+'.json')).read_text());assert rec['candidate_sha256']==h
 if name=='plant_regression':assert rec['passed']
 if name=='asset_checks':assert rec['all_passed'] and rec['native_bone_count']==65
 if name=='saved_checks':assert rec['all_passed'] and not rec['protected_mesh_changes'] and all(x['vertices']>0 and x['triangles']>0 for x in rec['actual_surface_coverage'].values())
count=r['frames'][1]-r['frames'][0]+1
rec=json.loads((OUT/'video_checks.json').read_text());assert set(rec)=={'quarter','side','game'}
for view,c in rec.items():
 assert c['candidate_sha256']==h and c['decoded_timing_table_sample_count']==count and c['constant_fps']==30
 assert len(list((OUT/'frames'/view).glob('*.png')))==count
for name in ('manifest','body_checks','planted_body_only_checks','body_equipment_checks','plant_regression','plant_regression_red','failed_unplanted_body_only_checks','equipment_regression','saved_checks','asset_checks','cameras','render_receipt','media_receipt','video_receipt','video_checks'):
 shutil.copy2(OUT/(name+'.json'),HERE/(name+'.json'))
print('FROZEN',h,count,'native frames per view')

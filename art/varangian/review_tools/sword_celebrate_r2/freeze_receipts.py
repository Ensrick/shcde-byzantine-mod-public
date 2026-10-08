"""Fail closed on complete current-scene and native media evidence."""
import hashlib,json,shutil
from pathlib import Path
HERE=Path(__file__).absolute().parent;ROOT=HERE.parents[3];OUT=ROOT/'art/varangian/review/sword_celebrate_r2'
r=json.loads((OUT/'manifest.json').read_text());h=hashlib.sha256((OUT/r['candidate']).read_bytes()).hexdigest()
assert h==r['candidate_sha256'] and r['state']=='PROPOSED'
assert json.loads((OUT/'worker_status.json').read_text())['state']=='complete'
assert json.loads((OUT/'finish_status.json').read_text())['state']=='complete'
assert json.loads((OUT/'body_equipment_checks.json').read_text())['all_passed']
for name in ('body_checks','plant_regression','gesture_checks','saved_checks','asset_checks'):
 c=json.loads((OUT/(name+'.json')).read_text());assert c['candidate_sha256']==h
 if name in ('plant_regression','gesture_checks'):assert c['passed']
 if name in ('saved_checks','asset_checks'):assert c['all_passed']
assert not json.loads((OUT/'gesture_baseline_red.json').read_text())['passed']
assert not json.loads((OUT/'failed_cancelled_pulse_gesture_checks.json').read_text())['passed']
count=r['frames'][1]-r['frames'][0]+1
v=json.loads((OUT/'video_checks.json').read_text());assert set(v)=={'quarter','side','game'}
for view,c in v.items():
 assert c['candidate_sha256']==h and c['decoded_timing_table_sample_count']==count and c['constant_fps']==30
 assert len(list((OUT/'frames'/view).glob('*.png')))==count
review=json.loads((HERE/'self_review.json').read_text());assert review['candidate_sha256']==h
assert set(review['views'])=={'quarter','side','game'}
assert all(x['native_frames_inspected']==count for x in review['views'].values())
for name in ('manifest','body_checks','planted_body_only_checks','body_equipment_checks','plant_regression','gesture_checks','gesture_baseline_red','failed_cancelled_pulse_gesture_checks','saved_checks','asset_checks','cameras','render_receipt','media_receipt','video_receipt','video_checks','final_proof_cameras','final_proof_render_receipt'):
 shutil.copy2(OUT/(name+'.json'),HERE/(name+'.json'))
print('FROZEN',h,count,'native frames per view',flush=True)

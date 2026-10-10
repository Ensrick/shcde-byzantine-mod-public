"""Actual preserved RED and selected GREEN reports; no synthetic geometry."""
import json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/sword_fidget_idle_r1';H=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text(encoding='utf-8'))
red=read(O/'failures/distributed_turn_r1/manifest.json');green=read(O/'manifest.json');assert hashlib.sha256((O/'candidate.blend').read_bytes()).hexdigest()==green['candidate_sha256']
def cloak_pairs(d):return max(x['contacts']['cloak'][n][target] for x in d['rows'] for n in x['contacts']['cloak'] for target in x['contacts']['cloak'][n] if target!='minimum_z')
assert cloak_pairs(red)==10;assert cloak_pairs(green)==0,'New cloak contacts remain'
for c in ['weapon','shield']:
 for target in green['rows'][0]['contacts'][c]:
  assert max(x['contacts'][c][target] for x in green['rows'])<=max(x['contacts'][c][target] for x in red['rows']),'Carry contact maximum increased'
record={'red_candidate':red['candidate_sha256'],'red_actual_cloak_triangle_max':10,'green_candidate':green['candidate_sha256'],'green_actual_cloak_triangle_max':0,'half_frame_samples_each':241,'sampled_carry_contact_maximum_increase':False,'grasp_rest_native_feet':'Identical saved-scene validator gates pass, see manifest','limits':'Sampled named triangle intersections only, not continuous collision or clinical anatomy. Existing physical carry fitting remains open.'}
(H/'REGRESSION.json').write_text(json.dumps(record,indent=2),encoding='utf-8');print('FIDGET_CONTACT_REGRESSION_GREEN')

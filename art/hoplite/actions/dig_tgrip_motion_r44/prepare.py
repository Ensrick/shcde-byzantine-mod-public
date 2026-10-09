"""Claim native review and pin immutable starting inputs. No game writes."""
import json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[3]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
line='2026-10-09 Sol Hoplite R44 CLAIM: Own art/hoplite/actions/dig_tgrip_motion_r44 and Hoplite digging tracking fields only. Author requests animation from R43 AJ with rear T crossbar parallel to ground. Preserve AJ, original anatomy/fingers/character and installed B4; native review only. No game or desktop writes.'
p=ROOT/'WORK_LOG.md'
if line not in p.read_text(encoding='utf-8'):p.open('a',encoding='utf-8').write('\n'+line+'\n')
(H/'out').mkdir(exist_ok=True)
inputs=['art/hoplite/actions/dig_dgrip_reset_r43/out/fresh_end_grip_aj.blend','art/hoplite/actions/dig_dgrip_reset_r43/out/fresh_end_grip_aj.json','art/hoplite/actions/dig_r20/out/key/p14.blend','art/hoplite/review/dig_motion_r21/protected_baseline_key.json']
record={'author_request':'Try to animate it from there, the shovel is oriented poorly in his hand. the rear T grip should have the top of the T parallel with the ground','source_reason':'Explicit author direction from R43 AJ, superseding prior static-only phase. Historical p14 supplies anatomy calibration only.','inputs':{p:sha(ROOT/p) for p in inputs},'installed_dig_fill':'B4 unchanged','author_approved':False}
(H/'inputs.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
for p in ('DIG_CURRENT.json',):
 d=json.loads((H.parent/p).read_bytes());print(json.dumps({k:d.get(k) for k in ('current_grip_study','current_static_initial_pose','latest_request','current_motion')},indent=2))
items=json.loads((ROOT/'PROJECT_WORK_ITEMS.json').read_bytes());hop=next(p for p in items['deliverables'] if p['id']=='U-HOP');print(json.dumps({'parent':{k:v for k,v in hop.items() if k!='items'},'dig':next(i for i in hop['items'] if i['id']=='U-HOP-02')},indent=2))

"""Measured rejected-source regression: slow roll must not be accepted as smooth."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
m=json.loads((HERE/'manifest.json').read_text());old=json.loads((HERE/'joint_diagnosis.json').read_text());new=json.loads((HERE/'motion_checks.json').read_text())
assert old['scene_sha256']==m['source_sha256'] and new['sha256']==m['sha256']
old_roll=sum(abs(r['shoulder_roll_step_deg']) for r in old['candidate'] if 75<r['frame']<=97)
new_roll=next(r['absolute_cumulative_shoulder_roll_deg'] for r in new['phases'] if r['frames']==[75,97])
assert old_roll>100 and new_roll<20
receipt={'source_sha256':m['source_sha256'],'candidate_sha256':m['sha256'],'rejected_source_return_absolute_shoulder_roll_deg':old_roll,'candidate_return_absolute_shoulder_roll_deg':new_roll,'old_return_rejected_by_current_phase_limit':True,'scope':'Regression on actual measured saved poses; not a general anatomical test.'}
(HERE/'regression.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))

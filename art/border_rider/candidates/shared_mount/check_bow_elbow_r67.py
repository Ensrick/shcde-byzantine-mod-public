"""Fast complete native check; render remains the final authority."""
import sys,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import bow_elbow_r67 as e
s=e.setup();rows=json.loads((e.c.OUT/'fit_probe.json').read_text());checks=[]
for i in range(32):
 f,r=e.apply(s,i,rows);checks.append(r)
 print('## HULL',i+1,{side:round(r['elbow_contacts'][side]['elbow_capsule_clearance_m'],4) for side in 'lr'},flush=True)
(e.OUT/'_work/hull_checks.json').write_text(json.dumps(checks,indent=2))
assert all(all(x['elbow_contacts'][side]['elbow_capsule_clearance_m']>=0 and x['elbow_contacts'][side]['elbow_torso_pairs']==0 for side in 'lr') for x in checks)

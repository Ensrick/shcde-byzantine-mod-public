from pathlib import Path
import json,numpy as np
H=Path(__file__).resolve().parent;O=Path(json.loads((H/'TASK.json').read_text())['output'])
report=json.loads((O/'probe.json').read_text())
for aim in [1,5,6]:
 row=next(r for r in report if r['aim']==aim and r['case']=='scale_stationary');q=np.array(row['rings']);print('AIM',aim,'normal-range',np.array(row['shield_limits'])[:,0], 'mods',row['shield_modifiers'])
 for j in range(0,150,5):print(j,np.round(q[j],3))

from pathlib import Path
import json,numpy as np
p=json.loads((Path(__file__).parent/'probe.json').read_text());a=p['mameluke'];b=p['cataphract']
for n,v in a['bones'].items():
 print(n, 'rest_error',np.max(np.abs(np.array(v['rest'])-b['bones'][n]['rest'])),'basis_error',np.max(np.abs(np.array(v['basis'])-b['bones'][n]['basis'])),'head_error',np.linalg.norm(np.array(v['head'])-b['bones'][n]['head']))
print('targethand',a['hand_mesh']);print('sourcehand',b['hand_mesh'])
for o in a['shields']:
 if not o['hide']:print(o)

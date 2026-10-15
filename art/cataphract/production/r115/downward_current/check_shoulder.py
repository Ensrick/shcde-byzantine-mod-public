"""Check the exact transferred collar islands over the native downward torso cache."""
from pathlib import Path
import json,sys
import numpy as np
H=Path(__file__).resolve().parent
R=H.parents[4]
sys.path.insert(0,str(H.parent))
from cpu_guard import bound_current_process
bound_current_process()
read=lambda p:json.loads(p.read_text(encoding='utf8'))
receipt=read(H/'appearance_receipt.json')
source=read(H.parent/'shoulder_follow/candidate_receipt.json')
ids=np.array([p['id'] for p in source['patches']])
assert len(ids)==27
patch=next(v for k,v in receipt['patches'].items() if k.endswith('Full_Original_Torso'))
assert set(patch['weight_ids'])==set(ids.tolist())
baseline=np.load(H.parent/'shoulder_follow/_work/baseline_torso.npz')
q=np.load(H/'_work/current_torso.npz')['q']
assert q.shape[0]==201
edges=baseline['edges']
affected=edges[np.any(np.isin(edges,ids),axis=1)]
l0=np.linalg.norm(q[0,affected[:,1]]-q[0,affected[:,0]],axis=1)
valid=l0>.0001
affected,l0=affected[valid],l0[valid]
ratio=np.linalg.norm(q[:,affected[:,1]]-q[:,affected[:,0]],axis=2)/l0[None,:]
out={'sample_count':201,'transferred_complete_collar_vertices':len(ids),
     'affected_edges':len(affected),'maximum_edge_ratio':float(ratio.max()),
     'minimum_edge_ratio':float(ratio.min()),
     'coverage':'Actual downward torso cache. Fresh saved candidate gate independently compares every cached body vertex at these201 phases. Same scoped2x collar-stretch guard as forward; not universal anatomical or contact proof.',
     'status':'MEASURED; unchanged scoped guard follows'}
(H/'shoulder_checks.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
assert ratio.max()<2.,out
out['status']='PASS scoped transferred-collar full-action strain'
(H/'shoulder_checks.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
print(json.dumps(out))

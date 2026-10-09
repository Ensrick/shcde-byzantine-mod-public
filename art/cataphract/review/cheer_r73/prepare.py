"""Explicit recovery closure after fresh physics; retain raw samples separately."""
from pathlib import Path
import numpy as np,json,hashlib
H=Path(__file__).resolve().parent;W=H/'_work'
cap=np.load(W/'capture.npz');cm=json.loads((W/'cape/cape_metrics.json').read_text(encoding='utf-8'));pm=json.loads((W/'plume/plume_metrics.json').read_text(encoding='utf-8'))
assert cm['root_error_m']<1e-6 and pm['root_error_m']<1e-4
assert cm['edge_stretch']['p95']<1.06 and cm['edge_stretch']['max']<1.25
assert cm['seam_mm']<50 and pm['seam_mm']<50,'Retain large drift; do not silently snap it'
data={};corrections={}
for label,path,name in [('cape',W/'cape/cape_pbd.npz','Cataphract_Native_Cloth_Cloak_R1'),('plume',W/'plume/plume_chain.npz','Cataphract_Plume')]:
 raw=np.load(path)[name].copy();q=raw.copy();assert q.shape[0]==181
 # Only the final recovery closes measured residual drift. No amplitude gain.
 t=np.clip((np.linspace(0,1,181)-.8)/.2,0,1);weight=(t*t*(3-2*t))[:,None,None]
 q-=weight*(q[-1]-q[0])[None,:,:];q[-1]=q[0]
 roots=list(range(15)) if label=='cape' else list(range(10))+[50]
 assert np.max(np.abs(q[:180,roots]-cap[label][:,roots]))<1e-4
 data[label]=q;corrections[label]=float(np.linalg.norm(q-raw,axis=2).max()*1000)
np.savez_compressed(W/'cloth_loop.npz',**data)
receipt={'status':'PROPOSED: fresh cape/plume simulations, explicit smoothstep closure only in final recovery; not an exact physical orbit','raw_seam_mm':{'cape':cm['seam_mm'],'plume':pm['seam_mm']},'closure_adjustment_max_mm':corrections,'cache_sha256':hashlib.sha256((W/'cloth_loop.npz').read_bytes()).hexdigest(),'period_frames':180,'fps':40,'amplitude_gain_or_temporal_filter':None,'raw_metrics':{'cape':cm,'plume':pm}}
for value in receipt['raw_metrics'].values():value['config']['inputs']='art/cataphract/review/cheer_r73/_work'
(H/'cloth_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in receipt.items() if k!='raw_metrics'},indent=2))

"""Hem rise in the actual fixed-attachment frame of the rebuilt cloak."""
from pathlib import Path
import sys,json,numpy as np
folder=Path(sys.argv[-1]);data=np.load(folder/'raw_cloth.npz');q=data['positions'];pins=data['pins']
assert q.shape==(300,1241,3) and len(pins)==35
A=q[119,pins];am=A.mean(0);rows=[]
for f in range(120,301):
 B=q[f-1,pins];bm=B.mean(0);u,s,v=np.linalg.svd((A-am).T@(B-bm));assert s[-1]>1e-7
 if np.linalg.det(u@v)<0:u[:,-1]*=-1
 rot=u@v;error=float(np.linalg.norm((A-am)@rot+bm-B,axis=1).max());assert error<1e-6,(f,error)
 relative=(q[f-1]-bm)@rot.T+am;delta=relative[-25:,2]-q[119,-25:,2]
 rows.append(dict(frame=f,pin_rigid_fit_error_m=error,mean_relative_hem_rise_m=float(delta.mean()),maximum_relative_hem_rise_m=float(delta.max())))
result=dict(rows=rows,maximum_mean_hem_rise_m=max(r['mean_relative_hem_rise_m'] for r in rows),maximum_individual_hem_rise_m=max(r['maximum_relative_hem_rise_m'] for r in rows),scope='Exact rebuilt cloak hem movement relative to verified rigid collar; no force attribution or acceptance')
(folder/'hem_rise_audit.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k!='rows'},indent=2))

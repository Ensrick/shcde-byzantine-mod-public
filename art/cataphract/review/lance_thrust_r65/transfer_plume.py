"""Retarget only the approved R58 plume, proving helmet-rigid equivalence.
No new plume bake or cape transfer. Inherited helmet contacts must stay visible
in the equipped receipt and may only be matched to this source geometrically.
"""
from pathlib import Path
import numpy as np,json,hashlib
H=Path(__file__).resolve().parent
root=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract');W=root/'lance_thrust_r65'
path=root/'soft_melee_cape_r58/soft_clear_04/cloth_loop.npz'
assert hashlib.sha256(path.read_bytes()).hexdigest()=='539250d435af351726cda35e20099ed4ab0ba1eaedadfedbfa5c9b37d3f253d1'
a=np.load(root/'mace_swing_r55/capture.npz');b=np.load(W/'capture.npz');p=np.load(path)['plume'];out=[];geometry=[];roots=[]
for f in range(72):
 x=a['collider_Helmet'][f];y=b['collider_Helmet'][f];cx=x.mean(0);cy=y.mean(0)
 u,s,v=np.linalg.svd((x-cx).T@(y-cy));r=v.T@np.diag([1,1,np.sign(np.linalg.det(v.T@u.T))])@u.T;t=cy-r@cx
 error=float(np.linalg.norm(x@r.T+t-y,axis=1).max());assert error<1e-6,error
 q=p[f]@r.T+t;root_error=float(np.linalg.norm(q[:10]-b['plume'][f,:10],axis=1).max());assert root_error<1e-6,root_error
 out.append(q);geometry.append(error);roots.append(root_error)
np.savez_compressed(W/'plume_transfer.npz',plume=np.array(out+[out[0]]))
report={'status':'PROPOSED rigid retarget of approved physical plume; not a fresh simulation','source_cache':str(path),'source_cache_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'source_approval':'art/cataphract/review/soft_melee_cape_r58/author_approval.json','helmet_rigid_equivalence_max_m':max(geometry),'plume_root_error_max_m':max(roots),'motion':'Every original physical ring trajectory retained with a rigid helmet transform; no gain, filtering, new mesh or stiffness','caveat':'R58 has inherited plume/dome contacts. Integer phase contact-pair identity must be verified; fractional checks remain independent.'}
(H/'plume_transfer_receipt.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))

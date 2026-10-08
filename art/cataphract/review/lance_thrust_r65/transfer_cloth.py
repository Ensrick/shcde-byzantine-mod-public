"""Retarget approved R58 physical secondary motion; NOT a new physics bake.

Rigid per-frame chest mapping preserves lengths and original cloth topology.
Every sewn vertex must match the new pose; equipped contacts are checked next.
Fresh current-body plume is retained. This transfer has no author approval.
"""
from pathlib import Path
import numpy as np,json,hashlib
H=Path(__file__).resolve().parent
root=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract');W=root/'lance_thrust_r65'
cache=root/'soft_melee_cape_r58/soft_clear_04/cloth_loop.npz'
expected='539250d435af351726cda35e20099ed4ab0ba1eaedadfedbfa5c9b37d3f253d1'
assert hashlib.sha256(cache.read_bytes()).hexdigest()==expected
old=np.load(root/'mace_swing_r55/capture.npz')['cape'];new=np.load(W/'capture.npz')['cape'];cape=np.load(cache)['cape'];assert old.shape==new.shape==(72,285,3)
mapped=[];errors=[]
for f in range(72):
 a=old[f];b=new[f];ca=a.mean(0);cb=b.mean(0);u,s,vt=np.linalg.svd((a-ca).T@(b-cb));d=np.diag([1,1,np.sign(np.linalg.det(vt.T@u.T))]);rotation=vt.T@d@u.T
 assert np.max(np.abs(rotation.T@rotation-np.eye(3)))<1e-10
 target=(a-ca)@rotation.T+cb;error=float(np.max(np.abs(target-b)));assert error<1e-5,error
 q=(cape[f]-ca)@rotation.T+cb
 root_error=float(np.max(np.abs(q[:15]-b[:15])));assert root_error<1e-5,root_error
 q[:15]=b[:15];mapped.append(q);errors.append(error)
mapped=np.array(mapped+[mapped[0]])
plume=np.load(W/'plume5/plume_chain.npz')['Cataphract_Plume'].copy()
drift=plume[-1]-plume[0];plume-=(.5-.5*np.cos(np.linspace(0,np.pi,73)))[:,None,None]*drift[None,:,:];plume[-1]=plume[0]
meta=json.loads((W/'capture_meta.json').read_text());edges=np.array(sorted({tuple(sorted((f[i],f[(i+1)%len(f)]))) for f in meta['faces']['cape'] for i in range(len(f))}))
length=np.linalg.norm(new[0,edges[:,1]]-new[0,edges[:,0]],axis=1);ratios=np.linalg.norm(mapped[:,edges[:,1]]-mapped[:,edges[:,0]],axis=2)/length[None,:]
assert np.percentile(ratios,95)<1.06 and ratios.max()<1.25
np.savez_compressed(W/'cloth_loop.npz',cape=mapped,plume=plume)
receipt={'state':'PROPOSED physical secondary-motion transfer; not a newly solved lance trajectory','cape_source':str(cache),'cape_source_sha256':expected,'approved_source_scene_sha256':'ec351369d7d66754461a02df4f4ba2e8f58864b2bb8c91f2e365f0322f70322b','source_approval':'art/cataphract/review/soft_melee_cape_r58/author_approval.json','method':'Rigid per-frame Kabsch chest mapping, exact sewn roots, no motion amplitude gain/filter','mapping_error_max_m':max(errors),'fitted_stretch':{'p95':float(np.percentile(ratios,95)),'max':float(ratios.max())},'plume':'Fresh current-body plume5; bounded explicit endpoint drift closure','plume_correction_max_mm':float(np.linalg.norm(drift,axis=1).max()*1000),'cache_sha256':hashlib.sha256((W/'cloth_loop.npz').read_bytes()).hexdigest(),'coverage':'Numerical length/root/binding preservation only; new equipped contacts and author review pending'}
(H/'cloth_transfer_receipt.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt,indent=2))

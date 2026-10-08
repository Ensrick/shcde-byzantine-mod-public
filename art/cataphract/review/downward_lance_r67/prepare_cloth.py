"""Seal new cape/plume loops with explicitly measured endpoint correction."""
from pathlib import Path
import numpy as np,json,hashlib
W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/downward_lance_r67')
cm=json.loads((W/'selected_cape/cape_metrics.json').read_text(encoding='utf-8'));pm=json.loads((Path(__file__).resolve().parent/'plume_transfer_receipt.json').read_text(encoding='utf-8'))
assert cm['root_error_m']<1e-6 and pm['plume_root_error_max_m']<1e-6
assert cm['edge_stretch']['p95']<1.06 and cm['edge_stretch']['max']<1.25
assert cm['seam_mm']<50
raw=np.load(W/'selected_cape/cape_pbd.npz')['Cataphract_Native_Cloth_Cloak_R1'].copy();q=raw.copy();assert q.shape[0]==101
# Keep windup/contact and early recovery untouched; close measured drift only
# during the final 0.625 s of recovery, with zero endpoint blend derivatives.
t=np.clip((np.linspace(0,1,101)-.75)/.25,0,1);blend=t*t*(3-2*t)
q-=blend[:,None,None]*(q[-1]-q[0])[None,:,:]
q[-1]=q[0]
data={'cape':q,'plume':np.load(W/'plume_transfer.npz')['plume']}
corrections={'cape':float(np.linalg.norm(q-raw,axis=2).max()*1000),'plume':0.0}
capture=np.load(W/'capture.npz');meta=json.loads((W/'capture_meta.json').read_text(encoding='utf-8'))
edges=np.array(sorted({tuple(sorted((f[i],f[(i+1)%len(f)]))) for f in meta['faces']['cape'] for i in range(len(f))}))
length=np.linalg.norm(capture['cape'][0,edges[:,1]]-capture['cape'][0,edges[:,0]],axis=1)
ratios=np.linalg.norm(data['cape'][:,edges[:,1]]-data['cape'][:,edges[:,0]],axis=2)/length[None,:]
fitted_stretch={'p95':float(np.percentile(ratios,95)),'max':float(ratios.max())}
assert fitted_stretch['p95']<1.06 and fitted_stretch['max']<1.25
root_error=float(np.max(np.abs(data['cape'][:100,:15]-capture['cape'][:,:15])))
assert root_error<1e-6
np.savez_compressed(W/'cloth_loop.npz',**data)
receipt={'status':'PROPOSED fresh cape physics with bounded explicit final-recovery smoothstep drift closure; approved physical plume rigidly retargeted; not an exact physical periodic orbit','correction_max_mm':corrections,'fitted_stretch':fitted_stretch,'fitted_root_error_m':root_error,'cape_metrics':cm,'plume_metrics':pm,'cache_sha256':hashlib.sha256((W/'cloth_loop.npz').read_bytes()).hexdigest()}
(W/'cloth_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print(json.dumps(receipt,indent=2))

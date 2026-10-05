"""Small explicit seam closure of a native bake; raw data is never overwritten.

Native cloth need not land at an identical phase after one gait period. Remove
only its measured end-to-start drift with a smooth, zero-end-slope correction.
The corrected render surfaces still require the complete collision review.
"""
from pathlib import Path
import numpy as np,json,hashlib
H=Path(__file__).resolve().parent
W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_current_r53')
raw=np.load(W/'native_physics_raw.npz');out={};report={}
phase=np.arange(33)/32;weight=(.5-.5*np.cos(np.pi*phase))[:,None,None]
for name in raw.files:
 q=raw[name];drift=q[-1]-q[0]
 limit=.06 if 'Quarter_Armor' in name else .002
 maximum=float(np.linalg.norm(drift,axis=1).max())
 assert maximum<limit,('Native output not stable enough to close',name,maximum,limit)
 closed=q-weight*drift[None,:,:]
 assert np.max(np.abs(closed[-1]-closed[0]))<1e-9
 out[name]=closed
 report[name]={'maximum_correction_mm':maximum*1000,'maximum_added_frame_step_mm':float(np.linalg.norm(np.diff(weight*drift[None,:,:],axis=0),axis=2).max()*1000),'position_seam_mm':0.,'source':'native canter armor; cape/plume are temporary carry targets pending secondary stage','post_bake_collision_pushout':False}
np.savez_compressed(W/'native_physics_loop.npz',**out)
(H/'loop_closure.json').write_text(json.dumps({'native_sha256':hashlib.sha256((W/'native_physics_raw.npz').read_bytes()).hexdigest(),'loop_sha256':hashlib.sha256((W/'native_physics_loop.npz').read_bytes()).hexdigest(),'method':'Subtract measured end-to-start drift with half-cosine weighting (zero endpoint slope); collision and visual review required afterward. No collision pushout, noise, or replacement motion.','surfaces':report},indent=2))
print(json.dumps(report,indent=2))

"""Inspect raw solver output without altering it or claiming visual acceptance."""
from pathlib import Path
import numpy as np,json
H=Path(__file__).resolve().parent
W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/quiet_cloak_r51')
raw=np.load(W/'native_physics_raw.npz');source=np.load(W/'physics_input.npz')
report={'scope':'All raw native vertices at all 33 final-cycle samples; no fitting or numerical correction. Visual and anatomical collision review remains separate.','surfaces':{}}
for name in raw.files:
 q=raw[name];assert q.shape[0]==33 and np.isfinite(q).all()
 ref=source[name];ref=np.concatenate([ref,ref[:1]])
 assert q.shape==ref.shape
 residual=q-ref;motion=np.linalg.norm(np.diff(q,axis=0),axis=2)
 report['surfaces'][name]={'vertices':q.shape[1],'raw_loop_join_mm':float(np.linalg.norm(q[-1]-q[0],axis=1).max()*1000),'maximum_frame_step_mm':float(motion.max()*1000),'residual_centroid_motion_mm':float(np.linalg.norm(np.diff(residual.mean(axis=1),axis=0),axis=1).max()*1000),'residual_vertex_range_mm':float(np.linalg.norm(residual.max(axis=0)-residual.min(axis=0),axis=1).max()*1000),'finite':True}
(H/'raw_audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))

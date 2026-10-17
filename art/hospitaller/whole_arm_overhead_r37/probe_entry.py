"""Actual initial grip branch against the unpruned native first-frame bank."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from arm_drive import *
rig,guard,solver,controls,initial=setup()
fixed=np.array([initial[bone.name]['rotation'] for bone in solver.chain],dtype=np.float64)
fixed/=np.linalg.norm(fixed,axis=1,keepdims=True)
rows=[]
for f in (121.25,196.75):
    body_pose(rig,solver,controls,f)
    bank=choices(solver,*arm_controls(rig,solver,controls,f))
    errors=[]
    for rank,row in enumerate(bank):
        q=np.array(row['rotations'],dtype=np.float64)
        q/=np.linalg.norm(q,axis=1,keepdims=True)
        angles=np.degrees(2*np.arccos(np.clip(np.abs(np.sum(q*fixed,axis=1)),0,1)))
        errors.append((float(max(angles)),rank,list(angles)))
    best=sorted(errors)[:5]
    rows.append(dict(frame=f,candidates=len(bank),closest=best))
    print('READY NATIVE BRANCH',f,best,flush=True)
dump(PROJECT/'entry_probe.json',dict(rows=rows))

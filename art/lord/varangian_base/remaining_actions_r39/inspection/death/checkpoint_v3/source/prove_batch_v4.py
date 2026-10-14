"""Independent scalar-law check for the new death residual, no Blender."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
import json,hashlib,sys,time
from pathlib import Path
import numpy as np
OWN=Path(__file__).resolve().parent
COMMON=OWN.parent.parent/'existing_actions';sys.path.insert(0,str(COMMON))
from arm_model import ArmModel,fit
from death_batch_v2 import smooth
from death_batch_v4 import DeathBatchV4 as DeathBatch,fit_batch
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/inspection/death')
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
model=ArmModel(load('D:/CodexArtWork/Lord_Remaining_Actions_R39/inventory/INVENTORY.json'),load('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json'),load(OWN.parents[2]/'carry_skirt_r28/PROPOSED_REVIEW.json'))
z=np.load('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v2/death.npz');pg=np.load(WORK/'SOURCE_RELATIVE_GUIDES_V1.npz');dg=np.load(WORK/'SOURCE_LIMB_DIRECTION_GUIDES_V1.npz')
worlds=z['chest']@model.attachment;relative=pg['original_closed_grasp_relative'];palms=pg['guide_palms'];dirs=dg['world_upper_forearm_and_roll_direction_guides']
batch=DeathBatch(model,relative,worlds,palms,dirs)
norm=lambda a:a[:3,:3]/np.linalg.norm(a[:3,:3],axis=0)
unit=lambda a:a/np.linalg.norm(a)
def scalar(v,index,seed):
    t=index/2;world=worlds[index];f=model.fk(v,False);cups={s:world@f['hand_'+s]@model.palms[s] for s in ('l','r')};l,r=cups['l'],cups['r'];expected=r@relative;targets=palms[index];parts=[]
    if t<=21:
        parts.extend([100000*(l[:3,3]-expected[:3,3]),30000*(norm(l)-norm(expected)).ravel(),600*(r[:3,3]-targets[1,:3,3]),300*(norm(r)-norm(targets[1])).ravel()])
    else:
        alpha=smooth(21,24,t);pw=1-smooth(24,36,t);dw=smooth(21,30,t);leftgoal=(1-alpha)*expected[:3,3]+alpha*targets[0,:3,3]
        for j,s in enumerate(('l','r')):
            cup=cups[s];goal=leftgoal if s=='l' else targets[1,:3,3]
            if pw>0:parts.append(1200*pw*(cup[:3,3]-goal))
            upper=world@f['upperarm_'+s];lower=world@f['lowerarm_'+s];hand=world@f['hand_'+s];actual=np.stack([unit(lower[:3,3]-upper[:3,3]),unit(hand[:3,3]-lower[:3,3]),unit(lower[:3,0])])
            parts.extend([300*dw*(actual[:2]-dirs[index,j,:2]).ravel(),60*dw*(actual[2]-dirs[index,j,2])])
    return np.r_[*parts,5*(v-seed)]
rng=np.random.default_rng(39);maximum=0.;max_fk=0.;count=0
for index in range(325):
    values=np.vstack([model.start,rng.uniform(model.lo,model.hi,(3,len(model.start)))])
    observed=batch.residual(values,index,model.start)
    expected=np.array([scalar(v,index,model.start) for v in values])
    maximum=max(maximum,float(np.max(abs(observed-expected))));count+=len(values)
    assert observed.shape==expected.shape
assert maximum<1e-8,(maximum,count)
fit_proofs=[]
for index in (0,42,48,60,66,132,264):
    a,ca=fit(lambda v:scalar(v,index,model.start),model.start,model.lo,model.hi,iterations=4)
    b,cb,n=fit_batch(lambda v:batch.residual(v,index,model.start),model.start,model.lo,model.hi,iterations=4)
    error=float(np.max(abs(a-b)));assert error<1e-5,(index,error)
    fit_proofs.append(dict(source_phase=index/2,controls_max_absolute_error_rad=error,cost_absolute_error=abs(ca-cb)))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
result=dict(status='Scalar and batched new death residual equivalent; numerical preparation only',source_phase_count=325,random_plus_initial_vector_count=count,maximum_residual_absolute_error=maximum,fit4iteration_checks=fit_proofs,unchanged_scalar_model_sha256=sha(COMMON/'arm_model.py'),audited_batched_fk_sha256=sha(COMMON/'batched_fk.py'),death_batch_sha256=sha(OWN/'death_batch_v4.py'),no_native_or_body_or_grip_acceptance=True)
(WORK/'BATCH_RESIDUAL_PROOF_V4.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))

"""Six additive full-action arm offsets with sealed native motion budgets.
No Blender/model edits. Held prefix exact; all native bounds and the original
2.5deg control-step cap constrain amplitudes before any floor optimization.
"""
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
from pathlib import Path
import sys,json,time,ctypes,numpy as np
ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1),0x4000)
OWN=Path(__file__).resolve().parent;sys.path[:0]=[str(OWN),str(OWN.parent.parent/'existing_actions')]
from arm_model import ArmModel
from death_batch_v2 import fit_batch
from arm_floor_surfaces_v3 import ArmFloorSurfaces
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/inspection/death');load=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
m=ArmModel(load('D:/CodexArtWork/Lord_Remaining_Actions_R39/inventory/INVENTORY.json'),load('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json'),load(OWN.parents[2]/'carry_skirt_r28/PROPOSED_REVIEW.json'));s=ArmFloorSurfaces(m,WORK)
z=dict(np.load('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v2/death.npz'));base=np.load(WORK/'complete_plan_v4/PLAN.npz')['controls'];h=np.load(WORK/'floor_heights_v1/HEIGHTS.npz')['root_z'][::2]
worlds=z['chest']@m.attachment;worlds=worlds.copy();worlds[:,2,3]+=h
indices=[0,1,2,3,4,11];delta=np.deg2rad(2.5);steps=np.diff(base,axis=0,prepend=base[:1]);positive=np.zeros((325,6));negative=np.zeros_like(positive);lo=[];hi=[]
for j,k in enumerate(indices):
    bounds=[]
    for sign,destination in [(1,positive),(-1,negative)]:
        capacity=np.maximum(0,delta-sign*steps[:,k]);window=np.lib.stride_tricks.sliding_window_view(np.pad(capacity,(2,2),mode='edge'),5).min(axis=1)
        rate=np.zeros(325);u=np.linspace(0,1,107);rate[49:156]=window[49:156]*np.sin(np.pi*u)**2
        if rate.sum()<1e-12:w=np.zeros(325);maximum=0.
        else:
            increment=rate/rate.sum();w=np.cumsum(increment);w[:49]=0;w[156:]=1
            dw=np.diff(w,prepend=0);valid=w>1e-10;moving=dw>1e-12
            room=(m.hi[k]-base[:,k]) if sign>0 else (base[:,k]-m.lo[k])
            maximum=float(min(np.min(room[valid]/w[valid]),np.min(capacity[moving]/dw[moving])))
            maximum=max(0,maximum-1e-8)
        destination[:,j]=w;bounds.append(maximum)
    hi.append(bounds[0]);lo.append(-bounds[1])
lo=np.array(lo);hi=np.array(hi);assert np.all(lo<=0) and np.all(hi>=0)
def curves(parameters):
    controls=np.broadcast_to(base,(len(parameters),*base.shape)).copy()
    offsets=np.maximum(parameters,0)[:,None]*positive[None]+np.minimum(parameters,0)[:,None]*negative[None]
    for j,k in enumerate(indices):controls[:,:,k]+=offsets[:,:,j]
    return controls
# The same frozen source shape moves late poses together. Only the six bounded
# amplitudes are optimized; the control-specific continuous release ramps are fixed.
active=sorted(set(list(range(60,325,20))+[92,125,149,169,170,171,190,210,264,324]));floor=-.004000000189989805;target=floor+.0012
out=WORK/'floor_global_v2';out.mkdir(exist_ok=False);started=time.monotonic();parameters=np.zeros(6);receipts=[]
def objective(values):
    controls=curves(values);parts=[6*values]
    for i in active:
        minima=s.minima_many(controls[:,i],worlds[i]);parts.append(np.column_stack([100000*np.maximum(target-v,0) for v in minima.values()]))
    return np.concatenate(parts,axis=1)
for cycle in range(6):
    assert time.monotonic()-started<300,'Offline global300second bound'
    parameters,cost,iters=fit_batch(objective,parameters,lo,hi,iterations=70)
    parameters=np.clip(parameters,lo,hi);x=curves(parameters[None])[0]
    assert np.array_equal(x[:49],base[:49]) and np.all(x>=m.lo-1e-12) and np.all(x<=m.hi+1e-12)
    assert np.max(abs(np.diff(x,axis=0)))<=delta+1e-10,'Original all-phase temporal cap violated'
    minima=[];names=[]
    for i in range(325):
        row=s.minima_many(x[i:i+1],worlds[i]);worst=min(row,key=lambda k:row[k][0]);minima.append(float(row[worst][0]));names.append(worst)
    minima=np.array(minima);worst=int(np.argmin(minima));bad=np.flatnonzero(minima<floor+.001)
    r=dict(cycle=cycle,elapsed_s=time.monotonic()-started,active_phase_count=len(active),cost=cost,iterations=iters,parameters_deg=np.rad2deg(parameters).tolist(),minimum_predicted_arm_z=float(minima.min()),worst_native_frame=worst,worst_part=names[worst],bad_count=len(bad),maximum_penetration_mm=max(0,(floor-float(minima.min()))*1000))
    receipts.append(r);(out/'CYCLES.json').write_text(json.dumps(receipts,indent=2)+'\n',encoding='utf-8');np.savez_compressed(out/f'CYCLE_{cycle:02d}.npz',controls=x,parameters=parameters,minima=minima,positive_ramps=positive,negative_ramps=negative)
    print('GLOBAL_FLOOR_CURVE',json.dumps(r),flush=True)
    if not len(bad):break
    add=sorted(bad,key=lambda i:minima[i])[:12];active=sorted(set(active)|set(int(i) for i in add))
passed=bool(minima.min()>=floor+.0008)
np.savez_compressed(out/'PLAN.npz',controls=x,native_frames=np.arange(325),parameters=parameters,minimum_arm_z=minima,positive_ramps=positive,negative_ramps=negative)
r=dict(status='UNACCEPTED complete global source-guided arm floor proposal' if passed else 'UNACCEPTED complete global diagnostic retains floor failures',floor_goal_pass=passed,phase_count=325,source_held_prefix0through48_exact=True,original_bounds_and2_5degree_step_cap_retained=True,parameter_indices=indices,amplitude_lo_deg=np.rad2deg(lo).tolist(),amplitude_hi_deg=np.rad2deg(hi).tolist(),chosen_parameters_deg=np.rad2deg(parameters).tolist(),maximum_control_step_deg=float(np.rad2deg(np.max(abs(np.diff(x,axis=0))))),minimum_arm_z=float(minima.min()),elapsed_s=time.monotonic()-started,cycles=len(receipts),limitations='Full325 source-specific numerical surfaces, exact original limits/temporal cap/held prefix. All649 actual native full geometry/contact/protected-model/body-clock/fists/wrist/grip and saved replay still required. No actor save/model edits.')
(out/'RESULT.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');print('GLOBAL_FLOOR_DONE',json.dumps(r),flush=True)

"""Whole-curve guarded released-arm floor adaptation; no native/model edits.
Maintains original12 controls/bounds and fixed wrists/fists. Every phase block
uses both neighbour constraints, so source-phase temporal limits cannot break.
"""
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
from pathlib import Path
import sys,json,time,hashlib,ctypes,numpy as np
ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1),0x4000)
OWN=Path(__file__).resolve().parent;sys.path[:0]=[str(OWN),str(OWN.parent.parent/'existing_actions')]
from arm_model import ArmModel
from death_batch_v4 import DeathBatchV4
from death_batch_v2 import fit_batch
from arm_floor_surfaces_v3 import ArmFloorSurfaces
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/inspection/death');load=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
model=ArmModel(load('D:/CodexArtWork/Lord_Remaining_Actions_R39/inventory/INVENTORY.json'),load('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json'),load(OWN.parents[2]/'carry_skirt_r28/PROPOSED_REVIEW.json'))
z=dict(np.load('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v2/death.npz'));base=dict(np.load(WORK/'complete_plan_v4/PLAN.npz'));heights=dict(np.load(WORK/'floor_heights_v1/HEIGHTS.npz'))
pg=dict(np.load(WORK/'SOURCE_RELATIVE_GUIDES_V1.npz'));dg=dict(np.load(WORK/'SOURCE_LIMB_DIRECTION_GUIDES_V1.npz'))
worlds=z['chest']@model.attachment;worlds=worlds.copy();worlds[:,2,3]+=heights['root_z'][::2]
palms=pg['guide_palms'].copy();palms[:,:,:,3][:,:,2]+=heights['root_z'][::2,None]
batch=DeathBatchV4(model,base['original_relative_grasp'],worlds,palms,dg['world_upper_forearm_and_roll_direction_guides']);surface=ArmFloorSurfaces(model,WORK)
x=base['controls'].copy();original=x.copy();delta=np.deg2rad(2.5);floor=-.004000000189989805;margin=.001
assert np.max(abs(np.diff(x,axis=0)))<=delta+1e-12
OUT=WORK/'floor_curve_v1';OUT.mkdir(exist_ok=False);start=time.monotonic();receipts=[]
def residual(values,i,seed):
    original_rows=batch.residual(values,i,seed)
    minima=surface.minima_many(values,worlds[i]);contact=np.column_stack([100000*np.maximum(floor+margin-v,0) for v in minima.values()])
    fidelity=4*(values-original[i])
    return np.concatenate([original_rows,contact,fidelity],axis=1)
def floors():
    data=[]
    for i in range(325):
        minima=surface.minima_many(x[i:i+1],worlds[i]);minimum=min(float(v[0]) for v in minima.values());data.append(minimum)
    return np.array(data)
for sweep in range(10):
    ordering=range(49,265) if sweep%2==0 else range(264,48,-1)
    with (OUT/f'SWEEP_{sweep:02d}.jsonl').open('x',encoding='utf-8') as stream:
        for i in ordering:
            assert time.monotonic()-start<300,'Owned offline whole-path300second budget'
            left=x[i-1];right=x[i+1] if i<264 else x[i]
            lo=np.maximum(model.lo,np.maximum(left-delta,right-delta));hi=np.minimum(model.hi,np.minimum(left+delta,right+delta))
            assert np.all(lo<=hi+1e-12),'Neighbour feasibility broken'
            seed=(left+right)/2;values,cost,iterations=fit_batch(lambda values:residual(values,i,seed),x[i],lo,hi,iterations=8)
            # Exact neighbour-equality coordinates may have zero-width intervals.
            # Retain the original hard interval after the LM interior margin.
            values=np.clip(values,lo,hi)
            assert np.all(values>=model.lo) and np.all(values<=model.hi) and np.all(np.isfinite(values))
            x[i]=values
            if i==264:x[264:]=values
            row=dict(sweep=sweep,native_frame=i,controls=values.tolist(),cost=cost,iterations=iterations)
            stream.write(json.dumps(row)+'\n');stream.flush()
    assert np.array_equal(x[:49],original[:49]),'Original held/right-release prefix changed'
    assert np.max(abs(np.diff(x,axis=0)))<=delta+1e-10,'Complete neighbour temporal gate broken'
    minimum=floors();worst=int(np.argmin(minimum));r=dict(sweep=sweep,elapsed_s=time.monotonic()-start,minimum_arm_surface_z=float(minimum.min()),worst_native_frame=worst,maximum_penetration_mm=max(0,(floor-float(minimum.min()))*1000),maximum_control_delta_deg=float(np.rad2deg(np.max(abs(x-original)))))
    receipts.append(r);(OUT/'SWEEPS.json').write_text(json.dumps(receipts,indent=2)+'\n',encoding='utf-8');np.savez_compressed(OUT/f'CONTROLS_{sweep:02d}.npz',controls=x,minimum_arm_z=minimum)
    print('FLOOR_WHOLE_CURVE',json.dumps(r),flush=True)
    if minimum.min()>=floor+.0008:break
minimum=floors();passed=bool(minimum.min()>=floor+.0008)
np.savez_compressed(OUT/'PLAN.npz',controls=x,native_frames=np.arange(325),minimum_arm_z=minimum)
result=dict(status='UNACCEPTED complete source-guided floor-aware arm curve; native proof required' if passed else 'UNACCEPTED complete diagnostic curve retains arm floor failures',floor_goal_pass=passed,actual_proposed_phases=325,unchanged_held_prefix0through48=True,source_limits_neutral_wrists_fists_not_changed=True,maximum_native_frame_control_step_deg=float(np.rad2deg(np.max(abs(np.diff(x,axis=0))))),minimum_predicted_arm_z=float(minimum.min()),floor_z=floor,elapsed_s=time.monotonic()-start,completed_sweeps=len(receipts),final_controls_constant_from264=True,limits='Actual source-specific10LBS/DQS patches and evaluated2hands/2bracers numerically evaluated over complete325native integers. Half-phase native geometry, torso/helmet/arm contacts, complete original static assets/188actions, held haft and corrected all649 native poses remain mandatory. No scene/mesh/material/rest/weights/limits/finger edits.')
(OUT/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print('FLOOR_CURVE_DONE',json.dumps(result),flush=True)

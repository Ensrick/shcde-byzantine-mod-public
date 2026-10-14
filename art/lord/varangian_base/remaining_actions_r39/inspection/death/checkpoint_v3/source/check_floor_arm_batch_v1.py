"""Numerical scalar/batch rigid floor residual equivalence; no native proof."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
from pathlib import Path
import sys,json,hashlib,numpy as np
OWN=Path(__file__).resolve().parent;sys.path[:0]=[str(OWN),str(OWN.parent.parent/'existing_actions')]
from arm_model import ArmModel
from floor_arm_batch_v1 import FloorArmBatch
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/inspection/death')
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
model=ArmModel(load('D:/CodexArtWork/Lord_Remaining_Actions_R39/inventory/INVENTORY.json'),load('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json'),load(OWN.parents[2]/'carry_skirt_r28/PROPOSED_REVIEW.json'))
geo=load('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/current_geometry_v1/RESULT.json');surfaces=dict(np.load(geo['surfaces_npz']))
z=dict(np.load('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v2/death.npz'));plan=dict(np.load(WORK/'complete_plan_v4/PLAN.npz'));pg=dict(np.load(WORK/'SOURCE_RELATIVE_GUIDES_V1.npz'));dg=dict(np.load(WORK/'SOURCE_LIMB_DIRECTION_GUIDES_V1.npz'))
start=model.fk(model.start,full=False);clouds={}
for side in ('l','r'):
    o=next(o for o in geo['objects'] if o['name']=='Lord_R26_Rigid_Bracer_'+side);points=surfaces[o['array_prefix']+'_world']
    calibration=model.armworld@start['lowerarm_'+side];inv=np.linalg.inv(calibration)
    clouds[side]=(np.c_[points,np.ones(len(points))]@inv.T)[:,:3]
worlds=z['chest']@model.attachment
batch=FloorArmBatch(model,plan['original_relative_grasp'],worlds,pg['guide_palms'],dg['world_upper_forearm_and_roll_direction_guides'],clouds,-.004000000189989805)
rng=np.random.default_rng(39);max_error=0.;count=0
for i in (0,42,48,49,90,92,103,137,170,206,264,324):
    values=np.vstack([plan['controls'][i],rng.uniform(model.lo,model.hi,(12,12))])
    actual=batch.bracer_minima(values,i)
    for n,v in enumerate(values):
        fk=model.fk(v,full=False)
        for side in ('l','r'):
            matrix=worlds[i]@fk['lowerarm_'+side]
            expected=float((clouds[side]@matrix[:3,:3].T+matrix[:3,3])[:,2].min())
            error=abs(expected-float(actual[side][n]));max_error=max(max_error,error);assert error<1e-12
            count+=1
    if i<=48:
        assert np.array_equal(batch.residual(values,i,plan['controls'][i]),super(FloorArmBatch,batch).residual(values,i,plan['controls'][i])),'Held source objective changed'
result=dict(status='PASS scalar/batch protected rigid-bracer floor formula, held objective unchanged',pointwise_comparisons=count,maximum_z_error_m=max_error,cloud_vertex_counts={s:len(c) for s,c in clouds.items()},source_model_limits_unchanged=True,limits='Numerical formula only; original skinned hands/scale, native floor/contact/visual guards remain mandatory.')
target=WORK/'FLOOR_ARM_BATCH_V1_PROOF.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result))

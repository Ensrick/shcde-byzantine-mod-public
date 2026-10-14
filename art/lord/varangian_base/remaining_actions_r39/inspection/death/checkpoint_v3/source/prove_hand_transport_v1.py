"""DQS fixed-descendant hand specialization from actual sealed source weights.
No weight changes, guessed rigid membership or general LBS substitution.
The full current-native corrected action remains independently required.
"""
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
from pathlib import Path
import sys,json,hashlib,numpy as np
OWN=Path(__file__).resolve().parent;sys.path.insert(0,str(OWN.parent.parent/'existing_actions'))
from arm_model import ArmModel
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
P=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/mapping_review/native_overhead_v12_popen_r1/output/source_provenance/SOURCE_PROVENANCE.json');meta=load(P)
assert meta['source_sha256']=='33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04' and meta['original_source_frame']==240
assert sha(P)=='67c574d047555a08d3f56a5e1bf17357a77c89fb39d1fb8da553596df9f7a8c2' and sha(meta['npz'])==meta['npz_sha256']
o=next(o for o in meta['objects'] if o['name']=='Lord_R30_Original_Closed_Hands');assert o['evaluated_to_raw_identity'] and o['modifiers']==[dict(name='Armature',type='ARMATURE',viewport=True,render=True,rig='Lord_R26_Original_Quaternius_Arm_Rig',preserve_volume=True)]
a=np.load(meta['npz']);weights=a[o['prefix']+'_raw_weights'];points=a[o['prefix']+'_evaluated_points_local'];world0=np.array(o['original_matrix_world']);source_world=points@world0[:3,:3].T+world0[:3,3]
model=ArmModel(load('D:/CodexArtWork/Lord_Remaining_Actions_R39/inventory/INVENTORY.json'),load('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json'),load(OWN.parents[2]/'carry_skirt_r28/PROPOSED_REVIEW.json'))
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/inspection/death');plan=dict(np.load(WORK/'complete_plan_v4/PLAN.npz'));z=dict(np.load('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v2/death.npz'))
active=[n for j,n in enumerate(o['group_names']) if np.any(weights[:,j]>0)]
def descendant(name,ancestor):
    while name is not None:
        if name==ancestor:return True
        name=model.parents[name]
    return False
side_groups={s:[j for j,n in enumerate(o['group_names']) if n in active and descendant(n,'lowerarm_'+s)] for s in ('l','r')}
assert len(side_groups['l'])+len(side_groups['r'])==len(active)
side_weight={s:weights[:,ids].sum(axis=1) for s,ids in side_groups.items()}
assert np.all((side_weight['l']>0)^(side_weight['r']>0)) and np.allclose(weights.sum(axis=1),1,atol=2e-6)
masks={s:side_weight[s]>0 for s in ('l','r')}
cal=model.fk(model.start,True);clouds={};fixed={}
for s in ('l','r'):
    base=np.array(model.armworld)@model.native['lowerarm_'+s]
    clouds[s]=(np.c_[source_world[masks[s]],np.ones(np.count_nonzero(masks[s]))]@np.linalg.inv(base).T)[:,:3]
    fixed[s]={n:np.linalg.inv(cal['lowerarm_'+s])@cal[n] for n in active if descendant(n,'lowerarm_'+s)}
max_chain=0.;rng=np.random.default_rng(42);tests=np.vstack([plan['controls'],rng.uniform(model.lo,model.hi,(64,12))])
for value in tests:
    fk=model.fk(value,True)
    for s in ('l','r'):
        inv=np.linalg.inv(fk['lowerarm_'+s])
        for n,expected in fixed[s].items():
            error=float(np.max(abs(inv@fk[n]-expected)));max_chain=max(max_chain,error);assert error<1e-12
observed={}
with (WORK/'current_floor_probe_v3_run1/PHASES.jsonl').open(encoding='utf-8') as stream:
    for line in stream:
        row=json.loads(line)
        if row['native_frame']%1==0:
            hand=next(a for a in row['objects'] if a['name']==o['name']);observed[int(row['native_frame'])]=hand['min_z']
comparisons=[]
for i,minimum in observed.items():
    fk=model.fk(plan['controls'][i],False);world=z['chest'][i]@model.attachment
    minima=[]
    for s in ('l','r'):
        matrix=world@fk['lowerarm_'+s];posed=clouds[s]@matrix[:3,:3].T+matrix[:3,3];minima.append(float(posed[:,2].min()))
    predicted=min(minima);comparisons.append(dict(native_frame=i,predicted_minimum_z=predicted,actual_minimum_z=minimum,error_m=abs(predicted-minimum)))
worst=max(comparisons,key=lambda r:r['error_m'])
result=dict(status='PROVEN fixed-descendant mathematical specialization with disclosed original-path native-minimum parity; not corrected-native acceptance',source_provenance_sha256=sha(P),source_npz_sha256=sha(meta['npz']),source_raw_weights_sha256=hashlib.sha256(weights.tobytes()).hexdigest(),source_preserve_volume=True,positive_weight_bones=active,vertex_counts={s:int(m.sum()) for s,m in masks.items()},all_membership_on_same_side_lowerarm_and_fixed_descendants=True,fixed_descendant_checks=len(tests),maximum_relative_chain_matrix_error=max_chain,original_path_native_minimum_phase_count=len(comparisons),maximum_native_minimum_error_m=worst['error_m'],worst_native_minimum=worst,comparisons=comparisons,proof='All real nonzero DQS influences of each vertex belong to the same lowerarm subtree. Original neutral wrist and finger bases remain fixed; every influenced bone therefore receives the same rigid left transform. Dual-quaternion blending is equivariant to that common rigid transform, so the original actual evaluated glove shape transports without inventing weights or substituting LBS.',limits='Original native source cloud and mathematical invariance over325source+64bounded vectors; G30 actual minimum checks cover207integerposes, not complete corrected full-vertex skin/contact/649half/action acceptance. Native guards must retain source wrist/fist/bounds, uniform rig scale and bindings. Float32 native differences are disclosed.')
out=WORK/'hand_transport_v1';out.mkdir(exist_ok=False)
np.savez_compressed(out/'HANDS.npz',left_lowerarm_local=clouds['l'],right_lowerarm_local=clouds['r'],left_source_vertex_ids=np.flatnonzero(masks['l']),right_source_vertex_ids=np.flatnonzero(masks['r']))
result['hand_clouds_sha256']=sha(out/'HANDS.npz');(out/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k not in ('comparisons','positive_weight_bones','proof','limits')}))

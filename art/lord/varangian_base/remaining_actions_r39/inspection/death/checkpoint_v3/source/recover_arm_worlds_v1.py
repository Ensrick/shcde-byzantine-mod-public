"""Diagnostic actual quarter-phase arm world recovery from rigid witnesses.
Three measured original surface points supply common rigid parent motion. This
is calibrated planning evidence; actual native body/arm checks remain authority.
"""
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
from pathlib import Path
import sys,json,numpy as np,hashlib
OWN=Path(__file__).resolve().parent;sys.path.insert(0,str(OWN.parent.parent/'existing_actions'))
from arm_model import ArmModel
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'));sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/inspection/death');m=ArmModel(load('D:/CodexArtWork/Lord_Remaining_Actions_R39/inventory/INVENTORY.json'),load('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json'),load(OWN.parents[2]/'carry_skirt_r28/PROPOSED_REVIEW.json'))
geo=load('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/current_geometry_v1/RESULT.json');surfaces=np.load(geo['surfaces_npz']);clouds={}
for s in ('l','r'):
    o=next(o for o in geo['objects'] if o['name']=='Lord_R26_Rigid_Bracer_'+s);v=surfaces[o['array_prefix']+'_world'];inv=np.linalg.inv(m.armworld@m.native['lowerarm_'+s]);clouds[s]=(np.c_[v,np.ones(len(v))]@inv.T)[:,:3]
o=next(o for o in geo['objects'] if o['name']=='Lord_R17_Neck_and_Upper_Chest_Guard');v=surfaces[o['array_prefix']+'_world'];inv=np.linalg.inv(m.armworld);guard=(np.c_[v,np.ones(len(v))]@inv.T)[:,:3]
base=np.load(WORK/'complete_plan_v4/PLAN.npz')['controls'];z=dict(np.load('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v2/death.npz'))
rows=[]
for file in [WORK/'current_floor_probe_v3_run1/PHASES.jsonl',WORK/'current_floor_tail_v4_run1/PHASES.jsonl']:rows.extend([json.loads(r) for r in file.read_text(encoding='utf-8').splitlines()])
worlds=[];receipts=[]
for row in rows:
    t=row['native_frame'];i=int(t);j=min(i+1,324);alpha=t%1;controls=base[i]*(1-alpha)+base[j]*alpha;fk=m.fk(controls,False);objects={o['name']:o for o in row['objects']};P=[];Q=[]
    for s in ('l','r'):
        r=objects['Lord_R26_Rigid_Bracer_'+s];point=clouds[s][r['minimum_vertex']];P.append((fk['lowerarm_'+s]@np.r_[point,1])[:3]);Q.append(r['minimum_world'])
    r=objects['Lord_R17_Neck_and_Upper_Chest_Guard'];P.append(guard[r['minimum_vertex']]);Q.append(r['minimum_world']);P=np.array(P);Q=np.array(Q)
    area=float(np.linalg.norm(np.cross(P[1]-P[0],P[2]-P[0]))/2);assert area>1e-5,'Rigid support triangle is too weak'
    pc=P.mean(axis=0);qc=Q.mean(axis=0);u,sv,vt=np.linalg.svd((P-pc).T@(Q-qc));rotation=vt.T@u.T
    if np.linalg.det(rotation)<0:vt[-1]*=-1;rotation=vt.T@u.T
    world=np.eye(4);world[:3,:3]=.93*rotation;world[:3,3]=qc-world[:3,:3]@pc;pred=P@world[:3,:3].T+world[:3,3];residual=float(np.linalg.norm(pred-Q,axis=1).max())
    matrix_error=float(np.max(abs(world-z['chest'][i]@m.attachment))) if alpha==0 else None
    assert residual<2e-5,('Original rigid point fit failed',t,residual)
    if matrix_error is not None:assert matrix_error<1e-4,('Integer world calibration too weak',t,matrix_error)
    worlds.append(world);receipts.append(dict(native_frame=t,triangle_area_m2=area,maximum_actual_point_residual_m=residual,integer_reference_world_error=matrix_error))
result=dict(status='CALIBRATED planning-only rigid witness reconstruction; no native replacement',phase_count=len(rows),source_complete_witness_sha256=sha(WORK/'current_floor_complete_v4/RESULT.json'),maximum_point_residual_m=max(r['maximum_actual_point_residual_m'] for r in receipts),maximum_integer_matrix_error=max(r['integer_reference_world_error'] or 0 for r in receipts),minimum_triangle_area_m2=min(r['triangle_area_m2'] for r in receipts),rows=receipts,limits='Actual original per-phase surface vertex IDs/coordinates, fixed source rigid attachments, declared uniform.93 arm scale and guarded model FK. Body/arm world matrices are reconstructed, not newly sampled native matrices. Corrected-native649/source/rig/grip/skin/contact checks remain mandatory.')
out=WORK/'arm_world_recovery_v1';out.mkdir(exist_ok=False);np.savez_compressed(out/'WORLDS.npz',worlds=np.array(worlds),native_half_frames=np.arange(0,324.01,.5));(out/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in result.items() if k!='rows'}))

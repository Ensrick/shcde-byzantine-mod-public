"""Independent whole-path FK/bounds/closure/endpoint and source proof."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
from pathlib import Path
import numpy as np,json,sys,hashlib
OWN=Path(__file__).resolve().parent;sys.path.insert(0,str(OWN.parent.parent/'existing_actions'))
from arm_model import ArmModel,euler
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/inspection/death')
model=ArmModel(load('D:/CodexArtWork/Lord_Remaining_Actions_R39/inventory/INVENTORY.json'),load('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json'),load(OWN.parents[2]/'carry_skirt_r28/PROPOSED_REVIEW.json'))
z=np.load('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v2/death.npz');p=np.load(WORK/'complete_plan_v4/PLAN.npz');v2=np.load(WORK/'complete_plan_v3/PLAN.npz')
rows=[json.loads(l) for l in (WORK/'complete_plan_v4/PHASES.jsonl').read_text().splitlines()]
assert len(rows)==325 and np.array_equal(p['source_phases'],np.arange(0,162.01,.5))
assert np.isfinite(p['controls']).all() and np.all(p['controls']>=model.lo) and np.all(p['controls']<=model.hi)
assert np.array_equal(p['controls'][43:],v2['controls'][43:])
assert np.array_equal(p['desired_mace_world'][60:],z['mace'][60:])
assert np.array_equal(p['controls'][264:],np.tile(p['controls'][264],(61,1)))
# Historical source matrices vary by float32 quaternion reconstruction, mostly
# leaf digit controls (measured4.1723e-7); do not label this byte-identical hold.
# The established native source/fist tolerance is2e-6; source data is unedited.
assert np.max(abs(z['basis'][264:]-z['basis'][264]))<2e-6
assert np.allclose(z['mace'][324],z['mace'][323],rtol=0,atol=1e-7)
original_relative=p['original_relative_grasp'];maxclosure=0.;maxangle=0.;maxstep=0.;maxbasis=0.;previous_basis={};fk_rows=[]
names=sorted(set(n for n,a in model.controls))
for i,t in enumerate(p['source_phases']):
    cups=model.cups(p['controls'][i],z['chest'][i]@model.attachment)
    rel=np.linalg.inv(cups['r'])@cups['l'];error=float(np.max(abs(rel-original_relative)))
    if t<=21:
        assert error<2e-6;maxclosure=max(maxclosure,error)
    angles={n:np.zeros(3) for n in names}
    for (n,a),v in zip(model.controls,p['controls'][i]):angles[n][a]=v
    basis={n:euler(a) for n,a in angles.items()}
    if previous_basis:
        step=max(float(np.degrees(np.arccos(np.clip((np.trace(previous_basis[n].T@basis[n])-1)/2,-1,1)))) for n in names)
        maxbasis=max(maxbasis,step)
    else:step=0.
    previous_basis=basis
    if i:
        delta=float(np.degrees(np.max(abs(p['controls'][i]-p['controls'][i-1]))));maxstep=max(maxstep,delta)
        if t>21:assert delta<=2.5+1e-9
    fk_rows.append(dict(source_phase=float(t),both_hand_required=bool(t<=21),right_hand_required=bool(t<=24),current_full_paired_matrix_error=error,local_joint_rotation_step_deg=step))
assert maxbasis<5,'Actual local joint rotation exceeds declared continuity gate'
sha=lambda path:hashlib.sha256(Path(path).read_bytes()).hexdigest()
result=dict(status='PASS complete offline current-arm path; native actual geometry/render/author acceptance pending',samples=325,plan_npz_sha256=sha(WORK/'complete_plan_v4/PLAN.npz'),held_prefix_objective_tightened_samples=43,released_continuation_unchanged_samples=282,original_bounds_preserved=True,maximum_held_relative_matrix_error=maxclosure,maximum_half_phase_control_step_deg=maxstep,maximum_actual_local_joint_rotation_step_deg=maxbasis,final132through162_controls_identical=True,source_released_mace_matrices_exact_from30=True,source_body_final_basis_max_drift=float(np.max(abs(z['basis'][264:]-z['basis'][264]))),source_body_final_evaluated_pose_max_drift=float(np.max(abs(z['pose'][264:]-z['pose'][264]))),source_body_final_is_not_byte_identical=True,release_policy='Left required through21, retreats21–24; right heldthrough24; original full-world drop blend24–30 and exact from30. Released grasps are not-required.',limitations='Scalar FK proof only; original calibrated fingers/rest/wrist bounds unchanged. Whole main accepted body is unedited source data; submicro float32 source held-basis reconstruction recorded rather than called exact132..162 byte hold. Actual saved body/palm/haft/model/surface/floor contacts, enclosed fist and cloak/production media remain native pending.')
(WORK/'complete_plan_v4/FK_PHASES.jsonl').write_text('\n'.join(json.dumps(r) for r in fk_rows)+'\n')
result['fk_phase_receipt_sha256']=sha(WORK/'complete_plan_v4/FK_PHASES.jsonl')
(WORK/'complete_plan_v4/WHOLE_PATH_CHECK.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))

import bpy,json,importlib.util,hashlib,math
from pathlib import Path
from mathutils import Matrix,Vector
root=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');H=root/'art/hoplite/actions/dig_complete_r36_motion';p=H/'reference/native_both_arm_solver.py'
spec=importlib.util.spec_from_file_location('r36_test',p);n=importlib.util.module_from_spec(spec);spec.loader.exec_module(n)
K=json.loads((root/'art/hoplite/review/dig_motion_r21/protected_baseline_key.json').read_text(encoding='utf-8'))
sol=n.NativeBothArmSolver(bpy.data.objects['Shared_Humanoid_CC0_Rig'],K)
seed=H/'out/initial_both_bind_seed.blend'
bpy.ops.wm.open_mainfile(filepath=str(seed));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];sol.bind(rig);W=rig.matrix_world.copy();pb=rig.pose.bones
M={s:(W@pb['hand_'+s].matrix).copy() for s in 'lr'};E={s:(W@pb['lowerarm_'+s].matrix).translation.copy() for s in 'lr'}
rows={s:sol.capture(s,M[s],E[s],t=0) for s in 'lr'};holdmax=0;handmax=0;rotmax=0;puremax=0
for i in range(3):
 for s in 'lr':
  before={name:b.matrix_basis.copy() for name,b in pb.items()}
  e,row=sol.solve(s,M[s],E[s],previous=rows[s]);puremax=max(puremax,max(max(abs(before[name][i][j]-pb[name].matrix_basis[i][j]) for i in range(4) for j in range(4)) for name in before));holdmax=max(holdmax,(e-E[s]).length)
  result=sol.apply(s,M[s],e);handmax=max(handmax,result['hand_position_error_m']);rotmax=max(rotmax,result['hand_rotation_error_deg']);rows[s]=row
 sol.guard.check(rig)
for i in range(1,4):
 for s in 'lr':
  target=M[s].copy();target.translation+=Vector((0,-.0001*i,0));e,row=sol.solve(s,target,E[s],previous=rows[s]);result=sol.apply(s,target,e);rows[s]=row
  handmax=max(handmax,result['hand_position_error_m']);rotmax=max(rotmax,result['hand_rotation_error_deg'])
 sol.guard.check(rig)
def basiserr(before):return max(max(abs(before[name][i][j]-pb[name].matrix_basis[i][j]) for i in range(4) for j in range(4)) for name in before)
before={name:b.matrix_basis.copy() for name,b in pb.items()};twists=dict(sol.previous_applied_twist)
bad=M['l'].copy();bad.translation+=Vector((4,0,0));refused=False
try:sol.apply('l',bad,E['l'])
except n.ArmFitError:refused=True
preerr=basiserr(before);assert refused and preerr==0 and twists==sol.previous_applied_twist
original_guard=sol.guard
class RefusingProxy:
 def __getattr__(self,name):return getattr(original_guard,name)
 def audit(self,rig):
  row=original_guard.audit(rig);row['failures'].append({'side':'l','check':'INJECTED_POST_NATIVE_REFUSAL'});return row
sol.guard=RefusingProxy();target=Matrix(rows['l']['target_hand_matrix']);refused=False
try:sol.apply('l',target,Vector(rows['l']['elbow']))
except n.ArmFitError:refused=True
posterr=basiserr(before);assert refused and posterr==0 and twists==sol.previous_applied_twist
sol.guard=original_guard
reinit=False
try:n.NativeBothArmSolver(rig,K)
except ValueError:reinit=True
old=sol.continuity['max_rotation_step_deg'];sol.continuity['max_rotation_step_deg']=180;widen=False
try:sol._verify()
except n.ArmFitError:widen=True
sol.continuity['max_rotation_step_deg']=old
passed=holdmax==0 and puremax==0 and reinit and widen
row={'schema':'hoplite_r36_native_both_helper_bounded_regression/1','scope':'Source-only initialization, reopened ONE outward seed, identical holds and three 0.1mm hand translations with both-side guard checks. No full digging motion, geometry clearance, bake or scene save.','helper_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'seed_sha256':hashlib.sha256(seed.read_bytes()).hexdigest(),'physical_policy_sha256':sol.guard.policy_receipt()['policy_sha256'],'checks':{'pose_pure_solve_error':puremax,'identical_hold_elbow_drift_m':holdmax,'maximum_hand_error_m':handmax,'maximum_hand_rotation_error_deg':rotmax,'pre_mutation_refusal_basis_error':preerr,'injected_post_mutation_refusal_basis_error':posterr,'trial_initialization_refused':reinit,'continuity_widening_refused':widen,'both_guard_after_each_pair_passed':True},'passed':passed,'scene_saved':False}
out=H/'out/native_both_helper_checks.json';assert not out.exists();out.write_text(json.dumps(row,indent=2)+'\n',encoding='utf-8',newline='\n');print('R36_NATIVE_BOTH_BOUNDED_CHECKS',json.dumps(row),flush=True);assert passed

import bpy,json,importlib.util,hashlib,math
from pathlib import Path
from mathutils import Matrix,Vector
root=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');H=root/'art/hoplite/actions/dig_complete_r36_motion';p=H/'reference/native_both_motion_interior_solver.py'
spec=importlib.util.spec_from_file_location('r36_test',p);n=importlib.util.module_from_spec(spec);spec.loader.exec_module(n)
K=json.loads((root/'art/hoplite/review/dig_motion_r21/protected_baseline_key.json').read_text(encoding='utf-8'))
sol=n.NativeBothMotionInteriorSolver(bpy.data.objects['Shared_Humanoid_CC0_Rig'],K)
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
except n.base.ArmFitError:refused=True
preerr=basiserr(before);assert refused and preerr==0 and twists==sol.previous_applied_twist
original_guard=sol.guard
class RefusingProxy:
 def __getattr__(self,name):return getattr(original_guard,name)
 def audit(self,rig):
  row=original_guard.audit(rig);row['failures'].append({'side':'l','check':'INJECTED_POST_NATIVE_REFUSAL'});return row
sol.guard=RefusingProxy();target=Matrix(rows['l']['target_hand_matrix']);refused=False
try:sol.apply('l',target,Vector(rows['l']['elbow']))
except n.base.ArmFitError:refused=True
posterr=basiserr(before);assert refused and posterr==0 and twists==sol.previous_applied_twist
sol.guard=original_guard
# Synthetic prior parent-frame quaternion isolates the exact missed gate:
# actual current pose and all WORLD/history/physical source data stay fixed.
import copy
side='r';target=Matrix(rows[side]['target_hand_matrix']);elbow=Vector(rows[side]['elbow']);shoulder=sol._shoulder(side)
pred=sol._predict(side,shoulder,elbow,target);physical_reasons,metrics=sol._physical(side,shoulder,elbow,target,pred)
assert not physical_reasons
native_bad=copy.deepcopy(rows[side]);name='upperarm_r'
from mathutils import Quaternion
native_bad['native_basis_quaternions'][name]=list(Quaternion(Vector((1,0,0)),math.radians(4.05))@pred['basis'][name].to_quaternion())
old_reasons,_,old_values=n.base.base.NativeBothArmSolver._motion(sol,side,shoulder,elbow,target,pred,metrics,native_bad)
new_reasons,_,new_values=sol._motion(side,shoulder,elbow,target,pred,metrics,native_bad)
assert not old_reasons and name+'_native_basis_rotation_step' in new_reasons
native_only_pure=basiserr(before);assert native_only_pure==0
# This is a refusal-input fixture, not a valid motion predecessor or reset.
saved_committed=copy.deepcopy(sol._committed_rows)
sol._committed_rows[side]=native_bad;native_refused=False
try:sol.apply(side,target,elbow)
except n.base.ArmFitError:native_refused=True
native_rollback=basiserr(before);sol._committed_rows=saved_committed
assert native_refused and native_rollback==0 and twists==sol.previous_applied_twist
missing=copy.deepcopy(rows[side]);missing.pop('native_basis_quaternions');missing_refused=False
try:sol._motion(side,shoulder,elbow,target,pred,metrics,missing)
except n.base.ArmFitError:missing_refused=True
assert missing_refused
below=copy.deepcopy(rows[side]);below['native_basis_quaternions'][name]=list(Quaternion(Vector((1,0,0)),math.radians(3.997))@pred['basis'][name].to_quaternion())
above=copy.deepcopy(rows[side]);above['native_basis_quaternions'][name]=list(Quaternion(Vector((1,0,0)),math.radians(3.999))@pred['basis'][name].to_quaternion())
below_reasons,_,below_values=sol._motion(side,shoulder,elbow,target,pred,metrics,below)
above_reasons,_,above_values=sol._motion(side,shoulder,elbow,target,pred,metrics,above)
assert not below_reasons and name+'_native_basis_rotation_step' in above_reasons
motion_fixture={'synthetic_prior_only':True,'old_world_guard_reasons':old_reasons,'new_native_guard_reasons':new_reasons,'new_native_step_values':new_values,'pose_pure_error':native_only_pure,'transactional_refusal_pose_error':native_rollback,'missing_previous_native_quaternions_refused':missing_refused,'inside_conservative_margin_reasons':below_reasons,'outside_conservative_margin_reasons':above_reasons,'physical_policy_sha256':sol.guard.policy_receipt()['policy_sha256']}
# Isolate the NEW layer's exact numeric branch by supplying inherited metrics.
# No candidate rig, source calibration, guard policy or contact transforms move.
assert n.MAX_SELECTED_ELLIPSE==.9999
assert sol.guard.policy['wrist_ellipse_max']==1.0
assert sol.guard.policy['ellipse_numeric_tolerance']==1e-5
policy_before=sol.guard.policy_receipt()['policy_sha256']
saved_parent_physical=n.base.NativeBothMotionSolver._physical
boundary_rows=[]
try:
 for ellipse in (.999899,.9999,.999901,1.0,1.0000105):
  def inherited_metrics(self,side,S,E,Mh,predicted):
   return [], dict(metrics,wrist_ellipse=ellipse)
  n.base.NativeBothMotionSolver._physical=inherited_metrics
  reasons,fixture_metrics=sol._physical(side,shoulder,elbow,target,pred)
  expected=ellipse>.9999
  assert ('wrist_ellipse_selection_interior' in reasons)==expected
  boundary_rows.append({'injected_inherited_ellipse':ellipse,'selection_refused':expected,'reasons':reasons})
finally:
 n.base.NativeBothMotionSolver._physical=saved_parent_physical
assert sol.guard.policy_receipt()['policy_sha256']==policy_before
assert basiserr(before)==0 and twists==sol.previous_applied_twist
old_selected=sol._selected_ellipse_max;sol._selected_ellipse_max=1.0
interior_widening_refused=False
try:sol._verify()
except n.base.ArmFitError:interior_widening_refused=True
finally:sol._selected_ellipse_max=old_selected
assert interior_widening_refused
sol._verify()
interior_fixture={'scope':'Injected inherited analytic metric unit fixtures only. No native candidate or geometry acceptance.', 'threshold':.9999,'original_physical_cap':sol.guard.policy['wrist_ellipse_max'],'original_numeric_tolerance':sol.guard.policy['ellipse_numeric_tolerance'],'boundaries':boundary_rows,'pose_basis_error':basiserr(before),'selection_widening_refused':interior_widening_refused,'original_policy_unchanged':sol.guard.policy_receipt()['policy_sha256']==policy_before}

reinit=False
try:n.NativeBothMotionInteriorSolver(rig,K)
except ValueError:reinit=True
old=sol.continuity['max_rotation_step_deg'];sol.continuity['max_rotation_step_deg']=180;widen=False
try:sol._verify()
except n.base.ArmFitError:widen=True
sol.continuity['max_rotation_step_deg']=old
passed=holdmax==0 and puremax==0 and reinit and widen
row={'schema':'hoplite_r36_native_both_motion_interior_helper_bounded_regression/1','scope':'Source-only initialization, reopened ONE outward seed, identical holds and three 0.1mm hand translations with both-side guard checks. Selection threshold uses explicit injected inherited metric unit fixtures; no source or candidate physical calibration altered. No full digging motion, geometry clearance, bake or scene save.','helper_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'seed_sha256':hashlib.sha256(seed.read_bytes()).hexdigest(),'physical_policy_sha256':sol.guard.policy_receipt()['policy_sha256'],'checks':{'pose_pure_solve_error':puremax,'identical_hold_elbow_drift_m':holdmax,'maximum_hand_error_m':handmax,'maximum_hand_rotation_error_deg':rotmax,'pre_mutation_refusal_basis_error':preerr,'injected_post_mutation_refusal_basis_error':posterr,'trial_initialization_refused':reinit,'continuity_widening_refused':widen,'both_guard_after_each_pair_passed':True},'passed':passed,'scene_saved':False,'native_motion_fixture':motion_fixture,'new_overlay_receipt':sol.receipt(),'selection_interior_fixture':interior_fixture,'test_script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
out=H/'out/native_both_motion_interior_helper_checks.json';assert not out.exists();out.write_text(json.dumps(row,indent=2)+'\n',encoding='utf-8',newline='\n');print('R36_INTERIOR_BOUNDED_CHECKS',json.dumps({'passed':row['passed'],'checks':row['checks'],'selection_interior_fixture':interior_fixture,'helper_sha256':row['helper_sha256'],'test_script_sha256':row['test_script_sha256']}),flush=True);assert passed

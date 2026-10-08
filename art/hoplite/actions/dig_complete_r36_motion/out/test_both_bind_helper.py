"""Original-source both-bind proof, wrong-axis negatives, old seed compatibility."""
import bpy,math,json,hashlib,sys,time
from pathlib import Path
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent.parent;ROOT=H.parents[3]
sys.path[:0]=[str(H/'reference'),str(H.parent/'dig_arm_push_r26')]
from native_both_arm_solver import NativeBothArmSolver
from native_left_arm_solver import NativeLeftArmSolver
import validate_cycle as checks
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def receipt(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)}
source=H.parent/'dig_r20/out/key/p14.blend';key=ROOT/'art/hoplite/review/dig_motion_r21/protected_baseline_key.json'
seed=H.parent/'dig_elbow_outward_r36/out/initial_elbow_outward.blend';out=H/'out/both_bind_helper_checks.json';assert not out.exists()
paths=[source,key,seed,H/'reference/native_left_arm_solver.py',H/'reference/native_both_arm_solver.py',H/'reference/guard_both_bind_hinge.py',H.parent/'dig_left_hinge_r35/guard_left_bind_hinge.py',H.parent/'dig_reset_r34/reference/guard_upper_body.py']
pins={p:sha(p) for p in paths};bpy.ops.wm.open_mainfile(filepath=str(source));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];K=json.loads(key.read_text(encoding='utf-8'))
old=NativeLeftArmSolver(rig,K);new=NativeBothArmSolver(rig,K)
assert new.guard.policy==old.guard.policy
receipt_new=new.receipt();initial=new.guard.audit(rig);historical=new.guard.audit(rig,allow_exact_historical_source=True)
restproof={};negative={}
for s in 'lr':
    U,L,Mh=[new._rest_world[n+s] for n in ('upperarm_','lowerarm_','hand_')]
    S,E,W=[M.translation for M in (U,L,Mh)]
    pred=new._predict(s,S,E,Mh)
    errors={n:checks.matrix_error(pred['world'][n],new._rest_world[n]) for n in pred['world']}
    if max(q[2] for q in errors.values())>2e-6:raise ValueError('BOTH native bind reconstruction differs from ORIGINAL rest')
    hinge=(S-E).cross(W-E).normalized();axis=new.guard._upper_hinge_local[s]
    genuine=(U.to_3x3()@axis).normalized();legacy=(old._predict(s,S,E,Mh)['world']['upperarm_'+s].to_3x3()@axis).normalized()
    reverse=(Matrix.Rotation(math.pi,3,(E-S).normalized())@U.to_3x3()@axis).normalized()
    restproof[s]={'original_rest_flex_deg':180-math.degrees((S-E).angle(W-E)), 'source_hinge_plane_error_deg':math.degrees(genuine.angle(hinge)),
                  'world_matrix_errors':errors,'full_target_hand_error':checks.matrix_error(pred['world']['hand_'+s],Mh),'unwrapped_residual_twist_deg':math.degrees(pred['total_twist_rad'])}
    negative[s]={'legacy_wrong_rest_reference_error_deg':math.degrees(legacy.angle(hinge)),
                 'legacy_wrong_reference_refused_by_original_2deg_cap':math.degrees(legacy.angle(hinge))>new.guard.policy['native_hinge_plane_error_max_deg'],
                 '180_degree_reverse_error_deg':math.degrees(reverse.angle(hinge)),
                 'reverse_refused_by_original_2deg_cap':math.degrees(reverse.angle(hinge))>new.guard.policy['native_hinge_plane_error_max_deg']}
rest_bases={n:M.copy() for n,M in new.guard._source_basis.items()}
try:
    new.guard._upper_hinge_local['r']*=-1
    try:new.guard.policy_receipt();raise RuntimeError('Calibration mutation was accepted')
    except ValueError:mutation_refused=True
finally:new.guard._upper_hinge_local['r']*=-1
new.guard.policy_receipt()
bpy.ops.wm.open_mainfile(filepath=str(seed));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];new.bind(rig);pb=rig.pose.bones;W=rig.matrix_world.copy()
T=bpy.data.objects['B3_Shovel'].matrix_world.copy();Mh={s:(W@pb['hand_'+s].matrix).copy() for s in 'lr'};E={s:(W@pb['lowerarm_'+s].matrix).translation.copy() for s in 'lr'}
seed_audit=new.guard.audit(rig);capture={}
for s in 'lr':
    try:capture[s]={'passed':True,'row':new.capture(s,Mh[s],E[s],t=0)}
    except ValueError as ex:capture[s]={'passed':False,'refusal':str(ex)}
new.reset_motion();fixed={n:b.matrix_basis.copy() for n,b in pb.items()};same_E={}
try:
    new.apply('r',Mh['r'],E['r']);same_E={'applied':True,'audit':new.guard.audit(rig),'full_RH_error':checks.matrix_error(W@pb['hand_r'].matrix,Mh['r']),
               'protected_other_bone_basis_max':max(checks.matrix_error(b.matrix_basis,fixed[n])[2] for n,b in pb.items() if n not in ('upperarm_r','lowerarm_r','hand_r'))}
except ValueError as ex:same_E={'applied':False,'refusal':str(ex)}
for n,M in fixed.items():pb[n].matrix_basis=M
bpy.context.view_layer.update()
for p,d in pins.items():assert sha(p)==d
report={'schema':'r36_both_bind_helper_source_regression/1','scope':'ORIGINAL source REST frame reconstruction and rejection tests, original p14 strict/historical separation, old legacy seed compatibility. In-memory disposable pose tests only. No scene saves, no capsule/cap/contact/source edits, no motion/equipment approval.',
        'script':receipt(Path(__file__)),'inputs':[receipt(p) for p in paths],'new_helper':receipt_new,'source_strict_audit':initial,'source_exact_historical_audit':historical,
        'rest_reconstruction':restproof,'negative_wrong_axis':negative,'post_calibration_axis_mutation_refused':mutation_refused,
        'old_seed_actual_audit':seed_audit,'old_seed_capture':capture,'same_E_native_RH_reconstruction':same_E,'scene_saved':False}
out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
print('BOTH_BIND_SOURCE_TEST_DONE',json.dumps({'output':receipt(out),'guard':receipt(H/'reference/guard_both_bind_hinge.py'),'solver':receipt(H/'reference/native_both_arm_solver.py'),
 'source_strict_passed':initial['passed'],'source_historical_passed':historical['passed'],'old_seed_passed':seed_audit['passed'],'capture':{s:r['passed'] for s,r in capture.items()},'same_E_applied':same_E['applied']}),flush=True)

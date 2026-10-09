"""One upright initial stance; fixed soles, original limbs and guarded grasps."""
import hashlib
import importlib.util
import json
import math
import sys
import traceback
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

H = Path(__file__).resolve().parent
ROOT = H.parents[3]
A = H.parent
SOURCE = A / 'dig_r20/out/key/p14.blend'
SEED = A / 'dig_complete_r36_motion/out/initial_both_bind_seed.blend'
KEY = ROOT / 'art/hoplite/review/dig_motion_r21/protected_baseline_key.json'
REF = A / 'dig_complete_r36_motion/reference'
OUT = H / 'out/standing_hold_a.json'
DEST = H / 'out/standing_hold_a.blend'
assert not OUT.exists() and not DEST.exists()
sys.dont_write_bytecode = True
sys.path[:0] = [str(REF), str(A / 'dig_straight_down_r39')]
from native_both_arm_solver import NativeBothArmSolver, ArmFitError
from static_fine_arm_selection import select_static_fine

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def module(name, p):
    s = importlib.util.spec_from_file_location(name, p)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m

def mat(M):
    return [list(r) for r in M]

def merr(M, N):
    return max(abs(M[i][j] - N[i][j]) for i in range(4) for j in range(4))

pins = {SOURCE: '98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4',
        SEED: 'a46cb7f3228d9d4c810eec999160b4e66754b072f1b6b4ed87cdc7eb0c9d2f5b',
        KEY: 'ed9d8f1e6946272c1230e3b117bb00da70a01df418c56f7c333e7ed8bb34cac6'}
for p, h in pins.items():
    assert sha(p) == h
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
bpy.context.scene.frame_set(16)
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
solver = NativeBothArmSolver(rig, json.loads(KEY.read_bytes()))
c = module('_r40_assets', A / 'dig_arm_push_r26/validate_cycle.py')
assets0 = c.capture_assets()
bpy.ops.wm.open_mainfile(filepath=str(SEED))
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
pb, W = rig.pose.bones, rig.matrix_world.copy()
tool, shield, soil = [bpy.data.objects[n] for n in
                      ('B3_Shovel', 'Byzantine_Left_Forearm_Shield', 'B3_Soil_Lump')]
for o in (rig, tool, shield, soil):
    o.animation_data_clear()
    if o != rig:
        M = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = M
soil.hide_render = True
solver.bind(rig)
base = {b.name: b.matrix_basis.copy() for b in pb}
world = {b.name: W @ b.matrix.copy() for b in pb}
feet = {s: world['foot_' + s].copy() for s in 'lr'}
T0 = tool.matrix_world.copy()
G0 = {s: T0.inverted() @ world['hand_' + s] for s in 'lr'}
mount = world['spine_02'].inverted() @ shield.matrix_world
rest = {b.name: W @ b.matrix_local for b in rig.data.bones}
rest_head = {b.name: W @ b.head_local for b in rig.data.bones}
up0 = world['spine_03'].to_3x3().col[1].normalized()
vertical = Vector((0, 0, 1))
axis = up0.cross(vertical).normalized()
midfeet = (feet['l'].translation + feet['r'].translation) * .5

def assign(name, M):
    bone = rig.data.bones[name]
    pb[name].matrix_basis = bone.convert_local_to_pose(
        W.inverted() @ M, bone.matrix_local,
        parent_matrix=pb[bone.parent.name].matrix if bone.parent else Matrix(),
        parent_matrix_local=bone.parent.matrix_local if bone.parent else Matrix(),
        invert=True)
    bpy.context.view_layer.update()

def plant(side):
    names = ['thigh_' + side, 'calf_' + side, 'foot_' + side]
    S = (W @ pb[names[0]].matrix).translation.copy()
    F = feet[side].translation.copy()
    Sr, Er, Fr = [rest_head[n] for n in names]
    a, b = (Er - Sr).length, (Fr - Er).length
    d = (F - S).length
    if not abs(a-b) + 1e-5 < d < a+b - 1e-5:
        raise ValueError('Unreachable original-length planted leg ' + side)
    u = (F - S).normalized()
    pole = world[names[1]].translation - world[names[0]].translation
    v = (pole - u * pole.dot(u)).normalized()
    x = (a*a + d*d - b*b) / (2*d)
    E = S + u*x + v*math.sqrt(max(0, a*a-x*x))
    ur, ar = (Er-Sr).normalized(), (Fr-Er).normalized()
    hr = (Sr-Er).cross(Fr-Er).normalized()
    ug, ag = (E-S).normalized(), (F-E).normalized()
    hg = (S-E).cross(F-E).normalized()
    D = Matrix((ug, hg, ug.cross(hg))).transposed() @ Matrix((ur, hr, ur.cross(hr)))
    U = D @ rest[names[0]].to_3x3()
    bend = math.atan2(hg.dot((D @ ar).cross(ag)), (D @ ar).dot(ag))
    L = Matrix.Rotation(bend, 3, hg) @ D @ rest[names[1]].to_3x3()
    for n, R, P in ((names[0], U, S), (names[1], L, E)):
        M = R.to_4x4()
        M.translation = P
        assign(n, M)
    assign(names[2], feet[side])
    flex = math.degrees(ug.angle(ag))
    if not 4 < flex < 135:
        raise ValueError('Original forward-knee interval refused ' + str(flex))
    return {'knee_flex_deg': flex, 'knee_world': list(E),
            'foot_error': merr(W @ pb[names[2]].matrix, feet[side]),
            'leg_segment_length_errors_m': [abs((E-S).length-a), abs((F-E).length-b)],
            'hinge_plane': list(hg), 'knee_on_original_bend_side': (E-(S+u*x)).dot(v) > 0}

def body(raise_m, upright_deg, hip_forward_gain):
    for n, M in base.items():
        pb[n].matrix_basis = M
    bpy.context.view_layer.update()
    P = world['pelvis'].translation.copy()
    delta = (midfeet-P) * hip_forward_gain
    delta.z = raise_m
    Q = Matrix.Rotation(math.radians(upright_deg), 4, axis)
    C = Matrix.Translation(P+delta) @ Q @ Matrix.Translation(-P)
    assign('pelvis', C @ world['pelvis'])
    legs = {s: plant(s) for s in 'lr'}
    shield.matrix_world = W @ pb['spine_02'].matrix @ mount
    return C, legs


# Nearly upright torso, soft12degree knees; sole orientation/height preserved,
# with deliberately adjusted horizontal foot positions rather than limb stretch.
for n,M in base.items():pb[n].matrix_basis=M
bpy.context.view_layer.update()
P0=world['pelvis'].translation.copy()
Q=Matrix.Rotation(math.radians(34),4,axis)
P=midfeet.copy();P.z=P0.z
C=Matrix.Translation(P) @ Q @ Matrix.Translation(-P0)
assign('pelvis',C @ world['pelvis'])
hip={s:(W @ pb['thigh_'+s].matrix).translation.copy() for s in 'lr'}
lengths={s:((rest_head['calf_'+s]-rest_head['thigh_'+s]).length,(rest_head['foot_'+s]-rest_head['calf_'+s]).length) for s in 'lr'}
span={s:math.sqrt(a*a+b*b+2*a*b*math.cos(math.radians(12))) for s,(a,b) in lengths.items()}
# Keep a broad base while satisfying the original limb lengths on BOTH sides.
height=min(feet[s].translation.z-(hip[s].z-P.z)+math.sqrt(span[s]**2-.12**2) for s in 'lr')
P.z=height
C=Matrix.Translation(P) @ Q @ Matrix.Translation(-P0)
assign('pelvis',C @ world['pelvis'])
newfeet={};adjust={}
for side in 'lr':
    S=(W @ pb['thigh_'+side].matrix).translation.copy()
    verticalspan=S.z-feet[side].translation.z
    radius=math.sqrt(max(0,span[side]**2-verticalspan**2))
    out=world['foot_'+side].translation-midfeet;out.z=0;out.normalize()
    M=feet[side].copy();M.translation=S+out*radius;M.translation.z=feet[side].translation.z
    adjust[side]=list(M.translation-feet[side].translation)
    newfeet[side]=M
feet=newfeet
legs={s:plant(s) for s in 'lr'}
shield.matrix_world=W @ pb['spine_02'].matrix @ mount
bpy.context.view_layer.update()
body_basis={b.name:b.matrix_basis.copy() for b in pb}
chest=(W @ pb['spine_02'].matrix).translation.copy()
posed_torso=(W @ pb['spine_03'].matrix).to_3x3().normalized()
bodyframe=posed_torso @ (solver.guard._source_world.to_3x3().normalized() @ solver.guard._torso_rest).inverted() @ (solver.guard._source_world.to_3x3().normalized() @ solver.guard._anatomical_rest)
front=bodyframe @ Vector((0,-1,0));front.z=0;front.normalize()
left=bodyframe @ Vector((1,0,0));left.z=0;left.normalize()
coat=c.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig)
def low_arm_clearance(side,S,E,Wr):
    lateral=left if side=='l' else -left
    nearest=coat['tree'].find_nearest(E)
    return {'elbow_below_shoulder':S.z-E.z-.12,
            'elbow_outside_torso_center':(E-chest).dot(lateral)-.14,
            'elbow_coat_surface_distance':nearest[3]-.035}
solver.clearance=low_arm_clearance
solver.guide_weight=240
report={'schema':'hoplite_r41_standing_low_hold/1','scope':'ONE static starting hold; no motion or acceptance.',
        'script_sha256':sha(__file__),'source_pins':{p.relative_to(ROOT).as_posix():h for p,h in pins.items()},
        'original_policy':solver.guard.policy_receipt(),'body':{'pelvis':list(P),'torso_lean_deg':math.degrees(((W @ pb['spine_03'].matrix).to_3x3().col[1].normalized()).angle(vertical)),
        'feet':{s:mat(feet[s]) for s in 'lr'},'foot_translation_changes':adjust,'legs':legs,'front':list(front),'left':list(left)},
        'saved':False,'author_approved':False,'installed':False,'trials':[]}
print('R41_BODY',json.dumps(report['body']),flush=True)
try:
    Sright=(W @ pb['upperarm_r'].matrix).translation.copy()
    count=0
    for target_height in (P.z+.28,P.z+.32,P.z+.36):
      for yaw in (25,40,10):
       for pitch in (35,30,40):
        for forward in (.08,.16,.24):
         T=Matrix.Rotation(math.radians(yaw),4,'Z') @ Matrix.Rotation(math.radians(45-pitch),4,T0.col[2].xyz.normalized().cross(vertical).normalized()) @ T0
         Wr=Sright+front*forward;Wr.z=target_height
         T.translation=Wr-T.to_3x3() @ G0['r'].translation
         row={'RH_height_m':target_height,'yaw_deg':yaw,'pitch_deg':pitch,'forward_m':forward,'arms':{},'contact_trials':[]}
         for n,M in body_basis.items():pb[n].matrix_basis=M
         bpy.context.view_layer.update();solver.reset_motion()
         try:
          declared={}
          for side in 'rl':
           S=(W @ pb['upperarm_'+side].matrix).translation.copy()
           outward=left if side=='l' else -left
           guide=S+outward*.09+front*.05-vertical*.25
           winner=None
           for orbit in ((0,-15,15) if side=='r' else (0,15,30,45,-15)):
            G=Matrix.Rotation(math.radians(orbit),4,'Z') @ G0[side]
            Mh=T @ G
            if not abs(solver.lengths[side][0]-solver.lengths[side][1])+1e-5 < (Mh.translation-S).length < sum(solver.lengths[side])-1e-5:
             row['contact_trials'].append({'side':side,'orbit':orbit,'error':'outside original arm reach'});continue
            palm=(Mh.to_3x3() @ solver.axes[side][2]).z
            if (side=='l' and palm<.2) or (side=='r' and palm>-.2):
             row['contact_trials'].append({'side':side,'orbit':orbit,'error':'underhand/overhand role threshold'});continue
            try:
             E,fit=solver.solve(side,Mh,guide,previous=None)
             solver.apply(side,Mh,E);winner=(G,fit,orbit,E);break
            except ArmFitError as exc:row['contact_trials'].append({'side':side,'orbit':orbit,'error':str(exc)})
           if winner is None:raise ArmFitError('Protected low '+side+' hold refused')
           G,fit,orbit,E=winner;declared[side]=G;row['arms'][side]={'fit':fit,'orbit_deg':orbit,'E':list(E),'S':list(S),'W':list((T @ G).translation),'palm_z':((T @ G).to_3x3() @ solver.axes[side][2]).z}
          tool.matrix_world=T;shield.matrix_world=W @ pb['spine_02'].matrix @ mount;bpy.context.view_layer.update()
          row['guard']=solver.guard.check(rig)
          if not row['guard']['passed']:raise ValueError('Original native guard refused '+repr(row['guard']['failures']))
          row['G_errors']={s:merr(T.inverted() @ W @ pb['hand_'+s].matrix,declared[s]) for s in 'lr'}
          row['shaft_stations']={s:declared[s].translation.z for s in 'lr'}
          row['feet_errors']={s:merr(W @ pb['foot_'+s].matrix,feet[s]) for s in 'lr'}
          if max(*row['G_errors'].values(),*row['feet_errors'].values())>2e-5:raise ValueError('Original contact/foot error')
          assets=c.capture_assets()
          if assets['rest']!=assets0['rest'] or assets['meshes']!=assets0['meshes']:raise ValueError('Original rest/assets changed')
          row['blade_low_z_m']=min((T @ v.co).z for v in tool.data.vertices if v.index>=32)
          if not .02 < row['blade_low_z_m'] < .50:raise ValueError('Blade not in bounded raised-before-dig region')
          row['tool_matrix']=mat(T);row['declared_G']={s:mat(declared[s]) for s in 'lr'}
          row['passed']=True
          scene=bpy.context.scene;scene.frame_start=scene.frame_end=1;scene.frame_set(1)
          scene['hoplite_motion_status']='DIAGNOSTIC_VALID_STATIC_CHECKPOINT_ONLY';scene['hoplite_motion_scope']='R41_UNAPPROVED_STANDING_LOW_HOLD'
          bpy.ops.wm.save_as_mainfile(filepath=str(DEST))
          report.update(saved=True,scene={'path':DEST.relative_to(ROOT).as_posix(),'sha256':sha(DEST)},winner=row)
         except Exception as exc:row.update(passed=False,error=str(exc))
         report['trials'].append(row);count+=1
         if count%12==0 or row['passed']:print('R41_TRIAL',count,row.get('passed'),row.get('error'),flush=True)
         if report['saved']:break
        if report['saved']:break
       if report['saved']:break
      if report['saved']:break
except Exception as exc:report.update(error=str(exc),traceback=traceback.format_exc())
OUT.write_text(json.dumps(report,indent=2,default=str)+'\n',encoding='utf-8')
print('R41_RESULT',report['saved'],report.get('error'),len(report['trials']),sha(OUT),flush=True)

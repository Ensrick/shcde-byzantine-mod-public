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
OUT = H / 'out/reference_pre_lift_m.json'
DEST = H / 'out/reference_pre_lift_m.blend'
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



# User-supplied marked human reference: high hips, close feet and a hip hinge.
# One pre-lift static study; no interpolation or unapproved motion.
P0=world['pelvis'].translation.copy()
R=world['spine_03'].to_3x3().normalized()
source_body=R@(solver.guard._source_world.to_3x3().normalized()@solver.guard._torso_rest).inverted()@(solver.guard._source_world.to_3x3().normalized()@solver.guard._anatomical_rest)
left=Vector((source_body.col[0].x,source_body.col[0].y,0)).normalized()
front=left.cross(vertical).normalized()
print('SOURCE_DIRECTIONS',list(up0),list(front),list(left),flush=True)
lengths={s:((rest_head['calf_'+s]-rest_head['thigh_'+s]).length,(rest_head['foot_'+s]-rest_head['calf_'+s]).length) for s in 'lr'}
report={'schema':'hoplite_r41_reference_pre_lift/1','scope':'ONE static pre-lift comparison with marked human reference; no motion.','source_pins':{p.relative_to(ROOT).as_posix():h for p,h in pins.items()},'script_sha256':sha(__file__),'saved':False,'author_approved':False,'trials':[]}
helpers=module('_r41_geometry',A/'dig_natural_arms_r38/inspect_motion_stow_reference.py')
# Original skin intersections for identity-based actual geometry review.
bpy.ops.wm.open_mainfile(filepath=str(SOURCE));bpy.context.scene.frame_set(16)
sr=bpy.data.objects['Shared_Humanoid_CC0_Rig']
source_skin={}
for side in 'lr':
 source_skin[side]=helpers.crossed(c.evaluated_triangles(['Male_Peasant_Arms'],sr,side,distal=True),c.evaluated_triangles(['Byzantine_Quilted_Cuirass'],sr))
bpy.ops.wm.open_mainfile(filepath=str(SEED))
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pb=rig.pose.bones
tool,shield,soil=[bpy.data.objects[n] for n in ('B3_Shovel','Byzantine_Left_Forearm_Shield','B3_Soil_Lump')]
for o in (rig,tool,shield,soil):
 o.animation_data_clear()
 if o!=rig:
  M=o.matrix_world.copy();o.parent=None;o.matrix_world=M
soil.hide_render=True;solver.bind(rig)
oldfeet={s:feet[s].copy() for s in 'lr'}
count=0
for lean in (65,55,75):
 for n,M in base.items():pb[n].matrix_basis=M
 bpy.context.view_layer.update()
 desired_up=vertical.copy()
 desired_back=desired_up.cross(left).normalized()
 desired_body=Matrix((left,desired_back,desired_up)).transposed()
 Q=(desired_body@source_body.inverted()).to_4x4()
 torsoQ=Q.copy()
 # Level the anatomical hip origins separately; retaining the old sideways
 # pelvis tilt forced a wide stance despite the small desired foot offset.
 probeQ=Matrix.Translation(P0)@Q@Matrix.Translation(-P0)
 hipline=(probeQ@world['thigh_l']).translation-(probeQ@world['thigh_r']).translation
 horizontal=Vector((hipline.x,hipline.y,0)).normalized()
 Q=hipline.normalized().rotation_difference(horizontal).to_matrix().to_4x4()@Q
 P=midfeet.copy();P.z=P0.z
 C=Matrix.Translation(P)@Q@Matrix.Translation(-P0);assign('pelvis',C@world['pelvis'])
 hip={s:(W@pb['thigh_'+s].matrix).translation.copy() for s in 'lr'}
 span={s:math.sqrt(a*a+b*b+2*a*b*math.cos(math.radians(12))) for s,(a,b) in lengths.items()}
 P.z=min(oldfeet[s].translation.z-(hip[s].z-P.z)+math.sqrt(span[s]**2-.055**2) for s in 'lr')
 C=Matrix.Translation(P)@Q@Matrix.Translation(-P0);assign('pelvis',C@world['pelvis'])
 feet={}
 for side in 'lr':
  S=(W@pb['thigh_'+side].matrix).translation.copy();vspan=S.z-oldfeet[side].translation.z
  radius=math.sqrt(max(0,span[side]**2-vspan**2))
  out=left if side=='l' else -left
  M=oldfeet[side].copy();M.translation=S+out*radius;M.translation.z=oldfeet[side].translation.z;feet[side]=M
 legs={s:plant(s) for s in 'lr'}
 # Standing pelvis/legs; native spine-chain hinge around the waist instead of
 # tilting both hip origins until one leg forces the pelvis up.
 waist=(W@pb['spine_01'].matrix).translation.copy()
 upper=torsoQ@world['spine_01'];upper.translation=waist
 assign('spine_01',upper)
 hinge=Matrix.Translation(waist)@Matrix.Rotation(math.radians(lean),4,left)@Matrix.Translation(-waist)
 assign('spine_01',hinge@(W@pb['spine_01'].matrix))
 shield.matrix_world=W@pb['spine_02'].matrix@mount;bpy.context.view_layer.update()
 body_basis={b.name:b.matrix_basis.copy() for b in pb}
 chest=(W@pb['spine_02'].matrix).translation.copy()
 coat=c.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig)
 def arm_clearance(side,S,E,Wr):
  nearest=coat['tree'].find_nearest(E)
  return {'elbow_below_shoulder':S.z-E.z-.05,'elbow_surface_distance':nearest[3]-.02}
 solver.clearance=arm_clearance;solver.guide_weight=240
 for pitch in (55,50,45):
  for yaw in (40,20,60):
   for roll in (0,):
    for target_forward in (.15,.25,.35):
     # Reference blade lies forward and just inside the left foot, before lifting.
     T=Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Rotation(math.radians(45-pitch),4,T0.col[2].xyz.normalized().cross(vertical).normalized())@T0@Matrix.Rotation(math.radians(roll),4,'Z')
     desired_wr=solver._shoulder('r')+front*target_forward;desired_wr.z=solver._shoulder('r').z-.1841345643997192
     T.translation=desired_wr-T.to_3x3()@G0['r'].translation
     row={'lean':lean,'pitch':pitch,'yaw':yaw,'roll':roll,'forward':target_forward,'arms':{},'contact_refusals':[]}
     for n,M in body_basis.items():pb[n].matrix_basis=M
     bpy.context.view_layer.update();solver.reset_motion()
     try:
      declared={}
      for side in 'rl':
       S=solver._shoulder(side);out=left if side=='l' else -left;guide=S+out*.10+front*.05-vertical*.28
       winner=None
       for orbit,slide in [(o,delta) for delta in ((0,-.12,-.20,-.24,-.30) if side=='l' else (0,)) for o in (0,45,-45,90,-90,135,-135,180)]:
        G=Matrix.Rotation(math.radians(orbit),4,'Z')@G0[side];G.translation.z+=slide;Mh=T@G
        reach=(Mh.translation-S).length
        if not abs(solver.lengths[side][0]-solver.lengths[side][1])+1e-5<reach<sum(solver.lengths[side])-1e-5:
         row['contact_refusals'].append({'side':side,'orbit':orbit,'slide':slide,'error':'original arm reach','reach':reach,'S':list(S),'W':list(Mh.translation)});continue
        palm=(Mh.to_3x3()@solver.axes[side][2]).z
        if (side=='l' and palm<=0) or (side=='r' and palm>=0):
         row['contact_refusals'].append({'side':side,'orbit':orbit,'slide':slide,'error':'source palm role','palm':palm});continue
        try:
         E,fit=solver.solve(side,Mh,guide,previous=None)
         solver.apply(side,Mh,E);winner=(G,fit,orbit,E);break
        except ArmFitError as exc:
         row['contact_refusals'].append({'side':side,'orbit':orbit,'slide':slide,'error':str(exc)})
         if side=='l':
          E,fit,fine=select_static_fine(solver,side,Mh,guide)
          row['contact_refusals'][-1]['fine']=fine
          if E is not None:
           solver.apply(side,Mh,E);winner=(G,fit,orbit,E);break
       if winner is None:raise ArmFitError('No bounded '+side+' reference hold')
       G,fit,orbit,E=winner;declared[side]=G;row['arms'][side]={'fit':fit,'orbit_deg':orbit,'S':list(S),'E':list(E),'W':list((T@G).translation),'palm_z':((T@G).to_3x3()@solver.axes[side][2]).z}
      tool.matrix_world=T;shield.matrix_world=W@pb['spine_02'].matrix@mount;bpy.context.view_layer.update()
      row['guard']=solver.guard.check(rig)
      if not row['guard']['passed']:raise ValueError('Complete native refusal')
      row['geometry']=helpers.geometry(rig,source_skin)
      geo=row['geometry'];fail=any(geo[s]['new_skin_faces_vs_original'] or any(geo[s][name].values()) for s in 'lr' for name in ('shield','full_arm_shield')) or any(geo['shield_cuirass']['narrow_phase'].values())
      if fail:raise ValueError('Actual selected geometry refused')
      assets=c.capture_assets()
      if assets['rest']!=assets0['rest'] or assets['meshes']!=assets0['meshes']:raise ValueError('Original assets changed')
      blade_low=min((T@v.co).z for v in tool.data.vertices if v.index>=32)
      if not -.25<blade_low<.15:raise ValueError('Blade outside shallow pre-lift ground region')
      row.update(passed=True,tool_matrix=mat(T),declared_G={s:mat(declared[s]) for s in 'lr'},legs=legs,feet={s:mat(feet[s]) for s in 'lr'},pelvis=list(P),shaft_stations={s:declared[s].translation.z for s in 'lr'},blade_low_z_m=min((T@v.co).z for v in tool.data.vertices if v.index>=32))
      scene=bpy.context.scene;scene.frame_start=scene.frame_end=1;scene.frame_set(1);scene['hoplite_motion_status']='DIAGNOSTIC_VALID_STATIC_CHECKPOINT_ONLY';scene['hoplite_motion_scope']='R41_UNAPPROVED_REFERENCE_PRE_LIFT'
      bpy.ops.wm.save_as_mainfile(filepath=str(DEST));report.update(saved=True,winner=row,scene={'path':DEST.relative_to(ROOT).as_posix(),'sha256':sha(DEST)})
     except Exception as exc:row.update(passed=False,error=str(exc))
     report['trials'].append(row);count+=1
     if count%60==0 or report['saved']:print('REFERENCE_TRIAL',count,lean,pitch,yaw,roll,target_forward,row.get('error'),'arms',list(row['arms']),flush=True)
     if report['saved']:break
    if report['saved']:break
   if report['saved']:break
  if report['saved']:break
 if report['saved']:break
OUT.write_text(json.dumps(report,indent=2,default=str)+'\n',encoding='utf-8')
print('REFERENCE_RESULT',report['saved'],len(report['trials']),sha(OUT),flush=True)

"""Separate whole-action Border Rider death transfer, keeping native arm guards."""
from pathlib import Path
import bpy,sys,json,math,hashlib,numpy as np
from mathutils import Matrix,Vector,Quaternion
H=Path(__file__).resolve().parent;R=H.parents[3]
W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/border_death_r68');W.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/cataphract/candidates/right_arm_guard_r1'),str(R/'art/border_rider')]
import common as c,gear_kit as gk,render_sprites as rs,controls
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [];MODE=args[0] if args else 'fit'
data=json.loads((H/'source_inventory.json').read_text(encoding='utf-8'));donor=data['donor'];recipient=data['recipient']
assert c.sha(R/donor['path'])==donor['sha256'];assert c.sha(R/recipient['path'])==recipient['sha256']
bpy.ops.wm.open_mainfile(filepath=str(R/recipient['path']));scene=bpy.context.scene;scene.frame_set(0)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature']
setup=json.loads(rig['cataphract_arm_guard_setup']);ctl=setup['controls'];controls.validate(rig,setup)
BASE={b.name:b.matrix_basis.copy() for b in rig.pose.bones};HBASE={b.name:b.matrix_basis.copy() for b in horse.pose.bones}
FINGERS=[n for n in BASE if any(t in n.lower() for t in ['thumb','index','middle','ring','pinky'])]
PROTECTED_MESH={o.name:c.mesh_hash(o) for o in scene.objects if o.type=='MESH'};MATERIALS={m.name:c.material_hash(m) for m in bpy.data.materials}
RREST={b.name:b.matrix_local.copy() for b in rig.data.bones};HREST={b.name:b.matrix_local.copy() for b in horse.data.bones}
rig.animation_data_clear();horse.animation_data_clear()
for o in [horse.parent,rig.parent]:
 if o and o.animation_data:o.animation_data_clear()
for o in scene.objects:
 for m in o.modifiers:
  if m.type=='CLOTH':m.show_viewport=m.show_render=False
cloth=bpy.data.objects['Cataphract_Native_Cloth_Cloak_R1'];plume=bpy.data.objects['Cataphract_Plume'];brooch=bpy.data.objects['Cataphract_Cloak_Brooch']
SP0=rig.matrix_world@rig.pose.bones['spine_03'].matrix;HD0=rig.matrix_world@rig.pose.bones['Head'].matrix
SHIELD=bpy.data.objects['Cataphract_Shield'];SH0=SHIELD.matrix_world.copy();LA0=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix
PROP0={o.name:o.matrix_world.copy() for o in [cloth,plume,brooch]}
SOURCE=donor['rigs']['Shared_Humanoid_CC0_Rig'];FIRST=donor['samples'][0]
IGNORED=set(ctl.values())|set(setup['originals'])|set(FINGERS)
BODY=[n for n in BASE if n in FIRST['rider_bones'] and n not in IGNORED]
map_axis={n:RREST[n].to_quaternion().inverted()@Matrix(SOURCE['bones'][n]['rest']).to_quaternion() for n in BODY}
first_q={n:Matrix(FIRST['rider_bones'][n]).to_quaternion() for n in BODY}
start_pelvis=Vector([r[3] for r in SOURCE['bones']['pelvis']['posed'][:3]])
dest_pelvis0=(rig.matrix_world@rig.pose.bones['pelvis'].matrix).translation.copy()
HWM0=horse.matrix_world.copy();HLOCAL=horse.matrix_basis.copy();DS_HWM0=Matrix(FIRST['horse_world'])
mace=bpy.data.objects['Cataphract_Mace'];lance=bpy.data.objects['Cataphract_Lance'];socket=mace.parent
mount=json.loads((R/'art/cataphract/review/border_lance_r66/preservation.json').read_text(encoding='utf-8'))['lance_fixed_mount']
lance.parent=socket;lance.matrix_parent_inverse=Matrix.Identity(4);lance.matrix_basis=Matrix(mount);mace.hide_render=True;mace.hide_set(True);lance.hide_render=False;lance.hide_set(False)
LO=np.array([-110,-75,-100,5,-50,-25,-15.]);HI=np.array([110,75,100,130,50,25,15.])
def set_arm(v):
 v=np.clip(v,LO,HI);controls.set_pose(rig,setup,proximal=v[:3],flex=v[3],twist=v[4],end=(v[5],0,v[6]));return v
def current_controls():
 p=lambda k:[math.degrees(x) for x in rig.pose.bones[ctl[k]].rotation_euler]
 return np.array(p('Proximal')+[p('Hinge')[0]+setup['rest_flex_deg'],p('Twist')[1],p('End')[0],p('End')[2]])
def source_pose(f):
 t=max(0,min(112,float(f)-1));i=int(t);j=min(112,i+1);a=t-i
 def mm(key,n=None):
  ms=[Matrix(donor['samples'][k][key][n] if n else donor['samples'][k][key]) for k in [i,j]]
  lq=[m.decompose() for m in ms];return Matrix.LocRotScale(lq[0][0].lerp(lq[1][0],a),lq[0][1].slerp(lq[1][1],a),lq[0][2].lerp(lq[1][2],a))
 return mm
def body(f):
 mm=source_pose(f);horse.parent.matrix_world=(mm('horse_world')@DS_HWM0.inverted()@HWM0)@HLOCAL.inverted()
 for n in HBASE:
  horse.pose.bones[n].matrix_basis=mm('horse_bones',n)
 for n in BODY:
  loc,q,sc=BASE[n].decompose();delta=first_q[n].inverted()@mm('rider_bones',n).to_quaternion();axis=map_axis[n]
  rig.pose.bones[n].matrix_basis=Matrix.LocRotScale(loc,q@(axis@delta@axis.inverted()),sc)
 # Release the mounted left-arm offset as the ragdoll begins. Carrying that
 # permanent riding offset through a horizontal fall sends the shield fist
 # below the ground. Blend into the complete donor arm, with fixed fingers.
 t=np.clip((float(f)-14)/16,0,1);t=t*t*(3-2*t)
 for n in ['upperarm_l','lowerarm_l','hand_l']:
  pb=rig.pose.bones[n];loc,q,sc=pb.matrix_basis.decompose();axis=map_axis[n]
  goal=axis@mm('rider_bones',n).to_quaternion()@axis.inverted()
  pb.matrix_basis=Matrix.LocRotScale(loc,q.slerp(goal,t),sc)
 bpy.context.view_layer.update()
 # Rigid-body root travel is a root translation, not separated limb joints.
 pb=rig.pose.bones['pelvis'];goal=dest_pelvis0+(mm('pelvis_world').translation-Matrix(FIRST['pelvis_world']).translation)
 pm=pb.parent.matrix@pb.parent.bone.matrix_local.inverted()@pb.bone.matrix_local
 pb.location=pm.to_3x3().inverted()@(rig.matrix_world.inverted()@goal-pm.translation)
 bpy.context.view_layer.update()
 for o,anchor,first in [(cloth,'spine_03',SP0),(brooch,'spine_03',SP0),(plume,'Head',HD0)]:
  o.matrix_world=(rig.matrix_world@rig.pose.bones[anchor].matrix)@first.inverted()@PROP0[o.name]
 SHIELD.matrix_world=(rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix)@LA0.inverted()@SH0
 return mm
def desired_arm(mm):
 # Original source bind is shared. Observe full coupled bone matrices in its
 # hierarchy; never transfer a wrist target without the shoulder and elbow.
 pose={};bones=SOURCE['bones']
 for name in bones:
  b=bones[name];rest=Matrix(b['rest']);basis=mm('rider_bones',name)
  pose[name]=(pose[b['parent']]@Matrix(bones[b['parent']]['rest']).inverted()@rest@basis) if b['parent'] else rest@basis
 chest_now=rig.pose.bones['clavicle_r'].matrix;chest_src=pose['clavicle_r']
 return {n:chest_now@chest_src.inverted()@pose[n] for n in ['upperarm_r','lowerarm_r','hand_r']}
def arm_residual(v,targets,previous):
 v=set_arm(v);err=[]
 # The donor ragdoll's axial humeral spin is outside the recipient's native
 # profile. Follow its coupled elbow/wrist path, retaining a neutral closed
 # fist, rather than forcing an impossible full-rotation target.
 for n in ['lowerarm_r','hand_r']:
  err.extend((rig.pose.bones[n].matrix.translation-targets[n].translation)*12)
 # Prefer small axial/wrist changes when the same endpoints have many fits.
 err.extend([v[4]*.001,v[5]*.001,v[6]*.001])
 return np.array(err+list((v-previous)*.0007))
def fit_arm(f,previous):
 mm=body(f);targets=desired_arm(mm)
 # Explicit complete proximal seed avoids a local solve trapped at a limit.
 name=ctl['Proximal'];pb=rig.pose.bones[name]
 goal=targets['upperarm_r']@RREST['upperarm_r'].inverted()@RREST[name]
 frame=pb.parent.matrix@pb.parent.bone.matrix_local.inverted()@pb.bone.matrix_local
 angles=np.array([math.degrees(x) for x in (frame.inverted()@goal).to_euler('XYZ')])
 seed=previous.copy();seed[:3]=np.clip(angles,LO[:3],HI[:3]);set_arm(seed)
 name=ctl['Hinge'];pb=rig.pose.bones[name];goal=targets['lowerarm_r']@RREST['lowerarm_r'].inverted()@RREST[name]
 frame=pb.parent.matrix@pb.parent.bone.matrix_local.inverted()@pb.bone.matrix_local
 seed[3]=np.clip(math.degrees((frame.inverted()@goal).to_euler('XYZ').x)+setup['rest_flex_deg'],5,130)
 candidates=[seed,previous,np.array([0,0,0,40,0,0,0.])];results=[]
 for initial in candidates:
  v=initial.copy();lam=.0001
 # Bounded damped whole-chain least squares; original constraints stay live.
  for it in range(100):
   e=arm_residual(v,targets,previous);columns=[]
   for k in range(7):
    step=.15 if v[k]<HI[k]-.15 else -.15
    columns.append((arm_residual(v+np.eye(7)[k]*step,targets,previous)-e)/step)
   J=np.column_stack(columns);step=np.linalg.solve(J.T@J+np.eye(7)*lam,J.T@e)
   trial=np.clip(v-step,LO,HI);et=arm_residual(trial,targets,previous)
   if et@et<e@e:v=trial;lam=max(1e-8,lam*.6)
   else:lam=min(100,lam*4)
   if np.linalg.norm(step)<.002:break
  e=arm_residual(v,targets,previous);results.append((e@e,v.copy()))
 _,v=min(results,key=lambda row:row[0]);set_arm(v);errors={}
 for n,t in targets.items():
  now=rig.pose.bones[n].matrix
  angle=math.degrees(now.to_quaternion().rotation_difference(t.to_quaternion()).angle)
  errors[n]={'orientation_deg':min(angle,360-angle),'origin_m':(now.translation-t.translation).length}
 errors['proximal_seed_deg']=angles.tolist()
 return v,errors
if MODE=='fit':
 rows=[];v=current_controls()
 for f in sorted(set(range(1,74,4))|{14,73}):
  v,err=fit_arm(f,v);controls.validate(rig,setup);rows.append({'frame':f,'controls':v.tolist(),'orientation_error_deg':err});print('## arm',f,err,flush=True)
 rows.append({**rows[-1],'frame':113,'held_from':73})
 (H/'native_arm_keys.json').write_text(json.dumps(rows,indent=2),encoding='utf-8');sys.exit(0)
keys=json.loads((H/'native_arm_keys.json').read_text(encoding='utf-8'))
def pose(f):
 body(f);i=max(0,min(len(keys)-2,next((i-1 for i,k in enumerate(keys) if k['frame']>f),len(keys)-2)))
 a,b=keys[i],keys[i+1];t=np.clip((f-a['frame'])/(b['frame']-a['frame']),0,1)
 set_arm(np.array(a['controls'])*(1-t)+np.array(b['controls'])*t)
 assert max(abs(x-y) for n in FINGERS for a,b in zip(BASE[n],rig.pose.bones[n].matrix_basis) for x,y in zip(a,b))<1e-6
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text(encoding='utf-8'));rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);scene.render.threads=2
cam=gk.ensure_camera('Cataphract_R68_Death');views={'front':(0,1,-.30),'side':(1,0,-.35),'quarter':(.65,.7,-.45)}
if MODE=='probe':
 for f in [1,25,49,73,113]:
  pose(f)
  for name,direction in views.items():
   gk.aim_camera(cam,(.9,-.25,1.15),direction,6.0);gk.render_png(cam,W/'probe'/f'{name}_{f:03d}.png',(600,600))
 print('## R68 whole-action fitting probe rendered; cloth and ground fitting pending',flush=True)

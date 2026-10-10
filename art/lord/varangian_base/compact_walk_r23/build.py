"""Fit the approved compact two-handed carry to the complete existing walk."""
import bpy,json,sys,hashlib,math
from pathlib import Path
import numpy as np
from mathutils import Matrix
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
sys.path[:0]=[str(repo/'art/lord/animation_review/motion_safety_r16')]
from guard import constraints,matrix_values,require
source=Path(bpy.data.filepath);require(hashlib.sha256(source.read_bytes()).hexdigest()=='236122013c23318be32d459a9da263b7abb8c5bd389576502c020d24c7d8e92e','Wrong compact source')
s=bpy.context.scene;s.frame_set(240);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];mace=bpy.data.objects['Lord_Mace']
data=json.loads(Path('D:/CodexArtBackups/lord-varangian/diagonal_r1/body_r4/calibration.json').read_text());cal=data
helper=repo/'art/varangian/review/danish_arm_anatomy_r2/fit_pose.py';code=helper.read_text().split("r= Limb('arm_r')")[0].replace("HERE=Path(__file__).resolve().parent;data=json.loads((HERE/'calibration.json').read_text())",'');exec(compile(code,str(helper),'exec'),globals())
r=Limb('arm_r');l=Limb('arm_l');nr=r.size;lo=np.r_[r.lo,l.lo];hi=np.r_[r.hi,l.hi]
def values(model):return np.array([rig.pose.bones[model.setup['controls'][k]].rotation_euler[a] for k in model.keys for a,i in model.indices[k]])
anchor=np.r_[values(r),values(l)];controls={n for m in [r,l] for n in m.setup['controls'].values()};seal={p.name:constraints(p) for p in rig.pose.bones};rest={b.name:matrix_values(b.matrix_local) for b in rig.data.bones}
chest_name='spine_03'
require(chest_name in rig.pose.bones,'Missing actual chest bone')
chest0=np.array(rig.pose.bones[chest_name].matrix);local_palms={side:np.linalg.inv(chest0)@np.array(rig.pose.bones['hand_'+side].matrix@Matrix(cal['palm_'+side])) for side in ['r','l']}
mace_local=(rig.matrix_world@rig.pose.bones[chest_name].matrix).inverted()@mace.matrix_world.copy()
original=bpy.data.actions['Lord R19 native60Hz walk clock'];rig.animation_data.action=original
rows=[];previous=anchor.copy();previous_bones=None
for frame in range(240,361):
 s.frame_set(frame);bpy.context.view_layer.update()
 source_fists={p.name:matrix_values(p.matrix_basis) for p in rig.pose.bones if p.name.startswith(('thumb_','index_','middle_','ring_','pinky_'))}
 for model in [r,l]:model.static={n:np.array(rig.pose.bones[n].matrix) for n in model.static}
 chest=np.array(rig.pose.bones[chest_name].matrix);gr=chest@local_palms['r'];gl=chest@local_palms['l']
 def residual(v):
  a=r.fk(v[:nr])['hand_r']@np.array(cal['palm_r']);b=l.fk(v[nr:])['hand_l']@np.array(cal['palm_l'])
  return np.r_[5000*(a[:3,3]-gr[:3,3]),5000*(b[:3,3]-gl[:3,3]),1800*(a[:3,2]-gr[:3,2]),1800*(b[:3,2]-gl[:3,2]),8*logrot(gr[:3,:3].T@a[:3,:3]),8*logrot(gl[:3,:3].T@b[:3,:3]),.1*(v-anchor),.1*(v-previous)]
 v,cost=fit(residual,previous,lo,hi,80)
 require(np.all(v>=lo) and np.all(v<=hi),'Raw native bounds exceeded')
 for model,x in [(r,v[:nr]),(l,v[nr:])]:
  for role,inds in model.indices.items():
   xyz=np.zeros(3)
   for axis,i in inds:xyz[axis]=x[i]
   rig.pose.bones[model.setup['controls'][role]].rotation_euler=xyz
 bpy.context.view_layer.update();errors={}
 for side,goal in [('r',gr),('l',gl)]:
  actual=np.array(rig.pose.bones['hand_'+side].matrix@Matrix(cal['palm_'+side]));mm=float(np.linalg.norm(actual[:3,3]-goal[:3,3])*1000);deg=float(np.degrees(np.arccos(np.clip(actual[:3,2]@goal[:3,2],-1,1))))
  errors[side]=dict(mm=mm,axis_deg=deg);require(mm<.1 and deg<.1,'Saved evaluated carry grip failed '+str((frame,side,errors)))
 require({p.name:constraints(p) for p in rig.pose.bones}==seal and {b.name:matrix_values(b.matrix_local) for b in rig.data.bones}==rest,'Native protection changed')
 require(all(matrix_values(rig.pose.bones[n].matrix_basis)==m for n,m in source_fists.items()),'Original fingers changed')
 bone_rot={n:rig.pose.bones[n].matrix.to_quaternion().copy() for n in controls}
 if previous_bones:
  steps={n:math.degrees(2*math.acos(min(1,abs(q.normalized().dot(previous_bones[n].normalized()))))) for n,q in bone_rot.items()}
  if max(steps.values())>=2:(out/'rejected_step.json').write_text(json.dumps(dict(frame=frame,steps=steps,controls={n:list(rig.pose.bones[n].rotation_euler) for n in controls},previous=previous.tolist(),current=v.tolist()),indent=2))
  require(max(steps.values())<2,'Arm motion discontinuity '+str((frame,steps)))
 world_mace=rig.matrix_world@rig.pose.bones[chest_name].matrix@mace_local
 rows.append(dict(frame=frame,controls={n:list(rig.pose.bones[n].rotation_euler) for n in controls},mace_world=[list(a) for a in world_mace],palms={'r':gr.tolist(),'l':gl.tolist()},errors=errors));previous=v.copy();previous_bones=bone_rot
 if (frame-240)%30==0:print('## R23 coupled walking fit',frame,errors,flush=True)
action=original.copy();action.name='Lord R23 compact paired carry walk';action.use_fake_user=True
sys.path.insert(0,str(repo/'art/reference_workflow/checks'));import compare_preservation as cp
for curve in list(cp.action_curves(action)):
 if any(('pose.bones["'+n+'"]') in curve.data_path for n in controls):
  for layer in action.layers:
   for strip in layer.strips:
    for bag in strip.channelbags:
     if curve in list(bag.fcurves):bag.fcurves.remove(curve)
rig.animation_data.action=action
mace.animation_data_clear();mode=mace.rotation_mode;require(mode!='AXIS_ANGLE','Unsupported mace axis angle mode');rotation_key='rotation_quaternion' if mode=='QUATERNION' else 'rotation_euler';previous_rotation=getattr(mace,rotation_key).copy()
for row in rows:
 s.frame_set(row['frame'])
 for n,v in row['controls'].items():
  p=rig.pose.bones[n];p.rotation_euler=v;p.keyframe_insert(data_path='rotation_euler',frame=row['frame'],group='Compact carry '+n)
 bpy.context.view_layer.update();mace.matrix_world=Matrix(row['mace_world'])
 if mode=='QUATERNION':
  if mace.rotation_quaternion.dot(previous_rotation)<0:mace.rotation_quaternion.negate()
 else:mace.rotation_euler.make_compatible(previous_rotation)
 previous_rotation=getattr(mace,rotation_key).copy()
 for key in ['location',rotation_key,'scale']:mace.keyframe_insert(data_path=key,frame=row['frame'])
for a in [action,mace.animation_data.action]:
 for fc in cp.action_curves(a):
  if a!=action or any(('pose.bones["'+n+'"]') in fc.data_path for n in controls):
   for k in fc.keyframe_points:k.interpolation='LINEAR'
s.frame_start=240;s.frame_end=360;s.frame_set(240);bpy.context.view_layer.update();candidate=out/'Lord_Compact_Carry_Walk_R23.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
(out/'fit.json').write_text(json.dumps(dict(source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),candidate=str(candidate),candidate_sha256=hashlib.sha256(candidate.read_bytes()).hexdigest(),source_action=original.name,candidate_action=action.name,chest=chest_name,rows=rows,scope='Complete original body walk retained, compact paired carry fitted at121 native60Hz steps. Original native cape replay reused; saved contact and visual review still required.'),indent=2));print('## R23 walking candidate saved',candidate,flush=True)

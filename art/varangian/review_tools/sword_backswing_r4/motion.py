"""Deepen the complete overhead backswing while preserving R3 reach and power."""
import bpy,json,hashlib,math,sys
import numpy as np
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_backswing_r4'
SOURCE=ROOT/'art/varangian/review/sword_edge_r2/Varangian_Sword_Overhead_Edge_R2.blend'
base=json.loads((ROOT/'art/varangian/review_tools/sword_edge_r2/manifest.json').read_text())
fit=json.loads((ROOT/'art/varangian/review_tools/sword_edge_r2/edge_fit.json').read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(SOURCE)==base['candidate_sha256']
assert sha(ROOT/'art/varangian/review/sword_power_r3/Varangian_Sword_Power_R3.blend')=='291eeb1adc69328444c7eb1ab4604f10862d24db98f39b5ce6571b5b6d05bf1e'
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0
weapon=bpy.data.objects['Varangian_Core_sword_shield_Weapon'];mount=Matrix(base['mounts'][weapon.name])
axis=Vector(fit['axis_local']);normal=Vector(fit['blade_face_normal_local']);tip=Vector(fit['tip_local']);grip=Vector(fit['grip_axis_pivot_local'])
def smooth(u):u=max(0,min(1,u));return u*u*(3-2*u)
def bend():
 s=rig.pose.bones['upperarm_r'].head;e=rig.pose.bones['lowerarm_r'].head;w=rig.pose.bones['hand_r'].head
 return math.degrees((e-s).angle(w-e)),(e-s).normalized(),(w-e).normalized()
def extension(t,original):
 knots=[(25,original),(41,35),(45,25),(56,4),(59,4),(63,12),(67,40),(73,original)]
 for (a,x),(b,y) in zip(knots,knots[1:]):
  if a<=t<=b:return x+(y-x)*smooth((t-a)/(b-a))
 return original
def shoulder_forward(t):
 knots=[(25,0),(41,60),(45,60),(54,45),(59,55),(63,35),(67,12),(73,0)]
 for (a,x),(b,y) in zip(knots,knots[1:]):
  if a<=t<=b:return x+(y-x)*smooth((t-a)/(b-a))
 return 0
poses=[];tips=[];rows=[];rest_locs={}
times=np.arange(25,73.0001,.25)
for t in times:
 sc.frame_set(math.floor(t),subframe=float(t%1));bpy.context.view_layer.update()
 upper=rig.pose.bones['upperarm_r'];pivot=upper.head.copy();original_upper_location=upper.location.copy()
 upper.matrix=Matrix.Translation(pivot)@Matrix.Rotation(math.radians(-shoulder_forward(float(t))),4,'X')@Matrix.Translation(-pivot)@upper.matrix
 bpy.context.view_layer.update();assert (upper.location-original_upper_location).length<1e-5
 original,u,v=bend();target=extension(float(t),original);hinge=u.cross(v).normalized();lo=rig.pose.bones['lowerarm_r'];pivot=lo.head.copy()
 before_loc=lo.location.copy();before_scale=lo.scale.copy();wrist=rig.pose.bones['hand_r'].matrix_basis.copy()
 lo.matrix=Matrix.Translation(pivot)@Matrix.Rotation(math.radians(target-original),4,hinge)@Matrix.Translation(-pivot)@lo.matrix
 bpy.context.view_layer.update();actual,_,_=bend()
 assert abs(actual-target)<.02,(t,actual,target)
 assert (lo.location-before_loc).length<1e-5 and (lo.scale-before_scale).length<1e-5
 assert max(abs(x-y) for a,b in zip(wrist,rig.pose.bones['hand_r'].matrix_basis) for x,y in zip(a,b))<1e-6
 pose={b.name:b.matrix_basis.copy() for b in rig.pose.bones};poses.append(pose)
 m=rig.matrix_world@rig.pose.bones['hand_r'].matrix@mount;tips.append(m@tip)
 rows.append({'source_frame':float(t),'tip_world':list(m@tip),'blade_axis_world':list((m.to_3x3()@axis).normalized()),'old_elbow_flex_deg':original,'new_elbow_flex_deg':actual,'shoulder_forward_delta_deg':shoulder_forward(float(t))})
def put_pose(p):
 for n,m in p.items():rig.pose.bones[n].matrix_basis=m
 bpy.context.view_layer.update()
# Recheck the constant grip roll against the new, extended stroke.
angles=[]
for i,t in enumerate(times):
 if not (43<t<59) or i==0 or i==len(times)-1:continue
 velocity=tips[i+1]-tips[i-1]
 if velocity.z>=0:continue
 put_pose(poses[i]);m=rig.matrix_world@rig.pose.bones['hand_r'].matrix@mount;a=(m.to_3x3()@axis).normalized();perp=velocity-a*velocity.dot(a)
 if perp.length<1e-6:continue
 desired=m.to_3x3().inverted()@a.cross(perp).normalized();desired=(desired-axis*desired.dot(axis)).normalized()
 angle=math.atan2(axis.dot(normal.cross(desired)),normal.dot(desired));angle=(angle+math.pi/2)%math.pi-math.pi/2
 angles.append((angle,perp.length))
roll=.5*math.atan2(sum(w*math.sin(2*a) for a,w in angles),sum(w*math.cos(2*a) for a,w in angles))
correction=Matrix.Translation(grip)@Matrix.Rotation(roll,4,axis)@Matrix.Translation(-grip);mount=mount@correction
edited_tips=[]
for pose in poses:
 put_pose(pose);edited_tips.append(rig.matrix_world@rig.pose.bones['hand_r'].matrix@mount@tip)
cut_indices=np.where((times>=41)&(times<=59))[0];cut_times=times[cut_indices]
arc=np.r_[0,np.cumsum([float((edited_tips[b]-edited_tips[a]).length) for a,b in zip(cut_indices,cut_indices[1:])])];arc/=arc[-1]
def source_time(t):
 if t<=25:return 25.
 if t<43:return 25+(t-25)*16/18
 if t<=55:
  u=(t-43)/12;distance=.2*u+.8*u*u
  return float(np.interp(distance,arc,cut_times))
 if t<60:return 59+(t-55)*4/5
 return 63+(t-60)*10/13
def sampled(s):
 index=min(len(times)-1,max(0,(s-25)/.25));a=int(math.floor(index));b=min(a+1,len(poses)-1);u=index-a
 p={}
 for n in poses[a]:
  la,qa,sa=poses[a][n].decompose();lb,qb,sb=poses[b][n].decompose();qb.make_compatible(qa)
  p[n]=Matrix.LocRotScale(la.lerp(lb,u),qa.slerp(qb,u),sa.lerp(sb,u))
 return p
props={weapon:'hand_r',bpy.data.objects['Varangian_Core_sword_shield_Shield']:'lowerarm_l'}
props.update({bpy.data.objects[n]:'spine_03' for n in ('Chest clasp boss','Chest clasp disk','Chest clasp inset')})
mounts={n:Matrix(m) for n,m in base['mounts'].items()};mounts[weapon.name]=mount
rig.animation_data_clear();rig.animation_data_create();rig.animation_data.action=bpy.data.actions.new('Varangian_R4_Deep_Overhead_Backswing')
for o in props:o.animation_data_clear()
previous={};previous_props={};mapping=[]
for t in np.arange(1,73.0001,.25):
 s=source_time(float(t));pose=sampled(s);put_pose(pose)
 for b in rig.pose.bones:
  q=b.rotation_quaternion.copy();q.make_compatible(previous.get(b.name,q));b.rotation_quaternion=q;previous[b.name]=q.copy()
  for path in ('rotation_quaternion','location','scale'):b.keyframe_insert(path,frame=float(t))
 bpy.context.view_layer.update()
 for o,n in props.items():
  m=turn.matrix_world.inverted()@rig.matrix_world@rig.pose.bones[n].matrix@mounts[o.name];l,q,scale=m.decompose();q.make_compatible(previous_props.get(o.name,q));previous_props[o.name]=q.copy()
  o.location=l;o.rotation_quaternion=q;o.scale=scale
  for path in ('location','rotation_quaternion','scale'):o.keyframe_insert(path,frame=float(t))
 if t>=25:mapping.append({'frame':float(t),'source_frame':s,'elbow_flex_deg':bend()[0]})
for o in [rig]+list(props):
 for fc in o.animation_data.action.fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
sc.frame_start=25;sc.frame_end=73;sc.frame_set(25);bpy.context.preferences.filepaths.save_version=0
candidate=OUT/'Varangian_Sword_Backswing_R4_body.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=False)
base.update({'candidate':candidate.name,'candidate_sha256':sha(candidate),'source_r2':SOURCE.relative_to(ROOT).as_posix(),'source_r2_sha256':sha(SOURCE),
 'action':rig.animation_data.action.name,'baseline_r3_sha256':'291eeb1adc69328444c7eb1ab4604f10862d24db98f39b5ce6571b5b6d05bf1e','allowed_changes':'Deepen overhead upper-arm preparation; right upper arm carries forward through hit; elbow extends about its existing hinge; complete-action timing; constant sword roll refit to extended stroke; fresh native cloak pending.',
 'cloth':'Body preview retains old cloth pending fresh simulation.','extra_sword_roll_deg':math.degrees(roll),'mounts':{n:[list(r) for r in m] for n,m in mounts.items()},'state':'PROPOSED_BODY_ONLY','author_review':'pending'})
(OUT/'manifest.json').write_text(json.dumps(base,indent=2))
(OUT/'motion_plan.json').write_text(json.dumps({'edited_source_elbow':rows,'frame_map':mapping,'delivery_target_frames':[43,55],'delivery_source_frames':[41,59],
 'delivery_distance_law':'.2*u + .8*u*u','arm_lengths_unchanged':True,'wrist_local_basis_unchanged':True,'blade_roll_refit_deg':math.degrees(roll)},indent=2))
print('POWER_BODY_READY',base['candidate_sha256'],'roll',math.degrees(roll),flush=True)

"""Complaint-focused measurements; joint landmarks, not continuous mesh proof."""
import math
from mathutils import Vector
from pathlib import Path
import json
def ready_world(ctx,b1,path):
 data=json.loads(Path(path).read_text());act=next(iter(data['actions'].values()))
 from mathutils import Quaternion
 pose={n:(Quaternion(act['rotation_quaternion'][n][0]),Vector(act['location'].get(n,[[0,0,0]])[0])) for n in b1.BODY}
 b1.apply_pose(ctx,pose)
 return {n:(ctx.rig.matrix_world@ctx.rig.pose.bones[n].matrix).to_quaternion() for n in ['pelvis','spine_01','spine_02','spine_03']}
def measure(rig,ref,kind):
 mw=rig.matrix_world;pb=rig.pose.bones
 world=lambda n:mw@pb[n].head
 front={n:((mw@pb[n].matrix).to_quaternion()@ref[n].inverted())@Vector((0,-1,0)) for n in ref}
 normal=front['spine_03'].normalized()
 plane_error=math.degrees(math.acos(min(1,abs(normal.z))))
 face_correct=normal.z<0 if kind=='forward' else normal.z>0
 fold=math.degrees(front['pelvis'].normalized().angle(normal))
 pelvis,neck=world('pelvis'),world('neck_01');axis=neck-pelvis;along=Vector((axis.x,axis.y,0))
 if along.length<.01:along=Vector((0,1,0))
 along.normalize();side=Vector((along.y,-along.x,0))
 length=(neck-pelvis).dot(along);under=[];landmarks={}
 for s in 'lr':
  for role,name in [('elbow','lowerarm'),('wrist','hand'),('knee','calf'),('ankle','foot')]:
   p=world(name+'_'+s);d=p-pelvis;x=d.dot(side);t=d.dot(along)
   baseline=pelvis.z+(neck.z-pelvis.z)*max(0,min(1,t/max(.01,length)))
   flag=abs(x)<.22 and -.07<t<length+.02 and p.z<baseline-.025
   label=role+'_'+s
   if flag:under.append(label)
   landmarks[label]=dict(lateral_m=x,axial_m=t,z_m=p.z,torso_axis_z_m=baseline,under_torso=flag)
 return dict(torso_face_normal=list(normal),face_correct=face_correct,torso_flat_error_deg=plane_error,
 pelvis_chest_fold_deg=fold,torso_axis_height_span_m=abs(neck.z-pelvis.z),torso_center_height_m=(neck.z+pelvis.z)/2,under_torso_landmarks=under,landmarks=landmarks)

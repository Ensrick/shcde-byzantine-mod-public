"""Use unchanged native limb controls with measured rest/parent FK foot fitting."""
import bpy,json,math
import numpy as np
from mathutils import Matrix,Vector
import limb_fk as fk
import controls
def body(rig):
 rw=rig.matrix_world.copy();inv=rw.inverted();head=rw@rig.pose.bones['Head'].matrix
 for name,deg in [('pelvis',2),('spine_01',1.5),('spine_02',1.5),('spine_03',1)]:
  p=rig.pose.bones[name];m=rw@p.matrix;point=m.translation.copy();rot=Matrix.Translation(point)@Matrix.Rotation(math.radians(deg),4,'X')@Matrix.Translation(-point);desired=rot@m
  if name=='pelvis':desired=Matrix.Translation((0,-.025,-.035))@desired
  p.matrix=inv@desired;bpy.context.view_layer.update()
 p=rig.pose.bones['Head'];now=rw@p.matrix;desired=head.copy();desired.translation=now.translation;loc=p.location.copy();scale=p.scale.copy();p.matrix=inv@desired;p.location=loc;p.scale=scale;bpy.context.view_layer.update()
def calibration(rig,setups):
 d={'native':{},'original_rest':{b.name:[list(r) for r in b.matrix_local] for b in rig.data.bones}}
 for s,setup in setups.items():
  names=list(setup['controls'].values())+list(setup['originals']);raw={n:{'rest':[list(r) for r in rig.data.bones[n].matrix_local],'parent':rig.data.bones[n].parent.name} for n in names};external={v['parent'] for v in raw.values()}-set(names);d['native']['leg_'+s]={'setup':setup,'bones':raw,'parent_pose':{n:[list(r) for r in rig.pose.bones[n].matrix] for n in external}}
 return d
def start_vector(rig,model):
 x=np.zeros(model.size)
 for k,inds in model.indices.items():
  for a,i in inds:x[i]=rig.pose.bones[model.setup['controls'][k]].rotation_euler[a]
 return x
def legs(rig,setups,targets,starts=None):
 fk.data=calibration(rig,setups);rows={};newstarts={}
 for s,setup in setups.items():
  controls.validate(rig,setup);model=fk.Limb('leg_'+s);target=np.array(rig.matrix_world.inverted()@targets[s]);start=starts[s] if starts and s in starts else start_vector(rig,model)
  def residual(x):
   m=model.fk(x)['foot_'+s];return np.r_[1500*(m[:3,3]-target[:3,3]),1000*fk.logrot(target[:3,:3].T@m[:3,:3]),.005*(x-start)]
  x,c=fk.fit(residual,start,model.lo,model.hi,100);values=model.values(x);controls.set_pose(rig,setup,proximal=values['proximal'],flex=values['flex'],end=values['end']);actual=rig.matrix_world@rig.pose.bones['foot_'+s].matrix;error=(actual.translation-targets[s].translation).length;angle=math.degrees(actual.to_quaternion().rotation_difference(targets[s].to_quaternion()).angle);assert error<.0005 and angle<.1,(s,error,angle,values)
  rows[s]={'control_values':values,'foot_position_error_m':error,'foot_angle_error_deg':angle,'actual_foot':[list(r) for r in actual]};newstarts[s]=x
 return rows,newstarts

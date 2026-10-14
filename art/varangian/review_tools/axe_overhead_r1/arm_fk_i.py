"""Measured rest/parent native control-chain FK and bounded NumPy fit."""
import math
import numpy as np
from mathutils import Matrix,Vector,Quaternion
import limb_fk
def rot_axis(axis,angle):
 axis=np.asarray(axis,float);axis/=np.linalg.norm(axis);x,y,z=axis;k=np.array([[0,-z,y],[z,0,-x],[-y,x,0]]);return np.eye(3)+math.sin(angle)*k+(1-math.cos(angle))*(k@k)
def rigid(r,loc=None):
 m=np.eye(4);m[:3,:3]=r
 if loc is not None:m[:3,3]=loc
 return m
class Arm:
 def __init__(self,rig,profile,mount):
  self.rig=rig;self.p=profile;self.names=profile['names'];self.mount=np.array(mount);self.rest={k:np.array(rig.data.bones[n].matrix_local) for k,n in self.names.items()};self.local={};self.parent=rig.pose.bones[self.names['Shoulder']].parent.name
  self.local['Shoulder']=np.linalg.inv(np.array(rig.data.bones[self.parent].matrix_local))@self.rest['Shoulder']
  for k in self.names:
   if k=='Shoulder':continue
   parent=rig.data.bones[self.names[k]].parent.name;pk=next(z for z,n in self.names.items() if n==parent);self.local[k]=np.linalg.inv(self.rest[pk])@self.rest[k]
  self.q0=np.array(Quaternion(profile['shoulder_reference_q']).to_matrix());self.loc=np.array(profile['shoulder_reference_location']);self.lo=np.radians([-175,-175,profile["shoulder_twist_deg"][0],8,-90]);self.hi=np.radians([175,175,profile["shoulder_twist_deg"][1],120,90]);self.lo[-1]=-math.radians(88);self.hi[-1]=math.radians(88);self.update_parent()
 def update_parent(self):self.external=np.array(self.rig.pose.bones[self.parent].matrix)
 def fk(self,x):
  sx,sz,tw,flex,roll=x;angle=math.hypot(sx,sz);swing=rot_axis([sx,0,sz],angle) if angle>1e-9 else np.eye(3);m={};m['Shoulder']=self.external@self.local['Shoulder']@rigid(self.q0@swing@rot_axis([0,1,0],tw),self.loc);m['Elbow']=m['Shoulder']@self.local['Elbow']@rigid(rot_axis([1,0,0],flex-math.radians(self.p['neutral_flex_deg'])));m['ForearmRoll']=m['Elbow']@self.local['ForearmRoll']@rigid(rot_axis([0,1,0],roll))
  for k,parent in [('UpperDriver','Shoulder'),('LowerDriver','ForearmRoll'),('HandDriver','ForearmRoll')]:m[k]=m[parent]@self.local[k]
  m['weapon']=m['HandDriver']@self.mount;return m
 def values(self,x):return dict(swing_x=float(x[0]),swing_z=float(x[1]),twist=float(x[2]),flex_deg=math.degrees(x[3]),forearm_roll_deg=math.degrees(x[4]))
 def start(self):
  q=self.rig.pose.bones[self.names['Shoulder']];e=self.rig.pose.bones[self.names['Elbow']];f=self.rig.pose.bones[self.names['ForearmRoll']];return np.array([q[k] for k in ['swing_x','swing_z','twist']]+[math.radians(self.p['neutral_flex_deg'])+e.rotation_euler.x,f.rotation_euler.y])
 def fit(self,fun,start,iterations=100):
  def bounded(x):
   extra=max(0.,math.hypot(x[0],x[1])-math.radians(175))*1000;return np.r_[fun(x),extra]
  x,cost=limb_fk.fit(bounded,start,self.lo,self.hi,iterations)
  norm=math.hypot(x[0],x[1]);cap=math.radians(self.p['swing_cone_deg'])-1e-7
  if norm>cap:x[:2]*=cap/norm
  return x,float(bounded(x)@bounded(x))

"""Native body hinge and planted forward knees; original rest lengths."""
import math
import bpy
from mathutils import Matrix,Vector
from native import assign
class Body:
 def __init__(self,rig):
  self.rig=rig;self.W=rig.matrix_world.copy();self.pb=rig.pose.bones
  self.P=self.W@self.pb['pelvis'].matrix
  self.rest={b.name:self.W@b.matrix_local for b in rig.data.bones}
  self.feet={s:(self.W@self.pb['foot_'+s].matrix).copy() for s in 'lr'}
  self.front=Vector((0,-1,0))
 def apply(self,drop,pitch,chestlean):
  D=Matrix.Rotation(math.radians(pitch),4,'X');D.translation=self.P.translation-D.to_3x3()@self.P.translation+Vector((0,0,-drop));assign(self.rig,'pelvis',D@self.P)
  for s in 'lr':
   S=(self.W@self.pb['thigh_'+s].matrix).translation;F=self.feet[s].translation
   Sr,Er,Fr=[self.rest[n+'_'+s].translation for n in ('thigh','calf','foot')];a,b=(Er-Sr).length,(Fr-Er).length;d=(F-S).length
   if not abs(a-b)+1e-5<d<a+b-1e-5:raise ValueError('Native leg reach '+s)
   u=(F-S).normalized();v=(self.front-u*self.front.dot(u)).normalized();x=(a*a+d*d-b*b)/(2*d);E=S+u*x+v*math.sqrt(max(0,a*a-x*x))
   ur,ar=(Er-Sr).normalized(),(Fr-Er).normalized();hr=(Sr-Er).cross(Fr-Er).normalized();ug,ag=(E-S).normalized(),(F-E).normalized();hg=(S-E).cross(F-E).normalized()
   Dleg=Matrix((ug,hg,ug.cross(hg))).transposed()@Matrix((ur,hr,ur.cross(hr)))
   bend=math.atan2(hg.dot((Dleg@ar).cross(ag)),(Dleg@ar).dot(ag))
   for n,R,P in [('thigh_'+s,Dleg@self.rest['thigh_'+s].to_3x3(),S),('calf_'+s,Matrix.Rotation(bend,3,hg)@Dleg@self.rest['calf_'+s].to_3x3(),E)]:
    M=R.to_4x4();M.translation=P;assign(self.rig,n,M)
   assign(self.rig,'foot_'+s,self.feet[s])
  chest=self.W@self.pb['spine_01'].matrix;C=Matrix.Rotation(math.radians(chestlean),4,'X');C.translation=chest.translation-C.to_3x3()@chest.translation;assign(self.rig,'spine_01',C@chest)
 def metrics(self):
  out={}
  for s in 'lr':
   S,E,F=[(self.W@self.pb[n+'_'+s].matrix).translation for n in ('thigh','calf','foot')];axis=(F-S).normalized();pole=E-S-axis*(E-S).dot(axis)
   out[s]={'flex':math.degrees((E-S).angle(F-E)),'forward_dot':pole.dot(self.front),'S':list(S),'E':list(E),'F':list(F)}
  return out

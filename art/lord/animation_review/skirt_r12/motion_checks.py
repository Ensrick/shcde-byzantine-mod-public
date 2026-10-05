"""Small complete-leg attachment probes, separate from production actions."""
import math
from mathutils import Vector,Matrix,Quaternion

def setup(rig):
 cal={};feet={};ankles={}
 for side in 'lr':
  bones=rig.data.bones;S,E,W=[bones[n+'_'+side].head_local for n in ['thigh','calf','foot']]
  U=(E-S).normalized();L=(W-E).normalized();H=U.cross(L);assert H.length>.01
  cal[side]={'rest_upper':bones['thigh_'+side].matrix_local.to_quaternion(),'rest_lower':bones['calf_'+side].matrix_local.to_quaternion(),
   'upper':U,'hinge':H.normalized(),'rest_flex':U.angle(L),'L1':(E-S).length,'L2':(W-E).length}
  feet[side]=rig.pose.bones['foot_'+side].matrix.copy();ankles[side]=feet[side].translation.copy()
 return cal,feet,ankles

def pose(rig,cal,feet,anchors,amount,choose,axes,gk,bindings):
 targets={s:p.copy() for s,p in anchors.items()}
 targets['l'].x+=.015*amount;targets['l'].y-=.030*amount
 targets['r'].x-=.015*amount;targets['r'].y+=.020*amount
 def solve(side):
  c=cal[side];upper=rig.pose.bones['thigh_'+side];lower=rig.pose.bones['calf_'+side];foot=rig.pose.bones['foot_'+side]
  S=upper.head.copy();W=targets[side];E=choose(S,W,c['L1'],c['L2'],(0,-1,0));U=(E-S).normalized();L=(W-E).normalized();H=U.cross(L).normalized();flex=U.angle(L)
  assert math.radians(5)<flex<math.radians(40)
  q=(axes(U,H)@axes(c['upper'],c['hinge']).inverted()).to_quaternion()@c['rest_upper']
  upper.matrix=Matrix.LocRotScale(S,q,upper.matrix.to_scale());rig.id_data.update_tag();import bpy;bpy.context.view_layer.update()
  lq=Quaternion(H,flex-c['rest_flex'])@q@c['rest_upper'].inverted()@c['rest_lower']
  lower.matrix=Matrix.LocRotScale(lower.head,lq,lower.matrix.to_scale());bpy.context.view_layer.update()
  foot.matrix=Matrix.LocRotScale(foot.head,feet[side].to_quaternion(),foot.matrix.to_scale());bpy.context.view_layer.update()
  assert (foot.head-W).length<2e-6
  return math.degrees(flex)
 for _ in range(2):
  for side in 'lr':solve(side)
  for side in 'lr':
   points,_=gk.world_mesh(__import__('bpy').data.objects['Lord_Varangian_BootGreave_'+side.upper()]);targets[side].z-=(float(points[:,2].min())-bindings.FLOOR)/bindings.FACTOR
 return {side:solve(side) for side in 'lr'}

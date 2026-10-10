"""Bounded rigid-lance motion; reconstruction, not a physics simulation.

Support follows the existing upper torso. A periodic critically damped filter
gives the shaft restrained angular lag. No rider or horse pose is modified.
"""
import numpy as np
import math
from mathutils import Vector
ANCHOR=np.array([-.18,-.44,2.06])

def unit(a):return a/np.linalg.norm(a)

def motion(poses,option):
 rotations=np.array([p['rotation'] for p in poses]);translations=np.array([p['translation'] for p in poses])
 carry_rotations=rotations.copy()
 if 'carry_yaw_limit_deg' in option:
  # The loosely suspended shaft does not orbit the rider through the complete
  # rear-shot twist. Retain shoulder travel/pitch/roll and bound only its yaw.
  limit=math.radians(option['carry_yaw_limit_deg'])
  def yaw_matrix(angle):
   c=math.cos(angle);s=math.sin(angle)
   return np.array([[c,-s,0.],[s,c,0.],[0.,0.,1.]])
  yaws=np.unwrap([math.atan2(rot[1,0],rot[0,0]) for rot in rotations])
  for i,rot in enumerate(rotations):
   yaw=yaws[i];carry_yaw=limit*math.tanh(yaw/limit)
   carry_rotations[i]=yaw_matrix(carry_yaw)@yaw_matrix(-yaw)@rot
 # Endpoint duplicates opening phase. Warm up repeated complete cycles so no
 # opening transient or nonperiodic random jitter enters the review loop.
 period=len(poses)-1
 measured=option.get('actual_chest',False)
 anchor=np.array([-.23,-.02,2.09]) if measured else ANCHOR
 offset=np.array([-option['outward'],option['rearward'] if measured else -option['rearward'],option['up']])
 if 'carry_yaw_limit_deg' in option:
  pivot=np.array([0.,-.25,2.06])
  centers=np.einsum('nij,j->ni',rotations,pivot)+translations
  support=centers+np.einsum('nij,j->ni',carry_rotations,anchor+offset-pivot)
 else:
  support=np.einsum('nij,j->ni',rotations,anchor+offset)+translations
 local=unit(np.array([option['lean_x'],option['lean_y'],1.]))
 wanted=np.einsum('nij,j->ni',carry_rotations,local)
 upright=option.get('upright_weight',.40)
 wanted= np.array([unit(v*(1-upright)+np.array([0.,0.,1.])*upright) for v in wanted])
 # Source sampling interval and natural angular frequency explicit, no noise.
 dt=(poses[1]['frame']-poses[0]['frame'])/30.;omega=10.
 axis=wanted[0].copy();velocity=np.zeros(3);states=[]
 for cycle in range(10):
  current=[]
  for i in range(period):
   goal=wanted[i]
   for _ in range(10):
    h=dt/10.;velocity+=(omega*omega*(goal-axis)-2*omega*velocity)*h
    axis+=velocity*h;axis=unit(axis)
   current.append(axis.copy())
  if cycle==9:states=current+[current[0].copy()]
 axes=np.array(states)
 bottom=support-axes*option['below_support']
 return support,axes,bottom

def lance_points(local,axis,bottom):
 rotation=np.array(Vector((0,0,1)).rotation_difference(Vector(axis)).to_matrix())
 return local@rotation.T+bottom

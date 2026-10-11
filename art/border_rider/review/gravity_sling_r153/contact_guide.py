"""Rigid contact projection: exact canonical shaft against equipped surfaces.

The supported pole retains inertia between targets. Contact impulses choose a
nearby feasible rigid direction; no shaft/body/finger deformation is permitted.
"""
import math,json
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def fit(ident,j,tr,to,rot,off,parts,raw,old,previous):
 if ident in old:
  desired=np.array(old[ident]['motion'][j*2]['axis'])
 else:
  # Maximum right aim: seek the actual back-shoulder envelope, with heel on
  # horse right side. It may slide across the back as the torso rotates.
  lower=tr@np.array([-.325,.36,1.20])+to
  target=rot@np.array([-.19,.065,2.055])+off;desired=target-lower;desired/=np.linalg.norm(desired)
 if previous is not None:
  # Damped compliant support response at 30Hz, gravity-loaded equilibrium.
  desired=desired*.42+previous*.58;desired/=np.linalg.norm(desired)
 tilt=math.degrees(math.acos(np.clip(desired[2],-1,1)));az=math.degrees(math.atan2(desired[1],desired[0]));horse_anchor=tr@np.array([-.325,.36,1.20])+to
 axes=[desired]
 for dt,da in sorted([(t,a) for t in (0,-2,2,-5,5,-9,9) for a in (0,-3,3,-8,8,-16,16,-32,32)],key=lambda q:q[0]**2+.2*q[1]**2):
  t=math.radians(np.clip(tilt+dt,8,32));a=math.radians(az+da);axes.append(np.array([math.sin(t)*math.cos(a),math.sin(t)*math.sin(a),math.cos(t)]))
 # Wider contact fallback is discrete and bounded, only used when no near
 # direction is feasible. This isn't evidence that body contact is realistic.
 for t in (12,18,24,30):
  for a in range(-180,180,20):axes.append(np.array([math.sin(math.radians(t))*math.cos(math.radians(a)),math.sin(math.radians(t))*math.sin(math.radians(a)),math.cos(math.radians(t))]))
 cape=next(t for n,t in parts if 'Cloth' in n);valid=[]
 for a in axes:
  bottom=horse_anchor-a*.28;rotation=np.array(Vector((0,0,1)).rotation_difference(Vector(a)).to_matrix());p=raw['points']@rotation.T+bottom;tree=BVHTree.FromPolygons(p,raw['triangles'],all_triangles=True)
  if any(tree.overlap(t) for n,t in parts):continue
  seat=bottom+a*((1.97-bottom[2])/a[2]);near,normal,idx,gap=cape.find_nearest(Vector(seat));
  cost=float(np.linalg.norm(a-desired)**2*3+max(gap-.03,0)**2*4)
  valid.append((cost,bottom,a,gap))
  # Keep a close feasible supported target; don't chase numerical zero.
  if len(valid)==1 and np.linalg.norm(a-desired)<.04 and gap<.10:break
 assert valid,('No contact-free rigid carry',ident,j)
 _,bottom,axis,gap=min(valid,key=lambda q:q[0])
 return bottom,axis,float(gap)

"""Bounded native elbow and wrist fit about fixed actual grasp axes/centers.

Permits wrist tilt/forearm turn without shaft slide, finger changes or role
reversal. Original static R43 axis offsets are retained (not certified wraps).
"""
import math
from mathutils import Matrix,Vector,Quaternion
from native import ArmFitError
def fit(solver,s,T,G,cavity,guide,previous=None,preferred=None):
 nominal=T@G;center=nominal@cavity;axis=T.to_3x3().col[2 if s=='l' else 0].normalized()
 oldE=Vector(previous['elbow']) if previous else Vector(guide);best=None;counts={}
 # Grasp roll is limited to 35 degrees about its unchanged contact line.
 oldroll=previous.get('contact_roll_deg',0) if previous else 0
 oldtilt=previous.get('contact_tilt_deg',0) if previous else 0
 rolls=sorted(set(max(-35,min(35,oldroll+d)) for d in (-2,0,2))) if previous else range(-35,36,5)
 tilts=sorted(set(max(-30,min(30,oldtilt+d)) for d in (-2,0,2))) if previous else range(-30,31,5)
 for roll,tilt in ((r,t) for r in rolls for t in tilts):
  transverse=T.to_3x3().col[0 if s=='l' else 2].normalized()
  R=Matrix.Rotation(math.radians(tilt),3,transverse)@Matrix.Rotation(math.radians(roll),3,axis)@nominal.to_3x3();M=R.to_4x4();M.translation=center-R@cavity
  palm=(R@solver.axes[s][2]).z
  if (s=='l' and palm<.05) or (s=='r' and palm>-.05):continue
  S=solver._shoulder(s)
  try:O,r,ax=solver._circle(s,S,M.translation)
  except ArmFitError:counts['reach']=counts.get('reach',0)+1;continue
  v=oldE-O;v=(v-ax*v.dot(ax)).normalized();w=ax.cross(v).normalized()
  for orbit in ((-6,-4,-2,-1,-.5,0,.5,1,2,4,6) if previous else range(-90,91,3)):
   E=O+r*(v*math.cos(math.radians(orbit))+w*math.sin(math.radians(orbit)))
   pred=solver._predict(s,S,E,M);reasons,metrics=solver._physical(s,S,E,M,pred)
   if E.z>S.z-.02:reasons.append('raised_elbow')
   if reasons:
    for reason in reasons:counts[reason]=counts.get(reason,0)+1
    continue
   if previous:
    why,cost,motion=solver._motion(s,S,E,M,pred,metrics,previous)
    if why:continue
   else:cost=0;motion={}
   score=cost+(E-Vector(guide)).length**2*25+(E-oldE).length**2*500+(roll**2+tilt**2)*.00007
   if preferred is not None:score+=.008*((roll-preferred[0])**2+(tilt-preferred[1])**2)
   if best is None or score<best[0]:best=(score,M.copy(),E.copy(),metrics,roll,tilt,motion,pred)
 if best is None:raise ArmFitError('Fixed grasp line/center fit refused '+s+' '+str(counts))
 _,M,E,metrics,roll,tilt,motion,pred=best
 row=solver._record(s,M,E,previous);row['elbow_guide']=list(guide);row['contact_roll_deg']=roll;row['contact_tilt_deg']=tilt;row['motion']=motion
 return M,E,row

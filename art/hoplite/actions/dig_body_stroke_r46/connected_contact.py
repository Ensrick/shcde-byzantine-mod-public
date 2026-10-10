"""Search limited contact tilt/roll using the immutable continuous native solver."""
import math
from mathutils import Matrix,Vector
from native import ArmFitError
def fit(solver,s,T,G,cavity,guide,previous,preferred):
 nominal=T@G;center=nominal@cavity;axis=T.to_3x3().col[2 if s=='l' else 0];transverse=T.to_3x3().col[0 if s=='l' else 2]
 oldroll=previous.get('contact_roll_deg',0);oldtilt=previous.get('contact_tilt_deg',0)
 rolls=sorted(set(max(-35,min(35,oldroll+d)) for d in (-2,0,2)))
 tilts=sorted(set(max(-30,min(30,oldtilt+d)) for d in (-2,0,2)))
 best=None;errors=[]
 for roll in rolls:
  for tilt in tilts:
   R=Matrix.Rotation(math.radians(tilt),3,transverse)@Matrix.Rotation(math.radians(roll),3,axis)@nominal.to_3x3();M=R.to_4x4();M.translation=center-R@cavity
   palm=(R@solver.axes[s][2]).z
   if (s=='l' and palm<.05) or (s=='r' and palm>-.05):continue
   try:E,row=solver.solve(s,M,guide,previous)
   except ArmFitError as e:errors.append(str(e)[:240]);continue
   score=row.get('cost',0)+.04*((roll-preferred[0])**2+(tilt-preferred[1])**2)
   if best is None or score<best[0]:best=(score,M.copy(),E.copy(),row,roll,tilt)
 if best is None:raise ArmFitError('Connected contact orientation refused '+s+' '+str(errors))
 _,M,E,row,roll,tilt=best;row['contact_roll_deg']=roll;row['contact_tilt_deg']=tilt
 return M,E,row

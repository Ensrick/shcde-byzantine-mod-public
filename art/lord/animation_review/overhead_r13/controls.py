"""Scoped overhead profile on existing calibrated Lord controllers.

The original lower-guard modules remain immutable. This private process changes
only the elevation bounds/profile needed for a raised preparation; elbow axis,
rest calibration, no-translation/scale constraints and wrist bounds stay native.
"""
import math
SHOULDER=((-140,-120,-110),(140,120,110))
ELBOW=((5,0,0),(150,0,0))
def configure(module,rig,setup,apply=False):
 module.BOUNDS={**module.BOUNDS,'Shoulder':SHOULDER,'Elbow':ELBOW}
 if apply:
  for key,(lo,hi) in [('Shoulder',SHOULDER),('Elbow',ELBOW)]:
   if key=='Elbow':lo=(lo[0]-setup['neutral_flex_deg'],0,0);hi=(hi[0]-setup['neutral_flex_deg'],0,0)
   constraint=rig.pose.bones[setup['names'][key]].constraints.get(module.ROT);assert constraint
   for axis,a,b in zip('xyz',lo,hi):setattr(constraint,'min_'+axis,math.radians(a));setattr(constraint,'max_'+axis,math.radians(b))
 def profile(rig,setup):
  d=module.measure(rig,setup)
  assert 4.9<=d['signed_elbow_flex_deg']<=150.1 and d['elbow_plane_residual']<1e-5,('overhead positive calibrated elbow hinge',d)
  assert 84<=d['upperarm_from_down_deg']<=156,('overhead elevation',d)
  assert -.066<=d['elbow_outside_m']<=.311 and -.061<=d['elbow_forward_m']<=.321,('overhead body-relative elbow guide',d)
  if d['elbow_outside_m']<0:assert d['elbow_forward_m']>=.074,('inward overhead elbow must remain in front of the chest',d)
  assert d['actual_glove_to_forearm_deg']<8.001,('overhead wrist bend',d)
  return d
 module.profile=profile
 module.validate(rig,setup)

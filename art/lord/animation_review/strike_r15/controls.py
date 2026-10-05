"""Private dynamic action profile; preserve source controller anatomy."""
import math
SHOULDER=((-90,-120,-120),(150,120,120));ELBOW=((10,0,0),(140,0,0))
def configure(module,rig,setup,apply=False,attack_wrist=False):
 # Isolated anatomy-axis probe: +local Z turns the hand toward the little-
 # finger side because local X is the index-to-pinky radial row and Y follows
 # the forearm. This remains an experiment, not a changed shared idle profile.
 WRIST=((-40,0,-15),(40,0,30)) if attack_wrist=='asymmetric_probe' else (((-40,0,-15),(40,0,15)) if attack_wrist else ((-20,0,-15),(20,0,15)))
 module.BOUNDS={**module.BOUNDS,'Shoulder':SHOULDER,'Elbow':ELBOW,'Wrist':WRIST}
 if apply:
  for key,(lo,hi) in [('Shoulder',SHOULDER),('Elbow',ELBOW),('Wrist',WRIST)]:
   if key=='Elbow':lo=(lo[0]-setup['neutral_flex_deg'],0,0);hi=(hi[0]-setup['neutral_flex_deg'],0,0)
   c=rig.pose.bones[setup['names'][key]].constraints.get(module.ROT);assert c
   for axis,a,b in zip('xyz',lo,hi):setattr(c,'min_'+axis,math.radians(a));setattr(c,'max_'+axis,math.radians(b))
 def profile(rig,setup):
  d=module.measure(rig,setup)
  assert 9.9<=d['signed_elbow_flex_deg']<=140.1 and d['elbow_plane_residual']<1e-4,('positive hinge',d)
  assert d['upperarm_from_down_deg']<156 and -.251<=d['elbow_outside_m']<=.331 and -.071<=d['elbow_forward_m']<=.351,('action elbow envelope',d)
  if d['elbow_outside_m']<0:assert d['elbow_forward_m']>.069,('inward elbow frontal guide; equipped mesh contacts still require checking',d)
  # A two-handed descending action may bring an elbow across the midline in
  # FRONT of the chest. An idle-only own-side rule is not an anatomical limit.
  # Positive native hinges/wrist bounds remain; equipped geometry must be reviewed.
  assert d['actual_glove_to_forearm_deg']<(40.001 if attack_wrist else 16.001),('dynamic wrist bend; original idle retained at entry',d)
  return d
 module.profile=profile;module.validate(rig,setup)

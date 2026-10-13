"""Coupled equipped guard gates; style checks cannot establish natural appearance."""
import math
from mathutils import Vector
def observe(rig,weapon,build):
 s,e,w=[rig.matrix_world@rig.pose.bones[n].head for n in ['upperarm_r','lowerarm_r','hand_r']];h=weapon.matrix_world@Vector(build['local_hilt_end']);t=weapon.matrix_world@Vector(build['local_tip']);d=(t-h).normalized()
 return {'upper_inclination_from_down_deg':math.degrees((e-s).angle(Vector((0,0,-1)))),'elbow_below_shoulder_m':s.z-e.z,'wrist_right_of_chest_m':-w.x,'blade_elevation_deg':math.degrees(math.asin(d.z)),'hilt_right_of_face_m':-h.x,'tip_right_of_face_m':-t.x,'hilt':list(h),'tip':list(t)}
def validate(rig,weapon,build):
 x=observe(rig,weapon,build)
 if x['upper_inclination_from_down_deg']>35 or x['elbow_below_shoulder_m']<.16:raise ValueError('Upper arm does not hang in the new guard')
 if x['wrist_right_of_chest_m']<.19 or min(x['hilt_right_of_face_m'],x['tip_right_of_face_m'])<.18:raise ValueError('Sword crosses face/chest in the new guard')
 if not 60<=x['blade_elevation_deg']<=78:raise ValueError('Sword not forward-pointing in the new combat guard')
 return x

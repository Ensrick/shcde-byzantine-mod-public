"""Bounded two-handed inspection targets on the current CC0 relaxed body motion."""
import bpy,sys,math
from pathlib import Path
from mathutils import Quaternion,Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'downward_r2'))
from hold_common import o,c,follow_body
o.hand_rolls={'l':[-32.],'r':[0.]}
o.hand_cants={'l':[-16.],'r':[0.]}

def smooth(u):
    u=max(0.,min(1.,u))
    return u*u*u*(u*(u*6-15)+10)

def envelope(frame,start,peak,hold,end):
    if frame<=start or frame>=end:return 0.
    if frame<peak:return smooth((frame-start)/(peak-start))
    if frame<=hold:return 1.
    return 1.-smooth((frame-hold)/(end-hold))

def look_at_weapon(pose,weight):
    """Split a small gaze target across neck and head; fingers and shoulders stay fitted."""
    c.b1.apply_pose(o.ctx,pose)
    head=o.rig.matrix_world@o.rig.pose.bones['Head'].matrix
    gaze=head.to_3x3().col[2].normalized()
    target=o.prop.matrix_world@Vector((0.,0.,.2))
    desired=(target-head.translation).normalized()
    turn=gaze.rotation_difference(desired)
    amount=weight*min(1.,math.radians(35.)/max(turn.angle,1e-9))
    for name,fraction in [('neck_01',.25),('Head',.75)]:
        q=Quaternion().slerp(turn,amount*fraction)
        axis=o.rig.matrix_world.inverted().to_3x3()@q.axis
        if q.angle>1e-7:c.b1.rotate_local(o.rig,name,axis.normalized(),q.angle)
    after=o.rig.matrix_world@o.rig.pose.bones['Head'].matrix
    new_gaze=after.to_3x3().col[2].normalized()
    desired_after=(target-after.translation).normalized()
    return c.b1.capture(o.rig),{'gaze_turn_deg':math.degrees(gaze.angle(new_gaze)),
          'gaze_pitch_deg':math.degrees(math.asin(new_gaze.z)),
          'gaze_target_dot_before':gaze.dot(desired),
          'gaze_target_dot_after':new_gaze.dot(desired_after),
          'inspection_target_world':list(target)}

def solve(frame,body,lift=.025,pitch_delta=4.,roll=4.,continuous_grip=False):
    weapon=envelope(frame,25,49,69,97)
    gaze=envelope(frame,13,41,75,105)
    if continuous_grip:
        o.hand_rolls={'l':[-32.],'r':[0.]}
        o.hand_cants={'l':[-16.-16.*weapon],'r':[0.]}
    b={k:(q.copy(),l.copy()) for k,(q,l) in body.items()}
    c.b1.apply_pose(o.ctx,b)
    # A tiny coordinated chest inclination supports the glance, without hunching.
    for name in ('spine_02','spine_03'):
        c.b1.rotate_local(o.rig,name,c.b1.LAT,math.radians(.6*gaze))
    b=c.b1.capture(o.rig)
    follow_body(b)
    pose,r=o.solve(o.pitch0+pitch_delta*weapon,lift*weapon,0.,
                   body=b,free_rear=True,barrel_roll=roll*weapon)
    if pose is None:return None,r
    pose,look=look_at_weapon(pose,gaze)
    r.update(look)
    r.update(frame=frame,weapon_envelope=weapon,gaze_envelope=gaze,
             lift_target_m=lift*weapon,roll_target_deg=roll*weapon)
    r['contacts']=c.cc.contacts(o.prop)
    return pose,r

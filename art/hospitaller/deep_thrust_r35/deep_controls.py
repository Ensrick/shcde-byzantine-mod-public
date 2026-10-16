"""Rearward sword-side chamber, body-driven forward extension, original grasp."""
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'icon_thrust_r33'))
from straight import *


def heading(rig):
    right=fit.position(rig,rig.pose.bones[P+'RightArm'])-fit.position(rig,rig.pose.bones[P+'LeftArm'])
    return math.atan2(-right.y,-right.x)


def hip_heading(rig):
    right=fit.position(rig,rig.pose.bones[P+'RightUpLeg'])-fit.position(rig,rig.pose.bones[P+'LeftUpLeg'])
    return math.atan2(-right.y,-right.x)


def shortest(angle):
    return math.atan2(math.sin(angle),math.cos(angle))


def donor_clock(f):
    # Hold the preparation's feet/body back; the forward step belongs to the drive.
    t=max(0.,min(1.,(f-141)/12))
    return 121+32*t*t*(3-2*t)


def elbow_guide(f,initial,chamber):
    if f<=141:
        return initial.lerp(chamber,smooth((f-121)/20))
    return chamber.lerp(Vector((.15,.25,-.7)),smooth((f-141)/12))


def elbow_min_drop(f):
    return .02+.18*smooth((f-141)/12)


def elbow_min_outward(f):
    return .10*(1-smooth((f-141)/12))


def body_pose(rig,f,initial_heading,heights=None,initial_hip=None):
    frame(donor_clock(f))
    drive=smooth((f-141)/12)
    desired=initial_heading+shortest(math.radians(-25)-initial_heading)*smooth((f-121)/20) if f<=141 else math.radians(-25+25*drive)
    hip_desired=desired
    delta=shortest(desired-heading(rig))
    feet={side:(fit.position(rig,rig.pose.bones[P+side+'Foot']),
        fit.position(rig,rig.pose.bones[P+side+'Leg']),
        fit.world(rig,rig.pose.bones[P+side+'Foot']).to_quaternion()) for side in ('Right','Left')}
    head=fit.world(rig,rig.pose.bones[P+'Head']).to_quaternion()
    hips=rig.pose.bones[P+'Hips']
    hip_turn=shortest(initial_hip+shortest(hip_desired-initial_heading)*.7-hip_heading(rig))
    fit.set_rotation(rig,hips,Quaternion((0,0,1),hip_turn)@fit.world(rig,hips).to_quaternion())
    fit.update()
    spine_turn=shortest(desired-heading(rig))
    for name in ('Spine','Spine1','Spine2'):
        bone=rig.pose.bones[P+name]
        fit.set_rotation(rig,bone,Quaternion((0,0,1),spine_turn/3)@fit.world(rig,bone).to_quaternion())
        fit.update()
    fit.set_rotation(rig,rig.pose.bones[P+'Head'],Quaternion((0,0,1),delta*.3)@head)
    fit.update()
    if heights:
        lo,hi=(121,141) if f<=141 else (141,153)
        t=smooth((f-lo)/(hi-lo))
        desired_z=(1-t)*heights[str(lo)]+t*heights[str(hi)]
        shoulder=fit.position(rig,rig.pose.bones[P+'RightArm'])
        difference=desired_z-shoulder.z
        dy=0.
        if 'y'+str(lo) in heights and 'y'+str(hi) in heights:
            desired_y=(1-t)*heights['y'+str(lo)]+t*heights['y'+str(hi)]
            dy=desired_y-shoulder.y
        parent=fit.world(rig,hips.parent) if hips.parent else rig.matrix_world
        rest=hips.parent.bone.matrix_local.inverted()@hips.bone.matrix_local if hips.parent else hips.bone.matrix_local
        dx=0.
        hips.location+=(parent.to_3x3()@rest.to_3x3()).inverted()@Vector((dx,dy,difference))
        fit.update()
        assert abs(fit.position(rig,rig.pose.bones[P+'RightArm']).z-desired_z)<2e-5
    legs={side:leg_pose(rig,side,*target) for side,target in feet.items()}
    assert abs(shortest(heading(rig)-desired))<2e-5
    return dict(heading=math.degrees(desired),hip_heading=math.degrees(hip_heading(rig)),correction=math.degrees(delta),donor_phase=donor_clock(f),legs=legs)


def targets(rig,solver,initial_heading,height=2.25,chamber_flex=110.):
    frame(121)
    start=fit.position(rig,solver.hand)
    initial=fit.world(rig,solver.hand).to_quaternion()
    initial_hip=hip_heading(rig)
    a,b,c=[fit.position(rig,bone) for bone in (solver.up,solver.lo,solver.hand)]
    initial_flex=math.degrees((b-a).angle(c-b))
    heights={}
    for f in (121,141,153):
        frame(donor_clock(f))
        heights[str(f)]=fit.position(rig,solver.up).z
    frame(141)
    q=fit.world(rig,solver.hand).to_quaternion()
    normal=(q@solver.hand_blade).rotation_difference(Vector((0,-1,0)))@q
    body_pose(rig,121,initial_heading,heights,initial_hip)
    heights['y121']=fit.position(rig,solver.up).y
    body_pose(rig,153,initial_heading,heights,initial_hip)
    shoulder=fit.position(rig,solver.up)
    heights['y153']=shoulder.y
    distance=math.sqrt(solver.l1**2+solver.l2**2+2*solver.l1*solver.l2*math.cos(math.radians(8)))
    contact=Vector((shoulder.x-.1,shoulder.y-math.sqrt(distance**2-(shoulder.z-height)**2-.1**2),height))
    body_pose(rig,141,initial_heading,heights,initial_hip)
    shoulder=fit.position(rig,solver.up)
    heights['y141']=shoulder.y
    chamber=Vector((shoulder.x-.40,shoulder.y+.25,2.85))
    reach=(chamber-shoulder).length
    chamber_flex=math.degrees(math.acos((reach**2-solver.l1**2-solver.l2**2)/(2*solver.l1*solver.l2)))
    chamber_orientation=normal.copy()
    return dict(start=start,initial=initial,normal=normal,chamber_orientation=chamber_orientation,chamber=chamber,contact=contact,
        body_heights=heights,initial_hip=initial_hip,flex_start=initial_flex,flex_chamber=chamber_flex,
        flex_contact=8.,palm_roll=15.,blade_pitch=12.)


def hand_control(f,controls,rig=None,solver=None):
    if f<=141:
        t=smooth((f-121)/20)
        target=controls['start'].lerp(controls['chamber'],t)
        orientation=controls['initial'].slerp(controls['chamber_orientation'],t)
        flex=(1-t)*controls['flex_start']+t*controls['flex_chamber']
    else:
        t=smooth((f-141)/12)
        shoulder=fit.position(rig,solver.up)
        chamber=controls['chamber']-Vector((controls['chamber'].x+.40,controls['body_heights']['y141'],controls['body_heights']['141']))
        contact=controls['contact']-Vector((controls['contact'].x+.1,controls['body_heights']['y153'],controls['body_heights']['153']))
        direction=chamber.normalized().lerp(contact.normalized(),t).normalized()
        flex=(1-t)*controls['flex_chamber']+t*controls['flex_contact']
        reach=math.sqrt(solver.l1**2+solver.l2**2+2*solver.l1*solver.l2*math.cos(math.radians(flex)))
        target=shoulder+direction*reach
        weight=math.sin(math.pi*t)**2
        orientation=Quaternion((0,-1,0),math.radians(controls['palm_roll']*weight))@Quaternion((-1,0,0),math.radians(controls['blade_pitch']*weight))@controls['chamber_orientation'].slerp(controls['normal'],t)
        flex=(1-t)*controls['flex_chamber']+t*controls['flex_contact']
    if rig and solver:
        distance=(target-fit.position(rig,solver.up)).length
        assert abs(solver.l1-solver.l2)+1e-4<distance<solver.l1+solver.l2-1e-4,('Unreachable direct chamber',f,distance)
    return target,orientation

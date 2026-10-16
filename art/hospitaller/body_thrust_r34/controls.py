"""Continuous body heading, planted feet and low thrust control targets."""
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


def body_pose(rig,f,initial_heading,heights=None,initial_hip=None):
    if f<=141:
        desired=initial_heading+shortest(math.radians(20)-initial_heading)*smooth((f-121)/20)
    else:
        desired=math.radians(20)*(1-smooth((f-141)/12))
    delta=shortest(desired-heading(rig))
    feet={side:(fit.position(rig,rig.pose.bones[P+side+'Foot']),
        fit.position(rig,rig.pose.bones[P+side+'Leg']),
        fit.world(rig,rig.pose.bones[P+side+'Foot']).to_quaternion()) for side in ('Right','Left')}
    head=fit.world(rig,rig.pose.bones[P+'Head']).to_quaternion()
    hips=rig.pose.bones[P+'Hips']
    hip_turn=delta*.6 if initial_hip is None else shortest(initial_hip+shortest(desired-initial_heading)*.7-hip_heading(rig))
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
        desired_z=(1-smooth((f-lo)/(hi-lo)))*heights[str(lo)]+smooth((f-lo)/(hi-lo))*heights[str(hi)]
        difference=desired_z-fit.position(rig,rig.pose.bones[P+'RightArm']).z
        parent=fit.world(rig,hips.parent) if hips.parent else rig.matrix_world
        rest=hips.parent.bone.matrix_local.inverted()@hips.bone.matrix_local if hips.parent else hips.bone.matrix_local
        hips.location+=(parent.to_3x3()@rest.to_3x3()).inverted()@Vector((0,0,difference))
        fit.update()
        assert abs(fit.position(rig,rig.pose.bones[P+'RightArm']).z-desired_z)<2e-5
    legs={side:leg_pose(rig,side,*target) for side,target in feet.items()}
    assert abs(shortest(heading(rig)-desired))<2e-5
    return dict(heading=math.degrees(desired),hip_heading=math.degrees(hip_heading(rig)),correction=math.degrees(delta),legs=legs)


def targets(rig,solver,initial_heading,height=2.25,chamber_flex=68.):
    frame(121)
    start=fit.position(rig,solver.hand)
    initial=fit.world(rig,solver.hand).to_quaternion()
    initial_hip=hip_heading(rig)
    heights={}
    initial_flex=guard_flex(rig,solver)
    for f in (121,141,153):
        frame(f)
        heights[str(f)]=fit.position(rig,solver.up).z
    frame(141)
    q=fit.world(rig,solver.hand).to_quaternion()
    normal=(q@solver.hand_blade).rotation_difference(Vector((0,-1,0)))@q
    body_pose(rig,141,initial_heading,heights,initial_hip)
    chamber_shoulder=fit.position(rig,solver.up)
    frame(153)
    body_pose(rig,153,initial_heading,heights,initial_hip)
    shoulder=fit.position(rig,solver.up)
    distance=math.sqrt(solver.l1**2+solver.l2**2+2*solver.l1*solver.l2*math.cos(math.radians(8)))
    remaining=distance**2-(shoulder.z-height)**2-.1**2
    assert remaining>0
    contact=Vector((shoulder.x-.1,shoulder.y-math.sqrt(remaining),height))
    chamber_distance=math.sqrt(solver.l1**2+solver.l2**2+2*solver.l1*solver.l2*math.cos(math.radians(chamber_flex)))
    chamber_remaining=chamber_distance**2-(chamber_shoulder.z-height)**2-(contact.x-chamber_shoulder.x)**2
    assert chamber_remaining>0
    chamber=Vector((contact.x,chamber_shoulder.y-math.sqrt(chamber_remaining),height))
    return dict(start=start,initial=initial,normal=normal,chamber=chamber,contact=contact,
        body_heights=heights,initial_hip=initial_hip,flex_start=initial_flex,flex_chamber=chamber_flex,flex_contact=8.,palm_roll=15.,blade_pitch=12.)


def guard_flex(rig,solver):
    a,b,c=[fit.position(rig,b) for b in (solver.up,solver.lo,solver.hand)]
    return math.degrees((b-a).angle(c-b))


def hand_control(f,controls,rig=None,solver=None):
    if f<=141:
        t=smooth((f-121)/20)
        target=controls['start'].lerp(controls['chamber'],t)
        orientation=controls['initial'].slerp(controls['normal'],t)
        flex=(1-t)*controls['flex_start']+t*controls['flex_chamber']
    else:
        t=smooth((f-141)/12)
        target=controls['chamber'].lerp(controls['contact'],t)
        weight=math.sin(math.pi*t)**2
        orientation=Quaternion((0,-1,0),math.radians(controls['palm_roll']*weight))@Quaternion((-1,0,0),math.radians(controls['blade_pitch']*weight))@controls['normal']
        flex=(1-t)*controls['flex_chamber']+t*controls['flex_contact']
    if rig and solver:
        shoulder=fit.position(rig,solver.up)
        distance=math.sqrt(solver.l1**2+solver.l2**2+2*solver.l1*solver.l2*math.cos(math.radians(flex)))
        remaining=distance**2-(target.x-shoulder.x)**2-(target.z-shoulder.z)**2
        assert remaining>0,('Unreachable coupled flexion',f,flex,remaining)
        target.y=shoulder.y-math.sqrt(remaining)
    return target,orientation

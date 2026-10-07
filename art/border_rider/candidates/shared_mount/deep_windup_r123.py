"""R120: level medium-target thrust, preserving R118 palm-down grip and R46 full-body donor.
A near-level shaft raised above the rejected R119 medium aim and longer reachable straight stroke. No
native arm bounds, fist shapes, source clips or approved R117/R118 files change.
This is a target-height art candidate; runtime selection remains separate.
"""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Quaternion
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import straight_jab_r47 as r47
r=r47.r;base=r47.base;build=r47.build
previous=r47.previous;controls_vector=r47.controls_vector;receipt=r47.receipt;Arm=r47.Arm
OUT=base.ART/'border_rider/review/deep_windup_r123'
ACTION='Border_Rider_Deep_Windup_R123_REVIEW'
FRAMES=61;FPS=r47.FPS
# Candidate target path; the bounded native solver must establish reachability.
DIRECTION=Vector((0,-1,0)).normalized()
READY=Vector((-.42,-.30,1.60))
BACK=Vector((-.465,.005,1.595))
REACH=Vector((-.42,-.77,1.66))
AIM=Vector((-.42,-.13,1.66))
TURN_OUT_DEG=-28.;TURN_IN_DEG=12.
LEAN_BACK_DEG=-6.;LEAN_IN_DEG=10.

def use_direction():
    # r47.Arm.solve reads its module-level DIRECTION for the shaft target.
    r47.DIRECTION=DIRECTION

def source_phase(frame):
    keys=((1,1),(11,7),(17,11),(29,17),(32,20),(55,43),(61,49))
    for (a,x),(b,y) in zip(keys,keys[1:]):
        if frame<=b:return x+(y-x)*(frame-a)/(b-a)
    return 49.

def body_source_phase(frame):
    keys=((1,1),(11,7),(17,7),(29,17),(32,20),(55,43),(61,49))
    for (a,x),(b,y) in zip(keys,keys[1:]):
        if frame<=b:return x+(y-x)*(frame-a)/(b-a)
    return 49.

def curve(frame,wind,strike):
    frame=body_source_phase(frame)
    ease=r.previous.ease
    if frame<=7:return wind*ease((frame-1)/6)
    if frame<=17:return wind+(strike-wind)*ease((frame-7)/10)
    if frame<=20:return strike
    if frame<=43:return strike*(1-ease((frame-20)/23))
    return 0.

def target(frame):
    frame=source_phase(frame)
    ease=r.previous.ease
    if frame<=7:return READY.lerp(BACK,ease((frame-1)/6))
    if frame<=11:return BACK.lerp(AIM,ease((frame-7)/4))
    if frame<=17:return AIM.lerp(REACH,ease((frame-11)/6))
    if frame<=20:return REACH.copy()
    if frame<=43:return REACH.lerp(READY,ease((frame-20)/23))
    return READY.copy()

def direction(frame):
    frame=source_phase(frame)
    # Allow preparation to turn with the shoulders, align before the straight delivery.
    ease=r.previous.ease
    if frame<=7:angle=-45*ease((frame-1)/6)
    elif frame<=11:angle=-45*(1-ease((frame-7)/4))
    else:angle=0.
    return Quaternion(Vector((0,0,1)),math.radians(angle))@DIRECTION

def body_overlay(rig,body,frame):
    body.basis={n:rig.pose.bones[n].matrix_basis.copy() for n in body.names}
    pitch=Quaternion(Vector((1,0,0)),math.radians(curve(frame,LEAN_BACK_DEG,LEAN_IN_DEG)))
    twist=Quaternion(Vector((0,0,1)),math.radians(curve(frame,TURN_OUT_DEG,TURN_IN_DEG)))
    body.pose(twist@pitch)

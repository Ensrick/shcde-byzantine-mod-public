"""R124: deeper straight rear draw, original fist and installed native guards.
No sideways sweep/alignment stage. Original R46 source action/recovery is retained.
The full installed shoulder search box is used; no saved constraint is changed.
Wrist and forearm search remain the R47 conservative envelope.
"""
import sys
from pathlib import Path
import numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import medium_stab_r120 as medium
import straight_jab_r47 as r47
r=medium.r;base=medium.base;build=medium.build;previous=medium.previous
OUT=base.ART/'border_rider/review/rear_draw_r124'
ACTION='Border_Rider_Straight_Rear_Draw_R124_REVIEW'
FRAMES=49;FPS=24
DIRECTION=Vector((0,-1,0))
READY=medium.READY.copy()
BACK=Vector((-.372,-.095,1.653))
REACH=medium.REACH.copy()
TURN_OUT_DEG=-24.;TURN_IN_DEG=12.
LEAN_BACK_DEG=-14.;LEAN_IN_DEG=10.
controls_vector=r47.controls_vector
class Arm(r47.Arm):
    def __init__(self,*args):
        super().__init__(*args)
        limits=self.setup['limits_deg']['Shoulder']
        self.lo[:3]=limits[0];self.hi[:3]=limits[1]

def use_direction():r47.DIRECTION=DIRECTION

def receipt():
    old,source,rig,body,_=r47.receipt()
    from mathutils import Matrix
    arm=Arm(rig,source['setup'],Matrix(old['socket_hand_local']),source['calibration'])
    return old,source,rig,body,arm

def curve(frame,wind,strike):return medium.curve(frame,wind,strike)

def target(frame):
    ease=r.previous.ease
    if frame<=7:return READY.lerp(BACK,ease((frame-1)/6))
    if frame<=17:return BACK.lerp(REACH,ease((frame-7)/10))
    if frame<=20:return REACH.copy()
    if frame<=43:return REACH.lerp(READY,ease((frame-20)/23))
    return READY.copy()

def body_overlay(rig,body,frame):
    from mathutils import Quaternion
    import math
    body.basis={n:rig.pose.bones[n].matrix_basis.copy() for n in body.names}
    pitch=Quaternion(Vector((1,0,0)),math.radians(curve(frame,LEAN_BACK_DEG,LEAN_IN_DEG)))
    twist=Quaternion(Vector((0,0,1)),math.radians(curve(frame,TURN_OUT_DEG,TURN_IN_DEG)))
    body.pose(twist@pitch)

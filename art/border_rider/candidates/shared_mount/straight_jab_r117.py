"""R117: the R47 low jab with a deeper recoil and a shoulder turn.

Author, 2026-10-06, on the R113 six-angle melee video: "He needs to recoil the
weapon back more and turn his shoulders out and in to make the strike more
convincing." R47 already drew the hand to the native shoulder limit (-60 deg),
so the extra recoil comes from the torso: a yaw over the three connected spine
joints turns the right shoulder back on the wind-up (out) and forward through
the strike (in), then returns on the recovery. The draw point moves 10 cm
further back. R47's spear line, palm-down grip, elbow-outward rule, timing,
pitch anticipation and every protected bone are kept.
"""
import sys,math
from pathlib import Path
from mathutils import Vector,Quaternion
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import straight_jab_r47 as r47
r=r47.r;base=r47.base;build=r47.build
previous=r47.previous;controls_vector=r47.controls_vector;receipt=r47.receipt;Arm=r47.Arm
OUT=base.ART/'border_rider/review/jab_shoulders_r117'
ACTION='Border_Rider_Low_Jab_Shoulder_Turn_R117_REVIEW'
FRAMES=r47.FRAMES;FPS=r47.FPS;DIRECTION=r47.DIRECTION
READY=r47.READY;REACH=r47.REACH
# First trial +0.18 m: the arm stopped 16 cm short at the shoulder limit and the
# strain bent the stroke (7.1 cm off line). +0.10 m is reachable with the turn.
BACK=r47.BACK+Vector((0,.10,0))
# World yaw about +Z; the rider faces -Y and his right is -X, so a negative
# angle swings the right shoulder back (out) and a positive one forward (in).
TURN_OUT_DEG=-24.;TURN_IN_DEG=14.

def yaw(frame):
    ease=r.previous.ease
    if frame<=7:return TURN_OUT_DEG*ease((frame-1)/6)
    if frame<=17:return TURN_OUT_DEG+(TURN_IN_DEG-TURN_OUT_DEG)*ease((frame-7)/10)
    if frame<=20:return TURN_IN_DEG
    if frame<=43:return TURN_IN_DEG*(1-ease((frame-20)/23))
    return 0.

def pullback_body(rig,body,frame):
    weight=r47.anticipation(frame)
    if frame<7:extension=0
    elif frame<=17:extension=1-weight
    elif frame<=20:extension=1
    elif frame<=43:extension=1-r.previous.ease((frame-20)/23)
    else:extension=0
    body.basis={n:rig.pose.bones[n].matrix_basis.copy() for n in body.names}
    pitch=Quaternion(Vector((1,0,0)),math.radians(-12*weight+4*extension))
    twist=Quaternion(Vector((0,0,1)),math.radians(yaw(frame)))
    body.pose(twist@pitch)
    return weight

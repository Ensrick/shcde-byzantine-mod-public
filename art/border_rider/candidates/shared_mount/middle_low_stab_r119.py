"""R119: middle/low-target thrust, preserving R118 palm-down grip and R46 full-body donor.
A shallower 13-degree down shaft and longer reachable straight stroke. No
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
OUT=base.ART/'border_rider/review/middle_low_stab_r119'
ACTION='Border_Rider_Middle_Low_Stab_R119_REVIEW'
FRAMES=r47.FRAMES;FPS=r47.FPS
# Candidate target path; the bounded native solver must establish reachability.
DIRECTION=Vector((0,-1,-.23)).normalized()
READY=Vector((-.42,-.30,1.58))
BACK=Vector((-.42,-.13,1.72))
REACH=BACK+DIRECTION*.68
TURN_OUT_DEG=-18.;TURN_IN_DEG=12.
LEAN_BACK_DEG=-6.;LEAN_IN_DEG=10.

def use_direction():
    # r47.Arm.solve reads its module-level DIRECTION for the shaft target.
    r47.DIRECTION=DIRECTION

def curve(frame,wind,strike):
    ease=r.previous.ease
    if frame<=7:return wind*ease((frame-1)/6)
    if frame<=17:return wind+(strike-wind)*ease((frame-7)/10)
    if frame<=20:return strike
    if frame<=43:return strike*(1-ease((frame-20)/23))
    return 0.

def target(frame):
    ease=r.previous.ease
    if frame<=7:return READY.lerp(BACK,ease((frame-1)/6))
    if frame<=17:return BACK.lerp(REACH,ease((frame-7)/10))
    if frame<=20:return REACH.copy()
    if frame<=43:return REACH.lerp(READY,ease((frame-20)/23))
    return READY.copy()

def body_overlay(rig,body,frame):
    body.basis={n:rig.pose.bones[n].matrix_basis.copy() for n in body.names}
    pitch=Quaternion(Vector((1,0,0)),math.radians(curve(frame,LEAN_BACK_DEG,LEAN_IN_DEG)))
    twist=Quaternion(Vector((0,0,1)),math.radians(curve(frame,TURN_OUT_DEG,TURN_IN_DEG)))
    body.pose(twist@pitch)

def probe():
    use_direction();OUT.mkdir(parents=True,exist_ok=True)
    old,source,rig,body,arm=receipt();rows=[];original=rig.animation_data.action
    for frame,label in ((1,'ready'),(7,'wind_up'),(12,'midstroke'),(17,'stab')):
        rig.animation_data.action=original;bpy.context.scene.frame_set(frame)
        rig.animation_data.action=None
        body_overlay(rig,body,frame)
        seed=controls_vector(rig,source['setup']);parent=build.matrices(rig,[arm.parent])[arm.parent]
        right,forward=body.frame();x,metrics=arm.solve(target(frame),parent,seed,seed[3],right,forward)
        arm.apply(x);rows.append({'frame':frame,'label':label,'target':list(target(frame)),'controls':x.tolist(),'metrics':metrics})
        print('## R119 probe',label,json.dumps({k:(round(v,3) if isinstance(v,float) else v) for k,v in metrics.items() if k!='grip' and k!='shaft'}),flush=True)
        if '--solve-only' in sys.argv:continue
        base.rs.setup_render(base.CFG,8);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
        bpy.context.scene.render.threads=2;cam=base.hc.gk.ensure_camera('R119_Keys')
        for view,d in (('side',(1,0,-.06)),('front',(0,1,-.08)),('threequarter',(1,1,-.12))):
            base.hc.gk.aim_camera(cam,Vector((-.22,-.45,1.6)),Vector(d),2.4)
            dest=OUT/'probe'/view/f'{frame:02d}_{label}.png';dest.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.render_png(cam,dest,(560,560))
    (OUT/'key_probe.json').write_text(json.dumps({'baseline_sha256':old['candidate_sha256'],
        'direction':list(DIRECTION),'keys':rows},indent=2),encoding='utf-8')

if __name__=='__main__':probe()

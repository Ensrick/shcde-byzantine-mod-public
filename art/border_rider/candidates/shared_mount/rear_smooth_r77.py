"""R77: retime the complete R76 rear action, preserving whole-arm coordination.
The source is an existing procedural action, not a mounted human motion donor.
"""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import shoot_rear_left_r76 as prior
source=prior.source;c=prior.c;base=prior.base
AIMS=prior.AIMS
FRAME_COUNT=83

def smooth(t):
    t=max(0,min(1,t));return t*t*t*(10+t*(-15+6*t))

def turn_profile(t):
    t=max(0,min(1,t));ramp=.18;area=ramp/2+(1-ramp)/3
    if t<ramp:return t*t/(2*ramp*area)
    return (ramp/2+(1-ramp)/3*(1-((1-t)/(1-ramp))**3))/area

def phase_at(t):
    if t<=.55:return 1+11*t/.55
    if t<1.75:
        return float(np.interp(120*turn_profile((t-.55)/1.2),(0,13.333333,46.666667,90,120),(12,13,14,15,16)))
    if t<2.15:return 16+2*turn_profile((t-1.75)/.4)
    if t<2.30:return 18+3*smooth((t-2.15)/.15)
    if t<2.35:return 21+(t-2.30)/.05
    if t<2.55:return 22+smooth((t-2.35)/.2)
    if t<3.65:return float(np.interp(120*(1-smooth((t-2.55)/1.1)),(0,28.125,90,120),(26,25,24,23)))
    if t<4.10:return 26+6*smooth((t-3.65)/.45)
    return 32.

def cache_source(s,f):
    # Exact R68 turn plus R76's measured phase-17 left-elbow refinement.
    new,r=prior.prior.turn(s,f,180)
    if f['p']==17:
        p=new['pose'];target=p.m['hand_l'].copy()
        axis=(target.translation-p.head('upperarm_l')).normalized()
        pole=p.head('lowerarm_l')-p.head('upperarm_l')
        p=c.fit.fit_arm(p,target,Quaternion(axis,math.radians(14))@pole,s['left_cal']);c.roll_outward(s,p)
        new={**new,'pose':p}
    new['cached_torso_deg']=r['torso_turn_deg']
    return new

def matrix_blend(a,b,t):
    la,qa,sa=a.decompose();lb,qb,sb=b.decompose()
    return Matrix.LocRotScale(la.lerp(lb,t),qa.slerp(qb,t),sa.lerp(sb,t))

def source_frame(s,frames,t):
    phase=phase_at(t);a=min(31,int(math.floor(phase))-1);b=min(31,a+1);u=phase-(a+1)
    fa,fb=frames[a],frames[b];ba,bb=fa['pose'].basis(),fb['pose'].basis()
    p=base.br.Pose(s['stage'].sc.rig).fk({n:matrix_blend(ba[n],bb[n],u) for n in ba})
    socket_a=fa['pose'].m['hand_l'].inverted()@fa['bow_m'];socket_b=fb['pose'].m['hand_l'].inverted()@fb['bow_m']
    bow=p.m['hand_l']@matrix_blend(socket_a,socket_b,u)
    palm=p.m['hand_r']@s['stage'].sc.grip['r']['socket'].translation
    nock=palm if 9<=phase<=21 else bow@s['flex'].rest_nock
    arrow=None
    if fa.get('arrow') is not None:
        if 9<=phase<=21:arrow=c.old.prior.shot.ba.br_frame(palm,bow.to_3x3()@Vector((0,1,0)))
        else:
            old=fa['pose'].m['hand_r'].inverted()@fa['arrow']
            nxt=fb['pose'].m['hand_r'].inverted()@fb['arrow'] if fb.get('arrow') is not None else old
            arrow=p.m['hand_r']@matrix_blend(old,nxt,u)
    spear=p.m['spine_03']@fa['pose'].m['spine_03'].inverted()@fa['spear']
    torso=fa['cached_torso_deg']*(1-u)+fb['cached_torso_deg']*u
    return {**fa,'p':phase,'pose':p,'bow_m':bow,'nock':nock,'arrow':arrow,'spear':spear,'cached_torso_deg':torso}

def apply(s,frame,degrees):
    assert degrees==180
    original=frame['pose'];p=original.clone();torso=frame['cached_torso_deg']
    before=p.m['spine_03'].copy()
    # Remove only the source yaw correction in reverse hierarchy order.
    for n,amount in [('spine_03',.35),('spine_02',.35),('spine_01',.30)]:p.rotate(n,Quaternion(Vector((0,0,1)),math.radians(-torso*amount)))
    # Lower trunk turns less; thoracic chain carries more of the rearward twist.
    for n,amount in [('spine_01',.15),('spine_02',.45),('spine_03',.40)]:p.rotate(n,Quaternion(Vector((0,0,1)),math.radians(torso*amount)))
    carry=p.m['spine_03']@before.inverted()
    # The full intermediate audit found one right sleeve/chest crossing.
    # A smooth, local complete-arm elbow guide preserves the actual palm.
    if 16.5<frame['p']<18.5:
        strength=math.sin(math.pi*(frame['p']-16.5)/2)**2
        outward=(p.head('upperarm_r')-p.head('upperarm_l')).normalized()
        target=p.m['hand_r'].copy()
        pole=p.head('lowerarm_r')-p.head('upperarm_r')+outward*(.012*strength)
        p=source.old.fit_target(s,p,target,pole)
    f={**frame,'pose':p,'bow_m':carry@frame['bow_m'],'nock':carry@frame['nock'],'arrow':carry@frame['arrow'] if frame['arrow'] is not None else None,'spear':carry@frame['spear']}
    f['strap']=base.br.strap_path(p,s['stage'].kit['anchors'],f['spear'])
    c.fit.apply_frame(s,f);bow=s['flex'].apply(f);bpy.context.view_layer.update()
    ids,pts=c.old.prior.source.source_hand_local(s['stage'])
    r=dict(aim_degrees=180,torso_turn_deg=torso,turn_weight=torso/120,
        arm_target_error_m={side:(p.head('hand_'+side)-(carry@original.m['hand_'+side]).translation).length for side in 'lr'},
        right_palm_error_m=((p.m['hand_r']@s['stage'].sc.grip['r']['socket'].translation)-carry@(original.m['hand_r']@s['stage'].sc.grip['r']['socket'].translation)).length,
        original_fist_error_m=float(np.abs(pts-np.array(s['reference']['hand_local_coordinates'])).max()),
        lower_body_error=max(float(np.abs(np.array(p.m[n])-np.array(original.m[n])).max()) for n in p.order if n not in p.subtree('spine_01')),
        limb_length_error_m=max(abs((p.head(b)-p.head(a)).length-p.length[a]) for a,b in [('upperarm_l','lowerarm_l'),('lowerarm_l','hand_l'),('upperarm_r','lowerarm_r'),('lowerarm_r','hand_r')]),
        wrist_bend_deg={side:math.degrees((c.fit.physical_hand(p).col[1] if side=='l' else source.old.physical(p)).angle((p.head('hand_'+side)-p.head('lowerarm_'+side)).normalized())) for side in 'lr'},
        elbow_contacts=source.contacts(s,p),shield_contacts=c.old.contacts(s),bow=bow,common_weapon_translation_m=[0,0,0])
    assert ids==s['reference']['ids'] and r['original_fist_error_m']<5e-6
    assert r['lower_body_error']<3e-6 and r['limb_length_error_m']<3e-6 and r['right_palm_error_m']<3e-6
    return f,r

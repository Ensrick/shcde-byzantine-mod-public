"""R79: grip-consistent forearm over continuous whole-rig pose curves, fixed grip and calibrated arm chains.
Rear-only review. Existing procedural source; no claim of a new human donor.
"""
import sys,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Matrix,Quaternion
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import rear_smooth_r77 as prior
source=prior.source;c=prior.c;base=prior.base
AIMS=prior.AIMS
FPS=30
FRAME_COUNT=108
KEY_PHASES=(1,4,9,12,18,21,22,26,28,32)
KEY_TIMES=(0,.27,.66,.82,1.82,2.05,2.20,3.0,3.18,3.55)
TANGENT_SCALE=.65

def smooth(u):
    u=max(0,min(1,u));return u**3*(10-15*u+6*u*u)

def decelerating(u):
    u=max(0,min(1,u));return 35*u**3-105*u**4+126*u**5-70*u**6+15*u**7

def torso_at(t):
    if t<.82:return 0
    if t<1.82:return 120*decelerating(t-.82)
    if t<2.20:return 120
    if t<3.0:return 120*(1-smooth((t-2.20)/.80))
    return 0

def cache_source(s,f):
    new=prior.cache_source(s,f);p=new['pose'].clone();before=p.m['spine_03'].copy()
    torso=new['cached_torso_deg']
    for n,amount in [('spine_03',.35),('spine_02',.35),('spine_01',.30)]:p.rotate(n,Quaternion(Vector((0,0,1)),math.radians(-torso*amount)))
    carry=p.m['spine_03']@before.inverted()
    return {**new,'pose':p,'bow_m':carry@new['bow_m'],'nock':carry@new['nock'],'spear':carry@new['spear'],'arrow':carry@new['arrow'] if new['arrow'] is not None else None}

def logq(q):
    q=q.normalized()
    if q.w<0:q.negate()
    v=Vector((q.x,q.y,q.z));m=v.length
    return v*(math.atan2(m,q.w)/m) if m>1e-9 else Vector()

def expq(v):
    m=v.length
    return Quaternion((math.cos(m),*(v*(math.sin(m)/m)))) if m>1e-9 else Quaternion()

class RotationCurve:
    def __init__(self,matrices):
        self.q=[m.to_quaternion().normalized() for m in matrices]
        for i in range(1,len(self.q)):
            if self.q[i-1].dot(self.q[i])<0:self.q[i].negate()
        self.v=[Vector()]
        for i in range(1,len(self.q)-1):
            hp=KEY_TIMES[i]-KEY_TIMES[i-1];hn=KEY_TIMES[i+1]-KEY_TIMES[i]
            vp=-logq(self.q[i].inverted()@self.q[i-1])/hp
            vn=logq(self.q[i].inverted()@self.q[i+1])/hn
            self.v.append((vp*hn+vn*hp)/(hp+hn)*TANGENT_SCALE)
        self.v.append(Vector())
        self.controls=[]
        for i in range(len(self.q)-1):
            h=KEY_TIMES[i+1]-KEY_TIMES[i]
            self.controls.append((self.q[i],self.q[i]@expq(self.v[i]*h/3),self.q[i+1]@expq(-self.v[i+1]*h/3),self.q[i+1]))
    def value(self,i,u):
        a,b,c,d=self.controls[i];ab=a.slerp(b,u);bc=b.slerp(c,u);cd=c.slerp(d,u)
        return ab.slerp(bc,u).slerp(bc.slerp(cd,u),u)

class PoseCurve:
    def __init__(self,frames):
        self.frames=[frames[p-1] for p in KEY_PHASES]
        self.basis=[f['pose'].basis() for f in self.frames]
        self.curves={n:RotationCurve([b[n] for b in self.basis]) for n in self.basis[0]}
        self.sockets=[f['pose'].m['hand_l'].inverted()@f['bow_m'] for f in self.frames]
        self.bow_curve=RotationCurve(self.sockets)
    def frame(self,s,t):
        if t>=KEY_TIMES[-1]:i=len(KEY_TIMES)-2;u=1.
        else:i=next(i for i in range(len(KEY_TIMES)-1) if KEY_TIMES[i]<=t<KEY_TIMES[i+1]);u=(t-KEY_TIMES[i])/(KEY_TIMES[i+1]-KEY_TIMES[i])
        # The source's small local translations/scales are not authored motion.
        # Hold their native source values; animate complete native rotations.
        basis={}
        for n,curve in self.curves.items():
            loc,q,scale=self.basis[0][n].decompose()
            if n.startswith(('index_','middle_','ring_','pinky_','thumb_')):basis[n]=self.basis[0][n].copy()
            else:basis[n]=Matrix.LocRotScale(loc,curve.value(i,u),scale)
        p=base.br.Pose(s['stage'].sc.rig).fk(basis)
        # Rebuild the calibrated hinge frames around the curve's own elbow and
        # hand targets, rather than interpolating a folded off-axis elbow frame.
        p=c.fit.fit_arm(p,p.m['hand_l'].copy(),p.head('lowerarm_l')-p.head('upperarm_l'),s['left_cal']);c.roll_outward(s,p)
        p=source.old.fit_target(s,p,p.m['hand_r'].copy(),p.head('lowerarm_r')-p.head('upperarm_r'))
        socket=self.sockets[0].copy();socket=Matrix.LocRotScale(socket.translation,self.bow_curve.value(i,u),socket.to_scale())
        bow=p.m['hand_l']@socket
        phase=KEY_PHASES[i]+(KEY_PHASES[i+1]-KEY_PHASES[i])*u
        # Smooth coupled draw-arm corridor, not a detached wrist translation.
        if 14<phase<24.8:
            weight=math.sin(math.pi*(phase-14)/10.8)**2
            target=p.m['hand_r'].copy()
            target.translation+=(p.head('upperarm_r')-p.head('upperarm_l')).normalized()*(.040*weight)
            p=source.old.fit_target(s,p,target,p.head('lowerarm_r')-p.head('upperarm_r'))
        palm=p.m['hand_r']@s['stage'].sc.grip['r']['socket'].translation
        nock=palm if .66<=t<=2.05 else bow@s['flex'].rest_nock
        arrow=None
        if .15<=t<=2.05:
            if t>=.66:direction=bow.to_3x3()@Vector((0,1,0))
            else:
                down=-s['stage'].kit['quiver'].matrix_world.to_3x3().col[2].normalized();aim=bow.to_3x3()@Vector((0,1,0))
                direction=Quaternion().slerp(down.rotation_difference(aim),smooth((t-.27)/.39))@down
            arrow=c.old.prior.shot.ba.br_frame(palm,direction)
        if t<.66:phase=min(phase,8.999999)
        if t>2.05:phase=max(phase,21.000001)
        fa=self.frames[i];spear=p.m['spine_03']@fa['pose'].m['spine_03'].inverted()@fa['spear']
        return {**fa,'p':phase,'pose':p,'bow_m':bow,'nock':nock,'arrow':arrow,'spear':spear,'cached_torso_deg':torso_at(t),'time_s':t}

def apply(s,frame,degrees):
    assert degrees==180
    original=frame['pose'];p=original.clone();torso=frame['cached_torso_deg']
    before=p.m['spine_03'].copy()
    # cache_source already removed the source yaw; apply the new turn once.
    # Lower trunk turns less; thoracic chain carries more of the rearward twist.
    for n,amount in [('spine_01',.15),('spine_02',.45),('spine_03',.40)]:p.rotate(n,Quaternion(Vector((0,0,1)),math.radians(torso*amount)))
    carry=p.m['spine_03']@before.inverted()
    f={**frame,'pose':p,'bow_m':carry@frame['bow_m'],'nock':carry@frame['nock'],'arrow':carry@frame['arrow'] if frame['arrow'] is not None else None,'spear':carry@frame['spear']}
    # Keep the forearm radial frame consistent with the fixed bow-hand grasp.
    # The old shoulder-outward projection can spin the distal bone ~180 degrees.
    cal=s['left_cal'].copy()
    rest=base.br.Pose(s['stage'].sc.rig).fk({})
    cal['radial_lower']=rest.m['lowerarm_l'].to_3x3().inverted()@c.fit.physical_hand(rest).col[0]
    old_arm=c.measure(s,p,cal)
    t=frame['time_s']
    influence=smooth((t-.82)/.68)*(1-smooth((t-2.60)/.40))
    original_twist=old_arm['physical_wrist']['twist_deg']
    target_twist=original_twist*(1-influence)+30*influence
    angle=original_twist-target_twist
    hand=p.m['hand_l'].copy();lower=p.m['lowerarm_l'].copy()
    axis=(p.head('hand_l')-p.head('lowerarm_l')).normalized()
    p.set('lowerarm_l',Matrix.Translation(lower.translation)@Quaternion(axis,math.radians(angle)).to_matrix().to_4x4()@lower.to_3x3().to_4x4())
    p.set('hand_l',hand)
    f['pose']=p
    new_arm=c.measure(s,p,cal)
    f['forearm_review']=dict(before=old_arm,after=new_arm,influence=influence,target_twist_deg=target_twist,correction_deg=angle)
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
        forearm_review=f['forearm_review'],elbow_contacts=source.contacts(s,p),shield_contacts=c.old.contacts(s),bow=bow,common_weapon_translation_m=[0,0,0])
    assert ids==s['reference']['ids'] and r['original_fist_error_m']<5e-6
    assert r['lower_body_error']<3e-6 and r['limb_length_error_m']<3e-6 and r['right_palm_error_m']<3e-6
    return f,r

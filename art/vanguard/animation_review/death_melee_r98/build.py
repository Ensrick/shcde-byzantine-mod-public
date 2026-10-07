"""R98: Vanguard melee/forward death from the approved Hoplite R4 knees-first fall (sword kit).

Hoplite precedent (author, 2026-10-02): "Reuse R4 for both non-arrow native death blocks,
including Maceman/siege causes; R2 fills the arrow block." The Vanguard's arrow death reused
R2 (R95, approved); this reuses R4 the same way on the current model (R90 appearance).

Body: R4's guided Bullet trajectory on exactly matching rest bones (not a new body simulation).
The R90 sword carry is held through the kneel and blends into the source fall over frames
14-26, around R4's own prop release (frame 21). Sword and shield: held to frame 21, controlled
outward release 21-23, free from 24, Blender 4.4 Bullet at 4x time resolution (every quarter-
frame key simulated), colliding with each other and the floor, then R95's flat settle 12 frames
after release. Scabbard: R95's death-only belt-anchored floor fit. Blood: R96's pool and timing.
"""
import bpy,json,hashlib,sys,math
from pathlib import Path
import numpy as np
from mathutils import Vector,Quaternion,Matrix
HERE=Path(__file__).resolve().parent;AR=HERE.parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((AR/'walk_r90/manifest.json').read_text());assert sha(bpy.data.filepath)==m['sha256']
source=REPO/'art/hoplite/actions/death_physics_r4/death_forward.json'
SOURCE_SHA='e5307d7519f03d14'  # prefix; full hash recorded below. Approved at commit 271e450a.
assert sha(source).startswith(SOURCE_SHA)
data=next(iter(json.loads(source.read_text())['actions'].values()))
receipt=json.loads((source.parent/'forward_build.json').read_text())
assert receipt['physics']['engine']=='Blender 4.4 Bullet' and receipt['physics']['head_fall_m']>.65
phases=json.loads((source.parent/'death_forward_phases.json').read_text())['meta']['phase_source_frames']
VARIANT=(sys.argv[sys.argv.index('--')+1] if '--' in sys.argv and len(sys.argv)>sys.argv.index('--')+1 else 'straps')
assert VARIANT in ('straps','kneelpush','impulse','ragdoll','r4soft'),VARIANT
# Default 'ragdoll' = the reviewed arms-first version. 'impulse' (shove from standing) and 'kneelpush' (shove at knee
# contact, strapped shield) are unadopted 2026-10-06 experiments: joint separation under landing loads, the strapped
# kite shield propping the body, whipping the arm overhead or (when held into the floor) launching the body.
IMP=VARIANT in ('impulse','kneelpush','straps')
# straps (author choice 2026-10-06, "Straps give on impact"): kneel, hand-off as the knees land with a gentle tip; the
# shield is held to the forearm by a breakable FIXED joint that gives when the shield strikes the ground.
KP=VARIANT in ('kneelpush','straps')
out=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-melee-death-r98')/('variant_'+VARIANT);out.mkdir(parents=True,exist_ok=True)
rig=bpy.data.objects[m['rig']];scene=bpy.context.scene
ac.play(rig,bpy.data.actions[m['action']]);scene.frame_set(1);bpy.context.view_layer.update()
for a in bpy.data.actions:a.use_fake_user=True
rig.animation_data_clear();scene.render.fps=30
turn=bpy.data.objects['Shared_Humanoid_Height'];turn.animation_data_clear();turn.rotation_euler.z=0
rest={n:max(abs(float(b.matrix_local[i][j])-v['matrix'][i*4+j]) for i in range(4) for j in range(4)) for n,v in receipt['rest'].items() if (b:=rig.data.bones.get(n))}
assert rest and max(rest.values())<1e-5,max(rest.values())
ready={p.name:(p.rotation_quaternion.copy(),p.location.copy(),p.scale.copy()) for p in rig.pose.bones}
body=list(data['rotation_quaternion']);assert all(n in rig.pose.bones for n in body)
original_visible=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and o.name!='Ground']
def worldverts(o):
    dg=bpy.context.evaluated_depsgraph_get();ev=o.evaluated_get(dg);mesh=ev.to_mesh()
    points=[ev.matrix_world@v.co for v in mesh.vertices];ev.to_mesh_clear();return points
def setf(f):scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
def smooth(a,b,t):w=max(0,min(1,(t-a)/(b-a)));return w*w*(3-2*w)
def put(keys,path,val,f):
    for j,v in enumerate(val):keys.setdefault((path,j),[]).extend((float(f),float(v)))
def sourcepose(t):
    n_=len(data['frames']);i=min(int(t),n_-1);j=min(i+1,n_-1);w=t-i;zero=[[0,0,0]]*n_
    return {n:(Quaternion(data['rotation_quaternion'][n][i]).slerp(Quaternion(data['rotation_quaternion'][n][j]),w),
               Vector(data.get('location',{}).get(n,zero)[i]).lerp(Vector(data.get('location',{}).get(n,zero)[j]),w)) for n in body}
armnames=[n for n in body if n.startswith(('clavicle','upperarm','lowerarm','hand'))]
ARM=(14,26)
# Per-prop release: the shield leaves the arm as he sinks (frame 12), before the arm blend can pull it into the
# skirt (run 1: phases 10-11) and early enough to land clear of the forward topple (run 1: arm through shield,
# phases 16-19). The sword leaves the hand at R4's own prop release (frame 21).
REL={'shield':12,'sword':17};  # ragdoll run 6 review: holding the sword while reaching read as a thrust; it drops as the reach begins
START=min(REL.values());RELEASE=START
skinned=[o for o in original_visible if any(x.type=='ARMATURE' and x.object==rig for x in o.modifiers) or o.parent==rig and o.parent_type=='BONE' and o.parent_bone=='Head']
assert skinned and any('Scale_Torso' in o.name for o in skinned)
times=[i*.25 for i in range(449)];poses=[];lifts=[]
PB=rig.pose.bones;W=rig.matrix_world.copy();Wi=W.inverted();ZUP=Vector((0,0,1))
T=lambda v:Matrix.Translation(v)
# r4soft: R4 in real time. Its head lands first (source ~43, 12 cm below its resting height) and is pushed back up
# 13 cm as the chest lands. In SOFT_WIN the neck extends just enough that the helmet never drops below its resting
# height (solved per quarter frame on the helmet mesh, smoothed); every other bone keeps R4's real-time physics.
SOFT_WIN=(34,48);SOFT_PHI_MAX=math.radians(70)
def sourcepose_w(t):return sourcepose(min(t,82))
def apply_source(t):
    pose=sourcepose_w(t);w=smooth(*ARM,t)
    for n,p in PB.items():
        p.rotation_quaternion,p.location,p.scale=ready[n]
        if n in pose:
            q,loc=pose[n]
            if n in armnames:q=ready[n][0].slerp(q,w)
            p.rotation_quaternion=q;p.location=loc
    bpy.context.view_layer.update()
def shift_pelvis(delta):
    p=PB['pelvis'];base=p.parent.matrix@p.parent.bone.matrix_local.inverted()@p.bone.matrix_local
    p.location+=base.to_3x3().inverted()@W.to_3x3().inverted()@delta;bpy.context.view_layer.update()
# ---- Planted-feet kneel (author 2026-10-05, on R98 run 5: "Why does he tuck his feet under and pop up at the
# start?"). R4's onset adapted a one-knee clip: the feet lifted up to 24 cm and swung back, and its 11 cm floor
# correction made the hips rise 4 cm (frames 9-12) before the knees landed. Frames 0-KF are rebuilt: the toe joints
# stay planted where R4 kneels, the heels lift as the knees go forward and down, the hips ease straight down
# (monotonic), and each leg is a two-bone solve between hip and ankle with R4's kneel twist. From KF on, R4's
# kneel and forward fall are unchanged, shifted horizontally by DELTA so the standing start sits where R4's did.
KA,KF=15,20
apply_source(KF)
K=dict(pelvis=W@PB['pelvis'].matrix)
for s in 'lr':
    K['ball_'+s]=W@PB['ball_'+s].head;K['ankle_'+s]=W@PB['foot_'+s].head;K['knee_'+s]=W@PB['calf_'+s].head
    K['foot_'+s]=(W@PB['foot_'+s].matrix).copy();K['toe_'+s]=(W@PB['ball_'+s].matrix).copy()
    K['hip_'+s]=K['pelvis'].inverted()@(W@PB['thigh_'+s].head)
    for b in ('thigh','calf','ball'):K[b+'q_'+s]=PB[b+'_'+s].rotation_quaternion.copy()
    K['reach_'+s]=PB['thigh_'+s].bone.length+PB['calf_'+s].bone.length
apply_source(0)
F0=dict(pelvis=W@PB['pelvis'].matrix)
for s in 'lr':F0['ankle_'+s]=W@PB['foot_'+s].head;F0['foot_'+s]=(W@PB['foot_'+s].matrix).copy();F0['toe_'+s]=(W@PB['ball_'+s].matrix).copy()
stance=(F0['ankle_l']+F0['ankle_r'])/2;offset=F0['pelvis'].translation-stance;offset.z=0
# R4 kneels on the tops of the feet, toes pointing back (instep down). Facing = from the kneeling ankles to the knees.
fwd=(K['knee_l']+K['knee_r'])/2-(K['ankle_l']+K['ankle_r'])/2;fwd.z=0;fwd.normalize();lat=fwd.cross(ZUP).normalized()
def about(p,axis,ang):return T(p)@Matrix.Rotation(ang,4,axis)@T(-p)
def toe_pitch(side,Mf=None,Mb=None):
    """Boot toe bend in degrees: ball vs foot in the foot's sagittal plane, relative to rest; + = toward the top of the foot."""
    fr=rig.data.bones['foot_'+side];br=rig.data.bones['ball_'+side]
    Mf=(Mf if Mf is not None else PB['foot_'+side].matrix).to_3x3();Mb=(Mb if Mb is not None else PB['ball_'+side].matrix).to_3x3()
    tp=Mf.inverted()@(Mb@Vector((0,1,0)));tr=fr.matrix_local.to_3x3().inverted()@(br.matrix_local.to_3x3()@Vector((0,1,0)))
    up=fr.matrix_local.to_3x3().inverted()@Vector((0,0,1));lt=tr.cross(up).normalized();up=lt.cross(tr).normalized()
    return math.degrees(math.atan2(tp.dot(up),tp.dot(tr)))
def scan(fn,lo,hi):
    best=None
    for i in range(int(lo*2),int(hi*2)+1):
        a=math.radians(i*.5);e=fn(a)
        if e is not None and (best is None or e<best[0]):best=(e,a)
    assert best is not None;return best[1]
# Author 2026-10-07: "as long as the left foot and anklets aren't mangled on the real model". Measured (ankle_deform.py,
# ankle_angles.py): standing feet built by turning R4's kneeling foot back upright twisted the left ankle 66 deg against
# the shin from frame 0 (approved R90 walk: within 3 deg apart from flexion) and crushed boot faces to 3% of their area;
# rolled onto their tops the boots stretched 2.8x. Now each foot lives in its own vertical plane (its R4 standing
# direction): the heel rises about the planted ball of the foot in that plane, the foot's sideways axis follows the
# knee hinge of its own leg (no twist or roll against the shin), and (straps) the feet stay tucked on the boot toe caps.
FOOTG={}
for s_ in 'lr':
    Fi_=rig.data.bones['foot_'+s_].matrix_local.inverted();bh_=Fi_@rig.data.bones['ball_'+s_].head_local;up_=Fi_.to_3x3()@ZUP
    FOOTG[s_]=dict(d=bh_.normalized(),lf=bh_.normalized().cross(up_).normalized(),L=bh_.length)
def foot_rot(s_,dirw,nW):
    """World rotation taking the foot's ankle-to-ball direction to dirw and its sideways (right) axis as close to nW."""
    g_=FOOTG[s_];e1=g_['d'];e2=(g_['lf']-e1*g_['lf'].dot(e1)).normalized();e3=e1.cross(e2)
    w1=dirw.normalized();w2=(nW-w1*nW.dot(w1)).normalized();w3=w1.cross(w2)
    return (Matrix((w1,w2,w3)).transposed()@Matrix((e1,e2,e3))).to_quaternion()
gamma={};beta={};P={};V={};S={};STOE={};RAISE=[0.];FW={};AL0={}
def foot_pose(s_,al,nW=None):
    """Pre-DELTA foot matrix with the ball of the foot at P, pitched al (0 = flat, -90 deg = vertical) in its plane."""
    dir_=FW[s_]*math.cos(al)+ZUP*math.sin(al);A_=P[s_]-dir_*FOOTG[s_]['L']
    return Matrix.LocRotScale(A_,foot_rot(s_,dir_,nW if nW is not None else FW[s_].cross(ZUP)),Vector((1,1,1)))
def prepare(h):
    """Planted toe joint height h above the R4-derived position (a tucked toe joint sits on the boot sole, not the floor)."""
    global s_loc,s_rot,DELTA
    RAISE[0]=h;up=Vector((0,0,h))
    for s in 'lr':
        P[s]=K['ankle_'+s]-ZUP*FOOTG[s]['L']+up   # tucked: ball of the foot straight below R4's kneeling ankle
        dF=F0['toe_'+s].translation-F0['ankle_'+s];fh=Vector((dF.x,dF.y,0));FW[s]=fh.normalized();AL0[s]=math.atan2(dF.z,fh.length)
        S[s]=foot_pose(s,AL0[s]);V[s]=foot_pose(s,-math.pi/2);beta[s]=AL0[s];gamma[s]=math.pi/2
        STOE[s]=(S[s]@F0['foot_'+s].inverted()@F0['toe_'+s]).to_quaternion()
    S_ank=(S['l'].translation+S['r'].translation)/2
    s_loc=S_ank+offset;s_loc.z=F0['pelvis'].translation.z;s_rot=F0['pelvis'].to_quaternion()
    for _ in range(200):
        pel=Matrix.LocRotScale(s_loc,s_rot,Vector((1,1,1)))
        if all((hip(pel,s)-S[s].translation).length<=.985*K['reach_'+s] for s in 'lr'):break
        s_loc.z-=.002
    DELTA=Vector((F0['pelvis'].translation.x-s_loc.x,F0['pelvis'].translation.y-s_loc.y,0))
def hip(pel,s):return pel@K['hip_'+s]
prepare(0.)
kneel_record=dict(knees_down_frame=KA,KF=KF,delta_m=list(DELTA),tuck_deg={s:math.degrees(a) for s,a in gamma.items()},stand_pitch_deg={s:math.degrees(a) for s,a in beta.items()},
    start_pelvis_z=s_loc.z,source_start_pelvis_z=F0['pelvis'].translation.z,ankle_error_m=0.,toe_joint_drift_while_planted_m=0.,
    method='0-KA: balls of the feet planted, heels rise in each foot\'s own plane (foot on its knee hinge, toes within the boot cap), knees forward and down, hips down; straps: feet stay tucked on the toe caps into the ragdoll (other variants roll onto the tops of the feet into R4\'s kneel by KF)')
def keep_scale(n):
    PB[n].scale=ready[n][2];bpy.context.view_layer.update()
# Author 2026-10-06: "I don't know why the feet keep deforming. From frame one they look like melted plastic." The
# planted toes were pitched about the body's sideways axis (the toed-out left boot twisted 16 deg sideways from frame
# 0) and held flat on the floor while the heel rose almost vertical (toe bends 45-97 deg); the boot mesh collapses
# there. The approved R90 walk bends its toes at most 23 deg, in the foot's own plane. Boot toes now bend only about
# the foot's own lateral axis, from KTOE_MIN to KTOE_CAP, just enough to keep the boot's toe sole on the floor; past
# the cap he rocks onto the toe caps and the foot (ball of the foot) lifts by what the cap cannot give.
KTOE_CAP,KTOE_MIN,ZSOLE=math.radians(35),math.radians(-10),.004
TOEGEO={}
for s_ in 'lr':
    fr_=rig.data.bones['foot_'+s_];br_=rig.data.bones['ball_'+s_];Fi_=fr_.matrix_local.inverted()
    tr_=(Fi_.to_3x3()@(br_.matrix_local.to_3x3()@Vector((0,1,0)))).normalized();up_=Fi_.to_3x3()@ZUP;lt_=tr_.cross(up_).normalized()
    TOEGEO[s_]=dict(lt=lt_,rel=(Fi_.to_3x3()@br_.matrix_local.to_3x3()),bh=Fi_@br_.head_local)
def toe_calibrate():
    # the boot's toe sole: its lowest vertex weighted to the toe bone, at R4's standing frame 0, in toe-bone space
    apply_source(0);fe=bpy.data.objects['Male_Peasant_Feet'];dg_=bpy.context.evaluated_depsgraph_get();e_=fe.evaluated_get(dg_);me_=e_.to_mesh()
    assert len(me_.vertices)==len(fe.data.vertices)
    for s_ in 'lr':
        gi_=fe.vertex_groups['ball_'+s_].index;cand_=[]
        for v_ in fe.data.vertices:
            w_=next((g_.weight for g_ in v_.groups if g_.group==gi_),0.)
            if w_>.5:cand_.append(e_.matrix_world@me_.vertices[v_.index].co)
        # boot-fix run 2: the lowest toe vertex sat under the ball (1.3 cm ahead of the joint), so bending barely moved
        # it and the real tips dug in; use the bottom of the toe tip (front quarter of the toe region)
        Bi_=(W@PB['ball_'+s_].matrix).inverted();loc_=[Bi_@q_ for q_ in cand_];ymax_=max(q_.y for q_ in loc_)
        front_=[(q_,w_) for q_,w_ in zip(loc_,cand_) if q_.y>=.75*ymax_];TOEGEO[s_]['sole']=min(front_,key=lambda c_:c_[1].z)[0]
        # boot-fix run 3: the toed-out left boot is slightly rolled, so one tip point left the outer toe edge 2 cm under
        # the floor (frames 4-7); the rule keeps the whole toe box (every vertex weighted to the toe) on or above it
        TOEGEO[s_]['pts']=np.asarray([list(q_) for q_ in loc_])
    e_.to_mesh_clear()
def toe_world(s_,foot_w,th):
    g_=TOEGEO[s_];q_=(foot_w.to_3x3()@Matrix.Rotation(th,3,g_['lt'])@g_['rel']).to_quaternion()
    return Matrix.LocRotScale(foot_w@g_['bh'],q_,Vector((1,1,1)))
def toe_rule(s_,foot_w):
    """Bend (rad) keeping the toe sole at ZSOLE within [KTOE_MIN, KTOE_CAP], and the lift the cap leaves."""
    def z_(th):
        M_=toe_world(s_,foot_w,th);return float(M_[2][3]+(TOEGEO[s_]['pts']@np.asarray([M_[2][0],M_[2][1],M_[2][2]])).min())
    if z_(KTOE_CAP)<ZSOLE:return KTOE_CAP,ZSOLE-z_(KTOE_CAP)
    if z_(0.)>=ZSOLE:return 0.,0.   # boot-fix run 4: clear of the floor, the toe stays straight (it drooped to the minimum)
    lo_,hi_=0.,KTOE_CAP
    for _ in range(30):
        mid_=(lo_+hi_)/2
        if z_(mid_)<ZSOLE:lo_=mid_
        else:hi_=mid_
    return hi_,0.
toe_calibrate()
def solve_leg(s,A):
    PB['thigh_'+s].rotation_quaternion=K['thighq_'+s];PB['calf_'+s].rotation_quaternion=K['calfq_'+s];bpy.context.view_layer.update()
    H=W@PB['thigh_'+s].head;N0=W@PB['calf_'+s].head;A0=W@PB['foot_'+s].head
    a=(N0-H).length;b=(A0-N0).length;d=min((A-H).length,(a+b)*.9999);u=(A-H).normalized()
    x=(a*a-b*b+d*d)/(2*d);h=math.sqrt(max(a*a-x*x,0));n0=N0-H;perp=(n0-u*n0.dot(u)).normalized();N=H+u*x+perp*h
    q1=(N0-H).rotation_difference(N-H).to_matrix().to_4x4();PB['thigh_'+s].matrix=Wi@(T(H)@q1@T(-H)@(W@PB['thigh_'+s].matrix));keep_scale('thigh_'+s)
    N1=W@PB['calf_'+s].head;A1=W@PB['foot_'+s].head;q2=(A1-N1).rotation_difference(A-N1).to_matrix().to_4x4()
    PB['calf_'+s].matrix=Wi@(T(N1)@q2@T(-N1)@(W@PB['calf_'+s].matrix));keep_scale('calf_'+s)
    hinge=(N-H).cross(A-N)
    if hinge.length<1e-6:hinge=FW[s].cross(ZUP)
    hinge.normalize()
    return hinge if hinge.dot(lat)>=0 else -hinge
def kneel(t):
    wA=smooth(0,KA,t);wB=smooth(KA,KF,t)
    loc=(s_loc+DELTA).lerp(K['pelvis'].translation+DELTA,wA);rot=s_rot.slerp(K['pelvis'].to_quaternion(),wA)
    PB['pelvis'].matrix=Wi@Matrix.LocRotScale(loc,rot,K['pelvis'].to_scale());keep_scale('pelvis')
    for s in 'lr':
        al=AL0[s]+(-math.pi/2-AL0[s])*wA if t<KA else -math.pi/2
        base=T(DELTA)@foot_pose(s,al);dir_=(P[s]+DELTA)-base.translation;lift_=0.
        for _ in range(4):   # leg solve to the ankle, foot on the knee hinge, toe rule; again with the accumulated lift
            A=base.translation+ZUP*lift_;hinge=solve_leg(s,A)
            foot=Matrix.LocRotScale(A,foot_rot(s,dir_,hinge),Vector((1,1,1)))
            if VARIANT!='straps' and t>=KA:   # legacy variants: roll onto the tops of the feet into R4's kneel by KF
                foot=Matrix.LocRotScale(A.lerp(K['ankle_'+s]+DELTA,wB),foot.to_quaternion().slerp(K['foot_'+s].to_quaternion(),wB),Vector((1,1,1)))
            th_,l2=toe_rule(s,foot)
            if l2<1e-5:break
            lift_+=l2
        head=W@PB['foot_'+s].head;PB['foot_'+s].matrix=Wi@Matrix.LocRotScale(head,foot.to_quaternion(),Vector((1,1,1)));keep_scale('foot_'+s)
        toe=toe_world(s,foot,th_).to_quaternion()
        kneel_record['toe_bend_max_deg']=max(kneel_record.get('toe_bend_max_deg',0),math.degrees(th_));kneel_record['toe_lift_max_m']=max(kneel_record.get('toe_lift_max_m',0),lift_)
        th=W@PB['ball_'+s].head;PB['ball_'+s].matrix=Wi@Matrix.LocRotScale(th,toe,Vector((1,1,1)));keep_scale('ball_'+s)
        kneel_record['ankle_error_m']=max(kneel_record['ankle_error_m'],((W@PB['foot_'+s].head)-A).length)
        if lift_==0 and (t<KA or VARIANT=='straps'):kneel_record['toe_joint_drift_while_planted_m']=max(kneel_record['toe_joint_drift_while_planted_m'],((W@PB['ball_'+s].head)-(P[s]+DELTA)).length)   # planted until the toe cap; then the ball lifts
# Standing fit (run 7 of the kneel: R4's standing toe angle on this steeper standing foot put the toe tips 5 cm under
# the floor): scan the planted toe-joint height until the lowest boot vertex rests on the floor; the boot-toe rule
# above sets the toe bend (it replaced a fixed 21 deg pitch about the body's sideways axis).
feet=bpy.data.objects['Male_Peasant_Feet'];best=None
for hi in range(0,17):
    prepare(hi*.005);apply_source(0);shift_pelvis(DELTA);kneel(0);low=min(v.z for v in worldverts(feet))
    print('## toe raise',hi*.005,low,flush=True)
    if .003<=low<.02:best=(low,hi*.005);break
assert best is not None,best
prepare(best[1]);kneel_record.update(delta_m=list(DELTA),stand_pitch_deg={s:math.degrees(a) for s,a in beta.items()},start_pelvis_z=s_loc.z,toe_joint_raise_m=best[1])
kneel_record.update(standing_lowest_boot_z_m=best[0],toe_cap_deg=math.degrees(KTOE_CAP),toe_min_deg=math.degrees(KTOE_MIN),toe_sole_target_m=ZSOLE)
kneel_record.pop('toe_bend_max_deg',None);kneel_record.pop('toe_lift_max_m',None)
# ---- Vanguard ragdoll topple (author 2026-10-05: the head "hit[s] the ground so fast ... It makes for an awkward
# fall"; a retimed fall then "no longer looks like he's ragdolling at all, it looks robotic"; a neck-only guide could
# not slow the head). R4's ragdoll had a near-rigid spine (flex 9/7/5 deg) and hips limited to 28 deg, so he toppled
# off his knees as one plank and the head, at the end of that lever, struck at 2.3 m/s and rebounded 9 cm.
# From frame RB a new Blender 4.4 Bullet ragdoll on this rig takes over from the kneel: R4's bodies and masses, a
# looser spine and hips so he can fold at the waist, a damped neck and head, zero restitution. Real gravity and
# timing; no retime, no guidance. Bodies do not collide with each other (as R95/R4 props), only with the floor.
# Author 2026-10-06: "When his knees hit the ground, there's a visible pause, and his shield kinda pops off his arm in
# an odd fashion. Can we try some ragdoll physics after apply a reasonable force to the body to let it fall more natural
# and like the shield is strapped to the arm." impulse: the ragdoll takes over at frame 3 with a forward shove (PUSH at
# head height, scaled down to zero at the feet) and a small hip sag; knees buckle under physics, no scripted kneel or
# pause. The shield is a body FIXED to the forearm; the sword drops at the blow; both collide with body and floor.
RB={'impulse':3,'kneelpush':17,'straps':17}.get(VARIANT,24);STRAP_BREAK=10.;RSIM_END=82;helm=bpy.data.objects['Vanguard_War_Helmet'];PUSH,SAG=1.2,.35
RSPEC={'pelvis':(.14,12),'spine_01':(.12,8),'spine_02':(.135,8),'spine_03':(.15,12),'neck_01':(.052,1),'Head':(.13,5)}
for side in 'lr':
    for part,r,mass in [('clavicle',.045,.6),('upperarm',.06,2.5),('lowerarm',.047,1.5),('hand',.04,.5),('thigh',.079,7),('calf',.058,3.5),('foot',.041,1),('ball',.03,.25)]:RSPEC[f'{part}_{side}']=(r,mass)
# Ragdoll run 4: unsimulated toes kept their angle as the simulated feet turned and dug 5.6 cm into the floor; the floor
# correction then lifted the whole body 6 cm (frame 38). The toes are bodies now, jointed to the feet.
assert len(RSPEC)==22
# Ragdoll run 1: spine 24/20/14 and hips 60 with angular damping .4 fell faster than R4 (head 3.3 m/s) and capsules
# thinner than the armour let the meshes sink 8 cm (floor lift pops). Now: moderate looseness, more drag, mesh hulls.
SPINE_FLEX={'spine_01':(-16,16),'spine_02':(-14,14),'spine_03':(-10,10)};HIP=(-45,45);NECK=(-18,18);HEADL=(-22,22)
DAMP_LIN=.3;DAMP_ANG={'neck_01':.9,'Head':.9};DAMP_ANG_DEFAULT=.5
# Author choice 2026-10-06 ("Arms/shoulder land first"): loose shoulders and elbows with weak spring-damping (residual
# tone) let the arms hang forward as he pitches, so hands and forearms reach the ground before the face and fold under
# him; bodies collide with each other (pairs already overlapping at handoff excluded) so the arms carry weight; the
# neck and head are sprung toward their handoff alignment so the head does not whip ahead of the chest.
# Ragdoll run 6 review: the arms held him propped up through phase 20, so he settled flat in the compressed phases 21-24;
# softer shoulders and elbows let them give way sooner.
SPRING={'upperarm':(2.,.4),'lowerarm':(.8,.3),'neck_01':(8.,1.),'Head':(6.,.8)}
REACH=(9,RB-1) if KP else (16,RB-1);REACH_FWD,REACH_DOWN,REACH_OUT=.36,.36,.06
def reach(t):
    w=smooth(*REACH,t)
    if w<=0:return
    for s_ in ('r' if KP else 'lr'):
        up,lo_,ha=PB['upperarm_'+s_],PB['lowerarm_'+s_],PB['hand_'+s_]
        S_=W@up.head;side=(S_-(W@PB['spine_03'].head)).dot(lat);side=lat if side>=0 else -lat
        tgt=S_+fwd*REACH_FWD+Vector((0,0,-REACH_DOWN))+side*REACH_OUT
        cur={n:(W@PB[n].matrix).copy() for n in (up.name,lo_.name)}
        H=S_;N0=W@lo_.head;A0=W@ha.head;a=(N0-H).length;b=(A0-N0).length;d=min((tgt-H).length,(a+b)*.98);u=(tgt-H).normalized()
        x_=(a*a-b*b+d*d)/(2*d);h=math.sqrt(max(a*a-x_*x_,0));pole=(-fwd+side*.3).normalized();perp=(pole-u*pole.dot(u)).normalized();N=H+u*x_+perp*h
        # full two-bone solve first (world rotations), then blend both bones from their current rotations by w
        q1=(N0-H).rotation_difference(N-H).to_matrix().to_4x4();up.matrix=Wi@(T(H)@q1@T(-H)@cur[up.name]);keep_scale(up.name)
        N1=W@lo_.head;A1=W@ha.head;goal=H+(tgt-H).normalized()*d
        q2=(A1-N1).rotation_difference(goal-N1).to_matrix().to_4x4();ik_up=(W@up.matrix).to_quaternion();ik_lo=(T(N1)@q2@T(-N1)@(W@lo_.matrix)).to_quaternion()
        up.matrix=Wi@Matrix.LocRotScale(H,cur[up.name].to_quaternion().slerp(ik_up,w),Vector((1,1,1)));keep_scale(up.name)
        lo_.matrix=Wi@Matrix.LocRotScale(W@lo_.head,cur[lo_.name].to_quaternion().slerp(ik_lo,w),Vector((1,1,1)));keep_scale(lo_.name)
# Kneelpush run 3: held through the kneel, the sword ended 18 cm and the strapped shield 15 cm under the floor at release
# and Bullet threw the body 4 m. While he sinks, each arm lifts forward about the shoulder just enough to keep its
# prop CLEAR above the floor (solved per quarter frame on the prop mesh, dilated and smoothed).
CLEAR=.005;ARM_PROP={'l':'Vanguard_Kite_Shield','r':'Vanguard_Sword'};ARM_PHI={'l':{},'r':{}};ARM_SIGN={'l':1.,'r':1.}
def prop_low(side):
    o=bpy.data.objects[ARM_PROP[side]];return min((o.matrix_world@v.co).z for v in o.data.vertices)
def arm_raise(side,phi):
    if phi<1e-9:return
    up=PB['upperarm_'+side];p_=W@up.head
    up.matrix=Wi@(T(p_)@Matrix.Rotation(ARM_SIGN[side]*phi,4,lat)@T(-p_)@(W@up.matrix));keep_scale(up.name)
def arm_clear(t):
    for side in 'lr':arm_raise(side,ARM_PHI[side].get(round(t*4),0.))
def rag_pose(t):
    apply_source(t);shift_pelvis(DELTA)
    if t<KF:kneel(t)
    if VARIANT=='ragdoll' or KP:reach(t)
    if KP:arm_clear(t)
bw=lambda n:W@PB[n].matrix
arm_record=None
if KP:
    for side in 'lr':
        apply_source(10);shift_pelvis(DELTA);kneel(10);reach(10);z0=prop_low(side);arm_raise(side,math.radians(10))
        ARM_SIGN[side]=1. if prop_low(side)>z0 else -1.
    qt=[i*.25 for i in range(int(RB*4)+1)];need={'l':[],'r':[]}
    for t in qt:
        for side in 'lr':
            apply_source(t);shift_pelvis(DELTA)
            if t<KF:kneel(t)
            reach(t)
            if prop_low(side)>=CLEAR:need[side].append(0.);continue
            base_=PB['upperarm_'+side].matrix.copy();lo,hi=0.,math.radians(80)
            for _ in range(12):
                mid=(lo+hi)/2;PB['upperarm_'+side].matrix=base_;keep_scale('upperarm_'+side);arm_raise(side,mid)
                if prop_low(side)>=CLEAR:hi=mid
                else:lo=mid
            need[side].append(hi)
    ker_=[math.exp(-(k/3.)**2) for k in range(-9,10)]
    for side in 'lr':
        d_=[max(need[side][max(0,i-3):i+4]) for i in range(len(need[side]))]
        sm_=[sum(d_[min(len(d_)-1,max(0,i+k-9))]*w_ for k,w_ in enumerate(ker_))/sum(ker_) for i in range(len(d_))]
        ARM_PHI[side]={round(t*4):max(a_,b_) for t,a_,b_ in zip(qt,sm_,need[side])}
    arm_record={side:dict(prop=ARM_PROP[side],max_raise_deg=math.degrees(max(ARM_PHI[side].values())),clearance_m=CLEAR) for side in 'lr'}
    print('## R98 arm clearance',json.dumps(arm_record),flush=True)
rag_col=bpy.data.collections.new('R98 ragdoll');scene.collection.children.link(rag_col)
rag={};roff={};fixq=Quaternion(Vector((1,0,0)),-math.pi/2).to_matrix().to_4x4()
rag_pose(RB)
hullpts={n:[] for n in RSPEC};hull_skipped=[]
dg=bpy.context.evaluated_depsgraph_get()
for o in skinned:
    if not any(x.type=='ARMATURE' and x.object==rig for x in o.modifiers):continue
    names={g.index:g.name for g in o.vertex_groups};ev=o.evaluated_get(dg);me=ev.to_mesh()
    if len(me.vertices)!=len(o.data.vertices):
        # topology-changing modifiers: assign evaluated vertices to the nearest simulated bone segment instead
        hull_skipped.append(o.name);segs={n:(bw(n).translation,(W@PB[n].tail)) for n in RSPEC if n!='Head'}
        for v in me.vertices:
            pw=ev.matrix_world@v.co;best=None
            for n,(a_,b_) in segs.items():
                ab=b_-a_;tt=max(0,min(1,(pw-a_).dot(ab)/max(ab.length_squared,1e-9)));d=(a_+ab*tt-pw).length
                if best is None or d<best[0]:best=(d,n)
            if best[0]<.16:hullpts[best[1]].append(pw)
        ev.to_mesh_clear();continue
    for v,v0 in zip(me.vertices,o.data.vertices):
        for g in v0.groups:
            if names.get(g.group) in RSPEC and g.weight>.3:hullpts[names[g.group]].append(ev.matrix_world@v.co)
    ev.to_mesh_clear()
lat_rb=bw('thigh_r').translation-bw('thigh_l').translation;lat_rb.z=0;lat_rb.normalize()
STRAP=VARIANT=='kneelpush'
if STRAP:
    sh_=bpy.data.objects['Vanguard_Kite_Shield'];hullpts['lowerarm_l']+=[sh_.matrix_world@v.co for v in sh_.data.vertices]
for gi,(n,(radius,mass)) in enumerate(RSPEC.items()):
    L=PB[n].bone.length
    bpy.ops.mesh.primitive_cube_add(size=2);o=bpy.context.object;o.name='R98 rag '+n
    for v in o.data.vertices:v.co=Vector((v.co.x*radius,v.co.y*radius,v.co.z*(L/2+radius)))
    off=Matrix.Translation((0,L/2,0))@fixq;shape='CAPSULE'
    if n!='Head' and len(hullpts[n])>=12:
        inv=bw(n).inverted();coords=[inv@p for p in hullpts[n]];c=sum(coords,Vector())/len(coords)
        mesh=bpy.data.meshes.new('R98 hull '+n);mesh.from_pydata([list(v-c) for v in coords],[],[]);o.data=mesh;off=Matrix.Translation(c);shape='CONVEX_HULL'
    if n=='Head':
        inv=bw(n).inverted();coords=[inv@p for p in worldverts(helm)];c=sum(coords,Vector())/len(coords)
        mesh=bpy.data.meshes.new('R98 helmet hull');mesh.from_pydata([list(v-c) for v in coords],[],[]);o.data=mesh;off=Matrix.Translation(c);shape='CONVEX_HULL'
    o.matrix_world=bw(n)@off
    for col in list(o.users_collection):col.objects.unlink(o)
    rag_col.objects.link(o);bpy.context.view_layer.objects.active=o;bpy.ops.rigidbody.object_add()
    # Impulse run 6: load-bearing joints (shield shoulder/elbow, knees) separated 5-10 cm under the landing; heavier limbs
    # (smaller mass ratios against the 12 kg torso and 3 kg shield) let the solver hold them.
    if IMP:mass={'upperarm':3.5,'lowerarm':3.,'hand':1.,'calf':5.,'foot':2.,'ball':.6,'clavicle':1.5}.get(n.split('_')[0],mass)
    if n=='lowerarm_l' and STRAP:mass+=3.   # the 3 kg shield rides on the forearm
    rb=o.rigid_body;rb.mass=mass;rb.collision_shape=shape;rb.use_margin=True;rb.collision_margin=.002;rb.friction=.8;rb.restitution=0.
    rb.linear_damping=DAMP_LIN;rb.angular_damping=DAMP_ANG.get(n,DAMP_ANG_DEFAULT)
    o.rotation_mode='QUATERNION';o.hide_render=True;rag[n]=o;roff[n]=off
PROPSRC=({} if VARIANT=='straps' else {'sword':'Vanguard_Sword'} if STRAP else {'shield':'Vanguard_Kite_Shield','sword':'Vanguard_Sword'}) if IMP else {}
for k,n_ in PROPSRC.items():
    src_=bpy.data.objects[n_];cl=sum((v.co for v in src_.data.vertices),Vector())/len(src_.data.vertices)
    mesh=bpy.data.meshes.new('R98 rag '+k);mesh.from_pydata([list(v.co-cl) for v in src_.data.vertices],[],[])
    o=bpy.data.objects.new('R98 rag '+k,mesh);rag_col.objects.link(o);roff[k]=Matrix.Translation(cl);o.matrix_world=src_.matrix_world@roff[k]
    bpy.context.view_layer.objects.active=o;bpy.ops.rigidbody.object_add();rb=o.rigid_body;rb.mass={'shield':3.,'sword':1.3}[k];rb.collision_shape='CONVEX_HULL'
    rb.use_margin=True;rb.collision_margin=.002;rb.friction=.8;rb.restitution=0.;rb.linear_damping=DAMP_LIN;rb.angular_damping=DAMP_ANG_DEFAULT
    o.rotation_mode='QUATERNION';o.hide_render=True;rag[k]=o
def body_world(n):return bpy.data.objects[PROPSRC[n]].matrix_world.copy() if n in PROPSRC else bw(n)
# Impulse run 2: moving each body by its own amount pulled the joints apart (13 cm rebuild error, boots under the floor).
# The shove is one rigid tip of the whole body about the ankles, PUSH m/s at head height, so every joint stays intact.
head_h=None;PIVOT=None;OMEGA=0.;TIP_AXIS=None
def tip(f):return T(PIVOT)@Matrix.Rotation(OMEGA*max(0,f-S0)/30,4,TIP_AXIS)@T(-PIVOT)
# kinematic handoff: proxies follow the start pose over RB-3..RB, then fall freely (impulse: with the shove's velocity)
# Kneelpush run 1: a single hand-off frame gave Bullet no usable release velocity (head 5.5 m/s). Three frames again,
# but the body holds its frame-RB pose and only tips rigidly, so the joints (anchored at S0) match it exactly at release.
S0=RB-3
PUSH={'kneelpush':.8,'straps':.9}.get(VARIANT,PUSH)
hk={n:{} for n in rag}
if IMP:
    rag_pose(RB);PIVOT=((bw('foot_l').translation+bw('foot_r').translation) if VARIANT=='impulse' else (bw('calf_l').translation+bw('calf_r').translation))/2;head_h=bw('Head').translation.z-PIVOT.z;OMEGA=PUSH/head_h
    TIP_AXIS=lat.copy();hp=bw('Head').translation
    if ((Matrix.Rotation(.05,3,TIP_AXIS)@(hp-PIVOT))-(hp-PIVOT)).dot(fwd)<0:TIP_AXIS=-TIP_AXIS
BASE={}
if IMP:
    rag_pose(RB);BASE={n:body_world(n)@roff[n] for n in rag}
for f in range(S0,RB+1):
    rag_pose(f)
    for n in rag:
        M_=tip(f)@BASE[n] if IMP else body_world(n)@roff[n]
        loc,q,sc=M_.decompose();put(hk[n],'location',loc,f);put(hk[n],'rotation_quaternion',q,f);put(hk[n],'scale',sc,f)
for n,o in rag.items():
    ac.write_keys('R98 rag handoff '+n,o,hk[n]);o.rigid_body.kinematic=True;o.keyframe_insert('rigid_body.kinematic',frame=RB-1);o.rigid_body.kinematic=False;o.keyframe_insert('rigid_body.kinematic',frame=RB)
rag_pose(RB)
# Impulse run 3: joints anchored at the frame-RB pose while the simulation started from the frame-0 pose held every joint
# misaligned (11 cm rebuild error). Anchors and frames now come from the bodies' actual keyed transforms at S0.
setf(S0);bpy.context.view_layer.update()
bwS=lambda n:rag[n].matrix_world@roff[n].inverted()
def body_frame(parent):
    y=(bwS(parent).to_3x3()@Vector((0,1,0))).normalized();x=(lat_rb-y*lat_rb.dot(y)).normalized();z=x.cross(y)
    return Matrix((x,y,z)).transposed().to_quaternion()
rag_joints=[];rag_limits={};toe_handoff={};TOE_MIN=-5.
def joint(par,ch,anchor,q,lim,spring=None):
    e=bpy.data.objects.new('R98 rag joint '+ch,None);rag_col.objects.link(e);e.location=anchor;e.rotation_mode='QUATERNION';e.rotation_quaternion=q;e.hide_render=True
    bpy.context.view_layer.objects.active=e;bpy.ops.rigidbody.constraint_add();c=e.rigid_body_constraint
    c.type='GENERIC';c.object1=rag[par];c.object2=rag[ch];c.disable_collisions=True;c.use_override_solver_iterations=True;c.solver_iterations=100
    for i,ax in enumerate('xyz'):
        setattr(c,'use_limit_lin_'+ax,True);setattr(c,'limit_lin_'+ax+'_lower',0);setattr(c,'limit_lin_'+ax+'_upper',0)
        setattr(c,'use_limit_ang_'+ax,True);setattr(c,'limit_ang_'+ax+'_lower',math.radians(lim[i][0]));setattr(c,'limit_ang_'+ax+'_upper',math.radians(lim[i][1]))
    if spring:
        c.type='GENERIC_SPRING';c.spring_type='SPRING2'
        for ax in 'xyz':setattr(c,'use_spring_ang_'+ax,True);setattr(c,'spring_stiffness_ang_'+ax,spring[0]);setattr(c,'spring_damping_ang_'+ax,spring[1])
    rag_joints.append(e);rag_limits[ch]=lim;return e
for n in RSPEC:
    pb=PB[n]
    if not pb.parent or pb.parent.name not in RSPEC:continue
    par=pb.parent.name;q=bwS(par).to_quaternion();lim=[(-7,7),(-6,6),(-6,6)];bend=None
    if n.startswith(('calf_','lowerarm_')):
        u=(bwS(par).to_3x3()@Vector((0,1,0))).normalized();v=(bwS(n).to_3x3()@Vector((0,1,0))).normalized();nm=u.cross(v)
        if nm.length<.01:nm=Vector((1,0,0))
        q=nm.normalized().to_track_quat('X','Y');bend=math.degrees(u.angle(v));mb=115 if n.startswith('calf') else 140
        lim=[(bend-mb,bend-4) if n.startswith('calf') else (-bend+2,mb-bend),(-2,2),(-2,2)]   # R4's hinge
        if n.startswith('calf') and VARIANT=='impulse':
            # Impulse run 5: standing legs are nearly straight, so the bend-plane normal is arbitrary and the knee hinged
            # sideways (6-7 cm joint separation when the knees hit). Hinge on the body's lateral axis instead; flexion is
            # the rotation sense that swings the shin backward.
            x_=lat_rb.copy();y_=u;x_=(x_-y_*x_.dot(y_)).normalized();z_=x_.cross(y_);q=Matrix((x_,y_,z_)).transposed().to_quaternion()
            flex=1 if ((Matrix.Rotation(math.radians(10),3,x_)@v)-v).dot(fwd)<0 else -1
            lim=[(-3,125) if flex>0 else (-125,3),(-3,3),(-3,3)]
    elif n.startswith('upperarm'):q=body_frame(par);lim=[(-50,50),(-35,35),(-35,35)] if (n=='upperarm_l' and KP) else [(-80,80),(-50,50),(-60,60)]
    elif n.startswith('thigh'):q=body_frame(par);lim=[(-90,90) if IMP else HIP,(-12,12),(-10,10)]
    elif n.startswith('foot') and IMP:
        # ankle-fix: +-50 deg let the lying boots roll 79 deg against the shin; boot range about the foot's own sideways axis
        x_=(bwS(n).to_3x3()@FOOTG[n[-1]]['lf']).normalized();y_=bwS(par).to_3x3()@Vector((0,1,0));y_=(y_-x_*y_.dot(x_)).normalized()
        q=Matrix((x_,y_,x_.cross(y_))).transposed().to_quaternion();lim=[(-30,30),(-8,8),(-8,8)]
    elif n.startswith(('hand','foot')):lim=[(-15,15),(-10,10),(-12,12)]
    elif n.startswith('ball_'):
        # toe-crumple report: +-35 deg about the (already folded) handoff pose let the boots crumple. A boot toe may
        # straighten from its handoff bend to TOE_MIN (slightly toward the sole) and not bend further toward the top.
        # boot-fix run 4: hinged on the body's sideways axis, the toed-out feet's toes bent up to 18 deg sideways in the
        # fall; the hinge is the foot's own lateral axis (the toe bends in the foot's plane, 3 deg sideways at most)
        g_=TOEGEO[n[-1]];x_=(bwS(par).to_3x3()@g_['lt']).normalized();y_=bwS(par).to_3x3()@(g_['rel']@Vector((0,1,0)));y_=(y_-x_*y_.dot(x_)).normalized()
        q=Matrix((x_,y_,x_.cross(y_))).transposed().to_quaternion()
        Wr=rig.matrix_world.to_3x3();th0=toe_pitch(n[-1],Wr.inverted()@bwS(par).to_3x3(),Wr.inverted()@bwS(n).to_3x3())
        fr_=rig.data.bones[par];br_=rig.data.bones[n];tr_=fr_.matrix_local.to_3x3().inverted()@(br_.matrix_local.to_3x3()@Vector((0,1,0)))
        lt_=bwS(par).to_3x3()@tr_.cross(fr_.matrix_local.to_3x3().inverted()@Vector((0,0,1)))
        # Sense measured, not assumed: with sg=+1 for x.lt>0 the toes bent on to 100/120 deg after the handoff (limits mirrored)
        sg=-1 if x_.dot(lt_)>0 else 1
        lo_,hi_=TOE_MIN-th0,2.;lim=[(lo_,hi_) if sg>0 else (-hi_,-lo_),(-3,3),(-3,3)];toe_handoff[n]=dict(pitch_deg=th0,sign=sg,limit=lim[0])
    elif n=='Head':lim=[HEADL,(-18,18),(-25,25)]
    elif n=='neck_01':lim=[NECK,(-8,8),(-12,12)]
    elif n.startswith('spine_'):q=body_frame(par);lim=[SPINE_FLEX[n],(-4,4),(-4,4)]
    elif n.startswith('clavicle_'):lim=[(-8,8),(-6,6),(-6,6)]
    sp_=SPRING.get(n.split('_')[0] if n.startswith(('upperarm','lowerarm')) else n)
    if n=='upperarm_l' and KP:sp_=(3.5,.7)   # kneelpush run 4: the strapped shield whipped the loose arm
    e=joint(par,n,bwS(n).translation,q,lim,sp_)
    if n.startswith('calf_') and VARIANT=='ragdoll':
        # (kneelpush run 2: forcing the knees open from an upright tucked-toe kneel threw the body, head 9.5 m/s)
        # R4: the knee's lower limit opens over the fall so the shins unfold from the kneel
        c=e.rigid_body_constraint;c.keyframe_insert('limit_ang_x_lower',frame=RB-1);c.limit_ang_x_lower=math.radians(bend-55);c.keyframe_insert('limit_ang_x_lower',frame=RB+23)
if 'shield' in rag:
    e=bpy.data.objects.new('R98 rag strap shield',None);rag_col.objects.link(e);e.location=bwS('lowerarm_l').translation;e.hide_render=True
    bpy.context.view_layer.objects.active=e;bpy.ops.rigidbody.constraint_add();c=e.rigid_body_constraint
    c.type='FIXED';c.object1=rag['lowerarm_l'];c.object2=rag['shield'];c.disable_collisions=True;c.use_override_solver_iterations=True;c.solver_iterations=100;rag_joints.append(e)
    if VARIANT=='straps':
        # straps run 3-4: kneeling, the kite shield's point rests on the ground; held unbreakable past release it levered the
        # arm overhead as he pitched forward. Breakable from the start: the point taking his weight is the impact that
        # makes the straps give, and the shield topples on its own.
        c.use_breaking=True;c.breaking_threshold=STRAP_BREAK
        # straps run 5: once the strap broke, its collision exclusion went with it and the forearm, nested in the shield's
        # hollow, blasted the shield into the air. A separate permanent no-collide keeps them apart after the break.
        e2=bpy.data.objects.new('R98 rag nocollide lowerarm_l shield',None);rag_col.objects.link(e2);e2.hide_render=True
        bpy.context.view_layer.objects.active=e2;bpy.ops.rigidbody.constraint_add();c2=e2.rigid_body_constraint
        c2.type='GENERIC';c2.object1=rag['lowerarm_l'];c2.object2=rag['shield'];c2.disable_collisions=True;rag_joints.append(e2)
import bmesh
from mathutils.bvhtree import BVHTree
def hull_tree(o):
    bm=bmesh.new()
    for v in o.data.vertices:bm.verts.new(o.matrix_world@v.co)
    bmesh.ops.convex_hull(bm,input=list(bm.verts));tr=BVHTree.FromBMesh(bm);bm.free();return tr
jointed={frozenset((PB[n].parent.name,n)) for n in RSPEC if PB[n].parent and PB[n].parent.name in RSPEC}|({frozenset(('lowerarm_l','shield'))} if 'shield' in rag else set())
trees={n:hull_tree(o) for n,o in rag.items()};names_=list(rag);excluded=[]
start_low={n:round(min((o.matrix_world@v.co).z for v in o.data.vertices),4) for n,o in rag.items()}
print('## R98 rag start lowest z',json.dumps(sorted(start_low.items(),key=lambda x:x[1])[:8]),flush=True)
for i,a_ in enumerate(names_):
    for b_ in names_[i+1:]:
        if frozenset((a_,b_)) in jointed:continue
        if trees[a_].overlap(trees[b_]):
            e=bpy.data.objects.new('R98 rag nocollide '+a_+' '+b_,None);rag_col.objects.link(e);e.hide_render=True
            bpy.context.view_layer.objects.active=e;bpy.ops.rigidbody.constraint_add();c=e.rigid_body_constraint
            c.type='GENERIC';c.object1=rag[a_];c.object2=rag[b_];c.disable_collisions=True;rag_joints.append(e);excluded.append([a_,b_])
bpy.ops.mesh.primitive_cube_add(size=2,location=(0,0,-.25));rfloor=bpy.context.object;rfloor.scale=(6,6,.25);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
bpy.ops.rigidbody.object_add();rfloor.rigid_body.type='PASSIVE';rfloor.rigid_body.friction=.8;rfloor.rigid_body.restitution=0.;rfloor.rigid_body.collision_collections=[True]*20;rfloor.hide_render=True
# Impulse run 1: joints stretched under the shove and the rebuilt leg chain put the boots 5 cm under the floor; a
# stiffer solve keeps the bodies together. Reconstruction error is recorded below.
RSUB,RITER=(80,250) if IMP else (20,100)
rworld=scene.rigidbody_world;rworld.substeps_per_frame=RSUB;rworld.solver_iterations=RITER;rworld.time_scale=1.;rworld.point_cache.frame_start=S0;rworld.point_cache.frame_end=RSIM_END;scene.gravity=(0,0,-9.81)
RAGT={}
for f in range(S0,RSIM_END+1):
    setf(f);dg=bpy.context.evaluated_depsgraph_get();RAGT[f]={n:o.evaluated_get(dg).matrix_world@roff[n].inverted() for n,o in rag.items()}
head_drop=[(RAGT[f]['Head'].translation.z-RAGT[f+1]['Head'].translation.z)*30 for f in range(RB,RSIM_END)]
strap_broke=None
if 'shield' in RAGT[S0]:
    fit0=RAGT[S0]['lowerarm_l'].inverted()@RAGT[S0]['shield'].translation
    strap_broke=next((f for f in range(S0,RSIM_END+1) if ((RAGT[f]['lowerarm_l']@fit0)-RAGT[f]['shield'].translation).length>.02),None)
    print('## R98 strap gives at frame',strap_broke,flush=True)
# Joint gaps in the simulation itself: the child's head in its parent's frame should stay where it was at S0.
joint_gap={}
for n in RSPEC:
    pn=PB[n].parent.name if PB[n].parent else None
    if pn not in RSPEC:continue
    loc0=RAGT[S0][pn].inverted()@RAGT[S0][n].translation
    g=max(((RAGT[f][pn]@loc0)-RAGT[f][n].translation).length for f in range(S0,RSIM_END+1))
    joint_gap[n]=round(g,4)
print('## R98 joint gaps',json.dumps(sorted(joint_gap.items(),key=lambda x:-x[1])[:8]),flush=True)
dg=bpy.context.evaluated_depsgraph_get();first_touch={}
for f in range(RB,RSIM_END+1):
    setf(f);dg=bpy.context.evaluated_depsgraph_get()
    for n in ('hand_l','hand_r','lowerarm_l','lowerarm_r','spine_03','Head'):
        if n in first_touch:continue
        o=rag[n].evaluated_get(dg);low=min((o.matrix_world@v.co).z for v in rag[n].data.vertices)
        if low<.02:first_touch[n]=f
rag_record=dict(handoff_frame=RB,toe_handoff=toe_handoff,arm_clearance=arm_record,impulse=dict(push_mps_at_head=PUSH,method='rigid forward tip about the '+('ankles' if VARIANT=='impulse' else 'knees')+' over the handoff frame',strapped_shield=True,sword_dropped_at_frame=RB) if IMP else None,reach=dict(frames=list(REACH),forward_m=REACH_FWD,down_m=REACH_DOWN,out_m=REACH_OUT),self_collision_excluded_at_handoff=excluded,springs=SPRING,hull_meshes_skipped=hull_skipped,collision_shapes={n:(len(hullpts[n]) if n!='Head' else 'helmet') for n in RSPEC},simulation_end=RSIM_END,engine='Blender 4.4 Bullet',substeps=20,iterations=100,bodies={n:dict(radius=r,mass=m_) for n,(r,m_) in RSPEC.items()},
    limits_deg=rag_limits,linear_damping=DAMP_LIN,angular_damping=dict(DAMP_ANG,default=DAMP_ANG_DEFAULT),restitution=0.,self_collision=True,
    first_floor_contact_frame=first_touch,head_fall_m=RAGT[RB]['Head'].translation.z-RAGT[RSIM_END]['Head'].translation.z,peak_head_bone_drop_mps=max(head_drop))
print('## R98 ragdoll',json.dumps({k:v for k,v in rag_record.items() if k not in ('bodies','limits_deg')}),flush=True)
assert rag_record['head_fall_m']>.4,('ragdoll did not collapse',rag_record['head_fall_m'])
for o in list(rag.values())+rag_joints+[rfloor]:bpy.data.objects.remove(o,do_unlink=True)
bpy.data.collections.remove(rag_col);bpy.ops.rigidbody.world_remove()
ORDER=sorted(RSPEC,key=lambda n:len(PB[n].parent_recursive))
def rag_apply(t):
    f=min(t,RSIM_END);a=int(f);b=min(a+1,RSIM_END);w=f-a
    for n in ORDER:
        Ma=RAGT[a][n];Mb=RAGT[b][n];rot=Ma.to_quaternion().slerp(Mb.to_quaternion(),w)
        head=Ma.translation.lerp(Mb.translation,w) if n=='pelvis' else W@PB[n].head
        PB[n].matrix=Wi@Matrix.LocRotScale(head,rot,Vector((1,1,1)));keep_scale(n)
    if w==0 and t<=RSIM_END:
        for n in RSPEC:
            e_=((W@PB[n].head)-Ma_head(a,n)).length
            if e_>RECON_BONE.get(n,(0,0))[0]:RECON_BONE[n]=(e_,a)
        RECON[0]=max(v[0] for v in RECON_BONE.values())
RECON=[0.];RECON_BONE={}
def Ma_head(a,n):return RAGT[a][n].translation
SOFT_PHI={};soft_record=None
if VARIANT=='r4soft':
    helm_=bpy.data.objects['Vanguard_War_Helmet'];hlow=lambda:min(v.z for v in worldverts(helm_))
    def neck_extend(phi):
        if phi<1e-9:return
        lat_=(W@PB['clavicle_r'].head)-(W@PB['clavicle_l'].head);lat_.normalize()
        for n,f in (('neck_01',.4),('Head',.6)):
            p_=W@PB[n].head;PB[n].matrix=Wi@(T(p_)@Matrix.Rotation(SGN*phi*f,4,lat_)@T(-p_)@(W@PB[n].matrix));keep_scale(n)
    SGN=1.;apply_source(40);shift_pelvis(DELTA);z0=hlow();neck_extend(math.radians(10));SGN=1. if hlow()>z0 else -1.
    apply_source(60);shift_pelvis(DELTA);rest_=hlow();ts_=[SOFT_WIN[0]+i*.25 for i in range(int((SOFT_WIN[1]-SOFT_WIN[0])*4)+1)];need_=[]
    for t in ts_:
        apply_source(t);shift_pelvis(DELTA)
        if hlow()>=rest_-.002:need_.append(0.);continue
        base_={n:PB[n].matrix.copy() for n in ('neck_01','Head')};lo,hi=0.,SOFT_PHI_MAX
        for _ in range(12):
            mid=(lo+hi)/2
            for n in ('neck_01','Head'):PB[n].matrix=base_[n];keep_scale(n)
            neck_extend(mid)
            if hlow()>=rest_-.002:hi=mid
            else:lo=mid
        need_.append(hi)
    dil_=[max(need_[max(0,i-2):i+3]) for i in range(len(need_))];ker_=[math.exp(-(k/2.5)**2) for k in range(-6,7)]
    phis_=[min(SOFT_PHI_MAX,sum(dil_[min(len(dil_)-1,max(0,i+k-6))]*w_ for k,w_ in enumerate(ker_))/sum(ker_)) for i in range(len(dil_))]
    phis_[0]=phis_[-1]=0.
    SOFT_PHI=dict(zip([round(t*4) for t in ts_],phis_))
    soft_record=dict(window=list(SOFT_WIN),rest_helmet_m=rest_,max_extension_deg=math.degrees(max(phis_)),unreachable=sum(1 for x in need_ if x>=SOFT_PHI_MAX-1e-6),sign=SGN)
    print('## R98 soft head',json.dumps(soft_record),flush=True)
# Every visible body mesh counts for floor contact (ragdoll run 5: the leather-scale arm overlay, not skinned to the rig,
# went 6 mm under the floor). Equipment is excluded: it has its own drops.
floor_meshes=[o for o in original_visible if o.name not in ('Vanguard_Sword','Vanguard_Kite_Shield','Vanguard_Belt_Scabbard','Vanguard_Sword_Sheathed','Cube') and not o.name.startswith('Vanguard_Javelin')]
apply_source(0);shift_pelvis(DELTA);kneel(0)
floor_meshes=[o for o in floor_meshes if min(v.z for v in worldverts(o))>-.01]   # body meshes stand on the floor; helpers sit below it
kneel_lift=0.;kneel_dips=[];rag_lift=0.;rag_dips=[]
for t in times:
    apply_source(t);shift_pelvis(DELTA)
    if t<KF:kneel(t)
    if KP and t<=RB:reach(t);arm_clear(t)
    if VARIANT=='ragdoll':
        if t<=RB:reach(t)
        else:rag_apply(t)
    elif IMP and t>RB:rag_apply(t)
    elif IMP and t>=S0:
        scripted={n:(W@PB[n].matrix).copy() for n in ORDER};rag_apply(t);w_=smooth(S0,RB,t)
        for n in ORDER:
            A_=scripted[n];B_=W@PB[n].matrix
            PB[n].matrix=Wi@Matrix.LocRotScale(A_.translation.lerp(B_.translation,w_) if n=='pelvis' else W@PB[n].head,A_.to_quaternion().slerp(B_.to_quaternion(),w_),Vector((1,1,1)));keep_scale(n)
    if SOFT_PHI:neck_extend(SOFT_PHI.get(round(t*4),0.))
    low=min(v.z for o in floor_meshes for v in worldverts(o));lift=max(0,.004-low)
    if t>RB:
        rag_lift=max(rag_lift,lift)
        if lift>.006:rag_dips.append((t,round(lift,4),min(((v.z,o.name) for o in floor_meshes for v in worldverts(o)))[1]))
    if t<KF and not (IMP and t>=S0):
        kneel_lift=max(kneel_lift,lift)
        if lift>.006:
            worst=min(((v.z,o.name,tuple(round(c,3) for c in v)) for o in skinned for v in worldverts(o)));kneel_dips.append((t,round(lift,4),worst[1],worst[2]))
    if lift:
        p=PB['pelvis'];base=p.parent.matrix@p.parent.bone.matrix_local.inverted()@p.bone.matrix_local
        p.location+=base.to_3x3().inverted()@W.to_3x3().inverted()@Vector((0,0,lift));bpy.context.view_layer.update()
    poses.append({p.name:(p.rotation_quaternion.copy(),p.location.copy(),p.scale.copy()) for p in PB});lifts.append(lift)
kneel_record['max_floor_lift_during_kneel_m']=kneel_lift;kneel_record['dips']=kneel_dips[:40]
print('## R98 kneel',json.dumps(kneel_record),flush=True)
assert kneel_lift<.006 and kneel_record['toe_joint_drift_while_planted_m']<.005 and kneel_record['ankle_error_m']<.005,kneel_record
keys={};prev={}
for t,row in zip(times,poses):
    for n,(q,loc,scale) in row.items():
        if n in prev:q.make_compatible(prev[n])
        prev[n]=q.copy()
        for field,val in [('rotation_quaternion',q),('location',loc),('scale',scale)]:put(keys,f'pose.bones["{n}"].{field}',val,t)
action=ac.write_keys('Vanguard_R98_Guided_Bullet_Melee_Death',rig,keys);ac.play(rig,action);setf(0)

# ---- sword and shield: death-only copies sharing the original meshes; originals hidden for this action
names={'shield':('Vanguard_Kite_Shield','lowerarm_l'),'sword':('Vanguard_Sword','hand_r')}
copies={};mounts={};originals={}
for k,(n,bone) in names.items():
    o=bpy.data.objects[n];assert o.parent==rig and o.parent_bone==bone,(n,o.parent_bone)
    c=o.copy();c.data=o.data;c.name='Vanguard_R98_Death_'+k;scene.collection.objects.link(c);c.animation_data_clear()
    c.parent=None;c.matrix_parent_inverse=Matrix.Identity(4);c.rotation_mode='QUATERNION';c.hide_render=False;c.hide_viewport=False;c.hide_set(False)
    assert not c.modifiers and not c.constraints;copies[k]=c;originals[k]=o
    mounts[k]=(rig.matrix_world@rig.pose.bones[bone].matrix).inverted()@o.matrix_world
localcoords={k:[v.co.copy() for v in c.data.vertices] for k,c in copies.items()}
held=lambda k,t:(setf(t),rig.matrix_world@rig.pose.bones[names[k][1]].matrix@mounts[k])[1]
SUB=4;SIDE={'shield':1,'sword':-1};MASS={'shield':3,'sword':1.3};SPEED={'shield':1.4,'sword':1.2}
ROLL={'shield':4,'sword':4};ANGDAMP={'shield':.65,'sword':.65};GUIDE={'shield':(.4,12,24)}
if IMP:
    REL={'shield':None,'sword':RB};samples={};floor_lift={};strap_record=None
    if VARIANT=='straps':
        # straps run 7 (author choice "Straps give on impact"): the shield is strapped (follows the forearm exactly) until
        # its first ground contact, then the straps give: a separate Blender 4.4 Bullet drop from that frame, starting
        # with the forearm's motion (kinematic over the two frames before), at 4x time resolution, floor only.
        TC=next((f for f in range(RB+1,RSIM_END+1) if min((held('shield',f)@v).z for v in localcoords['shield'])<=0.),RSIM_END)   # first frame the strapped shield meets the ground
        # straps runs 11-14: held nearly flat (7 deg), any outward tip levered the sword's hilt up and stood it on its point
        # (63 deg); dropped flat beside him his right arm and helmet fell through it (frames 28-40), and thrown forward it
        # toppled into the still-strapped shield (kinematic), which batted it 3.8 m up. Each prop drops in its own
        # collision group (floor only, so nothing kinematic can bat it); the sword is dropped flat (no tip) and the build
        # simulates several throws to his right and back in one world, keeping the first that never intersects the
        # baked body or the shield.
        SCAN=[(0,.8),(30,.8),(60,.8),(0,1.4),(30,1.4),(60,1.4),(90,1.),(-30,1.2),(45,2.)]
        # ankle-fix run: with the feet tucked on the toe caps he falls further onto his left; his helmet, arm and skirt
        # then lay through the shield dropped beside him (frames 38-82). The shield may also slide outward as the straps
        # give; candidates are scanned like the sword's and the first that the body never intersects is kept.
        SHS=[0.,.5,.8,1.1,1.4]
        DROP={'shield%d'%i_:dict(prop='shield',at=TC,speed=v_,tip=6.,out=None) for i_,v_ in enumerate(SHS)}
        for i_,(ang,spd) in enumerate(SCAN):
            dr_=(lat_rb*math.cos(math.radians(ang))-fwd*math.sin(math.radians(ang)));dr_.z=0;DROP['sword%d'%i_]=dict(prop='sword',at=RB,speed=spd,tip=0.,out=dr_.normalized(),angle_deg=ang)
        dprox={};doff={}
        for gi_,(k,dk) in enumerate(DROP.items()):
            pr_=dk['prop'];sc_=localcoords[pr_];cen=sum(sc_,Vector())/len(sc_);doff[k]=Matrix.Translation(cen);Tk=dk['at']
            mesh=bpy.data.meshes.new('R98 '+k+' drop collider');mesh.from_pydata([list(v-cen) for v in sc_],[],[])
            sp=bpy.data.objects.new('R98 '+k+' drop',mesh);scene.collection.objects.link(sp);sp.matrix_world=held(pr_,Tk-2)@doff[k]
            bpy.context.view_layer.objects.active=sp;bpy.ops.rigidbody.object_add();sp.rotation_mode='QUATERNION';rb=sp.rigid_body
            rb.collision_shape='CONVEX_HULL';rb.mass={'shield':3,'sword':1.3}[pr_];rb.friction=.9;rb.restitution=.01;rb.linear_damping=.45;rb.angular_damping=.3;rb.use_margin=True;rb.collision_margin=.002
            rb.collision_collections=[j_==gi_ for j_ in range(20)]
            # straps run 9: released upright on its point the shield balanced for ~1 s; it tips outward (away from the
            # body) about its lowest point over the last kinematic frame.
            out_=dk['out'] or (held(pr_,Tk)@cen)-bw('pelvis').translation;out_=out_.copy();out_.z=0;out_.normalize()
            tax=Vector((0,0,1)).cross(out_).normalized()
            pk={};last=None
            for P in range(SUB*(Tk-2),SUB*Tk+1):
                # straps run 8: the forearm path dips under the floor before contact; unclamped keys started the drop inside it
                Mh=held(pr_,P/SUB);Mh.translation.z+=max(0,.004-min((Mh@v).z for v in sc_))
                if P>SUB*(Tk-1):
                    x_=(P-SUB*(Tk-1))/SUB;low_=min((Mh@v for v in sc_),key=lambda q_:q_.z)
                    Mh=T(out_*dk['speed']*x_/30)@T(low_)@Matrix.Rotation(math.radians(dk['tip'])*x_,4,tax)@T(-low_)@Mh
                    Mh.translation.z+=max(0,.004-min((Mh@v).z for v in sc_))
                loc,q,sc=(Mh@doff[k]).decompose()
                if last:q.make_compatible(last)
                last=q.copy();put(pk,'location',loc,P);put(pk,'rotation_quaternion',q,P);put(pk,'scale',sc,P)
            ac.write_keys('R98 '+k+' release',sp,pk);rb.kinematic=True;sp.keyframe_insert('rigid_body.kinematic',frame=SUB*Tk-1);rb.kinematic=False;sp.keyframe_insert('rigid_body.kinematic',frame=SUB*Tk);dprox[k]=sp
        bpy.ops.mesh.primitive_cube_add(size=2,location=(0,0,-.25));fl=bpy.context.object;fl.scale=(6,6,.25);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);bpy.ops.rigidbody.object_add();fl.rigid_body.type='PASSIVE';fl.rigid_body.friction=.9;fl.hide_render=True
        fl.rigid_body.collision_collections=[True]*20
        P0=SUB*(min(d['at'] for d in DROP.values())-2)
        wd=scene.rigidbody_world;wd.substeps_per_frame=20;wd.solver_iterations=100;wd.time_scale=1/SUB;wd.point_cache.frame_start=P0;wd.point_cache.frame_end=SUB*82
        STRJ={k:{} for k in DROP}
        for P in range(P0,SUB*82+1):
            setf(P);dg=bpy.context.evaluated_depsgraph_get()
            for k,sp in dprox.items():STRJ[k][P]=sp.evaluated_get(dg).matrix_world@doff[k].inverted()
        for sp in list(dprox.values())+[fl]:bpy.data.objects.remove(sp,do_unlink=True)
        bpy.ops.rigidbody.world_remove()
        drop_rise={k:max((STRJ[k][P]@cen_).z for P in range(SUB*DROP[k]['at'],SUB*82+1))-(STRJ[k][SUB*DROP[k]['at']]@cen_).z for k,cen_ in ((k,sum(localcoords[DROP[k]['prop']],Vector())/len(localcoords[DROP[k]['prop']])) for k in DROP)}
        # surface intersections of each sword throw with the baked body meshes and the shield (verify.py's test, every frame)
        BODYM=('Vanguard_Fantasy_Scale_Torso_Skirt_R17','Vanguard_War_Helmet','Male_Peasant_Legs','Male_Peasant_Feet','Male_Peasant_Arms')
        def wtree(o_,dg_):
            e_=o_.evaluated_get(dg_);me_=e_.to_mesh();M_=e_.matrix_world;tr_=BVHTree.FromPolygons([M_@v.co for v in me_.vertices],[list(f_.vertices) for f_ in me_.polygons],all_triangles=False);e_.to_mesh_clear();return tr_
        polys_={k_:[list(f_.vertices) for f_ in copies[k_].data.polygons] for k_ in copies}
        ptree=lambda pr_,M_:BVHTree.FromPolygons([M_@v for v in localcoords[pr_]],polys_[pr_],all_triangles=False)
        def trj(k,f):
            ft=min(f,82)*SUB;a_=int(ft);b_=min(a_+1,SUB*82);la,qa,sa=STRJ[k][a_].decompose();lb,qb,sb=STRJ[k][b_].decompose()
            return Matrix.LocRotScale(la.lerp(lb,ft-a_),qa.slerp(qb,ft-a_),sa.lerp(sb,ft-a_))
        SCANF=sorted(set(range(RB,83))|{f for f in phases if f>=RB})   # whole frames and the native sprite frames
        BT={}
        def btrees(f):
            if f not in BT:setf(f);dg=bpy.context.evaluated_depsgraph_get();BT[f]=[wtree(bpy.data.objects[n_],dg) for n_ in BODYM]
            return BT[f]
        # the shipped shield path: R95's flat settle 8-28 frames after the straps give (straps run 10), exactly as baked
        # below; scanned raw, every slide was clean while the settle turned the shield into his helmet (frames 42-82)
        # (the sword gets the same settle 8-28 frames after its own release)
        SNORM={};STC={}
        for pr_ in ('shield','sword'):_v,_ax=np.linalg.eigh(np.cov(np.asarray([list(v) for v in localcoords[pr_]]).T));SNORM[pr_]=Vector(_ax[:,0])
        def srow(k,t):
            pr_=DROP[k]['prop'];T0=DROP[k]['at'];sc0=localcoords[pr_];M_=held(pr_,t) if t<T0 else trj(k,t)
            M_=M_.copy();M_.translation.z+=max(0,.004-min((M_@v).z for v in sc0));return M_
        def settled(k,t):
            pr_=DROP[k]['prop'];T0=DROP[k]['at'];sc0=localcoords[pr_]
            if k not in STC:
                ref_=srow(k,T0+8);bq_=ref_.to_quaternion();wn_=bq_@SNORM[pr_];tq_=wn_.rotation_difference(Vector((0,0,1 if wn_.z>=0 else -1)))@bq_;e_=srow(k,82)
                tg_=Matrix.LocRotScale(e_.translation.copy(),tq_,e_.to_scale());tg_.translation.z+=.004-min((tg_@v).z for v in sc0);STC[k]=tg_
            b_=srow(k,t);w_=smooth(T0+8,T0+28,t);l1,q1,s1=b_.decompose();l2,q2,s2=STC[k].decompose()
            M_=Matrix.LocRotScale(l1.lerp(l2,w_),q1.slerp(q2,w_),s1.lerp(s2,w_));M_.translation.z+=max(0,.004-min((M_@v).z for v in sc0));return M_
        shits={k:0 for k in DROP if k.startswith('shield')}
        for f in SCANF:
            if f<TC:continue
            bt_=btrees(f)
            for k in shits:
                tr_=ptree('shield',settled(k,f));shits[k]+=sum(len(tr_.overlap(t_)) for i_,t_ in enumerate(bt_) if not (BODYM[i_]=='Male_Peasant_Arms' and f<TC+3))
        sok=[k for k in shits if shits[k]==0 and drop_rise[k]<.05]
        spick=sok[0] if sok else min(shits,key=lambda k:(drop_rise[k]>=.05,shits[k]))
        print('## R98 shield scan',json.dumps({k:dict(speed=DROP[k]['speed'],hits=shits[k],rise=round(drop_rise[k],3)) for k in shits}),'pick',spick,flush=True)
        STRJ['shield']=STRJ[spick]
        hits_={k:0 for k in DROP if k.startswith('sword')}
        for f in SCANF:
            bt_=btrees(f);Msh=held('shield',f) if f<TC else settled(spick,f);st_=ptree('shield',Msh)
            for k in hits_:
                # as verify.py: the grip is inside the fist until 3 frames after the release
                tr_=ptree('sword',settled(k,f));hits_[k]+=sum(len(tr_.overlap(t_)) for i_,t_ in enumerate(bt_+[st_]) if not (BODYM[i_:i_+1]==('Male_Peasant_Arms',) and f<RB+3))
        ok_=[k for k in hits_ if hits_[k]==0 and drop_rise[k]<.05]
        pick=ok_[0] if ok_ else min(hits_,key=lambda k:(hits_[k],drop_rise[k]))
        print('## R98 sword scan',json.dumps({k:dict(angle_deg=DROP[k]['angle_deg'],speed=DROP[k]['speed'],hits=hits_[k],rise=round(drop_rise[k],3)) for k in hits_}),'pick',pick,flush=True)
        assert drop_rise[spick]<.05 and drop_rise[pick]<.05,drop_rise
        SPEED={'shield':DROP[spick]['speed'],'sword':DROP[pick]['speed']};ROLL={'shield':6.,'sword':0.};ANGDAMP={'shield':.3,'sword':.3};GUIDE={}   # manifest record
        STRJ['sword']=STRJ[pick];sword_throw=dict(angle_back_from_right_deg=DROP[pick]['angle_deg'],speed_mps=DROP[pick]['speed'],scan_hits=hits_[pick])
        shield_slide=dict(speed_mps=DROP[spick]['speed'],scan_hits=shits[spick],candidates_mps=SHS)
        REL['sword']=RB
        REL['shield']=TC;strap_record=dict(gave_at_frame=TC,method='follows the baked forearm until first ground contact, then a separate Bullet drop',sword_throw=sword_throw,shield_slide=shield_slide)
        print('## R98 straps give at',TC,'sword drops at',RB,flush=True)
    for k in copies:
        rows=[];lf=[]
        for t in times:
            if t<S0 or (k=='shield' and STRAP) or (VARIANT=='straps' and t<REL[k]):matrix=held(k,t)
            elif VARIANT=='straps':
                P_=min(t,82)*SUB;a_=int(P_);b_=min(a_+1,SUB*82);la,qa,sa=STRJ[k][a_].decompose();lb,qb,sb=STRJ[k][b_].decompose();matrix=Matrix.LocRotScale(la.lerp(lb,P_-a_),qa.slerp(qb,P_-a_),sa.lerp(sb,P_-a_))
            else:
                f_=min(t,RSIM_END);a_=int(f_);b_=min(a_+1,RSIM_END);la,qa,sa=RAGT[a_][k].decompose();lb,qb,sb=RAGT[b_][k].decompose()
                matrix=Matrix.LocRotScale(la.lerp(lb,f_-a_),qa.slerp(qb,f_-a_),sa.lerp(sb,f_-a_))
            lift=0. if (k=='shield' and STRAP) else max(0,.004-min((matrix@v).z for v in localcoords[k]));matrix.translation.z+=lift;lf.append(lift);rows.append(matrix)
        samples[k]=rows;floor_lift[k]=max(lf)
else:
    SUB=4;SIDE={'shield':1,'sword':-1};MASS={'shield':3,'sword':1.3};SPEED={'shield':1.4,'sword':1.2}
    # Run 2: the shield landed on its point beside him and his hand swept through it at phase 10. Run 3: a 10 deg/frame
    # tip turned its top inward, through the arm and under the falling head. Keep R95's release (4 deg/frame, damping .65)
    # and, as R95 did for its shield, guide it outward (+0.4 m over frames 12-24), retaining its simulated spin and landing.
    ROLL={'shield':4,'sword':4};ANGDAMP={'shield':.65,'sword':.65};GUIDE={'shield':(.4,12,24)}
    proxies={};offsets={};first={}
    for k in copies:
        r=REL[k];first[k]=held(k,r);center=sum(localcoords[k],Vector())/len(localcoords[k]);offsets[k]=Matrix.Translation(center)
        mesh=bpy.data.meshes.new('R98 '+k+' collider');mesh.from_pydata([list(v-center) for v in localcoords[k]],[],[])
        proxy=bpy.data.objects.new('R98 '+k+' physics',mesh);scene.collection.objects.link(proxy);proxy.matrix_world=first[k]@offsets[k]
        bpy.context.view_layer.objects.active=proxy;bpy.ops.rigidbody.object_add();proxy.rotation_mode='QUATERNION';proxy.hide_render=True;rb=proxy.rigid_body
        rb.collision_shape='CONVEX_HULL';rb.mass=MASS[k];rb.friction=.9;rb.restitution=.01;rb.linear_damping=.45;rb.angular_damping=ANGDAMP[k];rb.use_margin=True;rb.collision_margin=.002
        pk={};last=None;s=SIDE[k]
        # Kinematic in the hand from the simulation start until its own release (quarter-frame keys).
        for P in range(SUB*START,SUB*r):
            loc,q,sc=(held(k,P/SUB)@offsets[k]).decompose()
            if last:q.make_compatible(last)
            last=q.copy();put(pk,'location',loc,P);put(pk,'rotation_quaternion',q,P);put(pk,'scale',sc,P)
        for f in range(r,r+3):
            mat=first[k].copy();rotation=Quaternion(Vector((0,1,0)),math.radians(s*ROLL[k]*(f-r)))
            mat=Matrix.Translation(mat.translation)@rotation.to_matrix().to_4x4()@Matrix.Translation(-mat.translation)@mat
            mat.translation+=Vector((s*SPEED[k]*(f-r)/30,0,-.5*9.81*((f-r)/30)**2))
            low=min((mat@v).z for v in localcoords[k]);mat.translation.z+=max(0,.008-low)
            loc,q,sc=(mat@offsets[k]).decompose()
            if last:q.make_compatible(last)
            last=q.copy();put(pk,'location',loc,SUB*f);put(pk,'rotation_quaternion',q,SUB*f);put(pk,'scale',sc,SUB*f)
        ac.write_keys('R98 controlled '+k+' release',proxy,pk);rb.kinematic=True;proxy.keyframe_insert('rigid_body.kinematic',frame=SUB*(r+2));rb.kinematic=False;proxy.keyframe_insert('rigid_body.kinematic',frame=SUB*(r+3));proxies[k]=proxy
    bpy.ops.mesh.primitive_cube_add(size=2,location=(0,0,-.25));floor=bpy.context.object;floor.scale=(6,6,.25);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);bpy.ops.rigidbody.object_add();floor.rigid_body.type='PASSIVE';floor.rigid_body.friction=.9;floor.hide_render=True
    world=scene.rigidbody_world;world.substeps_per_frame=20;world.solver_iterations=100;world.time_scale=1/SUB;world.point_cache.frame_start=SUB*RELEASE;world.point_cache.frame_end=SUB*82;scene.gravity=(0,0,-9.81);trajectory={}
    for f in range(SUB*RELEASE,SUB*82+1):
        setf(f);dg=bpy.context.evaluated_depsgraph_get();trajectory[f]={k:[list(r) for r in p.evaluated_get(dg).matrix_world] for k,p in proxies.items()}
    assert len(world.collection.objects)==len(proxies)+1
    assert max((Matrix(trajectory[SUB*(REL[k]+3)][k]).translation-Matrix(trajectory[SUB*82][k]).translation).length for k in proxies)>.25
    (out/'equipment_trajectory.json').write_text(json.dumps(trajectory)+'\n')
    samples={};floor_lift={}
    for k in copies:
        rows=[];lf=[]
        for t in times:
            if t<REL[k]:matrix=held(k,t)
            else:
                ft=min(t,82)*SUB;a=int(ft);b=min(a+1,SUB*82);la,qa,sa=Matrix(trajectory[a][k]).decompose();lb,qb,sb=Matrix(trajectory[b][k]).decompose()
                matrix=Matrix.LocRotScale(la.lerp(lb,ft-a),qa.slerp(qb,ft-a),sa.lerp(sb,ft-a))@offsets[k].inverted()
            if k in GUIDE:g,a0,a1=GUIDE[k];matrix.translation.x+=SIDE[k]*g*smooth(a0,a1,t)
            lift=max(0,.004-min((matrix@v).z for v in localcoords[k]));matrix.translation.z+=lift;lf.append(lift);rows.append(matrix)
        samples[k]=rows;floor_lift[k]=max(lf)
    for p in list(proxies.values())+[floor]:bpy.data.objects.remove(p,do_unlink=True)
    bpy.ops.rigidbody.world_remove()
settle={}
for k,rows in samples.items():
    if IMP and VARIANT!='straps':
        pk={};last=None
        for i,matrix in enumerate(rows):
            loc,q,s_=matrix.decompose()
            if last:q.make_compatible(last)
            last=q.copy();put(pk,'location',loc,i*.25);put(pk,'rotation_quaternion',q,i*.25);put(pk,'scale',s_,i*.25)
        ac.write_keys('Vanguard_R98_'+k+'_Ragdoll',copies[k],pk);continue
    # Run 4: the curved shield rolled back onto its edge at phases 15-16; settle from 12 frames after release (R95: 20).
    SETTLE=(REL[k]+8,REL[k]+28) if VARIANT=='straps' else (REL[k]+12,REL[k]+32)   # straps run 10: the loose shield rocked on its curve
    coords=localcoords[k];arr=np.asarray([list(v) for v in coords]);vals,axes=np.linalg.eigh(np.cov(arr.T));normal=Vector(axes[:,0])
    ref=rows[int(SETTLE[0]*4)];baseq=ref.to_quaternion();wn=baseq@normal;targetq=wn.rotation_difference(Vector((0,0,1 if wn.z>=0 else -1)))@baseq
    target=Matrix.LocRotScale(rows[82*4].translation.copy(),targetq,rows[82*4].to_scale());target.translation.z+=.004-min((target@v).z for v in coords)
    pk={};last=None
    for i,base in enumerate(rows):
        f=i*.25;w=smooth(*SETTLE,f);loc,q,s=base.decompose();lt,qt,st=target.decompose()
        matrix=Matrix.LocRotScale(loc.lerp(lt,w),q.slerp(qt,w),s.lerp(st,w));matrix.translation.z+=max(0,.004-min((matrix@v).z for v in coords))
        loc,q,s=matrix.decompose()
        if last:q.make_compatible(last)
        last=q.copy();put(pk,'location',loc,f);put(pk,'rotation_quaternion',q,f);put(pk,'scale',s,f)
    ac.write_keys('Vanguard_R98_'+k+'_Drop_Settle',copies[k],pk);settle[k]=dict(window=list(SETTLE),target_matrix=[list(r) for r in target])
for o in originals.values():o.hide_render=True;o.hide_set(True)

# ---- R95's death-only scabbard: swings about its upper belt anchor only when it would meet the floor
setf(0);original=bpy.data.objects['Vanguard_Belt_Scabbard'];scab=original.copy();scab.data=original.data;scab.name='Vanguard_R98_Death_Scabbard';scene.collection.objects.link(scab);scab.animation_data_clear()
scab.parent=None;scab.matrix_parent_inverse=Matrix.Identity(4);scab.rotation_mode='QUATERNION';scab.hide_viewport=False;scab.hide_set(False)
coords=np.asarray([list(v.co) for v in original.data.vertices]);vals,vecs=np.linalg.eigh(np.cov(coords.T))
pivot=min([Vector(v) for v in coords],key=lambda v:(original.matrix_world@v-rig.matrix_world@rig.pose.bones['pelvis'].head).length)
far=max([Vector(v) for v in coords],key=lambda v:(v-pivot).length)
pk={};last=None;tilts=[]
for t in times:
    setf(t);matrix=original.matrix_world.copy();anchor=matrix@pivot;long=(matrix.to_3x3()@(far-pivot)).normalized();flat=Vector((long.x,long.y,0))
    if flat.length<.05:flat=Vector((0,1,0))
    flat.normalize();tilt=long.rotation_difference(flat);best=matrix.copy();fraction=0
    if min((matrix@Vector(v)).z for v in coords)<.004:
        for fraction in np.linspace(0,1,41):
            q=Quaternion().slerp(tilt,float(fraction));best=Matrix.Translation(anchor)@q.to_matrix().to_4x4()@Matrix.Translation(-anchor)@matrix
            if min((best@Vector(v)).z for v in coords)>=.004:break
        assert min((best@Vector(v)).z for v in coords)>=-.001,('sheath cannot clear around belt',t)
    loc,q,s=best.decompose()
    if last:q.make_compatible(last)
    last=q.copy();tilts.append(float(fraction))
    for field,val in [('location',loc),('rotation_quaternion',q),('scale',s)]:put(pk,field,val,t)
ac.write_keys('Vanguard_R98_Belt_Scabbard_Floor_Fit',scab,pk);original.hide_render=True;original.hide_set(True)
if 'Cube' in bpy.data.objects:bpy.data.objects['Cube'].hide_render=True

# ---- R96's blood pool, centred under the chest of the settled corpse, same material and timing
setf(82);head=lambda n:rig.matrix_world@rig.pose.bones[n].head
centre=head('spine_03');centre.z=0;lateral=head('clavicle_r')-head('clavicle_l');lateral.z=0;lateral.normalize()
along=head('spine_03')-head('pelvis');along.z=0;along.normalize()
r96=json.loads((AR/'death_arrow_r96/manifest.json').read_text());LOBES=r96['blood']['lobes']
verts=[];faces=[]
for lobe in LOBES:
    first_=len(verts);ox,oy=lobe['offset'];verts.append(list(lateral*ox+along*oy+Vector((0,0,lobe['z']))))
    for i in range(lobe['n']):
        a=math.tau*i/lobe['n'];r=1+.09*math.sin(3*a+lobe['phase'])+.05*math.sin(7*a+2*lobe['phase'])
        p=lateral*(ox+lobe['rx']*r*math.cos(a))+along*(oy+lobe['ry']*r*math.sin(a));verts.append([p.x,p.y,lobe['z']])
    faces+=[(first_,first_+1+i,first_+1+(i+1)%lobe['n']) for i in range(lobe['n'])]
mesh=bpy.data.meshes.new('R98 blood pool');mesh.from_pydata(verts,[],faces)
mat=bpy.data.materials.new('R98 Blood');mat.use_nodes=True;mat.diffuse_color=(.32,.015,.015,1)
bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.32,.015,.015,1);bs.inputs['Roughness'].default_value=1;mesh.materials.append(mat)
pool=bpy.data.objects.new('Vanguard_Death_Blood_R98',mesh);scene.collection.objects.link(pool);pool.location=(centre.x,centre.y,0)
for t,s in r96['blood']['growth']:pool.scale=(max(s,.00001),max(s,.00001),1);pool.keyframe_insert('scale',frame=t)

scene.frame_start=0;scene.frame_end=112;setf(0)
dest=out/'vanguard_melee_death_r98.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
manifest=dict(scene=str(dest),sha256=sha(dest),rig=rig.name,action=action.name,kit='sword_shield_default',source_scene=m['scene'],source_sha256=m['sha256'],source_pose_frame=1,
    physics_source=str(source),physics_source_sha256=sha(source),physics_receipt_sha256=sha(source.parent/'forward_build.json'),physics_approval='Hoplite R4 knees-first melee death, approved 2026-10-02 at 271e450a',
    body_method=('Frames 0-14: planted-feet kneel (toes planted, heels rise onto tucked toes, knees forward and down, hips only go down); the right arm reaches forward and down over frames 9-16 and each arm lifts just enough to keep its prop 5 mm above the floor. Over frames 14-17, as the knees reach the floor (15), the body blends into a rigid forward tip about the knees (0.9 m/s at head height) and at frame 17 hands over to a new Blender 4.4 Bullet ragdoll of the Vanguard (22 mesh-hull bodies, self-collision, sprung shoulders/elbows/neck, no restitution); no pause at the knees. Shield and sword are not ragdoll bodies.' if VARIANT=='straps' else None) or ('Frames 0-15: planted-feet kneel (toes planted, heels rise onto tucked toes, knees forward and down, hips only go down). At frame 15, as the knees reach the floor, a forward shove (1.0 m/s at head height, a rigid tip about the knees) hands the body to a new Blender 4.4 Bullet ragdoll of the Vanguard (22 mesh-hull bodies, self-collision, sprung shoulders/elbows/neck, no restitution). Shield fixed to the forearm (strapped); sword dropped at the shove; both simulated with the body.' if VARIANT=='kneelpush' else None) or ('Frames 0-3: standing start of the planted-feet stance. From frame 3: a forward shove (1.2 m/s at head height, scaled to zero at the feet, 0.35 m/s hip sag) hands the body to a new Blender 4.4 Bullet ragdoll of the Vanguard (22 mesh-hull bodies, self-collision, sprung shoulders/elbows/neck, no restitution); knees buckle under physics. Shield fixed to the forearm (strapped); sword dropped at the blow; both simulated with the body.' if IMP else None) or 'Frames 0-20: rebuilt kneel (0-15 toe joints planted, heels rise onto tucked toes, knees forward and down, hips monotonic down, two-bone leg solve with R4 kneel twist; 15-20 feet roll onto their tops into R4 kneel; R4 upper-body rotations kept). Frames 20-24: R4 kneeling support beat on exactly matching rest bones, shifted so the start sits where R4 starts. From frame 24: new Blender 4.4 Bullet ragdoll of the Vanguard from that kneel (R4 bodies and masses; looser spine and hips, damped neck/head, no restitution). R90 sword carry blended into the source over frames 14-26 up to the handoff.',kneel=kneel_record,**({'ragdoll':dict(rag_record,max_floor_lift_after_handoff_m=rag_lift,floor_dips=rag_dips[:30],bone_reconstruction_max_m=RECON[0],bone_reconstruction_by_bone={k:[round(v[0],4),v[1]] for k,v in RECON_BONE.items()})} if VARIANT in ('ragdoll','impulse','kneelpush','straps') else {'soft_head':dict(soft_record,phi_deg_by_quarter_frame={str(k):math.degrees(v) for k,v in SOFT_PHI.items()})}),
    arm_blend_frames=list(ARM),rest_max_difference=max(rest.values()),body_floor_max_lift_m=max(lifts),
    equipment_method='Shield strapped: follows the baked forearm exactly until its first ground contact (frame 18), then the straps give: tipped outward 6 deg over the last kinematic frame and dropped. Sword dropped flat at the handoff (frame 17), thrown to his right at 1.4 m/s (the first of 9 scanned throws with no surface intersection with the baked body or the shield). Each a separate Blender 4.4 Bullet drop at 4x time resolution (20 substeps, 100 iterations), floor only, in its own collision group; R95 flat settle 8-28 frames after release. Scabbard: R95 belt-anchored floor fit.' if VARIANT=='straps' else 'Shield released as he sinks (frame 12, outward 1.4 m/s), sword at the R4 prop release (frame 21, outward 1.2 m/s); each kinematic in hand until its release, controlled 3-frame release, then free; Blender 4.4 Bullet at 4x time resolution, 20 substeps per quarter frame, 100 iterations, colliding with each other and the floor; shield guided +0.4 m outward over frames 12-24; R95 flat settle 12-32 frames after release. Scabbard: R95 belt-anchored floor fit.',
    prop_release_frames=REL,strap=strap_record if IMP else None,prop_release_speed_mps=SPEED,prop_release_roll_deg_per_frame=ROLL,prop_angular_damping=ANGDAMP,prop_outward_guide=GUIDE,prop_floor_max_lift_m=floor_lift,equipment_settle=settle,native_phase_source_frames=phases,raw_render_root=str(out),blood=dict(object=pool.name,from_r96=True,lobes=LOBES),
    status='PROPOSED; pending checks and complete review; not exported or installed',author_review='pending')
manifest['variant']=VARIANT
(HERE/('manifest.json' if VARIANT=='straps' else f'manifest_{VARIANT}.json')).write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
print('## R98 melee death saved',manifest['sha256'],'rest',max(rest.values()),'lift',max(lifts),flush=True)

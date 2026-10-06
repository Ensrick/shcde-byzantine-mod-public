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
VARIANT=(sys.argv[sys.argv.index('--')+1] if '--' in sys.argv and len(sys.argv)>sys.argv.index('--')+1 else 'ragdoll')
assert VARIANT in ('ragdoll','r4soft'),VARIANT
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
def scan(fn,lo,hi):
    best=None
    for i in range(int(lo*2),int(hi*2)+1):
        a=math.radians(i*.5);e=fn(a)
        if e is not None and (best is None or e<best[0]):best=(e,a)
    assert best is not None;return best[1]
gamma={};beta={};P={};V={};S={};STOE={};RAISE=[0.]
def prepare(h):
    """Planted toe joint height h above the R4-derived position (a tucked toe joint sits on the boot sole, not the floor)."""
    global s_loc,s_rot,DELTA
    RAISE[0]=h;up=Vector((0,0,h))
    for s in 'lr':
        A=K['ankle_'+s];d=K['ball_'+s]-A
        gamma[s]=scan(lambda a:1-(Matrix.Rotation(a,3,lat)@d).normalized().dot(-ZUP),-180,180)
        V[s]=T(up)@about(A,lat,gamma[s])@K['foot_'+s];P[s]=A+Matrix.Rotation(gamma[s],3,lat)@d+up
        def err(a,A=A,s=s):
            an=P[s]+Matrix.Rotation(a,3,lat)@(A+up-P[s])
            return None if (an-P[s]).dot(fwd)>0 else abs(an.z-F0['ankle_'+s].z)
        beta[s]=scan(err,-150,150);S[s]=about(P[s],lat,beta[s])@V[s]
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
    method='0-KA: toes planted, heels rise onto tucked toes, knees forward and down, hips down; KA-KF: knees and hips still, feet roll from tucked toes onto their tops (R4 kneel); from KF: R4')
def keep_scale(n):
    PB[n].scale=ready[n][2];bpy.context.view_layer.update()
def kneel(t):
    wA=smooth(0,KA,t);wB=smooth(KA,KF,t)
    loc=(s_loc+DELTA).lerp(K['pelvis'].translation+DELTA,wA);rot=s_rot.slerp(K['pelvis'].to_quaternion(),wA)
    PB['pelvis'].matrix=Wi@Matrix.LocRotScale(loc,rot,K['pelvis'].to_scale());keep_scale('pelvis')
    for s in 'lr':
        if t<KA:foot=T(DELTA)@about(P[s],lat,beta[s]*(1-wA))@V[s]
        else:foot=T(DELTA)@T(Vector((0,0,RAISE[0]*(1-wB))))@about(K['ankle_'+s],lat,gamma[s]*(1-wB))@K['foot_'+s]
        A=foot.translation
        PB['thigh_'+s].rotation_quaternion=K['thighq_'+s];PB['calf_'+s].rotation_quaternion=K['calfq_'+s];bpy.context.view_layer.update()
        H=W@PB['thigh_'+s].head;N0=W@PB['calf_'+s].head;A0=W@PB['foot_'+s].head
        a=(N0-H).length;b=(A0-N0).length;d=min((A-H).length,(a+b)*.9999);u=(A-H).normalized()
        x=(a*a-b*b+d*d)/(2*d);h=math.sqrt(max(a*a-x*x,0));n0=N0-H;perp=(n0-u*n0.dot(u)).normalized();N=H+u*x+perp*h
        q1=(N0-H).rotation_difference(N-H).to_matrix().to_4x4();PB['thigh_'+s].matrix=Wi@(T(H)@q1@T(-H)@(W@PB['thigh_'+s].matrix));keep_scale('thigh_'+s)
        N1=W@PB['calf_'+s].head;A1=W@PB['foot_'+s].head;q2=(A1-N1).rotation_difference(A-N1).to_matrix().to_4x4()
        PB['calf_'+s].matrix=Wi@(T(N1)@q2@T(-N1)@(W@PB['calf_'+s].matrix));keep_scale('calf_'+s)
        head=W@PB['foot_'+s].head;PB['foot_'+s].matrix=Wi@Matrix.LocRotScale(head,foot.to_quaternion(),Vector((1,1,1)));keep_scale('foot_'+s)
        flat=(Matrix.Rotation(TOE_PITCH,3,lat)@STOE[s].to_matrix()).to_quaternion()
        toe=flat if t<KA else flat.slerp(K['toe_'+s].to_quaternion(),wB)
        th=W@PB['ball_'+s].head;PB['ball_'+s].matrix=Wi@Matrix.LocRotScale(th,toe,Vector((1,1,1)));keep_scale('ball_'+s)
        kneel_record['ankle_error_m']=max(kneel_record['ankle_error_m'],((W@PB['foot_'+s].head)-A).length)
        if t<KA:kneel_record['toe_joint_drift_while_planted_m']=max(kneel_record['toe_joint_drift_while_planted_m'],((W@PB['ball_'+s].head)-(P[s]+DELTA)).length)
# Planted toes lie flat: R4's standing toe angle on this steeper standing foot put the toe tips 5 cm under the floor
# (run 7). Pitch them about the toe joint until the lowest boot vertex rests on the floor, measured on the mesh.
TOE_PITCH=0.;feet=bpy.data.objects['Male_Peasant_Feet'];best=None
for hi in range(0,17):
    prepare(hi*.005);cand=None
    for i in range(-20,41):
        TOE_PITCH=math.radians(i);apply_source(0);shift_pelvis(DELTA);kneel(0)
        low=min(v.z for v in worldverts(feet))
        if low>=.003 and (cand is None or low<cand[0]):cand=(low,TOE_PITCH)
    print('## toe raise',hi*.005,cand,flush=True)
    if cand and cand[0]<.02:best=(cand[0],cand[1],hi*.005);break
assert best is not None,best
prepare(best[2]);kneel_record.update(delta_m=list(DELTA),stand_pitch_deg={s:math.degrees(a) for s,a in beta.items()},start_pelvis_z=s_loc.z,toe_joint_raise_m=best[2])
TOE_PITCH=best[1];kneel_record['planted_toe_pitch_deg']=math.degrees(TOE_PITCH);kneel_record['standing_lowest_boot_z_m']=best[0]
# ---- Vanguard ragdoll topple (author 2026-10-05: the head "hit[s] the ground so fast ... It makes for an awkward
# fall"; a retimed fall then "no longer looks like he's ragdolling at all, it looks robotic"; a neck-only guide could
# not slow the head). R4's ragdoll had a near-rigid spine (flex 9/7/5 deg) and hips limited to 28 deg, so he toppled
# off his knees as one plank and the head, at the end of that lever, struck at 2.3 m/s and rebounded 9 cm.
# From frame RB a new Blender 4.4 Bullet ragdoll on this rig takes over from the kneel: R4's bodies and masses, a
# looser spine and hips so he can fold at the waist, a damped neck and head, zero restitution. Real gravity and
# timing; no retime, no guidance. Bodies do not collide with each other (as R95/R4 props), only with the floor.
RB=24;RSIM_END=82;helm=bpy.data.objects['Vanguard_War_Helmet']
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
REACH=(16,RB-1);REACH_FWD,REACH_DOWN,REACH_OUT=.36,.36,.06
def reach(t):
    w=smooth(*REACH,t)
    if w<=0:return
    for s_ in 'lr':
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
def rag_pose(t):
    apply_source(t);shift_pelvis(DELTA)
    if t<KF:kneel(t)
    if VARIANT=='ragdoll':reach(t)
bw=lambda n:W@PB[n].matrix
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
    rb=o.rigid_body;rb.mass=mass;rb.collision_shape=shape;rb.use_margin=True;rb.collision_margin=.002;rb.friction=.8;rb.restitution=0.
    rb.linear_damping=DAMP_LIN;rb.angular_damping=DAMP_ANG.get(n,DAMP_ANG_DEFAULT)
    o.rotation_mode='QUATERNION';o.hide_render=True;rag[n]=o;roff[n]=off
# kinematic handoff: proxies follow the kneeling pose over RB-3..RB, then fall freely
hk={n:{} for n in RSPEC}
for f in range(RB-3,RB+1):
    rag_pose(f)
    for n in RSPEC:
        loc,q,sc=(bw(n)@roff[n]).decompose();put(hk[n],'location',loc,f);put(hk[n],'rotation_quaternion',q,f);put(hk[n],'scale',sc,f)
for n,o in rag.items():
    ac.write_keys('R98 rag handoff '+n,o,hk[n]);o.rigid_body.kinematic=True;o.keyframe_insert('rigid_body.kinematic',frame=RB-1);o.rigid_body.kinematic=False;o.keyframe_insert('rigid_body.kinematic',frame=RB)
rag_pose(RB)
def body_frame(parent):
    y=(bw(parent).to_3x3()@Vector((0,1,0))).normalized();x=(lat_rb-y*lat_rb.dot(y)).normalized();z=x.cross(y)
    return Matrix((x,y,z)).transposed().to_quaternion()
rag_joints=[];rag_limits={}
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
    par=pb.parent.name;q=bw(par).to_quaternion();lim=[(-7,7),(-6,6),(-6,6)];bend=None
    if n.startswith(('calf_','lowerarm_')):
        u=(W.to_3x3()@(pb.parent.tail-pb.parent.head)).normalized();v=(W.to_3x3()@(pb.tail-pb.head)).normalized();nm=u.cross(v)
        if nm.length<.01:nm=Vector((1,0,0))
        q=nm.normalized().to_track_quat('X','Y');bend=math.degrees(u.angle(v));mb=115 if n.startswith('calf') else 140
        lim=[(bend-mb,bend-4) if n.startswith('calf') else (-bend+2,mb-bend),(-2,2),(-2,2)]   # R4's hinge
    elif n.startswith('upperarm'):q=body_frame(par);lim=[(-80,80),(-50,50),(-60,60)]
    elif n.startswith('thigh'):q=body_frame(par);lim=[HIP,(-12,12),(-10,10)]
    elif n.startswith(('hand','foot')):lim=[(-15,15),(-10,10),(-12,12)]
    elif n.startswith('ball_'):lim=[(-35,35),(-5,5),(-5,5)]
    elif n=='Head':lim=[HEADL,(-18,18),(-25,25)]
    elif n=='neck_01':lim=[NECK,(-8,8),(-12,12)]
    elif n.startswith('spine_'):q=body_frame(par);lim=[SPINE_FLEX[n],(-4,4),(-4,4)]
    elif n.startswith('clavicle_'):lim=[(-8,8),(-6,6),(-6,6)]
    e=joint(par,n,W@pb.head,q,lim,SPRING.get(n.split('_')[0] if n.startswith(('upperarm','lowerarm')) else n))
    if n.startswith('calf_'):
        # R4: the knee's lower limit opens over the fall so the shins unfold from the kneel
        c=e.rigid_body_constraint;c.keyframe_insert('limit_ang_x_lower',frame=RB-1);c.limit_ang_x_lower=math.radians(bend-55);c.keyframe_insert('limit_ang_x_lower',frame=RB+23)
import bmesh
from mathutils.bvhtree import BVHTree
def hull_tree(o):
    bm=bmesh.new()
    for v in o.data.vertices:bm.verts.new(o.matrix_world@v.co)
    bmesh.ops.convex_hull(bm,input=list(bm.verts));tr=BVHTree.FromBMesh(bm);bm.free();return tr
jointed={frozenset((PB[n].parent.name,n)) for n in RSPEC if PB[n].parent and PB[n].parent.name in RSPEC}
trees={n:hull_tree(o) for n,o in rag.items()};names_=list(RSPEC);excluded=[]
for i,a_ in enumerate(names_):
    for b_ in names_[i+1:]:
        if frozenset((a_,b_)) in jointed:continue
        if trees[a_].overlap(trees[b_]):
            e=bpy.data.objects.new('R98 rag nocollide '+a_+' '+b_,None);rag_col.objects.link(e);e.hide_render=True
            bpy.context.view_layer.objects.active=e;bpy.ops.rigidbody.constraint_add();c=e.rigid_body_constraint
            c.type='GENERIC';c.object1=rag[a_];c.object2=rag[b_];c.disable_collisions=True;rag_joints.append(e);excluded.append([a_,b_])
bpy.ops.mesh.primitive_cube_add(size=2,location=(0,0,-.25));rfloor=bpy.context.object;rfloor.scale=(6,6,.25);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
bpy.ops.rigidbody.object_add();rfloor.rigid_body.type='PASSIVE';rfloor.rigid_body.friction=.8;rfloor.rigid_body.restitution=0.;rfloor.rigid_body.collision_collections=[True]*20;rfloor.hide_render=True
rworld=scene.rigidbody_world;rworld.substeps_per_frame=20;rworld.solver_iterations=100;rworld.time_scale=1.;rworld.point_cache.frame_start=RB-3;rworld.point_cache.frame_end=RSIM_END;scene.gravity=(0,0,-9.81)
RAGT={}
for f in range(RB-3,RSIM_END+1):
    setf(f);dg=bpy.context.evaluated_depsgraph_get();RAGT[f]={n:o.evaluated_get(dg).matrix_world@roff[n].inverted() for n,o in rag.items()}
head_drop=[(RAGT[f]['Head'].translation.z-RAGT[f+1]['Head'].translation.z)*30 for f in range(RB,RSIM_END)]
dg=bpy.context.evaluated_depsgraph_get();first_touch={}
for f in range(RB,RSIM_END+1):
    setf(f);dg=bpy.context.evaluated_depsgraph_get()
    for n in ('hand_l','hand_r','lowerarm_l','lowerarm_r','spine_03','Head'):
        if n in first_touch:continue
        o=rag[n].evaluated_get(dg);low=min((o.matrix_world@v.co).z for v in rag[n].data.vertices)
        if low<.02:first_touch[n]=f
rag_record=dict(handoff_frame=RB,reach=dict(frames=list(REACH),forward_m=REACH_FWD,down_m=REACH_DOWN,out_m=REACH_OUT),self_collision_excluded_at_handoff=excluded,springs=SPRING,hull_meshes_skipped=hull_skipped,collision_shapes={n:(len(hullpts[n]) if n!='Head' else 'helmet') for n in RSPEC},simulation_end=RSIM_END,engine='Blender 4.4 Bullet',substeps=20,iterations=100,bodies={n:dict(radius=r,mass=m_) for n,(r,m_) in RSPEC.items()},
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
    if VARIANT=='ragdoll':
        if t<=RB:reach(t)
        else:rag_apply(t)
    if SOFT_PHI:neck_extend(SOFT_PHI.get(round(t*4),0.))
    low=min(v.z for o in floor_meshes for v in worldverts(o));lift=max(0,.004-low)
    if t>RB:
        rag_lift=max(rag_lift,lift)
        if lift>.006:rag_dips.append((t,round(lift,4),min(((v.z,o.name) for o in floor_meshes for v in worldverts(o)))[1]))
    if t<KF:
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
    # Run 4: the curved shield rolled back onto its edge at phases 15-16; settle from 12 frames after release (R95: 20).
    SETTLE=(REL[k]+12,REL[k]+32)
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
    body_method='Frames 0-20: rebuilt kneel (0-15 toe joints planted, heels rise onto tucked toes, knees forward and down, hips monotonic down, two-bone leg solve with R4 kneel twist; 15-20 feet roll onto their tops into R4 kneel; R4 upper-body rotations kept). Frames 20-24: R4 kneeling support beat on exactly matching rest bones, shifted so the start sits where R4 starts. From frame 24: new Blender 4.4 Bullet ragdoll of the Vanguard from that kneel (R4 bodies and masses; looser spine and hips, damped neck/head, no restitution). R90 sword carry blended into the source over frames 14-26 up to the handoff.',kneel=kneel_record,**({'ragdoll':dict(rag_record,max_floor_lift_after_handoff_m=rag_lift,floor_dips=rag_dips[:30])} if VARIANT=='ragdoll' else {'soft_head':dict(soft_record,phi_deg_by_quarter_frame={str(k):math.degrees(v) for k,v in SOFT_PHI.items()})}),
    arm_blend_frames=list(ARM),rest_max_difference=max(rest.values()),body_floor_max_lift_m=max(lifts),
    equipment_method='Shield released as he sinks (frame 12, outward 1.4 m/s), sword at the R4 prop release (frame 21, outward 1.2 m/s); each kinematic in hand until its release, controlled 3-frame release, then free; Blender 4.4 Bullet at 4x time resolution, 20 substeps per quarter frame, 100 iterations, colliding with each other and the floor; shield guided +0.4 m outward over frames 12-24; R95 flat settle 12-32 frames after release. Scabbard: R95 belt-anchored floor fit.',
    prop_release_frames=REL,prop_release_speed_mps=SPEED,prop_release_roll_deg_per_frame=ROLL,prop_angular_damping=ANGDAMP,prop_outward_guide=GUIDE,prop_floor_max_lift_m=floor_lift,equipment_settle=settle,native_phase_source_frames=phases,raw_render_root=str(out),blood=dict(object=pool.name,from_r96=True,lobes=LOBES),
    status='PROPOSED; pending checks and complete review; not exported or installed',author_review='pending')
manifest['variant']=VARIANT
(HERE/('manifest.json' if VARIANT=='ragdoll' else f'manifest_{VARIANT}.json')).write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
print('## R98 melee death saved',manifest['sha256'],'rest',max(rest.values()),'lift',max(lifts),flush=True)

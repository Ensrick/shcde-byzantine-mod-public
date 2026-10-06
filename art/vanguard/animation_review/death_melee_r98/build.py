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
out=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-melee-death-r98');out.mkdir(parents=True,exist_ok=True)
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
REL={'shield':12,'sword':21};START=min(REL.values());RELEASE=START
skinned=[o for o in original_visible if any(x.type=='ARMATURE' and x.object==rig for x in o.modifiers) or o.parent==rig and o.parent_type=='BONE' and o.parent_bone=='Head']
assert skinned and any('Scale_Torso' in o.name for o in skinned)
times=[i*.25 for i in range(449)];poses=[];lifts=[]
PB=rig.pose.bones;W=rig.matrix_world.copy();Wi=W.inverted();ZUP=Vector((0,0,1))
T=lambda v:Matrix.Translation(v)
# ---- Softer topple (author 2026-10-05: "can we have the head fall slower so it doesn't hit the ground so fast as
# he's falling. It makes for an awkward fall"). R4's helmet dropped at up to 2.3 m/s, went 9 cm below its resting
# height (source 43) and rebounded. In game phases 1-20 play source 0-45 in real time and phases 21-24 compress
# 45-82, so the landing must finish near 45. The topple (source 24 to the frame the helmet first reaches its resting
# height) is retimed so the helmet's lowest point never drops faster than HEAD_VMAX, easing to 0.3 m/s just before
# that height; then an eased blend reaches the settled source pose (no dip, no rebound). Kneel 0-20 is unchanged.
T0=24;S_END=38.5;S_SETTLED=47;BLEND_OUT=5;HEAD_VMAX=1.4;DECEL=(35.5,38.5,.3)
# Run 2 of the retime: the torso still finished its drop between phases 20 (45) and 21 (51), which the game shows in one
# 75 ms step. R4's kneeling pause (source 20-24) now plays in one output frame (20-21) so the topple starts at 21.
T_OUT0=21
RETIME={'table':None}
def sourcepose_w(t):
    tb=RETIME['table']
    if tb is None or t<=KF:return sourcepose(min(t,82))
    if t<=T_OUT0:return sourcepose(KF+(T0-KF)*(t-KF)/(T_OUT0-KF))
    te=tb[-1][0]
    if t<=te:
        for (ta,sa),(tb_,sb) in zip(tb,tb[1:]):
            if ta<=t<=tb_:return sourcepose(sa+(sb-sa)*(t-ta)/(tb_-ta))
    if t<te+BLEND_OUT:
        A_=sourcepose(S_END);B_=sourcepose(S_SETTLED);w_=smooth(te,te+BLEND_OUT,t)
        return {n:(A_[n][0].slerp(B_[n][0],w_),A_[n][1].lerp(B_[n][1],w_)) for n in A_}
    return sourcepose(min(82,S_SETTLED+(82-S_SETTLED)*min(1,(t-te-BLEND_OUT)/(82-te-BLEND_OUT))))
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
# Source helmet descent (kneel unchanged before T0) -> output time per source quarter frame under the speed cap.
helm=bpy.data.objects['Vanguard_War_Helmet'];hsrc=[]
srcs=[T0+i*.25 for i in range(int((S_END-T0)*4)+1)]
for s_ in srcs:
    apply_source(s_);shift_pelvis(DELTA);hsrc.append(min(v.z for v in worldverts(helm)))
def vlim(s_):
    a,b,v1=DECEL
    return HEAD_VMAX if s_<=a else HEAD_VMAX+(v1-HEAD_VMAX)*min(1,(s_-a)/(b-a))
table=[[T_OUT0,T0]];tcur=T_OUT0
for i in range(len(srcs)-1):
    v=(hsrc[i]-hsrc[i+1])/(.25/30);tcur+=.25*max(1.,v/vlim(srcs[i+1]));table.append([tcur,srcs[i+1]])
RETIME['table']=table
retime_record=dict(head_speed_cap_mps=HEAD_VMAX,decel_source_frames=list(DECEL),kneel_pause=dict(source=[KF,T0],output=[KF,T_OUT0]),source_span=[T0,S_END],output_span=[T_OUT0,tcur],
    blend_output=[tcur,tcur+BLEND_OUT],blend_source=[S_END,S_SETTLED],source_peak_head_speed_mps=max((a-b)/(.25/30) for a,b in zip(hsrc,hsrc[1:])))
print('## R98 retime',json.dumps(retime_record),flush=True)
assert tcur+BLEND_OUT<=46.5,('landing would fall into the compressed phases',tcur)
kneel_lift=0.;kneel_dips=[]
for t in times:
    apply_source(t);shift_pelvis(DELTA)
    if t<KF:kneel(t)
    low=min(v.z for o in skinned for v in worldverts(o));lift=max(0,.004-low)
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
SUB=4;SIDE={'shield':1,'sword':-1};MASS={'shield':3,'sword':1.3};SPEED={'shield':1.4,'sword':1.8}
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
    body_method='Frames 0-20: rebuilt kneel (0-15 toe joints planted, heels rise onto tucked toes, knees forward and down, hips monotonic down, two-bone leg solve with R4 kneel twist; 15-20 feet roll onto their tops into R4 kneel; R4 upper-body rotations kept). From frame 20: R4 guided Bullet trajectory on exactly matching rest bones, shifted horizontally so the start sits where R4 starts. R90 sword carry held through the kneel and blended into the fall over frames 14-26. Not a new body simulation.',kneel=kneel_record,topple_retime=dict(retime_record,table=table,settled_source=S_SETTLED,blend_output_frames=BLEND_OUT),
    arm_blend_frames=list(ARM),rest_max_difference=max(rest.values()),body_floor_max_lift_m=max(lifts),
    equipment_method='Shield released as he sinks (frame 12, outward 1.4 m/s), sword at the R4 prop release (frame 21, outward 1.8 m/s; retime run 3: at 1.2 the earlier topple swept the right arm through it); each kinematic in hand until its release, controlled 3-frame release, then free; Blender 4.4 Bullet at 4x time resolution, 20 substeps per quarter frame, 100 iterations, colliding with each other and the floor; shield guided +0.4 m outward over frames 12-24; R95 flat settle 12-32 frames after release. Scabbard: R95 belt-anchored floor fit.',
    prop_release_frames=REL,prop_release_speed_mps=SPEED,prop_release_roll_deg_per_frame=ROLL,prop_angular_damping=ANGDAMP,prop_outward_guide=GUIDE,prop_floor_max_lift_m=floor_lift,equipment_settle=settle,native_phase_source_frames=phases,raw_render_root=str(out),blood=dict(object=pool.name,from_r96=True,lobes=LOBES),
    status='PROPOSED; pending checks and complete review; not exported or installed',author_review='pending')
(HERE/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
print('## R98 melee death saved',manifest['sha256'],'rest',max(rest.values()),'lift',max(lifts),flush=True)

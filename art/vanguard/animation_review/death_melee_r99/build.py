"""R99: the 3-javelin kit melee/forward death, built on the R98 straps motion (approved 2026-10-06, boot-toe fix).

Author, 2026-10-05 (for the deaths): "We'll need a javelin in hand version with the same motion for when he dies while
having 3 javelins because the third is always in hand. He also holds them with the shield hand." Kit javelin3
(art/vanguard/gear/kits.py): the javelin in the right hand, spares B and C in the shield hand, the sword sheathed.
Method as R97 (the approved javelin3 arrow death):

Same motion: every bone keeps R98's keys except the right arm (clavicle_r, upperarm_r, lowerarm_r, hand_r) before
frame 12, which blends from the approved R84/R85 javelin-ready hold (R85 frame 1) into R98's own arm with smooth(0,12).
From frame 12 on, the body is R98's, including the ragdoll. R98's strapped-shield drop is unchanged. The javelin and both
spares are held to frame 4, released (R97's controlled release), then dropped by Blender 4.4 Bullet against the floor and
R98's moving shield; their throw directions are chosen by simulating several in one world (each candidate in its own
collision group) and keeping the first that never intersects the baked body or the shield (R98's sword scan).
The sheathed sword follows R98's floor-fitted scabbard copy.
"""
import bpy,json,hashlib,sys,math
from pathlib import Path
import numpy as np
from mathutils import Vector,Quaternion,Matrix
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;AR=HERE.parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r98=json.loads((AR/'death_melee_r98/manifest.json').read_text());assert sha(bpy.data.filepath)==r98['sha256'] and r98['variant']=='straps'
r85=json.loads((AR/'shield_wrist_r85/manifest.json').read_text());probe=json.loads((AR/'death_arrow_r97/probe.json').read_text())
assert probe['r85']['sha256']==r85['sha256']
scene=bpy.context.scene;rig=bpy.data.objects[r98['rig']];assert rig.name==probe['r85']['rig']
rest_diff=max(abs(a-b) for n,M_ in probe['r85']['rest'].items() for ra,rb in zip(M_,rig.data.bones[n].matrix_local) for a,b in zip(ra,rb))
assert rest_diff<1e-6 and set(probe['r85']['rest'])==set(rig.data.bones.keys()),rest_diff
hold=probe['r85']['frames']['1'];props85=hold['props']
def setf(f):scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
def put(keys,path,val,f):
    for j,v in enumerate(val):keys.setdefault((path,j),[]).extend((float(f),float(v)))
def smooth(a,b,t):w=max(0,min(1,(t-a)/(b-a)));return w*w*(3-2*w)
M=lambda rows:Matrix(rows);T=Matrix.Translation;ZUP=Vector((0,0,1))

# ---- the prop meshes must be the ones R85 fitted: compare vertex coordinates with R85's own data
names={'javelin':'Vanguard_Javelin_Throw','spare_b':'Vanguard_Javelin_Left_B','spare_c':'Vanguard_Javelin_Left_C','sheathed':'Vanguard_Sword_Sheathed'}
local_data={k:bpy.data.objects[n].data for k,n in names.items()}
want=[props85[n]['data'] for n in names.values()];before=set(bpy.data.meshes)
with bpy.data.libraries.load(r85['scene'],link=False) as (src,dst):dst.meshes=[n for n in want]
for (k,data),theirs in zip(local_data.items(),dst.meshes):
    a=np.empty(len(data.vertices)*3);b=np.empty(len(theirs.vertices)*3)
    data.vertices.foreach_get('co',a);theirs.vertices.foreach_get('co',b)
    assert a.shape==b.shape and np.abs(a-b).max()<1e-6,(k,'mesh differs from the R85-fitted mesh')
for mesh in set(bpy.data.meshes)-before:bpy.data.meshes.remove(mesh)

# ---- body: R98's keys, right arm re-blended from the javelin-ready hold before frame 12
old=rig.animation_data.action;assert old.name==r98['action']
RIGHT=('clavicle_r','upperarm_r','lowerarm_r','hand_r');TB=12
bag=ac.channelbag(old);keys={};arm_change={}
for fc in bag.fcurves:
    co=np.empty(len(fc.keyframe_points)*2);fc.keyframe_points.foreach_get('co',co);keys[(fc.data_path,fc.array_index)]=list(co)
for n in RIGHT:
    path=f'pose.bones["{n}"].rotation_quaternion';rows=[keys[(path,j)] for j in range(4)]
    times=rows[0][0::2];assert all(r[0::2]==times for r in rows);vals=[Quaternion([rows[j][2*i+1] for j in range(4)]) for i in range(len(times))]
    start=Quaternion(hold['pose'][n]['q']);assert hold['pose'][n]['mode']=='QUATERNION'
    new=list(vals);last=None
    for i in reversed(range(len(times))):
        if times[i]>=TB:last=new[i];continue
        v_=vals[i].normalized();s_=start.copy()
        if s_.dot(v_)<0:s_=-s_
        q=s_.slerp(v_,smooth(0,TB,times[i]))
        if last is not None:q.make_compatible(last)
        new[i]=q;last=q
    arm_change[n]=max(math.degrees(vals[i].normalized().rotation_difference(new[i].normalized()).angle) for i in range(len(times)))
    for j in range(4):rows[j][1::2]=[q[j] for q in new]
    for j in range(4):keys[(path,j)]=rows[j]
body=ac.write_keys('Vanguard_R99_Javelin3_Melee_Death',rig,dict(keys));ac.play(rig,body);old.use_fake_user=True
setf(0)

# ---- kit: hide the sword-kit death sword; javelin, spares and sheathed sword as death-only copies
for n in ('Vanguard_R98_Death_sword',):bpy.data.objects[n].hide_render=True;bpy.data.objects[n].hide_set(True)
mount={'javelin':('hand_r',M(props85['Vanguard_Javelin_Throw']['relative']['hand_r'])),
       'spare_b':('hand_l',M(props85['Vanguard_Javelin_Left_B']['relative']['hand_l'])),
       'spare_c':('hand_l',M(props85['Vanguard_Javelin_Left_C']['relative']['hand_l']))}
bonew=lambda b:rig.matrix_world@rig.pose.bones[b].matrix
copies={}
for k,n in list(names.items()):
    original=bpy.data.objects[n];copy=original.copy();copy.data=original.data;copy.name='Vanguard_R99_Death_'+k
    scene.collection.objects.link(copy);copy.animation_data_clear()
    for c in list(copy.constraints):copy.constraints.remove(c)
    copy.parent=None;copy.matrix_parent_inverse=Matrix.Identity(4);copy.rotation_mode='QUATERNION';copy.hide_render=False;copy.hide_viewport=False;copy.hide_set(False)
    assert not copy.modifiers and not copy.constraints;copies[k]=copy
    original.hide_render=True;original.hide_set(True)
localcoords={k:[v.co.copy() for v in copies[k].data.vertices] for k in mount}
polys={k:[list(f.vertices) for f in copies[k].data.polygons] for k in mount}
# R97: the R85 spare fit sits in the fist when hand_l keeps R85's straight wrist; record R98's hand_l against it
setf(0);hand_l_vs_r85=math.degrees(rig.pose.bones['hand_l'].rotation_quaternion.normalized().rotation_difference(Quaternion(hold['pose']['hand_l']['q']).normalized()).angle)
FIST=Vector(r85['left_fist_center_hand_local']);TILT_DEG=25;TILT=(0,3);AXIS=None
def _axis():
    setf(0);hand=bonew('hand_l');head=rig.matrix_world@rig.pose.bones['Head'].head
    arr=np.asarray([list(v) for v in localcoords['spare_b']]);vals,vecs=np.linalg.eigh(np.cov(arr.T));e=Vector(vecs[:,-1])
    d=(mount['spare_b'][1].to_3x3()@e).normalized();h=(hand.inverted()@head)-FIST
    if d.dot(h)<0:d=-d
    return d.cross(h).normalized()
def held(k,t):
    setf(t);bone,m=mount[k]
    if k.startswith('spare'):
        # The fist opens at the blow: both spares tip together, top away from the helmet (R97).
        r=Matrix.Rotation(-math.radians(TILT_DEG)*smooth(*TILT,t),4,AXIS)
        m=Matrix.Translation(FIST)@r@Matrix.Translation(-FIST)@m
    return bonew(bone)@m
AXIS=_axis()
setf(0);fit_check=dict(hand_r_world_vs_r85_m=(bonew('hand_r').translation-M(hold['bones']['hand_r']).translation).length,hand_l_local_rotation_vs_r85_deg=hand_l_vs_r85)
# his facing at the R4 kneel (as R98): from the ankles to the knees; RIGHT_ = his right
setf(20);pb=rig.pose.bones;W=rig.matrix_world
fwd=((W@pb['calf_l'].head+W@pb['calf_r'].head)-(W@pb['foot_l'].head+W@pb['foot_r'].head))/2;fwd.z=0;fwd.normalize();RIGHT_=fwd.cross(ZUP).normalized()

# ---- Bullet drops: held to 4, controlled release 4-6 (R97), free from 7, at 4x time resolution
out=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-melee-death-r99');out.mkdir(parents=True,exist_ok=True)
SUB=4;REL=4;MASS={'javelin':.9,'spare_b':.9,'spare_c':.9};DAMP={'javelin':(.45,.75),'spare_b':(.3,.2),'spare_c':(.3,.2)}
def outdir(side,ang):   # side +1 = his right, -1 = his left; ang = degrees back (toward his feet) from straight sideways
    d=RIGHT_*side*math.cos(math.radians(ang))-fwd*math.sin(math.radians(ang));d.z=0;return d.normalized()
# run 4: R85's ready hold carries the javelin diagonally across the front of his legs, so sideways throws meet the knees
# coming forward; the spares sit inside the strapped shield. Forward throws for the javelin (negative = toward his front),
# gentle backward drops for the spares.
# run 7: of 7 javelin throws only straight forward at 2.2 m/s was clean; scan around it and widen the spares' scan.
JAV=[(-90,2.2),(-90,2.6),(-75,2.2)]
SPR=[(60,1.1),(90,1.1),(120,.8),(60,.6),(90,.6),(30,.8),(45,1.5),(90,.3),(75,1.1),(105,1.1),(90,1.5),(60,1.5),(120,1.2),(135,1.),(75,.8),(150,.8)]
CANDS=[dict(name='javelin%d'%i,members=['javelin'],side=1,angle=a,speed=v) for i,(a,v) in enumerate(JAV)]+[dict(name='spares%d'%i,members=['spare_b','spare_c'],side=-1,angle=a,speed=v) for i,(a,v) in enumerate(SPR)]
assert len(CANDS)<=19
first={k:held(k,REL) for k in mount};offsets={k:Matrix.Translation(sum(localcoords[k],Vector())/len(localcoords[k])) for k in mount}
setf(REL);FISTW=bonew('hand_l')@FIST   # the spares' shared release pivot (world)
proxies={}
# R99 run 3: R97's scripted 3-frame release swung the javelin's rear end into his rising thigh and skirt (frames 5-6)
# before physics could act, and per-spare floor clamps shifted one spare into the other. R98's release instead: each prop
# follows the hand over the last two frames (quarter-frame kinematic keys), gains the throw over the last one (a 4 deg
# outward tip about the javelin's centre / the shared fist centre, plus the outward speed), and is free from frame REL,
# so the body colliders act from the moment he lets go. The spare pair shares one floor clamp.
PATH={}
for P in range(SUB*(REL-2),SUB*REL+1):
    t=P/SUB;setf(t);fw_=bonew('hand_l')@FIST;PATH[P]={k:(held(k,t),fw_) for k in mount}
# R99 run 2: with only the floor and shield solid, the javelin fell through his thighs and skirt as he knelt (frames
# 5-14, every direction) and the spares ended under his helmet and legs. Run 6: deforming triangle-mesh copies of the
# body are hollow shells to Bullet (a shaft the moving knee stepped past stayed inside) and ran 25 min. The body rides
# along as one solid convex hull per bone (the visible body meshes' vertices nearest that bone, at the release pose,
# shrunk 3%), kinematic and keyed to the bone at every simulated quarter frame. The gripping fist and forearm do not
# collide with the shafts they hold; run 7: later the arm fell through them, so second copies of those two hulls grow
# in from 5% about the joint over frames REL+2..REL+5 (Blender rescales kinematic shapes every step).
BODYM=('Vanguard_Fantasy_Scale_Torso_Skirt_R17','Vanguard_War_Helmet','Male_Peasant_Legs','Male_Peasant_Feet','Male_Peasant_Arms')   # intersection-checked meshes
HB=('pelvis','spine_01','spine_02','spine_03','neck_01','Head','clavicle_l','upperarm_l','lowerarm_l','hand_l','clavicle_r','upperarm_r','lowerarm_r','hand_r','thigh_l','calf_l','foot_l','ball_l','thigh_r','calf_r','foot_r','ball_r')
FISTB={'javelin':('hand_r','lowerarm_r'),'spare_b':('hand_l','lowerarm_l'),'spare_c':('hand_l','lowerarm_l')}
setf(REL);dg=bpy.context.evaluated_depsgraph_get()
bodyobjs=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and o.visible_get() and not o.name.startswith(('Vanguard_R98_Death_','Vanguard_R99_Death_','Vanguard_Death_Blood','R99 '))
          and (o.parent==rig or any(md.type=='ARMATURE' and md.object==rig for md in o.modifiers))]
pts=[]
for o_ in bodyobjs:
    e_=o_.evaluated_get(dg);me_=e_.to_mesh();M_=e_.matrix_world;pts+=[M_@v.co for v in me_.vertices];e_.to_mesh_clear()
P_=np.asarray([list(v) for v in pts]);segs={n:(np.asarray(list(rig.matrix_world@rig.pose.bones[n].head)),np.asarray(list(rig.matrix_world@rig.pose.bones[n].tail))) for n in HB}
def segd(h,t_):
    d=t_-h;u=np.clip(((P_-h)@d)/max(d@d,1e-12),0,1);return np.linalg.norm(P_-(h+u[:,None]*d),axis=1)
near=np.argmin(np.stack([segd(*segs[n]) for n in HB]),axis=0)
hullmesh={};hull_record={}
for bi,n in enumerate(HB):
    sel=P_[near==bi]
    if len(sel)<8:continue
    Bi=(rig.matrix_world@rig.pose.bones[n].matrix).inverted();loc_=[Bi@Vector(list(q)) for q in sel];c0=sum(loc_,Vector())/len(loc_);loc_=[c0+(q-c0)*.97 for q in loc_]
    hullmesh[n]=bpy.data.meshes.new('R99 hull '+n);hullmesh[n].from_pydata([list(q) for q in loc_],[],[]);hull_record[n]=len(sel)
print('## R99 body hulls',json.dumps(hull_record),flush=True)
HULLPATH={}
for P in range(SUB*(REL-2),SUB*82+1):
    setf(P/SUB);HULLPATH[P]={n:(rig.matrix_world@rig.pose.bones[n].matrix).copy() for n in hullmesh}
import time;t0_=time.time()
def run_world(groups,label):
    """Simulate each group in its own collision group (members collide with each other, the floor, R98's shield path and
    the body hulls; the holding fists/forearms only from REL+2). Returns trajectories keyed (group name, prop)."""
    assert len(groups)<=19
    proxies={}
    for gi,g in enumerate(groups):
        pk={k:{} for k in g['members']};last={k:None for k in g['members']}
        for P in range(SUB*(REL-2),SUB*REL+1):
            mats={}
            for k,(od,spd) in g['members'].items():
                Mh,fw_=PATH[P][k];Mh=Mh.copy()
                if P>SUB*(REL-1):
                    ax=ZUP.cross(od).normalized();x_=(P-SUB*(REL-1))/SUB;piv=fw_ if k.startswith('spare') else Mh@offsets[k].translation
                    Mh=T(od*spd*x_/30)@T(piv)@Matrix.Rotation(math.radians(4)*x_,4,ax)@T(-piv)@Mh
                mats[k]=Mh
            # the spare pair shares one floor clamp (run 3: separate clamps shifted one into the other)
            for grp in (['javelin'],['spare_b','spare_c']):
                ks=[k for k in grp if k in mats]
                if not ks:continue
                lift=max(max(0,.004-min((mats[k]@v).z for v in localcoords[k])) for k in ks)
                for k in ks:mats[k].translation.z+=lift
            for k,Mh in mats.items():
                loc,q,sc=(Mh@offsets[k]).decompose()
                if last[k]:q.make_compatible(last[k])
                last[k]=q.copy();put(pk[k],'location',loc,P);put(pk[k],'rotation_quaternion',q,P);put(pk[k],'scale',sc,P)
        for k in g['members']:
            center=offsets[k].translation
            mesh=bpy.data.meshes.new('R99 '+k+' collider');mesh.from_pydata([list(v-center) for v in localcoords[k]],[],[])
            proxy=bpy.data.objects.new('R99 %s %s physics'%(g['name'],k),mesh);scene.collection.objects.link(proxy);proxy.matrix_world=PATH[SUB*(REL-2)][k][0]@offsets[k]
            bpy.context.view_layer.objects.active=proxy;bpy.ops.rigidbody.object_add();proxy.rotation_mode='QUATERNION';proxy.hide_render=True;rb=proxy.rigid_body
            rb.collision_shape='CONVEX_HULL';rb.mass=MASS[k];rb.friction=.9;rb.restitution=.01;rb.linear_damping,rb.angular_damping=DAMP[k];rb.use_margin=True;rb.collision_margin=.002
            rb.collision_collections=[j==gi for j in range(20)]
            ac.write_keys('R99 release '+proxy.name,proxy,pk[k]);rb.kinematic=True;proxy.keyframe_insert('rigid_body.kinematic',frame=SUB*REL-1);rb.kinematic=False;proxy.keyframe_insert('rigid_body.kinematic',frame=SUB*REL)
            proxies[(g['name'],k)]=proxy
    made=[]
    bpy.ops.mesh.primitive_cube_add(size=2,location=(0,0,-.25));floor=bpy.context.object;floor.scale=(6,6,.25);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);bpy.ops.rigidbody.object_add();floor.rigid_body.type='PASSIVE';floor.rigid_body.friction=.9;floor.hide_render=True
    floor.rigid_body.collision_collections=[True]*20;made.append(floor)
    # R98's approved shield (strapped to the forearm, then dropped) as an animated triangle-mesh collider (R97)
    shield=bpy.data.objects['Vanguard_R98_Death_shield'];sp=bpy.data.objects.new('R99 shield collider',shield.data);scene.collection.objects.link(sp)
    sp.rotation_mode='QUATERNION';pk={};last=None
    for i in range(SUB*(REL-2),SUB*82+1):
        t=i/SUB;setf(t);loc,q,sc=shield.matrix_world.decompose()
        if last:q.make_compatible(last)
        last=q.copy();put(pk,'location',loc,i);put(pk,'rotation_quaternion',q,i);put(pk,'scale',sc,i)
    ac.write_keys('R99 shield collider path',sp,pk)
    bpy.context.view_layer.objects.active=sp;bpy.ops.rigidbody.object_add();sp.rigid_body.type='PASSIVE';sp.rigid_body.kinematic=True;sp.rigid_body.collision_shape='MESH';sp.rigid_body.mesh_source='BASE'
    sp.rigid_body.friction=.9;sp.rigid_body.use_margin=True;sp.rigid_body.collision_margin=.002;sp.hide_render=True;sp.rigid_body.collision_collections=[True]*20;made.append(sp)
    held_by=[set(b_ for k in g['members'] for b_ in FISTB[k]) for g in groups]
    for n in hullmesh:
        for late in (False,True):
            cols=[j<len(groups) and ((n in held_by[j]) if late else (n not in held_by[j])) for j in range(20)]
            if not any(cols):continue
            h_=bpy.data.objects.new(('R99 late ' if late else 'R99 hull ')+n,hullmesh[n]);scene.collection.objects.link(h_);h_.rotation_mode='QUATERNION';h_.hide_render=True
            bpy.context.view_layer.objects.active=h_;bpy.ops.rigidbody.object_add();rb=h_.rigid_body;rb.type='PASSIVE';rb.kinematic=True;rb.collision_shape='CONVEX_HULL'
            rb.friction=.8;rb.restitution=0.;rb.use_margin=True;rb.collision_margin=.004;rb.collision_collections=cols
            hk={};lq=None
            for P in range(SUB*(REL-2),SUB*82+1):
                loc,q,sc=HULLPATH[P][n].decompose()
                if lq:q.make_compatible(lq)
                if late:sc=sc*(.05+.95*smooth(SUB*(REL+2),SUB*(REL+5),P))
                lq=q.copy();put(hk,'location',loc,P);put(hk,'rotation_quaternion',q,P);put(hk,'scale',sc,P)
            ac.write_keys('R99 hull path '+h_.name,h_,hk);made.append(h_)
    world=scene.rigidbody_world;world.substeps_per_frame=20;world.solver_iterations=100;world.time_scale=1/SUB;world.point_cache.frame_start=SUB*(REL-2);world.point_cache.frame_end=SUB*82;scene.gravity=(0,0,-9.81)
    traj={key:{} for key in proxies}
    for P in range(SUB*(REL-2),SUB*82+1):
        setf(P);dg=bpy.context.evaluated_depsgraph_get()
        if P%80==0:print('## R99 sim',label,P,round(time.time()-t0_),flush=True)
        for key,p_ in proxies.items():traj[key][P]=p_.evaluated_get(dg).matrix_world@offsets[key[1]].inverted()
    assert len(world.collection.objects)==len(proxies)+len(made)
    for p_ in list(proxies.values())+made:bpy.data.objects.remove(p_,do_unlink=True)
    bpy.ops.rigidbody.world_remove()
    rise={key:max((tr[P]@offsets[key[1]].translation).z for P in range(SUB*REL,SUB*82+1))-(tr[SUB*REL]@offsets[key[1]].translation).z for key,tr in traj.items()}
    return traj,rise
# ---- surface intersections with the baked body, the shield and the group's own members, every frame
def wtree(o_,dg_):
    e_=o_.evaluated_get(dg_);me_=e_.to_mesh();M_=e_.matrix_world;tr_=BVHTree.FromPolygons([M_@v.co for v in me_.vertices],[list(f_.vertices) for f_ in me_.polygons],all_triangles=False);e_.to_mesh_clear();return tr_
ptree=lambda k,M_:BVHTree.FromPolygons([M_@v for v in localcoords[k]],polys[k],all_triangles=False)
TGT=[n_.replace('Vanguard_','').replace('Male_Peasant_','') for n_ in BODYM+('Vanguard_R98_Death_shield',)]
BT={}
def body_trees(f):
    if f not in BT:setf(f);dg=bpy.context.evaluated_depsgraph_get();BT[f]=[wtree(bpy.data.objects[n_],dg) for n_ in BODYM+('Vanguard_R98_Death_shield',)]
    return BT[f]
# run 11: clean at whole frames, the javelin touched a spare at native phase frame 26.05; scan the native phases too
SCANF=sorted(set(range(REL,83))|{f for f in r98['native_phase_source_frames'] if f>=REL})
# run 12: the baked rows lifted any prop vertex under 4 mm to 4 mm, pushing a spare lying under his hip into the skirt
# (frames 60-82) after a scan that never saw the lift. One clamp (1 mm) for scan and bake.
FLOORCLAMP=.001
def clampf(k,M_):
    M_=M_.copy();M_.translation.z+=max(0,FLOORCLAMP-min((M_@v).z for v in localcoords[k]));return M_
def trm(tr,t,k=None):
    ft=min(t,82)*SUB;a=int(ft);b=min(a+1,SUB*82);la,qa,sa=tr[a].decompose();lb,qb,sb=tr[b].decompose()
    M_=Matrix.LocRotScale(la.lerp(lb,ft-a),qa.slerp(qb,ft-a),sa.lerp(sb,ft-a));return clampf(k,M_) if k else M_
def scan_groups(groups,traj,rise):
    hits={g['name']:0 for g in groups};detail={g['name']:{} for g in groups}
    for f in SCANF:
        bt=body_trees(f)
        for g in groups:
            tr_={k:ptree(k,trm(traj[(g['name'],k)],f,k)) for k in g['members']}
            for k,t_ in tr_.items():
                for i_,b_ in enumerate(bt):
                    if i_==4 and f<REL+3:continue   # as verify.py: shafts in the gripping fists until 3 frames after release
                    c_=len(t_.overlap(b_))
                    if c_:hits[g['name']]+=c_;d_=detail[g['name']].setdefault(k+'/'+TGT[i_],[0,f,f]);d_[0]+=c_;d_[2]=f
            ks=list(tr_)
            for i_ in range(len(ks)):
                for j_ in range(i_+1,len(ks)):
                    c_=len(tr_[ks[i_]].overlap(tr_[ks[j_]]))
                    if c_:hits[g['name']]+=c_;d_=detail[g['name']].setdefault(ks[i_]+'/'+ks[j_],[0,f,f]);d_[0]+=c_;d_[2]=f
    return {g['name']:dict(hits=hits[g['name']],rise_m=round(max(rise[(g['name'],k)] for k in g['members']),3),detail=detail[g['name']]) for g in groups}
# pass 1: each throw alone (javelin candidates, spare-pair candidates). `-- pick=javelinN,sparesM` reuses a recorded
# full scan (throw_scan.json) and simulates only that pairing (Bullet groups do not interact; the pairing's own
# scan below still gates it).
for cd in CANDS:
    od=outdir(cd['side'],cd['angle']);cd['dir']=list(od);cd['members']={k:(od,cd['speed']) for k in cd['members']}
ARGS=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
PICK=next((a_[5:].split(',') for a_ in ARGS if a_.startswith('pick=')),None);SCANREC=None
if PICK:
    SCANREC=json.loads((HERE/'throw_scan.json').read_text());scan={k:dict(v,detail={}) for k,v in SCANREC['throw_scan'].items()}
else:
    traj1,rise1=run_world(CANDS,'pass1');scan=scan_groups(CANDS,traj1,rise1)
    for cd in CANDS:scan[cd['name']].update(angle_back_deg=cd['angle'],speed_mps=cd['speed'])
print('## R99 throw scan',json.dumps({k:{x:v[x] for x in ('angle_back_deg','speed_mps','hits','rise_m')} for k,v in scan.items()}),flush=True)
rank=lambda prefix:sorted([cd for cd in CANDS if cd['name'].startswith(prefix)],key=lambda cd:(scan[cd['name']]['rise_m']>=.05,scan[cd['name']]['hits']))
# pass 2 (run 8: separately simulated, the chosen javelin and spares passed through each other at frame 26): the best
# javelin and spare throws together in one world, each pairing in its own group; the first clean pairing is used.
mkpair=lambda nm,cj,cs:dict(name=nm,jav=cj,spr=cs,members={'javelin':cj['members']['javelin'],'spare_b':cs['members']['spare_b'],'spare_c':cs['members']['spare_c']})
byname={cd['name']:cd for cd in CANDS}
PAIRS=[mkpair('pick',byname[PICK[0]],byname[PICK[1]])] if PICK else [mkpair('pair%d_%d'%(i,j),cj,cs) for i,cj in enumerate(rank('javelin')[:3]) for j,cs in enumerate(rank('spares')[:6])]
traj2,rise2=run_world(PAIRS,'pass2');scan2=scan_groups(PAIRS,traj2,rise2)
print('## R99 pair scan',json.dumps({k:dict(jav=g['jav']['name'],spr=g['spr']['name'],hits=scan2[k]['hits'],rise_m=scan2[k]['rise_m']) for g in PAIRS for k in [g['name']]}),flush=True)
okp=[g for g in PAIRS if scan2[g['name']]['hits']==0 and scan2[g['name']]['rise_m']<.05]
PAIR=okp[0] if okp else min(PAIRS,key=lambda g:(scan2[g['name']]['rise_m']>=.05,scan2[g['name']]['hits']))
print('## R99 pick',PAIR['name'],PAIR['jav']['name'],PAIR['spr']['name'],json.dumps(scan2[PAIR['name']]['detail']),flush=True)
PJ,PS=PAIR['jav'],PAIR['spr'];traj={(PAIR['name'],k):traj2[(PAIR['name'],k)] for k in mount}
(out/'equipment_trajectory.json').write_text(json.dumps({k:{str(P):[list(r) for r in M_] for P,M_ in traj[(PAIR['name'],k)].items()} for k in mount})+'\n')
choice={k:PAIR for k in mount}
samples={};floor_lift={}
for k in mount:
    rows=[];lifts=[];tr=traj[(choice[k]['name'],k)]
    for i in range(449):
        t=i*.25
        if t<REL:matrix=held(k,t)
        else:
            ft=min(t,82)*SUB;a=int(ft);b=min(a+1,SUB*82);la,qa,sa=tr[a].decompose();lb,qb,sb=tr[b].decompose()
            matrix=Matrix.LocRotScale(la.lerp(lb,ft-a),qa.slerp(qb,ft-a),sa.lerp(sb,ft-a))
        m2=clampf(k,matrix);lifts.append(m2.translation.z-matrix.translation.z);rows.append(m2)
    samples[k]=rows;floor_lift[k]=max(lifts)

# ---- spares: Bullet only (R97, no settle); javelin: R97's post-impact flat settle 24-44
# run 10: R97's flat settle (thinnest axis to vertical) swung the round javelin, which has no flat side, into the shield
# and spare B (frames 26-82). All three are Bullet only.
topple={k:dict(method='Bullet only; no post-impact settle') for k in ('javelin','spare_b','spare_c')};settle={}
for k,rows in samples.items():
    if k in topple:
        pk={};last=None
        for i,matrix in enumerate(rows):
            loc,q,sc=matrix.decompose()
            if last:q.make_compatible(last)
            last=q.copy();put(pk,'location',loc,i*.25);put(pk,'rotation_quaternion',q,i*.25);put(pk,'scale',sc,i*.25)
        ac.write_keys('Vanguard_R99_'+k+'_Drop_Topple',copies[k],pk);continue
    coords=localcoords[k];arr=np.asarray([list(v) for v in coords]);vals,axes=np.linalg.eigh(np.cov(arr.T));normal=Vector(axes[:,0])
    ref=rows[24*4];baseq=ref.to_quaternion();wn=baseq@normal;targetq=wn.rotation_difference(Vector((0,0,1 if wn.z>=0 else -1)))@baseq
    target=Matrix.LocRotScale(rows[82*4].translation.copy(),targetq,rows[82*4].to_scale());target.translation.z+=.004-min((target@v).z for v in coords)
    pk={};last=None
    for i,base in enumerate(rows):
        f=i*.25;w=smooth(24,44,f);loc,q,s=base.decompose();lt,qt,st=target.decompose()
        matrix=Matrix.LocRotScale(loc.lerp(lt,w),q.slerp(qt,w),s.lerp(st,w));matrix.translation.z+=max(0,.004-min((matrix@v).z for v in coords))
        loc,q,s=matrix.decompose()
        if last:q.make_compatible(last)
        last=q.copy();put(pk,'location',loc,f);put(pk,'rotation_quaternion',q,f);put(pk,'scale',s,f)
    ac.write_keys('Vanguard_R99_'+k+'_Drop_Settle',copies[k],pk);settle[k]=dict(start_physics_frame=24,held_from_frame=44,target_matrix=[list(r) for r in target])

# ---- sheathed sword rides R98's floor-fitted scabbard copy (same relative fit as on the belt, R97)
scab=bpy.data.objects['Vanguard_R98_Death_Scabbard'];scab0=bpy.data.objects['Vanguard_Belt_Scabbard'];sheath=bpy.data.objects['Vanguard_Sword_Sheathed']
assert scab0.parent_bone==sheath.parent_bone=='pelvis' and scab0.parent==sheath.parent==rig
local=lambda o:o.matrix_parent_inverse@o.matrix_basis
rel_sheath=local(scab0).inverted()@local(sheath)
pk={};last=None
for i in range(449):
    t=i*.25;setf(t);matrix=scab.matrix_world@rel_sheath
    loc,q,s=matrix.decompose()
    if last:q.make_compatible(last)
    last=q.copy();put(pk,'location',loc,t);put(pk,'rotation_quaternion',q,t);put(pk,'scale',s,t)
ac.write_keys('Vanguard_R99_Sheathed_Sword_On_Scabbard',copies['sheathed'],pk)
for n in ('Vanguard_Javelin_Left_A',):bpy.data.objects[n].hide_render=True

setf(0);dest=out/'vanguard_melee_death_r99.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
m=dict(scene=str(dest),sha256=sha(dest),rig=rig.name,action=body.name,kit='javelin3',source_scene=r98['scene'],source_sha256=r98['sha256'],
    approved_motion=dict(scene=r98['scene'],sha256=r98['sha256'],action=r98['action'],note='R98 straps approved 2026-10-06 at 8d508c01; this is its boot-toe fix scene'),
    hold_source=dict(scene=r85['scene'],sha256=r85['sha256'],frame=1,action=r85['action']),rest_max_difference_vs_r85=rest_diff,
    physics_source=r98['physics_source'],physics_source_sha256=r98['physics_source_sha256'],native_phase_source_frames=r98['native_phase_source_frames'],raw_render_root=str(out),
    body_method='R98 keys for every bone; right arm before frame 12 re-blended from the R85 javelin-ready hold into R98\'s own arm with smooth(0,12). Not a new body simulation.',
    right_arm_max_change_deg=arm_change,fit_check=fit_check,
    equipment_method='R98 shield (strapped, then dropped) unchanged. New Blender 4.4 Bullet drops for the javelin (to his right) and spares B/C (to his left): following the hand over frames 2-4 with the throw (4 deg outward tip, outward speed) added over the last frame, free from 4 (R98 release), at 4x time resolution (20 substeps per quarter frame, 100 iterations), against the floor, R98\'s shield path as an animated mesh collider and his body as one kinematic convex hull per bone (fist and forearm excepted for the shafts they hold); spares collide with each other. Throws chosen in two passes: each candidate alone (own collision group), then the best javelin and spare throws paired in one world (each pairing its own group), keeping the first pairing with no surface intersection with the baked body, the shield or each other. No post-impact settle (a round javelin has no flat side). Spares tip together about the R85 fist centre, top away from the helmet, 25 deg by frame 3; low spin damping; no settle. Sheathed sword follows R98 scabbard copy.',
    throw_scan={k:{x:v[x] for x in ('angle_back_deg','speed_mps','hits','rise_m')} for k,v in scan.items()},pair_scan={k:dict(javelin=g['jav']['name'],spares=g['spr']['name'],hits=scan2[k]['hits'],rise_m=scan2[k]['rise_m']) for g in PAIRS for k in [g['name']]},pair=PAIR['name'],scan_record=('throw_scan.json (recorded full scan; only the pick re-simulated)' if PICK else 'this build'),body_hull_vertices=hull_record,throws=dict(javelin=dict(name=PJ['name'],angle_back_from_right_deg=PJ['angle'],speed_mps=PJ['speed'],direction=PJ['dir']),spares=dict(name=PS['name'],angle_back_from_left_deg=PS['angle'],speed_mps=PS['speed'],direction=PS['dir'])),
    spare_tilt=dict(degrees=TILT_DEG,frames=TILT,pivot_hand_local=list(FIST),axis_hand_local=list(AXIS)),spare_topple=topple,
    prop_release_frame=REL,prop_floor_max_lift_m=floor_lift,equipment_settle=settle,blood='R96 Vanguard_Death_Blood_R96 (via R98)',
    status='PROPOSED; pending checks and complete review; not exported or installed',author_review='pending')
(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n',encoding='utf-8')
print('## R99 javelin3 scene saved',m['sha256'],json.dumps(arm_change),json.dumps(fit_check),flush=True)

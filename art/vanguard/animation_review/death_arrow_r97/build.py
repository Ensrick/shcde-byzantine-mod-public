"""R97: the 3-javelin kit arrow death, built on the approved R95 motion with R96's blood.

Author, 2026-10-05: "We'll need a javelin in hand version with the same motion for when he
dies while having 3 javelins because the third is always in hand. He also holds them with
the shield hand." Kit javelin3 (art/vanguard/gear/kits.py): the javelin in the right hand,
spares B and C in the shield hand, the sword sheathed.

Same motion: every bone keeps R95's keys except the right arm (clavicle_r, upperarm_r,
lowerarm_r, hand_r) before frame 12, which blends from the approved R84/R85 javelin-ready
hold (R85 frame 1) into the same physical fall, exactly as R95 blends from the R90 sword
carry. From frame 12 on, the body is R95's. R95's shield drop is kept unchanged (the left
arm and its exact hand_l are R95's). The javelin and both spares get new separate Bullet
drops (released like R95's sword and shield), then the same post-impact flat settle.
The sheathed sword follows R95's floor-fitted scabbard copy.
"""
import bpy,json,hashlib,sys,math
from pathlib import Path
import numpy as np
from mathutils import Vector,Quaternion,Matrix
HERE=Path(__file__).resolve().parent;AR=HERE.parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r96=json.loads((AR/'death_arrow_r96/manifest.json').read_text());assert sha(bpy.data.filepath)==r96['sha256']
r95=json.loads((AR/'death_arrow_r95/manifest.json').read_text());r85=json.loads((AR/'shield_wrist_r85/manifest.json').read_text())
probe=json.loads((HERE/'probe.json').read_text())
assert probe['r95']['sha256']==r95['sha256'] and probe['r85']['sha256']==r85['sha256']
assert probe['summary']['rest_max_difference']==0 and not probe['summary']['bone_set_difference']
scene=bpy.context.scene;rig=bpy.data.objects[r96['rig']];assert rig.name==probe['r85']['rig']
hold=probe['r85']['frames']['1'];props85=hold['props']
def setf(f):scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
def put(keys,path,val,f):
    for j,v in enumerate(val):keys.setdefault((path,j),[]).extend((float(f),float(v)))
def smooth(a,b,t):w=max(0,min(1,(t-a)/(b-a)));return w*w*(3-2*w)
M=lambda rows:Matrix(rows)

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

# ---- body: R95's keys, right arm re-blended from the javelin-ready hold before frame 12
old=rig.animation_data.action;assert old.name==r95['action']
source=Path(r95['physics_source']);assert sha(source)==r95['physics_source_sha256']
data=next(iter(json.loads(source.read_text())['actions'].values()))
def src(n,t):
    i=min(int(t),len(data['frames'])-1);j=min(i+1,len(data['frames'])-1)
    return Quaternion(data['rotation_quaternion'][n][i]).slerp(Quaternion(data['rotation_quaternion'][n][j]),t-i)
RIGHT=('clavicle_r','upperarm_r','lowerarm_r','hand_r');assert all(n in data['rotation_quaternion'] for n in RIGHT)
bag=ac.channelbag(old);keys={};arm_change={};construction_check={}
for fc in bag.fcurves:
    co=np.empty(len(fc.keyframe_points)*2);fc.keyframe_points.foreach_get('co',co);keys[(fc.data_path,fc.array_index)]=list(co)
for n in RIGHT:
    path=f'pose.bones["{n}"].rotation_quaternion';rows=[keys[(path,j)] for j in range(4)]
    times=rows[0][0::2];vals=[Quaternion([rows[j][2*i+1] for j in range(4)]) for i in range(len(times))]
    start=Quaternion(hold['pose'][n]['q']);assert hold['pose'][n]['mode']=='QUATERNION'
    # R95's own construction at these keys: R90 carry slerped into the source by smooth(0,12,t).
    ready=Quaternion(probe['r95']['frames']['0']['pose'][n]['q'])
    check=max(min((vals[i]-ready.slerp(src(n,t),smooth(0,12,t))).magnitude,(vals[i]+ready.slerp(src(n,t),smooth(0,12,t))).magnitude) for i,t in enumerate(times) if t<12)
    assert check<5e-3,(n,'R95 keys do not match their recorded construction',check);construction_check[n]=check
    new=list(vals);last=None
    for i in reversed(range(len(times))):
        if times[i]>=12:last=new[i];continue
        q=start.slerp(src(n,times[i]),smooth(0,12,times[i]))
        if last is not None:q.make_compatible(last)
        new[i]=q;last=q
    arm_change[n]=max(math.degrees(vals[i].rotation_difference(new[i]).angle) for i in range(len(times)))
    for j in range(4):rows[j][1::2]=[q[j] for q in new]
    for j in range(4):keys[(path,j)]=rows[j]
body=ac.write_keys('Vanguard_R97_Javelin3_Arrow_Death',rig,dict(keys));ac.play(rig,body);old.use_fake_user=True
setf(0)

# ---- kit: hide the sword-kit death sword; javelin, spares and sheathed sword as death-only copies
bpy.data.objects['Vanguard_R95_Death_sword'].hide_render=True;bpy.data.objects['Vanguard_R95_Death_sword'].hide_set(True)
mount={'javelin':('hand_r',M(props85['Vanguard_Javelin_Throw']['relative']['hand_r'])),
       'spare_b':('hand_l',M(props85['Vanguard_Javelin_Left_B']['relative']['hand_l'])),
       'spare_c':('hand_l',M(props85['Vanguard_Javelin_Left_C']['relative']['hand_l']))}
bonew=lambda b:rig.matrix_world@rig.pose.bones[b].matrix
copies={}
for k,n in list(names.items()):
    original=bpy.data.objects[n];copy=original.copy();copy.data=original.data;copy.name='Vanguard_R97_Death_'+k
    scene.collection.objects.link(copy);copy.animation_data_clear()
    for c in list(copy.constraints):copy.constraints.remove(c)
    copy.parent=None;copy.matrix_parent_inverse=Matrix.Identity(4);copy.rotation_mode='QUATERNION';copy.hide_render=False;copy.hide_viewport=False;copy.hide_set(False)
    assert not copy.modifiers and not copy.constraints;copies[k]=copy
    original.hide_render=True;original.hide_set(True)
localcoords={k:[v.co.copy() for v in copies[k].data.vertices] for k in mount}
AXIS=None
FIST=Vector(r85['left_fist_center_hand_local']);TILT_DEG=25;TILT=(0,3)
def _axis():
    setf(0);hand=bonew('hand_l');head=rig.matrix_world@rig.pose.bones['Head'].head
    arr=np.asarray([list(v) for v in localcoords['spare_b']]);vals,vecs=np.linalg.eigh(np.cov(arr.T));e=Vector(vecs[:,-1])
    d=(mount['spare_b'][1].to_3x3()@e).normalized();h=(hand.inverted()@head)-FIST
    if d.dot(h)<0:d=-d
    return d.cross(h).normalized()
def held(k,t):
    setf(t);bone,m=mount[k]
    if k.startswith('spare'):
        # The fist opens at the hit: both spares tip together, top away from the helmet.
        r=Matrix.Rotation(-math.radians(TILT_DEG)*smooth(*TILT,t),4,AXIS)
        m=Matrix.Translation(FIST)@r@Matrix.Translation(-FIST)@m
    return bonew(bone)@m
AXIS=_axis()
# the R85 fitting reproduced at the approved hold: right hand at frame 0 carries the javelin as R85 frame 1
setf(0)
fit_check=dict(hand_r_world_vs_r85_m=(bonew('hand_r').translation-M(hold['bones']['hand_r']).translation).length)

# ---- Bullet drops, as R95 fix_drops.py: held to frame 4, controlled release 4-6, free from 7
out=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-arrow-death-r97');out.mkdir(parents=True,exist_ok=True)
proxies={};offsets={};first={}
# The physics runs at SUB x the animation's time resolution (time_scale 1/SUB), so every quarter-frame key is a
# simulated pose: interpolating whole-frame results let spare B slide through the moving shield (R97 run 7).
SUB=4
SIDE={'javelin':-1,'spare_b':1,'spare_c':1};MASS={'javelin':.9,'spare_b':.9,'spare_c':.9}
# The spares' outward clearance is release speed inside the simulation (a post-hoc shift broke contact with the
# shield collider); low spin damping lets them topple instead of standing on their butts (R97 run 5).
SPEED={'javelin':1.4,'spare_b':1.9,'spare_c':1.9};DAMP={'javelin':(.45,.75),'spare_b':(.3,.2),'spare_c':(.3,.2)}
for k in mount:
    first[k]=held(k,4);center=sum(localcoords[k],Vector())/len(localcoords[k]);offsets[k]=Matrix.Translation(center)
    mesh=bpy.data.meshes.new('R97 '+k+' collider');mesh.from_pydata([list(v-center) for v in localcoords[k]],[],[])
    proxy=bpy.data.objects.new('R97 '+k+' physics',mesh);scene.collection.objects.link(proxy);proxy.matrix_world=first[k]@offsets[k]
    bpy.context.view_layer.objects.active=proxy;bpy.ops.rigidbody.object_add();proxy.rotation_mode='QUATERNION';proxy.hide_render=True;rb=proxy.rigid_body
    rb.collision_shape='CONVEX_HULL';rb.mass=MASS[k];rb.friction=.9;rb.restitution=.01;rb.linear_damping,rb.angular_damping=DAMP[k];rb.use_margin=True;rb.collision_margin=.002
    pk={};last=None;s=SIDE[k]
    for f in range(4,7):
        mat=first[k].copy();rotation=Quaternion(Vector((0,1,0)),math.radians(s*4*(f-4)))
        mat=Matrix.Translation(mat.translation)@rotation.to_matrix().to_4x4()@Matrix.Translation(-mat.translation)@mat
        mat.translation+=Vector((s*SPEED[k]*(f-4)/30,0,-.5*9.81*((f-4)/30)**2))
        low=min((mat@v).z for v in localcoords[k]);mat.translation.z+=max(0,.008-low)
        loc,q,sc=(mat@offsets[k]).decompose()
        if last:q.make_compatible(last)
        last=q.copy();put(pk,'location',loc,SUB*f);put(pk,'rotation_quaternion',q,SUB*f);put(pk,'scale',sc,SUB*f)
    ac.write_keys('R97 controlled '+k+' release',proxy,pk);rb.kinematic=True;proxy.keyframe_insert('rigid_body.kinematic',frame=SUB*6);rb.kinematic=False;proxy.keyframe_insert('rigid_body.kinematic',frame=SUB*7);proxies[k]=proxy
bpy.ops.mesh.primitive_cube_add(size=2,location=(0,0,-.25));floor=bpy.context.object;floor.scale=(6,6,.25);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);bpy.ops.rigidbody.object_add();floor.rigid_body.type='PASSIVE';floor.rigid_body.friction=.9;floor.hide_render=True
# R95's approved shield drop rides along as an animated triangle-mesh collider (no convex hull over its hollow).
shield=bpy.data.objects['Vanguard_R95_Death_shield'];sp=bpy.data.objects.new('R97 shield collider',shield.data);scene.collection.objects.link(sp)
sp.rotation_mode='QUATERNION';pk={};last=None
for i in range(16,329):
    t=i*.25;setf(t);loc,q,sc=shield.matrix_world.decompose()
    if last:q.make_compatible(last)
    last=q.copy();put(pk,'location',loc,i);put(pk,'rotation_quaternion',q,i);put(pk,'scale',sc,i)
ac.write_keys('R97 shield collider path',sp,pk)
bpy.context.view_layer.objects.active=sp;bpy.ops.rigidbody.object_add();sp.rigid_body.type='PASSIVE';sp.rigid_body.kinematic=True;sp.rigid_body.collision_shape='MESH';sp.rigid_body.mesh_source='BASE'
sp.rigid_body.friction=.9;sp.rigid_body.use_margin=True;sp.rigid_body.collision_margin=.002;sp.hide_render=True
world=scene.rigidbody_world;world.substeps_per_frame=20;world.solver_iterations=100;world.time_scale=1/SUB;world.point_cache.frame_start=SUB*4;world.point_cache.frame_end=SUB*82;scene.gravity=(0,0,-9.81);trajectory={}
for f in range(SUB*4,SUB*82+1):
    setf(f);dg=bpy.context.evaluated_depsgraph_get();trajectory[f]={k:[list(r) for r in p.evaluated_get(dg).matrix_world] for k,p in proxies.items()}
assert len(world.collection.objects)==len(proxies)+2
(out/'equipment_trajectory.json').write_text(json.dumps(trajectory)+'\n')
samples={};floor_lift={};GUIDE=0.
for k in mount:
    rows=[];lifts=[]
    for i in range(449):
        t=i*.25
        if t<4:matrix=held(k,t)
        else:
            ft=min(t,82)*SUB;a=int(ft);b=min(a+1,SUB*82);la,qa,sa=M(trajectory[a][k]).decompose();lb,qb,sb=M(trajectory[b][k]).decompose()
            matrix=Matrix.LocRotScale(la.lerp(lb,ft-a),qa.slerp(qb,ft-a),sa.lerp(sb,ft-a))@offsets[k].inverted()
        if k.startswith('spare'):matrix.translation.x+=GUIDE*smooth(4,14,t)
        lift=max(0,.004-min((matrix@v).z for v in localcoords[k]));matrix.translation.z+=lift;lifts.append(lift);rows.append(matrix)
    samples[k]=rows;floor_lift[k]=max(lifts)
for p in list(proxies.values())+[floor,sp]:bpy.data.objects.remove(p,do_unlink=True)
bpy.ops.rigidbody.world_remove()

# ---- spares: Bullet only, colliding with the floor, each other, the javelin and the shield; no flat settle.
topple={k:dict(method='Bullet only; no post-impact settle') for k in ('spare_b','spare_c')}

# ---- post-impact flat settle for the javelin, as R95 settle_equipment.py (blend 24-44, then hold)
settle={}
for k,rows in samples.items():
    if k in topple:
        pk={};last=None
        for i,matrix in enumerate(rows):
            loc,q,sc=matrix.decompose()
            if last:q.make_compatible(last)
            last=q.copy();put(pk,'location',loc,i*.25);put(pk,'rotation_quaternion',q,i*.25);put(pk,'scale',sc,i*.25)
        ac.write_keys('Vanguard_R97_'+k+'_Drop_Topple',copies[k],pk);continue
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
    ac.write_keys('Vanguard_R97_'+k+'_Drop_Settle',copies[k],pk);settle[k]=dict(start_physics_frame=24,held_from_frame=44,target_matrix=[list(r) for r in target])

# ---- sheathed sword rides R95's floor-fitted scabbard copy (same relative fit as on the belt)
scab=bpy.data.objects['Vanguard_R95_Death_Scabbard'];scab0=bpy.data.objects['Vanguard_Belt_Scabbard'];sheath=bpy.data.objects['Vanguard_Sword_Sheathed']
# Both originals are bone-parented to pelvis (probe), so their relative fit is their local matrices';
# hidden originals are not evaluated per frame, so never read their matrix_world here.
assert scab0.parent_bone==sheath.parent_bone=='pelvis' and scab0.parent==sheath.parent==rig
local=lambda o:o.matrix_parent_inverse@o.matrix_basis
rel_sheath=local(scab0).inverted()@local(sheath)
pk={};last=None
for i in range(449):
    t=i*.25;setf(t);matrix=scab.matrix_world@rel_sheath
    loc,q,s=matrix.decompose()
    if last:q.make_compatible(last)
    last=q.copy();put(pk,'location',loc,t);put(pk,'rotation_quaternion',q,t);put(pk,'scale',s,t)
ac.write_keys('Vanguard_R97_Sheathed_Sword_On_Scabbard',copies['sheathed'],pk)
sheath.hide_render=True;sheath.hide_set(True)
for o in bpy.data.objects:
    if o.name in ('Vanguard_Javelin_Left_A',):o.hide_render=True

setf(0);dest=out/'vanguard_arrow_death_r97.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
m=dict(scene=str(dest),sha256=sha(dest),rig=rig.name,action=body.name,kit='javelin3',source_scene=r96['scene'],source_sha256=r96['sha256'],
    approved_motion=dict(scene=r95['scene'],sha256=r95['sha256'],action=r95['action']),hold_source=dict(scene=r85['scene'],sha256=r85['sha256'],frame=1,action=r85['action']),
    physics_source=r95['physics_source'],physics_source_sha256=r95['physics_source_sha256'],native_phase_source_frames=r95['native_phase_source_frames'],raw_render_root=str(out),
    body_method='R95 keys for every bone; right arm before frame 12 re-blended from the R85 javelin-ready hold into the same source fall with R95 smooth(0,12). Not a new body simulation.',
    right_arm_max_change_deg=arm_change,r95_key_reconstruction_max_quat_delta=construction_check,fit_check=fit_check,
    equipment_method='R95 shield drop unchanged. New Blender 4.4 Bullet drops for javelin (right, like R95 sword, released at 1.4 m/s outward) and spares B/C (left, like R95 shield): held to 4, controlled release 4-6, free from 7, physics at 4x time resolution (time_scale 1/4, 20 substeps per quarter frame)/100 iterations, javelins collide with each other and the floor; R95 flat settle 24-44. Spares tip together about the R85 fist centre, top away from the helmet, 25 deg by frame 3; spares released outward at 1.9 m/s with low spin damping (linear .3, angular .2) and simulated against the R95 shield path as an animated mesh collider; no post-hoc guide or settle for the spares. Sheathed sword follows R95 scabbard copy.',spare_tilt=dict(degrees=TILT_DEG,frames=TILT,pivot_hand_local=list(FIST),axis_hand_local=list(AXIS)),spare_guide_m=GUIDE,spare_topple=topple,
    prop_floor_max_lift_m=floor_lift,equipment_settle=settle,blood='R96 Vanguard_Death_Blood_R96',
    status='PROPOSED; pending checks and complete review; not exported or installed',author_review='pending')
(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n',encoding='utf-8')
print('## R97 javelin3 scene saved',m['sha256'],json.dumps(arm_change),flush=True)

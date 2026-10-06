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
for t in times:
    pose=sourcepose(min(t,82));w=smooth(*ARM,t)
    for n,p in rig.pose.bones.items():
        p.rotation_quaternion,p.location,p.scale=ready[n]
        if n in pose:
            q,loc=pose[n]
            if n in armnames:q=ready[n][0].slerp(q,w)
            p.rotation_quaternion=q;p.location=loc
    bpy.context.view_layer.update()
    low=min(v.z for o in skinned for v in worldverts(o));lift=max(0,.004-low)
    if lift:
        p=rig.pose.bones['pelvis'];base=p.parent.matrix@p.parent.bone.matrix_local.inverted()@p.bone.matrix_local
        p.location+=base.to_3x3().inverted()@rig.matrix_world.to_3x3().inverted()@Vector((0,0,lift));bpy.context.view_layer.update()
    poses.append({p.name:(p.rotation_quaternion.copy(),p.location.copy(),p.scale.copy()) for p in rig.pose.bones});lifts.append(lift)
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
    body_method='Reuse R4 guided Bullet trajectory on exactly matching rest bones; R90 sword carry held through the kneel and blended into the source fall over frames 14-26. Not a new body simulation.',
    arm_blend_frames=list(ARM),rest_max_difference=max(rest.values()),body_floor_max_lift_m=max(lifts),
    equipment_method='Shield released as he sinks (frame 12, outward 1.4 m/s), sword at the R4 prop release (frame 21, outward 1.2 m/s); each kinematic in hand until its release, controlled 3-frame release, then free; Blender 4.4 Bullet at 4x time resolution, 20 substeps per quarter frame, 100 iterations, colliding with each other and the floor; shield guided +0.4 m outward over frames 12-24; R95 flat settle 12-32 frames after release. Scabbard: R95 belt-anchored floor fit.',
    prop_release_frames=REL,prop_release_speed_mps=SPEED,prop_release_roll_deg_per_frame=ROLL,prop_angular_damping=ANGDAMP,prop_outward_guide=GUIDE,prop_floor_max_lift_m=floor_lift,equipment_settle=settle,native_phase_source_frames=phases,raw_render_root=str(out),blood=dict(object=pool.name,from_r96=True,lobes=LOBES),
    status='PROPOSED; pending checks and complete review; not exported or installed',author_review='pending')
(HERE/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
print('## R98 melee death saved',manifest['sha256'],'rest',max(rest.values()),'lift',max(lifts),flush=True)

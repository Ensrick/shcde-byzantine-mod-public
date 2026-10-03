"""Isolated shared-horse death and limited rider ragdoll review. Never installs."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Quaternion,Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import build_victory_r52 as prev
base=prev.base
OUT=base.ART/'border_rider/review/death_r54'
FPS=40
FALL_END=73
END=113
RELEASE=14
ACTION='Border_Rider_Shared_Horse_Ragdoll_Death_R54_DRAFT'

def put(keys,path,value,f):
    for i,x in enumerate(value):keys.setdefault((path,i),[]).extend((f,float(x)))

def frame(f):bpy.context.scene.frame_set(int(f),subframe=f-int(f))

def orient(rig,pb,q):
    m=rig.matrix_world@(pb.parent.matrix@pb.parent.bone.matrix_local.inverted()@pb.bone.matrix_local if pb.parent else pb.bone.matrix_local)
    pb.rotation_quaternion=m.to_quaternion().inverted()@q
    bpy.context.view_layer.update()

def move_pelvis(rig,target):
    pb=rig.pose.bones['pelvis']
    m=rig.matrix_world@(pb.parent.matrix@pb.parent.bone.matrix_local.inverted()@pb.bone.matrix_local if pb.parent else pb.bone.matrix_local)
    pb.location=m.to_3x3().inverted()@(Vector(target)-m.translation)
    bpy.context.view_layer.update()

def horse_fall(horse):
    """Retimed human-authored Death clip, retaining the current horse bind."""
    source=base.cat_horse.PROOF
    with bpy.data.libraries.load(str(source),link=False) as (src,dst):
        assert 'Death' in src.actions;dst.actions=['Death']
    donor=dst.actions[0];donor.use_fake_user=True
    first={b.name:b.matrix_basis.copy() for b in horse.pose.bones}
    tt=horse.parent;tt0=tt.matrix_world.copy()
    keys={};ttkeys={};poses={};worlds={};lifts=[]
    base.hc.ac.play(horse,donor)
    for f in range(1,END+1):
        source_frame=30*min(1,(f-1)/(FALL_END-1))
        frame(source_frame)
        w=prev.eased((f-1)/6)
        pose={}
        for b in horse.pose.bones:
            q=first[b.name].to_quaternion().slerp(b.matrix_basis.to_quaternion(),w)
            loc=first[b.name].translation.lerp(b.location,w)
            scale=first[b.name].to_scale().lerp(b.scale,w)
            pose[b.name]=dict(q=q.copy(),loc=loc.copy(),scale=scale.copy())
            b.rotation_mode='QUATERNION';b.rotation_quaternion=q;b.location=loc;b.scale=scale
            for prop,x in [('rotation_quaternion',q),('location',loc),('scale',scale)]:put(keys,f'pose.bones["{b.name}"].{prop}',x,f)
        tt.matrix_world=tt0.copy();bpy.context.view_layer.update()
        mesh=bpy.data.objects[base.cat_horse.BODY]
        low=float(base.hc.ac.world_mesh(mesh)[0][:,2].min())
        lift=max(0,base.hc.GROUND_Z+.002-low)
        tt.matrix_world.translation.z+=lift;bpy.context.view_layer.update()
        loc,q,s=tt.matrix_basis.decompose()
        for prop,x in [('location',loc),('rotation_quaternion',q)]:put(ttkeys,prop,x,f)
        poses[f]=pose;worlds[f]=horse.matrix_world@horse.pose.bones['Torso2'].matrix
        lifts.append(dict(frame=f,ground_lift_m=lift))
    tt.rotation_mode='QUATERNION'
    base.hc.ac.write_keys('BR_R54_Horse_Death',horse,keys)
    base.hc.ac.write_keys('BR_R54_Horse_Ground',tt,ttkeys)
    frame(1)
    return worlds,dict(file=str(source),sha256=base.sha(source),clip='Death',author='Quaternius',license='CC0 motion; horse mesh retains existing source credits',source_frames=[0,30],floor_lifts=lifts)

def rigid(obj,mass,shape,passive=False):
    bpy.ops.object.select_all(action='DESELECT');obj.select_set(True)
    bpy.context.view_layer.objects.active=obj;bpy.ops.rigidbody.object_add()
    rb=obj.rigid_body;rb.mass=mass;rb.collision_shape=shape
    rb.type='PASSIVE' if passive else 'ACTIVE';rb.kinematic=True
    rb.use_margin=True;rb.collision_margin=.003;rb.friction=.7;rb.restitution=0
    rb.linear_damping=.35;rb.angular_damping=.7
    obj.rotation_mode='QUATERNION';obj.hide_render=True

def joint(a,b,anchor,q,limits,label):
    obj=bpy.data.objects.new('BR_R54_Joint_'+label,None);bpy.context.scene.collection.objects.link(obj)
    obj.location=anchor;obj.rotation_mode='QUATERNION';obj.rotation_quaternion=q
    bpy.context.view_layer.objects.active=obj;bpy.ops.rigidbody.constraint_add()
    c=obj.rigid_body_constraint;c.type='GENERIC';c.object1=a;c.object2=b;c.disable_collisions=True
    c.use_override_solver_iterations=True;c.solver_iterations=120
    for i,axis in enumerate('xyz'):
        setattr(c,'use_limit_lin_'+axis,limits is not None)
        setattr(c,'limit_lin_'+axis+'_lower',0);setattr(c,'limit_lin_'+axis+'_upper',0)
        setattr(c,'use_limit_ang_'+axis,limits is not None)
        if limits:
            setattr(c,'limit_ang_'+axis+'_lower',math.radians(limits[i][0]))
            setattr(c,'limit_ang_'+axis+'_upper',math.radians(limits[i][1]))
    obj.hide_render=True
    return obj

def bind_rigid_tack(horse):
    """Previously static rear connectors/reins travel with torso in this draft."""
    frame(1)
    changes=[]
    for name in ('BR_R30_Reins','BR_R31_Rear_Saddle_Connections'):
        o=bpy.data.objects[name];world=o.matrix_world.copy()
        base.br.parent_keep(o,horse,'Torso2')
        assert np.max(np.abs(np.array(o.matrix_world)-np.array(world)))<1e-5
        changes.append(dict(object=name,parent_bone='Torso2',limitation='Rigid torso carry; no falling rein cloth simulation'))
    return changes

def build():
    OUT.mkdir(parents=True,exist_ok=True);(OUT/'_work').mkdir(exist_ok=True)
    source=Path(bpy.data.filepath)
    approved=json.loads((prev.v.shields.OUT/'receipt.json').read_text())['patterns'][0]
    assert base.sha(source)==approved['candidate_sha256']
    frame(1);rig=bpy.data.objects[base.br.RIG];horse=bpy.data.objects['AnimalArmature']
    mesh_hashes={o.name:prev.team_cloth_r29.geometry_digest(o) for o in bpy.data.objects if o.type=='MESH'}
    material_hashes={m.name:prev.idle_padded_r6.material_signature(m) for m in bpy.data.materials if m.use_nodes and m.node_tree}
    initial_world={b.name:(rig.matrix_world@b.matrix).copy() for b in rig.pose.bones}
    finger_basis={b.name:list(map(list,b.matrix_basis)) for b in rig.pose.bones if b.name.startswith(('thumb_','index_','middle_','ring_','pinky_'))}
    prior_action=rig.animation_data.action;prior_action.use_fake_user=True;rig.animation_data.action=None
    muted=[]
    for b in rig.pose.bones:
        for c in b.constraints:
            if not c.mute:
                muted.append(dict(bone=b.name,constraint=c.name,type=c.type));c.mute=True
    # Preserve the actual posed skin when handing the deform rig to physics.
    # Alive-state native control constraints stay untouched in the source file.
    for b in rig.pose.bones:
        b.rotation_mode='QUATERNION';b.matrix=rig.matrix_world.inverted()@initial_world[b.name]
        bpy.context.view_layer.update()
    neutral={b.name:dict(q=b.rotation_quaternion.copy(),loc=b.location.copy(),scale=b.scale.copy()) for b in rig.pose.bones}
    for n,m in finger_basis.items():assert np.max(np.abs(np.array(rig.pose.bones[n].matrix_basis)-np.array(m)))<5e-6,n
    offsets_protected={n:dict(location=list(s['loc']),scale=list(s['scale'])) for n,s in neutral.items()}
    fist_ids,fist0=prev.v.jab.build.fist_local(rig)
    source_world_lengths={b.name:(rig.matrix_world.to_3x3()@(b.tail-b.head)).length for b in rig.pose.bones}
    saddle,horse_source=horse_fall(horse)
    tack=bind_rigid_tack(horse)
    lead={};keys={}
    for f in range(1,RELEASE+1):
        frame(f);delta=saddle[f]@saddle[1].inverted()
        for b in rig.pose.bones:
            s=neutral[b.name];b.location=s['loc'];b.scale=s['scale'];b.rotation_quaternion=s['q']
        orient(rig,rig.pose.bones['pelvis'],(delta@initial_world['pelvis']).to_quaternion())
        move_pelvis(rig,(delta@initial_world['pelvis']).translation)
        lead[f]={b.name:dict(q=b.rotation_quaternion.copy(),loc=b.location.copy(),scale=b.scale.copy()) for b in rig.pose.bones}
    frame(RELEASE)
    proxy={};offsets={};physics=[]
    spec={'pelvis':(.135,14),'spine_01':(.135,8),'spine_02':(.15,8),'spine_03':(.165,15),'neck_01':(.065,1),'Head':(.125,6)}
    for side in ('l','r'):
        for name,radius,mass in [('clavicle',.06,1),('upperarm',.055,3),('lowerarm',.055,2),('hand',.055,1),('thigh',.080,7),('calf',.065,4),('foot',.065,1.5)]:spec[name+'_'+side]=(radius,mass)
    fix=Quaternion(Vector((1,0,0)),-math.pi/2).to_matrix().to_4x4()
    handoff={}
    for name,(radius,mass) in spec.items():
        b=rig.pose.bones[name];length=b.bone.length
        offset=Matrix.Translation((0,length/2,0))@fix
        bpy.ops.mesh.primitive_cube_add(size=2);o=bpy.context.object;o.name='BR_R54_Physics_'+name
        for vert in o.data.vertices:vert.co=Vector((vert.co.x*radius,vert.co.y*radius,vert.co.z*(length/2+radius)))
        o.matrix_world=rig.matrix_world@b.matrix@offset;rigid(o,mass,'CAPSULE')
        proxy[name]=o;offsets[name]=offset;physics.append(o);handoff[name]=(rig.matrix_world@b.matrix).copy()
    constraints=[];joints=[]
    for name in spec:
        b=rig.pose.bones[name]
        if not b.parent or b.parent.name not in proxy:continue
        parent=b.parent.name;q=(rig.matrix_world@b.parent.matrix).to_quaternion()
        limits=[(-20,20),(-15,15),(-15,15)]
        if name.startswith(('lowerarm','calf')):
            u=(b.parent.tail-b.parent.head).normalized();d=(b.tail-b.head).normalized()
            n=rig.matrix_world.to_3x3()@u.cross(d)
            assert n.length>.02,(name,'ambiguous bend plane')
            q=n.normalized().to_track_quat('X','Y');bend=math.degrees(u.angle(d))
            limits=[(-bend+2,140-bend),(-3,3),(-3,3)]
        elif name.startswith(('upperarm','thigh')):limits=[(-65,65),(-40,40),(-55,55)]
        elif name.startswith(('hand','foot')):limits=[(-15,15),(-12,12),(-15,15)]
        elif name.startswith('clavicle'):limits=[(-10,10)]*3
        constraints.append(joint(proxy[parent],proxy[name],rig.matrix_world@b.head,q,limits,name))
        joints.append(dict(parent=parent,child=name,limits_deg=limits))
    core=['pelvis','spine_01','spine_02','spine_03','neck_01','Head','clavicle_l','clavicle_r']
    for i,a in enumerate(core):
        for b in core[i+1:]:constraints.append(joint(proxy[a],proxy[b],Vector(),Quaternion(),None,'ignore_'+a+'_'+b))
    # Close seated capsules overlap at the hips/shoulders. Disable internal
    # proxy contacts for this bounded draft; joint limits remain active.
    # Actual skin self-contact is a separate inspection, not a physics pass.
    for i,a in enumerate(spec):
        for b in list(spec)[i+1:]:
            if a in core and b in core:continue
            constraints.append(joint(proxy[a],proxy[b],Vector(),Quaternion(),None,'ignore_body_'+a+'_'+b))
    # Animated horse colliders follow the original Death, rather than falling
    # as a single rigid barrel. Convex subsets approximate its real weighted skin.
    frame(1);horse_mesh=bpy.data.objects[base.cat_horse.BODY]
    co,_=base.hc.ac.world_mesh(horse_mesh);groups={g.index:g.name for g in horse_mesh.vertex_groups}
    horse_colliders=[]
    for name in ('Back','Torso','Torso2','Torso3','Head'):
        inds=[vert.index for vert in horse_mesh.data.vertices if sum(g.weight for g in vert.groups if groups[g.group]==name)>.55]
        assert len(inds)>15,(name,len(inds))
        m=horse.matrix_world@horse.pose.bones[name].matrix;local=[m.inverted()@Vector(co[i]) for i in inds]
        mesh=bpy.data.meshes.new('R54_horse_hull_'+name);mesh.from_pydata(local,[],[])
        o=bpy.data.objects.new('BR_R54_Horse_Collider_'+name,mesh);bpy.context.scene.collection.objects.link(o)
        o.matrix_world=m;rigid(o,200,'CONVEX_HULL',True);physics.append(o)
        k={}
        for f in range(1,FALL_END+1):
            frame(f);m=horse.matrix_world@horse.pose.bones[name].matrix
            loc,q,s=m.decompose();put(k,'location',loc,f);put(k,'rotation_quaternion',q,f)
        base.hc.ac.write_keys(o.name,o,k);horse_colliders.append(name)
    frame(RELEASE)
    spear=bpy.data.objects['BR_Spear'];spear0=spear.matrix_world.copy()
    mesh=bpy.data.meshes.new('R54_spear_hull');mesh.from_pydata([v.co for v in spear.data.vertices],[],[])
    spear_proxy=bpy.data.objects.new('BR_R54_Dropped_Spear',mesh);bpy.context.scene.collection.objects.link(spear_proxy)
    spear_proxy.matrix_world=spear0;rigid(spear_proxy,1.5,'CONVEX_HULL');physics.append(spear_proxy)
    for name,o in proxy.items():constraints.append(joint(o,spear_proxy,Vector(),Quaternion(),None,'ignore_spear_'+name))
    bow=bpy.data.objects['BR_Bow'];bow0=bow.matrix_world.copy()
    mesh=bpy.data.meshes.new('R54_bow_hull');mesh.from_pydata([v.co for v in bow.data.vertices],[],[])
    bow_proxy=bpy.data.objects.new('BR_R54_Dropped_Bow',mesh);bpy.context.scene.collection.objects.link(bow_proxy)
    bow_proxy.matrix_world=bow0;rigid(bow_proxy,.8,'CONVEX_HULL');physics.append(bow_proxy)
    for name,o in proxy.items():constraints.append(joint(o,bow_proxy,Vector(),Quaternion(),None,'ignore_bow_'+name))
    # Shield remains strapped to the forearm; its collider supports the limb.
    shield=bpy.data.objects['BR_Sentinel_Shield_chi_rho'];shield0=shield.matrix_world.copy()
    pts=[]
    for o in shield.children:
        pts.extend(shield0.inverted()@o.matrix_world@v.co for v in o.data.vertices)
    mesh=bpy.data.meshes.new('R54_shield_hull');mesh.from_pydata(pts,[],[])
    shield_proxy=bpy.data.objects.new('BR_R54_Shield_Collider',mesh);bpy.context.scene.collection.objects.link(shield_proxy)
    shield_proxy.matrix_world=shield0;rigid(shield_proxy,2,'CONVEX_HULL');physics.append(shield_proxy)
    constraints.append(joint(proxy['lowerarm_l'],shield_proxy,shield0.translation,shield0.to_quaternion(),[(0,0)]*3,'shield_strap'))
    for name,o in proxy.items():constraints.append(joint(o,shield_proxy,Vector(),Quaternion(),None,'ignore_shield_'+name))
    bpy.ops.mesh.primitive_cube_add(size=2,location=(0,0,base.hc.GROUND_Z-.25));ground=bpy.context.object;ground.name='BR_R54_Physics_Ground'
    for vert in ground.data.vertices:vert.co=Vector((vert.co.x*8,vert.co.y*8,vert.co.z*.25))
    rigid(ground,1,'BOX',True);physics.append(ground)
    for o in list(proxy.values())+[spear_proxy,bow_proxy,shield_proxy]:
        start=o.matrix_world.copy();motionkeys={}
        for f,dx in ((RELEASE,0),(RELEASE+1,.055)):
            loc,q,s=start.decompose();loc.x+=dx
            put(motionkeys,'location',loc,f);put(motionkeys,'rotation_quaternion',q,f)
        base.hc.ac.write_keys(o.name+'_release',o,motionkeys)
        o.rigid_body.kinematic=True;o.keyframe_insert('rigid_body.kinematic',frame=RELEASE+1)
        o.rigid_body.kinematic=False;o.keyframe_insert('rigid_body.kinematic',frame=RELEASE+2)
    world=bpy.context.scene.rigidbody_world;world.substeps_per_frame=24;world.solver_iterations=120
    world.point_cache.frame_start=RELEASE;world.point_cache.frame_end=FALL_END
    assert len(world.collection.objects)==len(physics)
    scene=bpy.context.scene;scene.gravity=(0,0,-9.81);scene.render.fps=FPS;scene.frame_start=1;scene.frame_end=END
    trajectory={}
    for f in range(RELEASE,FALL_END+1):
        frame(f);dg=bpy.context.evaluated_depsgraph_get()
        trajectory[f]={name:o.evaluated_get(dg).matrix_world.copy() for name,o in proxy.items()}
        trajectory[f]['spear']=spear_proxy.evaluated_get(dg).matrix_world.copy()
        trajectory[f]['bow']=bow_proxy.evaluated_get(dg).matrix_world.copy()
    motion=(trajectory[FALL_END]['pelvis'].translation-trajectory[RELEASE]['pelvis'].translation).length
    assert motion>.5,('frozen ragdoll',motion)
    max_speed=max((trajectory[f]['pelvis'].translation-trajectory[f-1]['pelvis'].translation).length*FPS for f in range(RELEASE+1,FALL_END+1))
    assert max_speed<9,('unstable ragdoll velocity',max_speed)
    assert trajectory[FALL_END]['pelvis'].translation.z<.65,('rider did not land',list(trajectory[FALL_END]['pelvis'].translation))
    (OUT/'_work/physics_trajectory.json').write_text(json.dumps({str(f):{n:list(map(list,m)) for n,m in r.items()} for f,r in trajectory.items()}))
    # Bake connected bones; raw proxy positions do not become dislocated joints.
    spear_mount=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@spear.matrix_world
    bow_mount=(rig.matrix_world@rig.pose.bones['hand_l'].matrix).inverted()@bow.matrix_world
    prop_keys={'spear':{},'bow':{}};lastq={};floor_lifts=[]
    outfit=json.loads((prev.v.jab.build.OUT/'rig_checks.json').read_text())['visible_outfit_binding']
    body_objects=[bpy.data.objects[r['object']] for r in outfit]
    body_objects += [o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and o.parent_type=='BONE' and o.parent==rig and o.parent_bone=='Head']
    body_objects += list(shield.children)+[bpy.data.objects['BR_Quiver']]
    for f in range(1,END+1):
        frame(f)
        for b in rig.pose.bones:
            s=lead[min(f,RELEASE)][b.name];b.rotation_quaternion=s['q'];b.location=s['loc'];b.scale=s['scale']
        bpy.context.view_layer.update()
        if f>RELEASE:
            w=prev.eased((f-RELEASE)/3)
            row=trajectory[min(f,FALL_END)]
            for name in spec:
                b=rig.pose.bones[name];target=row[name]@offsets[name].inverted()
                orient(rig,b,handoff[name].to_quaternion().slerp(target.to_quaternion(),w))
                if name=='pelvis':move_pelvis(rig,handoff[name].translation.lerp(target.translation,w))
        low=min(float(base.hc.ac.world_mesh(o)[0][:,2].min()) for o in body_objects)
        lift=max(0,base.hc.GROUND_Z+.008-low)
        if lift:move_pelvis(rig,(rig.matrix_world@rig.pose.bones['pelvis'].matrix).translation+Vector((0,0,lift)))
        floor_lifts.append(dict(frame=f,lift_m=lift))
        for b in rig.pose.bones:
            q=b.rotation_quaternion.copy()
            if b.name in lastq:q.make_compatible(lastq[b.name])
            lastq[b.name]=q.copy()
            for prop,x in [('rotation_quaternion',q),('location',b.location),('scale',b.scale)]:put(keys,f'pose.bones["{b.name}"].{prop}',x,f)
        for name,obj,hand,mount in [('spear',spear,'hand_r',spear_mount),('bow',bow,'hand_l',bow_mount)]:
            sw=(rig.matrix_world@rig.pose.bones[hand].matrix@mount) if f<=RELEASE else trajectory[min(f,FALL_END)][name]
            sw=sw.copy();smin=min((sw@vert.co).z for vert in obj.data.vertices)
            sw.translation.z+=max(0,base.hc.GROUND_Z+.005-smin)
            loc,q,s=sw.decompose()
            if name in lastq:q.make_compatible(lastq[name])
            lastq[name]=q.copy();put(prop_keys[name],'location',loc,f);put(prop_keys[name],'rotation_quaternion',q,f)
    base.hc.ac.write_keys(ACTION,rig,keys)
    for name,obj in [('spear',spear),('bow',bow)]:
        obj.parent=None;obj.matrix_parent_inverse=Matrix.Identity(4);obj.rotation_mode='QUATERNION'
        base.hc.ac.write_keys('BR_R54_Released_'+name,obj,prop_keys[name])
    for o in constraints+physics:bpy.data.objects.remove(o,do_unlink=True)
    bpy.ops.rigidbody.world_remove()
    # Small 3D ground pool grows late in the fall; no painting of sprite pixels.
    frame(FALL_END);centre=(rig.matrix_world@rig.pose.bones['spine_02'].matrix).translation
    coords=[(0,0,0)]
    for i in range(32):
        a=math.tau*i/32;r=1+.08*math.sin(3*a)+.04*math.sin(7*a)
        coords.append((.32*r*math.cos(a),.21*r*math.sin(a),0))
    mesh=bpy.data.meshes.new('R54_ground_blood');mesh.from_pydata(coords,[],[(0,1+i,1+(i+1)%32) for i in range(32)])
    blood=bpy.data.objects.new('BR_R54_Ground_Blood',mesh);bpy.context.scene.collection.objects.link(blood)
    blood.location=(centre.x,centre.y,base.hc.GROUND_Z+.002)
    mat=bpy.data.materials.new('BR_R54_Blood');mat.use_nodes=True
    bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.32,.015,.015,1);bs.inputs['Roughness'].default_value=1
    mesh.materials.append(mat)
    bloodkeys={}
    for f in range(1,END+1):put(bloodkeys,'scale',[max(.001,prev.eased((f-60)/13))]*3,f)
    base.hc.ac.write_keys('BR_R54_Blood_Growth',blood,bloodkeys)
    frame(1)
    for name,h in mesh_hashes.items():assert prev.team_cloth_r29.geometry_digest(bpy.data.objects[name])==h,name
    for name,h in material_hashes.items():assert prev.idle_padded_r6.material_signature(bpy.data.materials[name])==h,name
    dest=OUT/'_work/Border_Rider_Ragdoll_Death_R54_DRAFT.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
    record=dict(source=str(source),source_sha256=approved['candidate_sha256'],candidate=str(dest),candidate_sha256=base.sha(dest),
        action=ACTION,fps=FPS,fall_end=FALL_END,frame_end=END,release_frame=RELEASE,horse_source=horse_source,
        ragdoll=dict(engine='Blender Bullet',bodies=len(spec),gravity=9.81,substeps=24,solver_iterations=120,joints=joints,
            measured_pelvis_travel_m=motion,note='Local proxy limits, not a certified biomechanical rig; fixed-length bones reconstructed from rotations'),
        meshes=mesh_hashes,materials=material_hashes,finger_basis=finger_basis,muted_alive_constraints=muted,
        floor_lifts=floor_lifts,tack=tack,author_review='pending',installed=False,
        protected_offsets=offsets_protected,world_bone_lengths=source_world_lengths,
        right_fist_ids=fist_ids,right_fist_local=fist0.tolist(),
        spear_mount=list(map(list,spear_mount)),bow_mount=list(map(list,bow_mount)),floor_objects=[o.name for o in body_objects],
        limitations=['Ordinary death only; arrow variant remains separate.','Rigid torso rein/rear-strap carry is preliminary.',
                     'No full body or horse skin self-collision certificate.','Physics baked into connected bones; no runtime ragdoll.'])
    (OUT/'build_receipt.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
    assert base.sha(source)==approved['candidate_sha256']
    print('## R54 baked death; rider pelvis travel',motion,'m',flush=True)

def proof():
    receipt=json.loads((OUT/'build_receipt.json').read_text());assert base.sha(Path(bpy.data.filepath))==receipt['candidate_sha256']
    base.rs.setup_render(base.CFG,16);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('BR_R54_Death_Review')
    views={'game':(-.45,1,-math.tan(math.radians(30))),'side':(-1,0,-.3),'opposite':(1,.6,-.4)}
    for f in (1,25,49,73):
        frame(f)
        for name,direction in views.items():
            base.hc.gk.aim_camera(cam,(0,0,1.15),direction,5.2)
            dest=OUT/'proof'/f'{name}_{f:03d}.png';dest.parent.mkdir(exist_ok=True)
            base.hc.gk.render_png(cam,dest,(520,520))
    print('## R54 key-pose proof rendered',flush=True)

def check():
    receipt=json.loads((OUT/'build_receipt.json').read_text())
    assert base.sha(Path(bpy.data.filepath))==receipt['candidate_sha256']
    assert base.sha(Path(receipt['source']))==receipt['source_sha256']
    rig=bpy.data.objects[base.br.RIG]
    assert rig.animation_data.action.name==ACTION
    assert bpy.context.scene.rigidbody_world is None,'Saved animation must not rely on live physics'
    for name,h in receipt['meshes'].items():assert prev.team_cloth_r29.geometry_digest(bpy.data.objects[name])==h,name
    for name,h in receipt['materials'].items():assert prev.idle_padded_r6.material_signature(bpy.data.materials[name])==h,name
    rows=[];failures=[];corpse=None;maximum_fist_error=0;maximum_bone_length_error=0
    ground=base.hc.GROUND_Z
    for k in range(4*(END-1)+1):
        f=1+k/4;frame(f)
        for name,s in receipt['protected_offsets'].items():
            b=rig.pose.bones[name]
            if name!='pelvis':assert (b.location-Vector(s['location'])).length<5e-6,(f,name,'joint offset')
            assert (b.scale-Vector(s['scale'])).length<5e-6,(f,name,'scale')
            length=(rig.matrix_world.to_3x3()@(b.tail-b.head)).length
            err=abs(length-receipt['world_bone_lengths'][name]);maximum_bone_length_error=max(maximum_bone_length_error,err)
            assert err<5e-6,(f,name,'bone length',err)
        for n,m in receipt['finger_basis'].items():assert np.max(np.abs(np.array(rig.pose.bones[n].matrix_basis)-np.array(m)))<5e-6,(f,n)
        if k%4==0:
            ids,points=prev.v.jab.build.fist_local(rig)
            assert ids==receipt['right_fist_ids']
            error=float(np.max(np.abs(points-np.array(receipt['right_fist_local']))));maximum_fist_error=max(maximum_fist_error,error)
            assert error<5e-6,(f,'fist deformation',error)
        low=min(float(base.hc.ac.world_mesh(bpy.data.objects[n])[0][:,2].min()) for n in receipt['floor_objects'])
        horse_low=float(base.hc.ac.world_mesh(bpy.data.objects[base.cat_horse.BODY])[0][:,2].min())
        prop_low={name:float(base.hc.ac.world_mesh(bpy.data.objects[obj])[0][:,2].min()) for name,obj in [('spear','BR_Spear'),('bow','BR_Bow')]}
        if min(low,horse_low,*prop_low.values())<ground-.004:failures.append(dict(frame=f,body_z=low,horse_z=horse_low,prop_z=prop_low))
        if f<=RELEASE:
            for name,obj,hand in [('spear','BR_Spear','hand_r'),('bow','BR_Bow','hand_l')]:
                expected=rig.matrix_world@rig.pose.bones[hand].matrix@Matrix(receipt[name+'_mount'])
                assert np.max(np.abs(np.array(bpy.data.objects[obj].matrix_world)-np.array(expected)))<1e-5,(f,name,'mount')
        if f>=FALL_END:
            snapshot={b.name:np.array(b.matrix) for b in rig.pose.bones}
            if corpse is None:corpse=snapshot
            else:assert max(np.max(np.abs(snapshot[n]-corpse[n])) for n in corpse)<5e-6,('corpse drift',f)
        rows.append(dict(frame=f,body_lowest_z=low,horse_lowest_z=horse_low,prop_lowest_z=prop_low))
    result=dict(passed=not failures,samples=len(rows),floor_failures=failures,checks=rows,
        maximum_right_fist_error=maximum_fist_error,maximum_bone_length_error_m=maximum_bone_length_error,
        corpse_hold_frames=[FALL_END,END],original_meshes=len(receipt['meshes']),original_materials=len(receipt['materials']),
        coverage='449 quarter-frame bone lengths/local offsets/fingers/body-horse-prop ground checks; 113 actual fist samples; one-second held corpse. No whole skin self-collision or continuous-contact certification.',
        author_review='pending',installed=False)
    (OUT/'saved_checks.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    assert not failures,('sampled floor penetration',len(failures),failures[:2])
    print('## R54 fresh-saved audit passed',len(rows),'poses; fist error',maximum_fist_error,flush=True)

def polish():
    """Exact mounted grip until release; quarter-frame floor protection."""
    receipt=json.loads((OUT/'build_receipt.json').read_text())
    assert base.sha(Path(bpy.data.filepath))==receipt['candidate_sha256']
    rig=bpy.data.objects[base.br.RIG]
    frame(1)
    for name,objname,hand in [('spear','BR_Spear','hand_r'),('bow','BR_Bow','hand_l')]:
        obj=bpy.data.objects[objname]
        initial=rig.matrix_world@rig.pose.bones[hand].matrix@Matrix(receipt[name+'_mount'])
        loc,q,s=initial.decompose()
        for curve in prev.action_curves(obj.animation_data.action):
            if curve.data_path not in ('location','rotation_quaternion'):continue
            value=(loc if curve.data_path=='location' else q)[curve.array_index]
            for key in curve.keyframe_points:
                if key.co.x<=RELEASE:
                    key.co.y=value
                    key.interpolation='CONSTANT' if key.co.x==RELEASE else 'LINEAR'
            curve.update()
        c=obj.constraints.new('CHILD_OF');c.name='R54_Original_Grip_Until_Release';c.target=rig;c.subtarget=hand
        c.inverse_matrix=(rig.matrix_world@rig.pose.bones[hand].matrix).inverted()
        c.influence=1;c.keyframe_insert('influence',frame=1);c.keyframe_insert('influence',frame=RELEASE)
        c.influence=0;c.keyframe_insert('influence',frame=RELEASE+1)
        for curve in prev.action_curves(obj.animation_data.action):
            if curve.data_path.startswith('constraints['):
                for key in curve.keyframe_points:key.interpolation='CONSTANT'
    frame(1)
    pelvis_keys={};horse_keys={};prop_keys={'spear':{},'bow':{}};lifts=[]
    tt=bpy.data.objects['AnimalArmature'].parent
    for k in range(4*(END-1)+1):
        f=1+k/4;frame(f)
        hlow=float(base.hc.ac.world_mesh(bpy.data.objects[base.cat_horse.BODY])[0][:,2].min())
        hpush=max(0,base.hc.GROUND_Z+.002-hlow)
        tt.location.z+=hpush;put(horse_keys,'location',tt.location,f)
        bpy.context.view_layer.update()
        low=min(float(base.hc.ac.world_mesh(bpy.data.objects[n])[0][:,2].min()) for n in receipt['floor_objects'])
        push=max(0,base.hc.GROUND_Z+.008-low)
        if push:move_pelvis(rig,(rig.matrix_world@rig.pose.bones['pelvis'].matrix).translation+Vector((0,0,push)))
        put(pelvis_keys,'pose.bones["pelvis"].location',rig.pose.bones['pelvis'].location,f)
        for name,objname in [('spear','BR_Spear'),('bow','BR_Bow')]:
            obj=bpy.data.objects[objname]
            if f>=RELEASE+1:
                low=float(base.hc.ac.world_mesh(obj)[0][:,2].min())
                obj.location.z+=max(0,base.hc.GROUND_Z+.005-low)
                put(prop_keys[name],'location',obj.location,f)
        lifts.append(dict(frame=f,body_floor_adjustment_m=push,horse_floor_adjustment_m=hpush))
    base.hc.ac.replace_keys(rig.animation_data.action,pelvis_keys)
    base.hc.ac.replace_keys(tt.animation_data.action,horse_keys)
    for name,objname in [('spear','BR_Spear'),('bow','BR_Bow')]:
        obj=bpy.data.objects[objname]
        replacements={}
        for curve in prev.action_curves(obj.animation_data.action):
            if curve.data_path=='location':
                prefix=[value for key in curve.keyframe_points if key.co.x<=RELEASE for value in key.co]
                replacements[('location',curve.array_index)]=prefix+prop_keys[name][('location',curve.array_index)]
        base.hc.ac.replace_keys(obj.animation_data.action,replacements)
        for curve in prev.action_curves(obj.animation_data.action):
            if curve.data_path=='location':
                for key in curve.keyframe_points:
                    if key.co.x==RELEASE:key.interpolation='CONSTANT'
    frame(1)
    bpy.ops.wm.save_as_mainfile(filepath=receipt['candidate'],compress=True)
    receipt['candidate_sha256']=base.sha(Path(receipt['candidate']));receipt['polish']=lifts
    receipt['grip_handoff']='Exact Child Of mounted grip through frame 14; independent dropped physics from 15 onward.'
    (OUT/'build_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    print('## R54 quarter-frame floor and exact grip polish saved',flush=True)

def render():
    receipt=json.loads((OUT/'build_receipt.json').read_text())
    assert base.sha(Path(bpy.data.filepath))==receipt['candidate_sha256']
    assert json.loads((OUT/'saved_checks.json').read_text())['passed']
    base.rs.setup_render(base.CFG,16);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('BR_R54_Death_Review')
    views={'game':(-.45,1,-math.tan(math.radians(30))),'side':(-1,0,-.3),'opposite':(1,.6,-.4)}
    for name,direction in views.items():
        for f in range(1,FALL_END+1,2):
            frame(f)
            base.hc.gk.aim_camera(cam,(.5,0,1.0),direction,5.5)
            dest=OUT/'_work/frames'/name/f'{f:03d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.render_png(cam,dest,(480,480))
        print('## R54 rendered',name,flush=True)

def inspect():
    OUT.mkdir(parents=True,exist_ok=True);(OUT/'_work').mkdir(exist_ok=True)
    bpy.context.scene.frame_set(1)
    rig=bpy.data.objects[base.br.RIG];horse=bpy.data.objects['AnimalArmature']
    report=dict(actions=[dict(name=a.name,frames=list(a.frame_range)) for a in bpy.data.actions],
        rider=[dict(name=b.name,parent=b.parent.name if b.parent else None,head=list(rig.matrix_world@b.head),
                    tail=list(rig.matrix_world@b.tail),constraints=[dict(name=c.name,type=c.type,mute=c.mute) for c in b.constraints]) for b in rig.pose.bones],
        objects=[dict(name=o.name,type=o.type,parent=o.parent.name if o.parent else None,bone=o.parent_bone,
            visible=not o.hide_render,modifiers=[dict(type=m.type,name=m.name) for m in o.modifiers]) for o in bpy.data.objects],
        horse_root=list(map(list,horse.matrix_world)),source=str(Path(bpy.data.filepath)),sha256=base.sha(Path(bpy.data.filepath)))
    (OUT/'intake.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('## actions',[(a.name,list(a.frame_range)) for a in bpy.data.actions if 'Death' in a.name],flush=True)
    for path in (base.cat_horse.PROOF,base.br.HORSE_GAITS,base.hc.REAL):
        with bpy.data.libraries.load(str(path),link=False) as (src,dst):
            print('## horse death library',str(path),[a for a in src.actions if 'Death' in a],flush=True)
    print('## horse bones',[(b.name,tuple(round(x,3) for x in horse.matrix_world@b.head),tuple(round(x,3) for x in horse.matrix_world@b.tail)) for b in horse.pose.bones if b.name in ('Body','Torso','Torso2','Torso3','Back','Neck','Head')],flush=True)
    print('## rider anchors',[(b.name,tuple(round(x,3) for x in rig.matrix_world@b.head)) for b in rig.pose.bones if b.name in ('pelvis','spine_01','spine_03','Head','thigh_l','thigh_r','calf_l','calf_r','upperarm_r','lowerarm_r','hand_r')],flush=True)
    print('## horse props',[(o.name,o.parent.name if o.parent else None,o.parent_bone) for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and o.name.startswith(('Kenchoo','BR_Tack','BR_R30','BR_R31'))],flush=True)

if __name__=='__main__':
    mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'inspect'
    {'inspect':inspect,'build':build,'proof':proof,'check':check,'polish':polish,'render':render}[mode]()

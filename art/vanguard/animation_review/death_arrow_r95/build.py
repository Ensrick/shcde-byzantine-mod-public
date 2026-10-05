"""Adapt existing guided Bullet body bake; simulate Vanguard equipment separately."""
import bpy, json, hashlib, sys, math
from pathlib import Path
from mathutils import Vector, Quaternion, Matrix
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent; REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/tools')); import anim_cookbook as ac
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((HERE.parent/'walk_r90/manifest.json').read_text())
assert sha(bpy.data.filepath)==m['sha256']
source=REPO/'art/hoplite/actions/death_physics_r2/death_back_arrow.json'
physics=json.loads(source.read_text()); data=next(iter(physics['actions'].values()))
receipt=json.loads((source.parent/'back_arrow_build.json').read_text())
assert receipt['physics']['engine']=='Blender 4.4 Bullet'
assert receipt['physics']['head_fall_m']>.65
out=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-arrow-death-r95');out.mkdir(parents=True,exist_ok=True)
rig=bpy.data.objects[m['rig']];scene=bpy.context.scene
ac.play(rig,bpy.data.actions[m['action']]);scene.frame_set(1);bpy.context.view_layer.update()
for a in bpy.data.actions:a.use_fake_user=True
rig.animation_data_clear();scene.render.fps=30
turn=bpy.data.objects['Shared_Humanoid_Height'];turn.animation_data_clear();turn.rotation_euler.z=0
ready={p.name:(p.rotation_quaternion.copy(),p.location.copy(),p.scale.copy()) for p in rig.pose.bones}
body=list(data['rotation_quaternion'])
assert all(n in rig.pose.bones for n in body)
inventory=json.loads((HERE/'source_inventory.json').read_text());assert max(inventory['rest_differences'].values())==0
original_visible=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and o.name!='Ground']
def worldverts(o):
    dg=bpy.context.evaluated_depsgraph_get();ev=o.evaluated_get(dg);mesh=ev.to_mesh()
    points=[ev.matrix_world@v.co for v in mesh.vertices];ev.to_mesh_clear();return points
def setframe(f):scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
def smooth(a,b,t):
    w=max(0,min(1,(t-a)/(b-a)));return w*w*(3-2*w)
def sourcepose(t):
    i=min(int(t),len(data['frames'])-1);j=min(i+1,len(data['frames'])-1);w=t-i
    return {n:(Quaternion(data['rotation_quaternion'][n][i]).slerp(Quaternion(data['rotation_quaternion'][n][j]),w),Vector(data.get('location',{}).get(n,[[0,0,0]]*len(data['frames']))[i]).lerp(Vector(data.get('location',{}).get(n,[[0,0,0]]*len(data['frames']))[j]),w)) for n in body}
armnames=[n for n in body if n.startswith(('clavicle','upperarm','lowerarm','hand'))]
skinned=[o for o in original_visible if any(x.type=='ARMATURE' and x.object==rig for x in o.modifiers) or o.parent==rig and o.parent_type=='BONE' and o.parent_bone=='Head']
assert skinned and any('Scale_Torso' in o.name for o in skinned)
times=[i*.25 for i in range(449)];poses=[];lifts=[]
for t in times:
    pose=sourcepose(min(t,82));w=smooth(0,12,t)
    for n,p in rig.pose.bones.items():
        p.rotation_quaternion,p.location,p.scale=ready[n]
        if n in pose:
            q,loc=pose[n]
            if n in armnames:q=ready[n][0].slerp(q,w)
            p.rotation_quaternion=q;p.location=loc
    bpy.context.view_layer.update()
    low=min(v.z for o in skinned for v in worldverts(o))
    lift=max(0,.004-low)
    if lift:
        p=rig.pose.bones['pelvis'];base=p.parent.matrix@p.parent.bone.matrix_local.inverted()@p.bone.matrix_local
        p.location+=base.to_3x3().inverted()@rig.matrix_world.to_3x3().inverted()@Vector((0,0,lift))
        bpy.context.view_layer.update()
    poses.append({p.name:(p.rotation_quaternion.copy(),p.location.copy(),p.scale.copy()) for p in rig.pose.bones});lifts.append(lift)
keys={};prev={}
def put(keys,path,values,f):
    for j,v in enumerate(values):keys.setdefault((path,j),[]).extend((float(f),float(v)))
for t,row in zip(times,poses):
    for n,(q,loc,scale) in row.items():
        if n in prev:q.make_compatible(prev[n])
        prev[n]=q.copy()
        for field,val in [('rotation_quaternion',q),('location',loc),('scale',scale)]:put(keys,f'pose.bones["{n}"].{field}',val,t)
a=ac.write_keys('Vanguard_R95_Guided_Bullet_Arrow_Death',rig,keys);ac.play(rig,a)
setframe(0)
copies={};localcoords={};mounts={};release=7
for key,name in [('shield','Vanguard_Kite_Shield'),('sword','Vanguard_Sword')]:
    original=bpy.data.objects[name];copy=original.copy();copy.data=original.data;copy.name='Vanguard_R95_Death_'+key
    scene.collection.objects.link(copy);copy.animation_data_clear();matrix=original.matrix_world.copy();copy.parent=None;copy.matrix_parent_inverse=Matrix.Identity(4);copy.matrix_world=matrix
    copy.rotation_mode='QUATERNION'
    copies[key]=copy;localcoords[key]=[v.co.copy() for v in copy.data.vertices]
    mounts[key]=(rig.matrix_world@rig.pose.bones[original.parent_bone].matrix).inverted()@matrix
    original.hide_render=True;original.hide_set(True)
proxies={};offsets={};simcol=bpy.data.collections.new('R95 Equipment Bullet');scene.collection.children.link(simcol)
for key,o in copies.items():
    coords=localcoords[key];center=sum(coords,Vector())/len(coords)
    mesh=bpy.data.meshes.new('R95 '+key+' collider');mesh.from_pydata([list(v-center) for v in coords],[],[])
    proxy=bpy.data.objects.new('R95 '+key+' physics',mesh);scene.collection.objects.link(proxy);proxy.matrix_world=o.matrix_world@Matrix.Translation(center)
    bpy.context.view_layer.objects.active=proxy;proxy.select_set(True);bpy.ops.rigidbody.object_add();proxy.select_set(False)
    rb=proxy.rigid_body;rb.collision_shape='CONVEX_HULL';rb.mass=3 if key=='shield' else 1.3;rb.friction=.85;rb.restitution=.01;rb.linear_damping=.45;rb.angular_damping=.7;rb.use_margin=True;rb.collision_margin=.002
    proxy.rotation_mode='QUATERNION';proxy.hide_render=True;offsets[key]=Matrix.Translation(center);proxies[key]=proxy
    propkeys={};last=None
    # Hold the exact bone mount through frame 3, then gently release outward.
    for f in range(4,7):
        setframe(f);bone='lowerarm_l' if key=='shield' else 'hand_r'
        world=rig.matrix_world@rig.pose.bones[bone].matrix@mounts[key]@offsets[key]
        world.translation+=Vector(((1 if key=='shield' else -1)*.75*(f-4)/30,0,.01))
        loc,q,scale=world.decompose()
        if last:q.make_compatible(last)
        last=q.copy();put(propkeys,'location',loc,f);put(propkeys,'rotation_quaternion',q,f)
    ac.write_keys('R95 '+key+' kinematic release',proxy,propkeys)
    rb.kinematic=True;proxy.keyframe_insert('rigid_body.kinematic',frame=6)
    rb.kinematic=False;proxy.keyframe_insert('rigid_body.kinematic',frame=7)
bpy.ops.mesh.primitive_cube_add(size=2,location=(0,0,-.25));ground=bpy.context.object;ground.scale=(6,6,.25);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
bpy.ops.rigidbody.object_add();ground.rigid_body.type='PASSIVE';ground.rigid_body.friction=.85;ground.hide_render=True
world=scene.rigidbody_world;world.substeps_per_frame=20;world.solver_iterations=100;world.point_cache.frame_start=4;world.point_cache.frame_end=82
scene.gravity=(0,0,-9.81);trajectory={}
for f in range(4,83):
    setframe(f);dg=bpy.context.evaluated_depsgraph_get();trajectory[f]={k:[list(r) for r in p.evaluated_get(dg).matrix_world] for k,p in proxies.items()}
assert len(world.collection.objects)==3
assert max((Matrix(trajectory[7][k]).translation-Matrix(trajectory[82][k]).translation).length for k in proxies)>.25
(out/'equipment_trajectory.json').write_text(json.dumps(trajectory)+'\n')
prop_rows={};max_prop_lift={}
for key,o in copies.items():
    propkeys={};prev=None;rows=[];lifts_prop=[]
    for t in times:
        setframe(t)
        if t<4:
            bone='lowerarm_l' if key=='shield' else 'hand_r';mat=rig.matrix_world@rig.pose.bones[bone].matrix@mounts[key]
        else:
            ft=min(t,82);i=int(ft);j=min(i+1,82);la,qa,sa=Matrix(trajectory[i][key]).decompose();lb,qb,sb=Matrix(trajectory[j][key]).decompose()
            mat=Matrix.LocRotScale(la.lerp(lb,ft-i),qa.slerp(qb,ft-i),sa.lerp(sb,ft-i))@offsets[key].inverted()
        low=min((mat@v).z for v in localcoords[key]);lift=max(0,.004-low);mat.translation.z+=lift;lifts_prop.append(lift)
        loc,q,scale=mat.decompose()
        if prev:q.make_compatible(prev)
        prev=q.copy();put(propkeys,'location',loc,t);put(propkeys,'rotation_quaternion',q,t);put(propkeys,'scale',scale,t);rows.append([list(r) for r in mat])
    ac.write_keys('Vanguard_R95_'+key+'_Bullet_Drop',o,propkeys);prop_rows[key]=rows;max_prop_lift[key]=max(lifts_prop)
for o in list(proxies.values())+[ground]:bpy.data.objects.remove(o,do_unlink=True)
bpy.ops.rigidbody.world_remove()
setframe(0)
# Fit the smaller arrow to the actual scale cuirass surface, not a guessed wrist/chest socket.
torso=bpy.data.objects['Vanguard_Fantasy_Scale_Torso_Skirt_R17'];ev=torso.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();co=[ev.matrix_world@v.co for v in mesh.vertices];polys=[list(p.vertices) for p in mesh.polygons];tree=BVHTree.FromPolygons(co,polys)
chest=rig.matrix_world@rig.pose.bones['spine_03'].head;inside=chest+Vector((-.065,0,.04));hit,normal,index,distance=tree.ray_cast(inside,Vector((0,-1,0)));ev.to_mesh_clear();assert hit is not None
axis=Vector((-.12,-1,.22)).normalized();length=.44;embed=.085;radius=.0045
verts=[];faces=[];material_indices=[]
for z in (0,length):
    for i in range(8):verts.append((radius*math.cos(i*math.tau/8),radius*math.sin(i*math.tau/8),z))
for i in range(8):faces.append((i,(i+1)%8,(i+1)%8+8,i+8));material_indices.append(0)
for i in range(3):
    ang=i*math.tau/3;d=Vector((math.cos(ang),math.sin(ang),0));start=len(verts)
    verts.extend([list(d*radius+Vector((0,0,length-.095))),list(d*radius+Vector((0,0,length-.015))),list(d*.021+Vector((0,0,length-.028))),list(d*.021+Vector((0,0,length-.08)))]);faces.append(tuple(range(start,start+4)));material_indices.append(1)
def mat(name,color,rough=.65):
    x=bpy.data.materials.new(name);x.diffuse_color=color;x.use_nodes=True;bs=x.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=color;bs.inputs['Roughness'].default_value=rough;return x
mesh=bpy.data.meshes.new('R95 small chest arrow');mesh.from_pydata(verts,[],faces);mesh.materials.append(mat('R95 Arrow wood',(.3,.17,.075,1)));mesh.materials.append(mat('R95 Arrow feather',(.6,.57,.5,1)))
for p,idx in zip(mesh.polygons,material_indices):p.material_index=idx
arrow=bpy.data.objects.new('Vanguard_R95_Chest_Arrow',mesh);scene.collection.objects.link(arrow);arrow.parent=rig;arrow.parent_type='BONE';arrow.parent_bone='spine_03';bpy.context.view_layer.update();arrow.matrix_world=Matrix.Translation(hit-axis*embed)@Vector((0,0,1)).rotation_difference(axis).to_matrix().to_4x4()
setframe(82);center=rig.matrix_world@rig.pose.bones['spine_03'].head
verts=[(0,0,0)];count=28
for i in range(count):
    angle=i*math.tau/count;r=1+.09*math.sin(angle*5+.7);verts.append((.28*r*math.cos(angle),.2*r*math.sin(angle),0))
faces=[(0,i+1,(i+1)%count+1) for i in range(count)];mesh=bpy.data.meshes.new('R95 blood pool');mesh.from_pydata(verts,[],faces);mesh.materials.append(mat('R95 Dark blood',(.16,.008,.005,1),.8));pool=bpy.data.objects.new('Vanguard_R95_Blood_Pool',mesh);scene.collection.objects.link(pool);pool.location=(center.x,center.y,.0015)
for t,s in [(0,.00001),(51,.00001),(70,.6),(82,1),(112,1)]:pool.scale=(s,s,1);pool.keyframe_insert('scale',frame=t)
scene.frame_start=0;scene.frame_end=112;scene.render.fps=30;setframe(0)
dest=out/'vanguard_arrow_death_r95.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
r=dict(scene=str(dest),sha256=sha(dest),rig=rig.name,action=a.name,source_scene=m['scene'],source_sha256=m['sha256'],source_pose_frame=1,
    physics_source=str(source),physics_source_sha256=sha(source),physics_receipt_sha256=sha(source.parent/'back_arrow_build.json'),body_method='Reuse existing guided UAL1 onset and constrained Bullet body trajectory on exactly matching rest bones. Current carry arms blend into physical fall over frames 0..12. Not a new body simulation.',
    equipment_method='New Blender 4.4 Bullet sword/shield drops, frame 7 release, 20 substeps / 100 iterations, floor collision; no body-equipment contact response.',
    original_fingers_preserved=True,rest_max_difference=0,body_floor_max_lift_m=max(lifts),prop_floor_max_lift_m=max_prop_lift,raw_render_root=str(out),
    native_phase_source_frames=json.loads((source.parent/'death_back_arrow_phases.json').read_text())['meta']['phase_source_frames'],frames=[0,112],physics_fps=30,arrow=dict(length_m=length,embedded_m=embed,entry=list(hit)),
    blood='appears during settling, reaches full size at final frame',status='Candidate pending independent reopen and complete material review; not exported or installed',author_review='pending',preview_gifs=[])
(HERE/'manifest.json').write_text(json.dumps(r,indent=2)+'\n');print('## R95 guided ragdoll saved',r['sha256'],flush=True)

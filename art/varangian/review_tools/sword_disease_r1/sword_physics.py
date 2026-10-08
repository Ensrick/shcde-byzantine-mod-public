"""Fresh Bullet sword release against moving, body-derived convex surrogates."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_disease_r1';sys.path.insert(0,str(ROOT/'art/tools'));import anim_cookbook as ac
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=json.loads((OUT/'manifest.json').read_text());body=OUT/r['body_candidate'];assert sha(body)==r['body_candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(body),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];sc.frame_set(0);bpy.context.view_layer.update();weapon=bpy.data.objects['Varangian_Core_sword_shield_Weapon'];shield=bpy.data.objects['Varangian_Core_sword_shield_Shield'];proxies=[]
collection=bpy.data.collections.new('Disease sword Bullet authoring');sc.collection.children.link(collection)
def rb(o,mass=1,shape='CONVEX_HULL'):
    bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.ops.rigidbody.object_add();p=o.rigid_body;p.mass=mass;p.collision_shape=shape;p.use_margin=True;p.collision_margin=.001;p.friction=.65;p.restitution=.01;p.linear_damping=.15;p.angular_damping=.2;p.kinematic=True;o.rotation_mode='QUATERNION';o.hide_render=True
def hull(n,points):
    assert len(points)>8,n
    mesh=bpy.data.meshes.new(n);mesh.from_pydata(points,[],[]);mesh.update();o=bpy.data.objects.new(n,mesh);collection.objects.link(o);rb(o);proxies.append(o);return o
def put(keys,path,vals,t):
    for i,v in enumerate(vals):keys.setdefault((path,i),[]).extend([float(t),float(v)])
mounts={};colliders={};coverage={}
for bone,names in {'spine_03':['Varangian_Armour_Torso'],'Head':['CC0_Head_Only','Varangian_Helmet_Steel','Varangian_Helmet_Silver','Varangian_Helmet_Gold','Varangian_Helmet_Mail','Varangian_Helmet_Coif'],'lowerarm_l':['Varangian_Core_sword_shield_Shield']}.items():
    m=rig.matrix_world@rig.pose.bones[bone].matrix;points=[]
    for n in names:points.extend(m.inverted()@Vector(p) for p in ac.world_mesh(bpy.data.objects[n])[0])
    o=hull('Bullet '+bone,points);mounts[o.name]=bone;coverage[o.name]=len(points);colliders[o.name]=o
for bone in ('thigh_l','calf_l','foot_l','thigh_r','calf_r','foot_r'):
    m=rig.matrix_world@rig.pose.bones[bone].matrix;points=[]
    for name in ('Varangian_Armour_BG','Varangian_Armour_Torso'):
        mesh=bpy.data.objects[name];world=ac.world_mesh(mesh)[0];assert len(world)==len(mesh.data.vertices)>0
        ids={g.index for g in mesh.vertex_groups if g.name==bone};selected=[v.index for v in mesh.data.vertices if any(w.group in ids and w.weight>.4 for w in v.groups)];points +=[m.inverted()@Vector(world[i]) for i in selected]
    kind='actual weighted body vertices'
    if len(points)<=8:
        kind='native-length leg capsule surrogate, no suitable weighted rendered vertices'
        length=rig.data.bones[bone].length;points=[Vector((.055*math.cos(j*math.pi/8),y,.055*math.sin(j*math.pi/8))) for y in (0,length) for j in range(16)]
    o=hull('Bullet '+bone,points);mounts[o.name]=bone;coverage[o.name]={'vertices':len(points),'kind':kind};colliders[o.name]=o
release=18;held=[];collider_keys={n:{} for n in colliders}
for t in range(163):
    sc.frame_set(t);bpy.context.view_layer.update()
    if t<=release:held.append(weapon.matrix_world.copy())
    for n,o in colliders.items():
        m=rig.matrix_world@rig.pose.bones[mounts[n]].matrix;l,q,s=m.decompose();put(collider_keys[n],'location',l,t);put(collider_keys[n],'rotation_quaternion',q,t);put(collider_keys[n],'scale',s,t)
for n,o in colliders.items():ac.write_keys(n+' motion',o,collider_keys[n])
sc.frame_set(0);bpy.context.view_layer.update();initial=held[0];verts=ac.world_mesh(weapon)[0];center=sum((Vector(p) for p in verts),Vector())/len(verts);offset=Matrix.Translation(initial.inverted()@center)
o=hull('Bullet released sword',[offset.inverted()@initial.inverted()@Vector(p) for p in verts]);o.rigid_body.mass=1.3;keys={};prior=None
for t,m in enumerate(held):
    m=m@offset;l,q,s=m.decompose();q.make_compatible(prior or q);prior=q.copy();put(keys,'location',l,t);put(keys,'rotation_quaternion',q,t);put(keys,'scale',s,t)
ac.write_keys('Bullet sword held onset',o,keys);o.rigid_body.kinematic=True;o.keyframe_insert('rigid_body.kinematic',frame=release);o.rigid_body.kinematic=False;o.keyframe_insert('rigid_body.kinematic',frame=release+1)
bpy.ops.mesh.primitive_cube_add(size=2,location=(0,0,-.254));ground=bpy.context.object;ground.scale=(8,8,.25);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);rb(ground,shape='BOX');ground.rigid_body.type='PASSIVE';ground.rigid_body.collision_margin=.001;ground.name='Bullet sword ground';proxies.append(ground)
world=sc.rigidbody_world;world.substeps_per_frame=30;world.solver_iterations=100;world.point_cache.frame_start=0;world.point_cache.frame_end=162;sc.gravity=(0,0,-9.81);sc.frame_start=0;sc.frame_end=162;sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0
authoring=OUT/'Sword_Bullet_Authoring.blend';bpy.ops.wm.save_as_mainfile(filepath=str(authoring),compress=False)
trajectory=[]
for t in range(163):
    sc.frame_set(t);bpy.context.view_layer.update();e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.matrix_world@offset.inverted();trajectory.append({'frame':t,'matrix':[list(v) for v in m]})
    if t%30==0:print('SWORD_BULLET',t,flush=True)
(OUT/'sword_physics.json').write_text(json.dumps({'release_frame':release+1,'engine':'Blender 4.4 Bullet','authoring_sha256':sha(authoring),'collision_surrogates':coverage,'rows':trajectory,'limits':['Moving bone-mounted body-derived convex hulls; not exact deforming cloth/body triangles.','Fresh sword dynamics only; body trajectory is replay of approved fall.','Ground surface at -4mm; actual production surfaces audited separately.']},indent=2))
# Preserve the authoring scene separately, then reopen untouched source and bake only the actual sword.
bpy.ops.wm.open_mainfile(filepath=str(body),load_ui=False);sc=bpy.context.scene;weapon=bpy.data.objects['Varangian_Core_sword_shield_Weapon'];turn=bpy.data.objects['Shared_Humanoid_Height'];original={'parent':weapon.parent.name,'parent_type':weapon.parent_type,'parent_bone':weapon.parent_bone,'matrix_parent_inverse':[list(v) for v in weapon.matrix_parent_inverse],'matrix_basis':[list(v) for v in weapon.matrix_basis]}
fine_held=[]
for i in range(4*release+1):
    t=i/4;sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update();fine_held.append({'frame':t,'matrix':[list(v) for v in weapon.matrix_world]})
weapon.parent=turn;weapon.parent_type='OBJECT';weapon.parent_bone='';weapon.matrix_parent_inverse=Matrix.Identity(4);weapon.rotation_mode='QUATERNION';keys={};prev=None
for row in fine_held+[x for x in trajectory if x['frame']>release]:
    m=turn.matrix_world.inverted()@Matrix(row['matrix']);l,q,s=m.decompose();q.make_compatible(prev or q);prev=q.copy();put(keys,'location',l,row['frame']);put(keys,'rotation_quaternion',q,row['frame']);put(keys,'scale',s,row['frame'])
ac.write_keys('Varangian Sword Disease R1 released sword',weapon,keys)
for o in sc.objects:
    if o.type=='MESH' and o.name.startswith('Horizontal Drive R7 cloak | '):o.hide_viewport=False
sc.frame_set(0);out=OUT/'Varangian_Sword_Disease_R1_released.blend';bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=False)
r.update(candidate=out.name,candidate_sha256=sha(out),body_candidate=out.name,body_candidate_sha256=sha(out),original_equipment_states={weapon.name:original},sword_release_frame=release+1,sword_physics_sha256=sha(OUT/'sword_physics.json'))
(OUT/'manifest.json').write_text(json.dumps(r,indent=2));print('SWORD_RELEASE_READY',r['candidate_sha256'],flush=True)

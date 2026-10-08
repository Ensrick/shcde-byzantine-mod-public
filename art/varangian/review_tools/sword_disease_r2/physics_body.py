"""Fresh native Bullet loss of support from the exact current sword guard.

No R4 hit pose, donor-arm blend, keyed recoil or upward windup. Original R7
rig is untouched; separate physical proxies use its actual body surfaces.
"""
import bpy, bmesh, json, math, sys, hashlib
from pathlib import Path
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_disease_r2'
sys.path.insert(0,str(ROOT/'art/tools'));import anim_cookbook as ac
source=ROOT/'art/varangian/review/sword_body_drive_r7/Varangian_Sword_Horizontal_Drive_R7.blend'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(source)=='f51f0acc1f0d2056d8bbe8658f958769a835fdfb226f5dd95a3a177d50ed1520'
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.animation_data_clear();turn.rotation_euler.z=0
sc.frame_set(25);bpy.context.view_layer.update();rig.animation_data_clear()
for obj in sc.objects:
    if obj.type=='MESH' and 'cloak |' in obj.name:obj.hide_viewport=True
start={b.name:[list(v) for v in rig.matrix_world@b.matrix] for b in rig.pose.bones}
original={b.name:[list(v) for v in b.matrix_basis] for b in rig.pose.bones}
collection=bpy.data.collections.new('Disease R2 Bullet body authoring');sc.collection.children.link(collection)
spec={'pelvis':(.115,13),'spine_01':(.1,7),'spine_02':(.11,9),'spine_03':(.12,13),'neck_01':(.047,1),'Head':(.115,5)}
for side in 'lr':
    for part,r,m in [('clavicle',.035,.4),('upperarm',.055,2.5),('lowerarm',.045,1.5),('hand',.042,.6),('thigh',.075,7.5),('calf',.055,3.5),('foot',.04,1.2)]:spec[part+'_'+side]=(r,m)
surfaces={n:[] for n in spec};proxies={};offsets={};coverage={};joints=[]
names=['Varangian_Armour_BG','Varangian_Armour_Torso','Male_Peasant_Arms','CC0_Head_Only','Varangian_Helmet_Mail','Varangian_Helmet_Steel','Varangian_Helmet_Silver','Varangian_Helmet_Gold','Varangian_Helmet_Coif']
for name in names:
    obj=bpy.data.objects[name];ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();assert mesh.vertices,name
    for v in mesh.vertices:
        sums={}
        for g in v.groups:
            n=obj.vertex_groups[g.group].name
            if n.startswith(('index','middle','pinky','ring','thumb')):n='hand_'+n[-1]
            elif n.startswith('ball_'):n='foot_'+n[-1]
            if n in spec:sums[n]=sums.get(n,0)+g.weight
        if sums:
            n=max(sums,key=sums.get)
            if sums[n]>.49:surfaces[n].append(ev.matrix_world@v.co)
    ev.to_mesh_clear()
# Rigid helmet pieces have no skin groups; they still belong to the head hull.
for name in ('Varangian_Helmet_Steel','Varangian_Helmet_Silver','Varangian_Helmet_Gold','Varangian_Helmet_Coif'):
    surfaces['Head'].extend(Vector(v) for v in ac.world_mesh(bpy.data.objects[name])[0])
def rb(obj,mass,shape='CONVEX_HULL'):
    world=obj.matrix_world.copy();bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj;bpy.ops.rigidbody.object_add()
    r=obj.rigid_body;r.mass=mass;r.collision_shape=shape;r.use_margin=True;r.collision_margin=.002;r.friction=.65;r.restitution=.01;r.linear_damping=.08;r.angular_damping=.15;r.kinematic=True
    obj.rotation_mode='QUATERNION';obj.matrix_world=world;obj.hide_render=True
def hull(n,points,mass,center=None):
    center=center if center is not None else sum(points,Vector())/len(points);mesh=bpy.data.meshes.new(n);mesh.from_pydata([p-center for p in points],[],[]);mesh.update()
    bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False);bm.to_mesh(mesh);bm.free()
    o=bpy.data.objects.new('Bullet '+n,mesh);collection.objects.link(o);o.matrix_world=Matrix.Translation(center);rb(o,mass);return o
for n,(radius,mass) in spec.items():
    bone=rig.pose.bones[n];world=rig.matrix_world@bone.matrix;points=surfaces[n]
    kind='actual nonempty weighted equipped vertices'
    if len(points)<8:
        kind='explicit native bone-length capsule surrogate'
        points=[world@Vector((radius*math.cos(j*math.pi/8),y,radius*math.sin(j*math.pi/8))) for y in (0,bone.length) for j in range(16)]
    center=rig.matrix_world@((bone.head+bone.tail)/2)
    o=hull(n,points,mass,center);proxies[n]=o;offsets[n]=world.inverted()@o.matrix_world;coverage[n]={'points':len(points),'kind':kind,'mass_center':'native bone midpoint; independent of tessellation'}
def joint(a,b,anchor,rotation,limits,label,fixed=False):
    o=bpy.data.objects.new('Joint '+label,None);collection.objects.link(o);o.location=anchor;o.rotation_mode='QUATERNION';o.rotation_quaternion=rotation;o.hide_render=True
    bpy.context.view_layer.objects.active=o;bpy.ops.rigidbody.constraint_add();c=o.rigid_body_constraint;c.type='FIXED' if fixed else 'GENERIC';c.object1=proxies[a];c.object2=proxies[b];c.disable_collisions=True;c.use_override_solver_iterations=True;c.solver_iterations=100
    for i,axis in enumerate('xyz'):
        setattr(c,'use_limit_lin_'+axis,limits is not None);setattr(c,'limit_lin_'+axis+'_lower',0);setattr(c,'limit_lin_'+axis+'_upper',0);setattr(c,'use_limit_ang_'+axis,limits is not None)
        if limits:setattr(c,'limit_ang_'+axis+'_lower',math.radians(limits[i][0]));setattr(c,'limit_ang_'+axis+'_upper',math.radians(limits[i][1]))
    joints.append({'parent':a,'child':b,'limits':limits,'fixed':fixed,'label':label})
    return o
for n in spec:
    b=rig.pose.bones[n];parent=b.parent
    while parent and parent.name not in spec:parent=parent.parent
    if not parent:continue
    q=(rig.matrix_world@parent.matrix).to_quaternion();limits=[(-5,5)]*3;fixed=n.startswith('clavicle')
    if n.startswith(('calf','lowerarm')):
        end=rig.pose.bones[('foot_' if n.startswith('calf') else 'hand_')+n[-1]]
        up=b.head-parent.head;low=end.head-b.head;bend=math.degrees(up.angle(low));axis=up.cross(low)
        if axis.length<1e-5:axis=(rig.matrix_world@parent.matrix).to_3x3()@Vector((1,0,0))
        else:axis=rig.matrix_world.to_3x3()@axis
        x=axis.normalized();y=(rig.matrix_world.to_3x3()@up).normalized();z=x.cross(y).normalized();q=Matrix((x,y,z)).transposed().to_quaternion()
        limits=[(bend-130,bend-3),(-1,1),(-1,1)]
        # Shield stays strapped; preserve the safe elbow bend under board load.
        if n=='lowerarm_l':fixed=True
    elif n.startswith('thigh'):limits=[(-60,60),(-40,40),(-45,45)]
    elif n.startswith('upperarm'):limits=[(-75,75),(-55,55),(-70,70)]
    elif n.startswith('hand'):limits=[(-25,25),(-15,15),(-15,15)];fixed=n=='hand_l'
    elif n=='neck_01':limits=[(-15,15),(-10,10),(-15,15)]
    elif n=='Head':limits=[(-25,25),(-20,20),(-25,25)]
    elif n.startswith('foot'):limits=[(-35,35),(-10,10),(-25,25)]
    elif n.startswith('spine'):limits=[(-15,15),(-8,8),(-8,8)]
    joint(parent.name,n,rig.matrix_world@b.head,q,limits,n,fixed)
shield=bpy.data.objects['Varangian_Core_sword_shield_Shield'];points=[Vector(v) for v in ac.world_mesh(shield)[0]];assert len(points)>8
o=hull('shield',points,5);proxies['shield']=o;offsets['shield']=shield.matrix_world.inverted()@o.matrix_world
o.rigid_body.collision_margin=.020
proxies['Head'].rigid_body.collision_margin=.015
joint('lowerarm_l','shield',shield.matrix_world.translation,shield.matrix_world.to_quaternion(),[(0,0)]*3,'forearm straps',True)
# Simulate the released weapon in the same finite-mass world as the body.
# A separate animated/passive body can inject unbounded collision energy.
sword=bpy.data.objects['Varangian_Core_sword_shield_Weapon'];points=[Vector(v) for v in ac.world_mesh(sword)[0]]
o=hull('sword',points,1.3);proxies['sword']=o;offsets['sword']=sword.matrix_world.inverted()@o.matrix_world
o.rigid_body.linear_damping=.15;o.rigid_body.angular_damping=.25
for n in ('pelvis','spine_01','spine_02','spine_03'):proxies[n].rigid_body.collision_margin=.035
proxies['lowerarm_r'].rigid_body.collision_margin=.015
def bounds(o):
    p=[o.matrix_world@v.co for v in o.data.vertices];return [(min(v[i] for v in p),max(v[i] for v in p)) for i in range(3)]
exclusions=[]
def hull_intersects(a,b):
    def tree(o):
        o.data.calc_loop_triangles();return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[tuple(t.vertices) for t in o.data.loop_triangles],all_triangles=True)
    return bool(tree(proxies[a]).overlap(tree(proxies[b])))
# The original guard has a convex-envelope overlap near the handle/ulnar guard.
# Keep that pair disabled only during initial grip clearance, then enable it
# before the material crossing reproduced at9. Never suppress it permanently.
early=joint('lowerarm_r','sword',Vector(),Quaternion(),None,'initial grip clearance, enables collision6')
early.rigid_body_constraint.disable_collisions=True;early.keyframe_insert('rigid_body_constraint.disable_collisions',frame=0);early.keyframe_insert('rigid_body_constraint.disable_collisions',frame=5)
early.rigid_body_constraint.disable_collisions=False;early.keyframe_insert('rigid_body_constraint.disable_collisions',frame=6)
for i,a in enumerate(proxies):
    for b in list(proxies)[i+1:]:
        # The sword must collide with the right ulnar armour after it releases.
        # Only its closed hand/handle grip is an intentional seam exclusion.
        if 'sword' in (a,b) and 'hand_r' not in (a,b):continue
        if any({j['parent'],j['child']}=={a,b} for j in joints):continue
        if all(min(x[1],y[1])-max(x[0],y[0])>.001 for x,y in zip(bounds(proxies[a]),bounds(proxies[b]))):
            # A broad AABB is not a sewn/strapped intersection. In particular,
            # disabling a clear shield/head pair let the landing board cross it.
            if ('shield' in (a,b) or 'sword' in (a,b)) and not hull_intersects(a,b):continue
            joint(a,b,Vector(),Quaternion(),None,'initial seam '+a+' '+b);exclusions.append([a,b])
bpy.ops.mesh.primitive_cube_add(size=2,location=(0,0,-.254));ground=bpy.context.object;ground.scale=(8,8,.25);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);rb(ground,1,'BOX');ground.rigid_body.type='PASSIVE';ground.rigid_body.collision_margin=.001;ground.name='Bullet ground'
for n,o in proxies.items():
    initial=o.matrix_world.copy()
    # Lose support at frame1. Small initial forward momentum, feet initially at
    # rest; gravity and joint/contact forces determine knee/torso descent.
    for frame in (0,1):
        m=initial.copy();m.translation.y-=frame*(.010 if not n.startswith(('foot','calf')) else .002)
        o.matrix_world=m;o.keyframe_insert('location',frame=frame);o.keyframe_insert('rotation_quaternion',frame=frame)
    o.rigid_body.kinematic=True;o.keyframe_insert('rigid_body.kinematic',frame=1);o.rigid_body.kinematic=False;o.keyframe_insert('rigid_body.kinematic',frame=2)
world=sc.rigidbody_world;world.substeps_per_frame=30;world.solver_iterations=100;world.point_cache.frame_start=0;world.point_cache.frame_end=132
sc.gravity=(0,0,-9.81);sc.render.fps=30;sc.frame_start=0;sc.frame_end=162;sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0
authoring=OUT/'Body_Bullet_Authoring.blend';bpy.ops.wm.save_as_mainfile(filepath=str(authoring),compress=False)
rows=[]
for f in range(133):
    sc.frame_set(f);dg=bpy.context.evaluated_depsgraph_get();rows.append({'frame':f,'matrices':{n:[list(v) for v in o.evaluated_get(dg).matrix_world@offsets[n].inverted()] for n,o in proxies.items()}})
    if f%15==0:print('BODY_BULLET',f,rows[-1]['matrices']['pelvis'][2][3],flush=True)
record={'source':str(source),'source_sha256':sha(source),'engine':'Blender4.4 Bullet','authoring_sha256':sha(authoring),'original_basis':original,'original_matrices':start,'rows':rows,'release_frame':2,'coverage':coverage,'joints':joints,'initial_seam_exclusions':exclusions,'gravity':list(sc.gravity),'limits':['Actual weighted convex hull surrogates, not deforming triangle collision. Initial seam overlaps excluded.','Shield elbow/wrist held at initial bend, shoulder dynamic; no clinical calibrated full-joint certificate.','Native original rig bake must preserve lengths and separately audit rendered surfaces.']}
record['coupled_sword']={'mass_kg':1.3,'release_frame':2,'torso_margin_m':.035,'method':'Same native Bullet solve as finite-mass body, strapped shield and ground.'}
record['coupled_sword']['forearm_collision_enabled_frame']=6
(OUT/'body_physics.json').write_text(json.dumps(record,indent=2));print('BODY_PHYSICS_READY',flush=True)

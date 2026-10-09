"""Fresh native Bullet loss of support from the exact current sword guard.

No R4 hit pose, donor-arm blend, keyed recoil or upward windup. Original R7
rig is untouched; separate physical proxies use its actual body surfaces.
"""
import bpy, bmesh, json, math, sys, hashlib
from pathlib import Path
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_disease_r5'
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
collection=bpy.data.collections.new('Disease R5 Bullet body authoring');sc.collection.children.link(collection)
BODY_MASS=80.0
# Published male segment fractions, scaled to an explicit 80kg unarmoured actor.
# Trunk/head-neck must be split over this rig's native control bones. This split
# and equipment loads are declared modelling assumptions, not measured actor data.
spec={'pelvis':(.115,10.5),'spine_01':(.1,6.8),'spine_02':(.11,7.4),'spine_03':(.12,9.268),'neck_01':(.047,.8),'Head':(.115,4.752)}
for side in 'lr':
    for part,r,m in [('clavicle',.035,.4),('upperarm',.055,2.168),('lowerarm',.045,1.296),('hand',.042,.488),('thigh',.075,11.328),('calf',.055,3.464),('foot',.04,1.096)]:spec[part+'_'+side]=(r,m)
assert abs(sum(v[1] for v in spec.values())-BODY_MASS)<1e-8
unarmoured={n:m for n,(_,m) in spec.items()}
gear={'Head':3.0,'spine_01':2.0,'spine_02':2.0,'spine_03':4.0,'pelvis':1.0,'thigh_l':1.0,'thigh_r':1.0,'lowerarm_l':.25,'lowerarm_r':.25}
carried={'upperarm_l':1.5,'lowerarm_l':3.5}
for n,m in {n:gear.get(n,0)+carried.get(n,0) for n in set(gear)|set(carried)}.items():r,b=spec[n];spec[n]=(r,b+m)
com_fractions={'upperarm':.5772,'lowerarm':.4574,'thigh':.4095,'calf':.4459}
mass_profile={'unarmoured_body_kg':BODY_MASS,'body_segment_kg':unarmoured,'equipment_segment_kg':gear,'shield_kg':5,'shield_load_distribution_kg':carried,'shield_feedback':'None: equivalent carried load in arm proxies; no shield rigid body or constraint in body world','sword_kg':1.3,'segment_reference':'Male deLeva fractions: head+neck6.94%, trunk43.46%, each upperarm2.71%, forearm1.62%, hand.61%, thigh14.16%, shank4.33%, foot1.37%.','sources':['https://ir.canterbury.ac.nz/server/api/core/bitstreams/cd21f835-1110-4662-9814-a945ebf0dbae/content','https://openaccess.thecvf.com/content/CVPR2021W/CVPM/papers/Webering_Markerless_Camera-Based_Vertical_Jump_Height_Measurement_Using_OpenPose_CVPRW_2021_paper.pdf'],'longitudinal_com_fractions':com_fractions,'assumptions':['80kg unarmoured actor,14.5kg worn equipment,5kg strapped shield and1.3kg sword are estimates.','Trunk/head-neck fractions split across existing rig bones, no clinical segment registration. Clavicles remain part of trunk mass.','Limb COM ratios mapped to native shoulder/elbow/hip/knee segment endpoints. Hands/feet and segmented trunk use native midpoint; head uses actual helmet/head hull bounds midpoint.','Equipment in body proxy shares segment center; exact composite armor inertia not measured. Bullet computes convex shape inertia, not published radius-of-gyration tensor.','Linear/angular damping .25/.8 and friction .75 are declared dissipative artist-model parameters; gravity and timing remain native.']}
surfaces={n:[] for n in spec};proxies={};offsets={};coverage={};joints=[];forearm_triangles=[]
names=['Varangian_Armour_BG','Varangian_Armour_Torso','Male_Peasant_Arms','CC0_Head_Only','Varangian_Helmet_Mail','Varangian_Helmet_Steel','Varangian_Helmet_Silver','Varangian_Helmet_Gold','Varangian_Helmet_Coif']
for name in names:
    obj=bpy.data.objects[name];ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();assert mesh.vertices,name
    assignment={};positions={v.index:ev.matrix_world@v.co for v in mesh.vertices}
    for v in mesh.vertices:
        sums={}
        for g in v.groups:
            n=obj.vertex_groups[g.group].name
            if n.startswith(('index','middle','pinky','ring','thumb')):n='hand_'+n[-1]
            elif n.startswith('ball_'):n='foot_'+n[-1]
            if n in spec:sums[n]=sums.get(n,0)+g.weight
        if sums:
            n=max(sums,key=sums.get)
            if sums[n]>.49:surfaces[n].append(positions[v.index]);assignment[v.index]=n
    mesh.calc_loop_triangles()
    for tri in mesh.loop_triangles:
        if all(assignment.get(i)=='lowerarm_l' for i in tri.vertices):forearm_triangles.append([positions[i].copy() for i in tri.vertices])
    ev.to_mesh_clear()
# Rigid helmet pieces have no skin groups; they still belong to the head hull.
for name in ('Varangian_Helmet_Steel','Varangian_Helmet_Silver','Varangian_Helmet_Gold','Varangian_Helmet_Coif'):
    surfaces['Head'].extend(Vector(v) for v in ac.world_mesh(bpy.data.objects[name])[0])
def rb(obj,mass,shape='CONVEX_HULL'):
    world=obj.matrix_world.copy();bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj;bpy.ops.rigidbody.object_add()
    r=obj.rigid_body;r.mass=mass;r.collision_shape=shape;r.use_margin=True;r.collision_margin=.002;r.friction=.75;r.restitution=0;r.linear_damping=.25;r.angular_damping=.8;r.kinematic=True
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
    ratio=com_fractions.get(n.rsplit('_',1)[0],.5)
    center=rig.matrix_world@bone.head.lerp(bone.tail,ratio)
    if n=='Head':center=Vector([(min(p[i] for p in points)+max(p[i] for p in points))/2 for i in range(3)])
    o=hull(n,points,mass,center);proxies[n]=o;offsets[n]=world.inverted()@o.matrix_world;coverage[n]={'points':len(points),'kind':kind,'mass_kg':mass,'mass_center_fraction':ratio,'mass_center_world':list(center),'mass_center':'declared anthropometric limb fraction or explicit rig/head-hull adaptation; independent of tessellation'}
    if n=='lowerarm_l':
        assert len(forearm_triangles)>100
        me=bpy.data.meshes.new('Actual rigid left forearm contact patch');me.from_pydata([p-center for tri in forearm_triangles for p in tri],[],[(3*i,3*i+1,3*i+2) for i in range(len(forearm_triangles))]);me.update();o.data=me;o.rigid_body.collision_shape='MESH';o.rigid_body.collision_margin=.008
        coverage[n].update(kind='Actual source guard weighted rigid triangle patches, native active GImpact MESH; not a deforming skin collider',triangles=len(forearm_triangles),collision_margin_m=.008)
def joint(a,b,anchor,rotation,limits,label,fixed=False):
    o=bpy.data.objects.new('Joint '+label,None);collection.objects.link(o);o.location=anchor;o.rotation_mode='QUATERNION';o.rotation_quaternion=rotation;o.hide_render=True
    bpy.context.view_layer.objects.active=o;bpy.ops.rigidbody.constraint_add();c=o.rigid_body_constraint;c.type='FIXED' if fixed else 'GENERIC';c.object1=proxies[a];c.object2=proxies[b];c.disable_collisions=True;c.use_override_solver_iterations=True;c.solver_iterations=200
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
        x=axis.normalized();longitudinal=low if n.startswith('lowerarm') else up
        y=(rig.matrix_world.to_3x3()@longitudinal).normalized();z=x.cross(y).normalized();q=Matrix((x,y,z)).transposed().to_quaternion()
        limits=[(bend-130,bend-3),(-1,1),(-1,1)]
        # Both elbows now fold naturally under their supported equipment load.
        # The shield remains rigidly strapped to forearm, not fixed in guard.
        if n.startswith('lowerarm'):limits=[(bend-130,bend-3),(-80,80) if n.endswith('_l') else (-60,60),(-3,3)]
    elif n.startswith('thigh'):limits=[(-60,60),(-40,40),(-45,45)]
    elif n.startswith('upperarm'):limits=[(-75,75),(-55,55),(-70,70)]
    elif n.startswith('hand'):limits=[(-25,25),(-15,15),(-15,15)];fixed=n=='hand_l'
    elif n=='neck_01':limits=[(-15,15),(-10,10),(-15,15)]
    elif n=='Head':limits=[(-25,25),(-20,20),(-25,25)]
    elif n.startswith('foot'):limits=[(-35,35),(-10,10),(-25,25)]
    elif n.startswith('spine'):limits=[(-15,15),(-8,8),(-8,8)]
    joint(parent.name,n,rig.matrix_world@b.head,q,limits,n,fixed)
shield=bpy.data.objects['Varangian_Core_sword_shield_Shield']
strap_anchor=rig.matrix_world@rig.pose.bones['lowerarm_l'].head.lerp(rig.pose.bones['lowerarm_l'].tail,.55)
strap={'angular_limit_deg':45,'forearm_anchor_local':list((rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix).inverted()@strap_anchor),'shield_anchor_local':list(shield.matrix_world.inverted()@strap_anchor),'joint_frame_world_quaternion':list(shield.matrix_world.to_quaternion()),'original_forearm_matrix':[list(v) for v in rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix],'original_shield_matrix':[list(v) for v in shield.matrix_world],'method':'Passive follower only, shared forearm anchor, no shield proxy/contact/constraint in body solve. Equivalent estimated5kg carried load distributed1.5kg upperarm3.5kg forearm; approximate inertia.'}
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
# Disable this pair only in the exact held entry, then enable it at release2.
# The new lighter hand/forearm path crosses at3 when this lasts longer.
early=joint('lowerarm_r','sword',Vector(),Quaternion(),None,'initial grip clearance, enables collision2')
early.rigid_body_constraint.disable_collisions=True;early.keyframe_insert('rigid_body_constraint.disable_collisions',frame=0);early.keyframe_insert('rigid_body_constraint.disable_collisions',frame=1)
early.rigid_body_constraint.disable_collisions=False;early.keyframe_insert('rigid_body_constraint.disable_collisions',frame=2)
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
            seam=joint(a,b,Vector(),Quaternion(),None,'initial seam '+a+' '+b);exclusions.append([a,b])
            if 'shield' in (a,b) and 'hand_l' not in (a,b):
                seam.rigid_body_constraint.disable_collisions=True;seam.keyframe_insert('rigid_body_constraint.disable_collisions',frame=0);seam.keyframe_insert('rigid_body_constraint.disable_collisions',frame=1)
                seam.rigid_body_constraint.disable_collisions=False;seam.keyframe_insert('rigid_body_constraint.disable_collisions',frame=2)
bpy.ops.mesh.primitive_cube_add(size=2,location=(0,0,-.254));ground=bpy.context.object;ground.scale=(8,8,.25);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);rb(ground,1,'BOX');ground.rigid_body.type='PASSIVE';ground.rigid_body.collision_margin=.001;ground.name='Bullet ground'
impulse_seed={}
for n,o in proxies.items():
    initial=o.matrix_world.copy()
    # Short rearward upper-body shove before dynamic release2. Blender's
    # kinematic-to-dynamic handoff seeds velocity from these two native samples.
    # This is an impulse approximation, not a calibrated external-force solver.
    delta=Vector((0,-(.004 if not n.startswith(('foot','calf')) else .001),0));impulse_seed[n]={'displacement_m':list(delta),'nominal_velocity_m_s':list(delta*30),'nominal_momentum_kg_m_s':list(delta*30*o.rigid_body.mass)}
    for frame in (0,1):
        m=initial.copy();m.translation+=delta*frame
        o.matrix_world=m;o.keyframe_insert('location',frame=frame);o.keyframe_insert('rotation_quaternion',frame=frame)
    o.rigid_body.kinematic=True;o.keyframe_insert('rigid_body.kinematic',frame=1);o.rigid_body.kinematic=False;o.keyframe_insert('rigid_body.kinematic',frame=2)
world=sc.rigidbody_world;world.substeps_per_frame=60;world.solver_iterations=200;world.point_cache.frame_start=0;world.point_cache.frame_end=132
sc.gravity=(0,0,-9.81);sc.render.fps=30;sc.frame_start=0;sc.frame_end=162
# Actual native force pulse: horizontal acceleration is multiplied by each
# segment's mass by Bullet. It avoids a light hand getting the same Newton load
# as the heavy trunk. This global acceleration is an art stand-in for a shove.
for f,accel in ((0,0),(1,0),(2,-4),(6,-4),(7,0),(162,0)):
    sc.gravity=(0,accel,-9.81);sc.keyframe_insert('gravity',frame=f)
for curve in sc.animation_data.action.fcurves:
    for key in curve.keyframe_points:key.interpolation='CONSTANT'
sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0
authoring=OUT/'Body_Bullet_Authoring.blend';bpy.ops.wm.save_as_mainfile(filepath=str(authoring),compress=False)
rows=[]
for f in range(133):
    sc.frame_set(f);dg=bpy.context.evaluated_depsgraph_get();rows.append({'frame':f,'matrices':{n:[list(v) for v in o.evaluated_get(dg).matrix_world@offsets[n].inverted()] for n,o in proxies.items()}})
    if f%15==0:print('BODY_BULLET',f,rows[-1]['matrices']['pelvis'][2][3],flush=True)
record={'source':str(source),'source_sha256':sha(source),'engine':'Blender4.4 Bullet','authoring_sha256':sha(authoring),'original_basis':original,'original_matrices':start,'rows':rows,'release_frame':2,'coverage':coverage,'joints':joints,'initial_seam_exclusions':exclusions,'gravity':list(sc.gravity),'limits':['Actual weighted convex hull surrogates, not deforming triangle collision. Initial seam overlaps excluded.','Shield elbow/wrist held at initial bend, shoulder dynamic; no clinical calibrated full-joint certificate.','Native original rig bake must preserve lengths and separately audit rendered surfaces.']}
record['mass_profile']=mass_profile
record['impulse_seed']={'method':'Original R4 entry seed retained; velocity seeding alone did not establish a meaningful shove. Actual force pulse is recorded separately.','segments':impulse_seed,'nominal_total_momentum_kg_m_s':list(sum((Vector(v['nominal_momentum_kg_m_s']) for v in impulse_seed.values()),Vector()))}
record['force_pulse']={'method':'Native Bullet scene gravity includes brief horizontal acceleration as an art stand-in for an impact shove. Force scales with segment mass; all physical segments and sword share it. This is not a calibrated point-contact impact.','direction_world':[0,-1,0],'horizontal_acceleration_m_s2':4,'active_frames':[2,6],'ends_at_frame':7,'nominal_duration_seconds':5/30,'nominal_unrestrained_delta_velocity_m_s':4*5/30,'vertical_acceleration_m_s2':-9.81,'nominal_segment_force_N':{n:4*o.rigid_body.mass for n,o in proxies.items()}}
record['shield_strap']=strap
record['limits']=[x.replace('Shield elbow/wrist held at initial bend, shoulder dynamic','Shield elbow and shoulder dynamic within original native hinge/frame limits; wrist remains strapped guard orientation') for x in record['limits']]
record['coupled_sword']={'mass_kg':1.3,'release_frame':2,'torso_margin_m':.035,'method':'Same native Bullet solve as finite-mass body and ground; shield represented by distributed carried arm load without shield collision feedback.'}
record['coupled_sword']['forearm_collision_enabled_frame']=2
(OUT/'body_physics.json').write_text(json.dumps(record,indent=2));print('BODY_PHYSICS_READY',flush=True)

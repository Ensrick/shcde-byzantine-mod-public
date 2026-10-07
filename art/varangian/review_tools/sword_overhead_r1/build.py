"""Approved Vanguard R53 choreography on the protected Varangian sword look."""
import bpy, hashlib, json, math, sys
from pathlib import Path
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree
ROOT = Path(__file__).absolute().parents[4]
OUT = ROOT/'art/varangian/review/sword_overhead_r1'
SOURCE = ROOT/'art/varangian/composite_review/gold_trim_candidate/helmet_bright_r2/varangian_gold_trim_helmet_r2_rest_still.blend'
DONOR = ROOT/'art/vanguard/animation_review/elbow_open_r53/vanguard_elbow_open_r53.blend'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(SOURCE)=='f601c05eb9771b3084c712abb931a94a7984714fc44b391e792dc90e16944b8e'
assert sha(DONOR)=='59b5ea6fb831b2a74d8b06740d8198ea81ecd8ba9d6b7b57cf8495839ed49f44'
bpy.ops.wm.open_mainfile(filepath=str(DONOR),load_ui=False)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];sc=bpy.context.scene
assert rig.animation_data.action.name=='Vanguard_Mild_Elbow_Extension_Cut_R53'
rest={b.name:b.matrix_local.copy() for b in rig.data.bones}
samples=[]
for i in range(97):
    t=1+i*.5;sc.frame_set(int(t),subframe=t%1)
    samples.append({b.name:b.matrix_basis.copy() for b in rig.pose.bones})
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height']
turn.rotation_euler.z=0;sc.frame_set(1);bpy.context.view_layer.update()
assert max(abs(x-y) for n,m in rest.items() for a,b in zip(m,rig.data.bones[n].matrix_local) for x,y in zip(a,b))<1e-7
assert all(not b.constraints for b in rig.pose.bones)
digits={b.name:b.matrix_basis.copy() for b in rig.pose.bones if b.name.startswith(('thumb','index','middle','ring','pinky'))}
props={bpy.data.objects['Varangian_Core_sword_shield_Weapon']:'hand_r',bpy.data.objects['Varangian_Core_sword_shield_Shield']:'lowerarm_l'}
props.update({bpy.data.objects[n]:'spine_03' for n in ('Chest clasp boss','Chest clasp disk','Chest clasp inset')})
mounts={o.name:(rig.matrix_world@rig.pose.bones[n].matrix).inverted()@o.matrix_world for o,n in props.items()}
protected={o.name:hashlib.sha256(b''.join(__import__('struct').pack('fff',*v.co) for v in o.data.vertices)).hexdigest() for o in sc.objects if o.type=='MESH'}
# Freeze rest-only corrective keys; they belong to a different action.
for o in sc.objects:
    if o.type=='MESH' and o.data.shape_keys and o.data.shape_keys.animation_data:
        o.data.shape_keys.animation_data_clear()
cloak=[]
for n in ('Broad shoulder drape and clasp fronts','Varangian back mantle | Corrective bake'):
    original=bpy.data.objects[n]
    solid=next(m for m in original.modifiers if m.type=='SOLIDIFY')
    solid.show_viewport=False;bpy.context.view_layer.update()
    e=original.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=bpy.data.meshes.new_from_object(e)
    solid.show_viewport=True
    world=[original.matrix_world@v.co for v in mesh.vertices]
    unpose=(rig.matrix_world@rig.data.bones['spine_03'].matrix_local)@(rig.matrix_world@rig.pose.bones['spine_03'].matrix).inverted()
    for v,p in zip(mesh.vertices,world):v.co=unpose@p
    o=bpy.data.objects.new('Sword overhead cloak | '+n,mesh);sc.collection.objects.link(o)
    o.matrix_world=Matrix.Identity(4)
    arm=o.modifiers.new('Sewn neckline follows chest','ARMATURE');arm.object=rig
    g=o.vertex_groups.new(name='spine_03');g.add(list(range(len(world))),1,'REPLACE')
    neck=rig.matrix_world@rig.pose.bones['neck_01'].head
    if 'back mantle' in n: top=max(p.z for p in world);selected=[i for i,p in enumerate(world) if p.z>top-.035]
    else:selected=[i for i,p in enumerate(world) if Vector((p.x-neck.x,p.y-neck.y,0)).length<.15 and p.z>neck.z-.14]
    assert 8<len(selected)<len(world)*.5
    pins=o.vertex_groups.new(name='Sewn neck');pins.add(selected,1,'REPLACE')
    c=o.modifiers.new('Native wool cloth','CLOTH');s=c.settings
    s.quality=10;s.mass=.2;s.air_damping=3;s.tension_stiffness=30;s.compression_stiffness=30;s.shear_stiffness=20;s.bending_stiffness=.45
    s.tension_damping=5;s.compression_damping=5;s.shear_damping=5;s.bending_damping=.6;s.vertex_group_mass=pins.name;s.pin_stiffness=1;s.effector_weights.wind=0
    c.collision_settings.use_collision=True;c.collision_settings.collision_quality=5;c.collision_settings.distance_min=.004
    c.collision_settings.use_self_collision=True;c.collision_settings.self_distance_min=.0015
    c.point_cache.frame_start=1;c.point_cache.frame_end=73
    sm=o.modifiers.new('Wool thickness','SOLIDIFY')
    for a in ('thickness','offset','use_even_offset','use_rim','material_offset','material_offset_rim'):setattr(sm,a,getattr(solid,a))
    sm.show_viewport=False;sm.show_render=False
    original.hide_render=True;original.hide_viewport=True
    cloak.append((o,c,sm,arm))
rig.animation_data_clear();rig.animation_data_create();action=bpy.data.actions.new('Varangian_Sword_Overhead_R1_From_Vanguard_R53');rig.animation_data.action=action
for o in props:
    o.animation_data_clear();o.parent=turn;o.parent_type='OBJECT';o.parent_bone='';o.matrix_parent_inverse=Matrix.Identity(4);o.rotation_mode='QUATERNION'
previous={};previous_prop={}
for i in range(145):
    t=1+i*.5;row=samples[max(0,int((t-25)*2))]
    for b in rig.pose.bones:
        b.rotation_mode='QUATERNION';b.matrix_basis=digits.get(b.name,row[b.name])
        q=b.rotation_quaternion.copy();q.make_compatible(previous.get(b.name,q));b.rotation_quaternion=q;previous[b.name]=q.copy()
        for path in ('rotation_quaternion','location','scale'):b.keyframe_insert(path,frame=t)
    bpy.context.view_layer.update()
    for o,n in props.items():
        m=turn.matrix_world.inverted()@rig.matrix_world@rig.pose.bones[n].matrix@mounts[o.name]
        l,q,s=m.decompose();q.make_compatible(previous_prop.get(o.name,q));previous_prop[o.name]=q.copy()
        o.location=l;o.rotation_quaternion=q;o.scale=s
        for path in ('location','rotation_quaternion','scale'):o.keyframe_insert(path,frame=t)
for o in [rig]+list(props):
    for fc in o.animation_data.action.fcurves:
        for k in fc.keyframe_points:k.interpolation='LINEAR'
sc.frame_start=1;sc.frame_end=73;sc.render.fps=30;sc.gravity=(0,0,-9.81)
for n in ('Varangian_Armour_Torso','Varangian_Armour_BG','Male_Peasant_Arms')+tuple(o.name for o in props if 'Core' in o.name):
    o=bpy.data.objects[n]
    if not any(m.type=='COLLISION' for m in o.modifiers):o.modifiers.new('Sword overhead cloth contact','COLLISION')
    o.collision.thickness_outer=.003;o.collision.thickness_inner=.001
    o.collision.cloth_friction=6;o.collision.use_culling=False
cloth_samples={o.name:[] for o,_,_,_ in cloak}
for f in range(1,74):
    sc.frame_set(f);dg=bpy.context.evaluated_depsgraph_get()
    for o,_,_,_ in cloak:
        e=o.evaluated_get(dg);m=e.to_mesh();cloth_samples[o.name].append([e.matrix_world@v.co for v in m.vertices]);e.to_mesh_clear()
    if f%10==0:print('CLOTH',f,flush=True)
for o,c,sm,arm in cloak:
    o.modifiers.remove(c);o.modifiers.remove(arm);o.vertex_groups.clear();o.parent=turn;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_world=Matrix.Identity(4)
    base=o.shape_key_add(name='Native cloth basis')
    for v,p in zip(base.data,cloth_samples[o.name][0]):v.co=p
    for f,points in enumerate(cloth_samples[o.name],1):
        k=o.shape_key_add(name=f'Native cloth {f:03}')
        for v,p in zip(k.data,points):v.co=p
        k.value=0;k.keyframe_insert('value',frame=f-1);k.value=1;k.keyframe_insert('value',frame=f);k.value=0;k.keyframe_insert('value',frame=f+1)
    for fc in o.data.shape_keys.animation_data.action.fcurves:
        for k in fc.keyframe_points:k.interpolation='LINEAR'
    sm.show_viewport=True;sm.show_render=True
    o['motion_method']='Fresh native Blender cloth with gravity, sewn-neck pins and body/shield/weapon collisions; frozen per frame.'
sc.frame_start=25;sc.frame_end=73;sc.frame_set(25);bpy.context.preferences.filepaths.save_version=0
candidate=OUT/'Varangian_Sword_Overhead_R1.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=False)
report={'state':'PROPOSED','author_review':'pending','source':SOURCE.relative_to(ROOT).as_posix(),'source_sha256':sha(SOURCE),
 'donor':DONOR.relative_to(ROOT).as_posix(),'donor_sha256':sha(DONOR),'donor_action':'Vanguard_Mild_Elbow_Extension_Cut_R53',
 'candidate':'Varangian_Sword_Overhead_R1.blend','candidate_sha256':sha(candidate),'action':action.name,'frames':[25,73],'fps':30,
 'same_rest_rig':True,'protected_mesh_positions':protected,'original_finger_pose':{n:[list(r) for r in m] for n,m in digits.items()},
 'mounts':{n:[list(r) for r in m] for n,m in mounts.items()},
 'cloth':'73 fresh native simulation frames, including 24-frame entry settle; rendered attack 25-73',
 'limitations':['First Varangian adaptation, pending visual/contact review and author verdict.','No sprite export, runtime routing or game testing.','Source sword licence remains an existing release blocker.']}
(OUT/'manifest.json').write_text(json.dumps(report,indent=2));print('CANDIDATE_READY',report['candidate_sha256'],flush=True)

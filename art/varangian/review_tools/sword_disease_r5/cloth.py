import bpy,json,hashlib,math,sys
from pathlib import Path
from mathutils import Matrix,Vector
import runpy
runpy.run_path(str(Path(__file__).absolute().with_name('arms_floor.py')),run_name='__main__')
runpy.run_path(str(Path(__file__).absolute().with_name('onset_check.py')),run_name='__main__')
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_disease_r5'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
manifest_record=json.loads((OUT/'manifest.json').read_text(encoding='utf-8'));BODY=OUT/manifest_record.get('body_candidate',manifest_record['candidate']);assert sha(BODY)==manifest_record.get('body_candidate_sha256',manifest_record['candidate_sha256'])
bpy.ops.wm.open_mainfile(filepath=str(BODY),load_ui=False)
END=manifest_record['frames'][1];ACTIVE=132
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0;sc.frame_set(0);bpy.context.view_layer.update()
physics=json.loads((OUT/'body_physics.json').read_text(encoding='utf-8'))
source_chest=Matrix(physics['original_matrices']['spine_03'])
guard_chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix
guard_transport=guard_chest@source_chest.inverted()
props={bpy.data.objects['Varangian_Core_sword_shield_Weapon']:'hand_r',bpy.data.objects['Varangian_Core_sword_shield_Shield']:'lowerarm_l'}
cloak=[]
source_cloaks=[o for o in sc.objects if o.name.startswith('Horizontal Drive R7 cloak | ') and not o.hide_render]
assert len(source_cloaks)==2, [o.name for o in source_cloaks]
for original in source_cloaks:
    n=original.name
    original=bpy.data.objects[n]
    assert not any(m.type=='ARMATURE' for m in original.modifiers),'Expected frozen source cloth independent of current fall rig'
    sc.frame_set(25);bpy.context.view_layer.update()
    solid=next(m for m in original.modifiers if m.type=='SOLIDIFY')
    solid.show_viewport=False;bpy.context.view_layer.update()
    e=original.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=bpy.data.meshes.new_from_object(e)
    solid.show_viewport=True
    world=[guard_transport@original.matrix_world@v.co for v in mesh.vertices]
    sc.frame_set(0);bpy.context.view_layer.update()
    unpose=(rig.matrix_world@rig.data.bones['spine_03'].matrix_local)@(rig.matrix_world@rig.pose.bones['spine_03'].matrix).inverted()
    for v,p in zip(mesh.vertices,world):v.co=unpose@p
    o=bpy.data.objects.new('Sword Disease R5 cloak | '+('Shoulder wrap' if 'Shoulder wrap' in n else 'Back mantle'),mesh);sc.collection.objects.link(o)
    o.matrix_world=Matrix.Identity(4)
    arm=o.modifiers.new('Sewn neckline follows chest','ARMATURE');arm.object=rig
    g=o.vertex_groups.new(name='spine_03');g.add(list(range(len(world))),1,'REPLACE')
    neck=rig.matrix_world@rig.pose.bones['neck_01'].head
    if 'Shoulder wrap' not in n: top=max(p.z for p in world);selected=[i for i,p in enumerate(world) if p.z>top-.035]
    else:selected=[i for i,p in enumerate(world) if Vector((p.x-neck.x,p.y-neck.y,0)).length<.15 and p.z>neck.z-.14]
    assert 8<len(selected)<len(world)*.5
    pins=o.vertex_groups.new(name='Sewn neck');pins.add(selected,1,'REPLACE')
    c=o.modifiers.new('Native wool cloth','CLOTH');s=c.settings
    s.quality=10;s.mass=.2;s.air_damping=3;s.tension_stiffness=30;s.compression_stiffness=30;s.shear_stiffness=20;s.bending_stiffness=.45
    s.tension_damping=5;s.compression_damping=5;s.shear_damping=5;s.bending_damping=.6;s.vertex_group_mass=pins.name;s.pin_stiffness=1;s.effector_weights.wind=0
    c.collision_settings.use_collision=True;c.collision_settings.collision_quality=5;c.collision_settings.distance_min=.004
    c.collision_settings.use_self_collision=True;c.collision_settings.self_distance_min=.0015
    c.point_cache.frame_start=0;c.point_cache.frame_end=END
    sm=o.modifiers.new('Wool thickness','SOLIDIFY')
    for a in ('thickness','offset','use_even_offset','use_rim','material_offset','material_offset_rim'):setattr(sm,a,getattr(solid,a))
    sm.show_viewport=False;sm.show_render=False
    original.hide_render=True;original.hide_viewport=True
    cloak.append((o,c,sm,arm))
sc.frame_start=0;sc.frame_end=END;sc.render.fps=30;sc.gravity=(0,0,-9.81)
collision_names=('Ground','Varangian_Armour_Torso','Varangian_Armour_BG','Male_Peasant_Arms','CC0_Head_Only','Varangian_Helmet_Steel','Varangian_Helmet_Silver','Varangian_Helmet_Gold','Varangian_Helmet_Mail','Varangian_Helmet_Coif')+tuple(o.name for o in props)
for n in collision_names:
    o=bpy.data.objects[n]
    if not any(m.type=='COLLISION' for m in o.modifiers):o.modifiers.new('Sword overhead cloth contact','COLLISION')

    for mod in o.modifiers:
        if mod.type=='COLLISION':mod.show_viewport=True;mod.show_render=True
    o.collision.thickness_outer=.003;o.collision.thickness_inner=.001
    o.collision.cloth_friction=6;o.collision.use_culling=False
cloth_samples={o.name:[] for o,_,_,_ in cloak}
for f in range(0,END+1):
    sc.frame_set(f);dg=bpy.context.evaluated_depsgraph_get()
    for o,_,_,_ in cloak:
        e=o.evaluated_get(dg);m=e.to_mesh();cloth_samples[o.name].append([e.matrix_world@v.co for v in m.vertices]);e.to_mesh_clear()
    if f%10==0:print('CLOTH',f,flush=True)
for o,c,sm,arm in cloak:
    o.modifiers.remove(c);o.modifiers.remove(arm);o.vertex_groups.clear();o.parent=turn;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_world=Matrix.Identity(4)
    base=o.shape_key_add(name='Native cloth basis')
    for v,p in zip(base.data,cloth_samples[o.name][0]):v.co=p
    for f,points in enumerate(cloth_samples[o.name],0):
        k=o.shape_key_add(name=f'Native cloth {f:03}')
        for v,p in zip(k.data,points):v.co=p
        k.value=0;k.keyframe_insert('value',frame=f-1);k.value=1;k.keyframe_insert('value',frame=f);k.value=0;k.keyframe_insert('value',frame=f+1)
    for fc in o.data.shape_keys.animation_data.action.fcurves:
        for k in fc.keyframe_points:k.interpolation='LINEAR'
    sm.show_viewport=True;sm.show_render=True
    o['motion_method']='Fresh native Blender cloth with gravity, sewn-neck pins and body/shield/weapon collisions; frozen per frame.'
sc.frame_start=0;sc.frame_end=END;sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0
for obj in sc.objects:
    for mod in obj.modifiers:
        if mod.type=='COLLISION':mod.show_viewport=False;mod.show_render=False
candidate=OUT/'Varangian_Sword_Disease_R5.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=False)
manifest_record.update({'source_cloak_objects':[o.name for o in source_cloaks],'cloth_collision_objects':list(collision_names),'frozen_collision_modifiers_disabled':True,'body_candidate':BODY.name,'body_candidate_sha256':sha(BODY),'candidate':candidate.name,'candidate_sha256':sha(candidate),'state':'PROPOSED','frames':[0,END],'body_active_frames':[0,ACTIVE],'settle_hold_frames':[ACTIVE,END],'cloth':'Fresh complete native Cloth solve for the retimed action, sewn neck and body/weapon/shield collisions; frozen per frame.'})
manifest_record['cloak_guard_source_frame']=25
manifest_record['cloak_guard_transport']=[list(v) for v in guard_transport]
(OUT/'manifest.json').write_text(json.dumps(manifest_record,indent=2));print('CELEBRATION_CLOTH_READY',manifest_record['candidate_sha256'],flush=True)

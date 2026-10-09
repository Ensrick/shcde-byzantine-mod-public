import bpy,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import *
from mathutils import Matrix,Vector
assert ACTION=='climb'
manifest_record=json.loads((OUT/'manifest.json').read_text());BODY=OUT/manifest_record['candidate'];assert sha(BODY)==manifest_record['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(BODY),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0;sc.frame_set(0);bpy.context.view_layer.update()
setup=json.loads((OUT/'climb_setup.json').read_text());guard_transport=Matrix(setup['guard_transport'])
END=432;ACTIVE=144
props={bpy.data.objects['Varangian_Core_sword_shield_Weapon']:'hand_r',bpy.data.objects['Varangian_Core_sword_shield_Shield']:'spine_03'}
cloak=[];source_cloaks=[bpy.data.objects[x['name']] for x in setup['source_cloth']]
for original in source_cloaks:
    n=original.name
    original=bpy.data.objects[n]
    assert not any(m.type=='ARMATURE' for m in original.modifiers),'Expected frozen source cloth independent of current fall rig'
    sc.frame_set(25);bpy.context.view_layer.update()
    solid=next(m for m in original.modifiers if m.type=='SOLIDIFY')
    solid.show_viewport=False;bpy.context.view_layer.update()
    e=original.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=bpy.data.meshes.new_from_object(e)
    solid.show_viewport=True
    entry=next(x for x in setup['source_cloth'] if x['name']==n)
    world=[guard_transport@Vector(p) for p in entry['points']]
    assert len(world)==len(mesh.vertices)
    sc.frame_set(0);bpy.context.view_layer.update()
    unpose=(rig.matrix_world@rig.data.bones['spine_03'].matrix_local)@(rig.matrix_world@rig.pose.bones['spine_03'].matrix).inverted()
    for v,p in zip(mesh.vertices,world):v.co=unpose@p
    o=bpy.data.objects.new('Sword Ladder Overnight R1 cloak | '+('Shoulder wrap' if 'Shoulder wrap' in n else 'Back mantle'),mesh);sc.collection.objects.link(o)
    o.matrix_world=Matrix.Identity(4)
    arm=o.modifiers.new('Sewn neckline follows chest','ARMATURE');arm.object=rig
    g=o.vertex_groups.new(name='spine_03');g.add(list(range(len(world))),1,'REPLACE')
    selected=entry['pins']
    assert 8<len(selected)<len(world)*.5
    pins=o.vertex_groups.new(name='Sewn neck');pins.add(selected,1,'REPLACE')
    c=o.modifiers.new('Native wool cloth','CLOTH');s=c.settings
    s.quality=20;s.mass=.2;s.air_damping=3;s.tension_stiffness=30;s.compression_stiffness=30;s.shear_stiffness=20;s.bending_stiffness=.45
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
        e=o.evaluated_get(dg);m=e.to_mesh()
        center=rig.matrix_world@rig.pose.bones['spine_03'].head
        distance=max((e.matrix_world@v.co-center).length for v in m.vertices)
        if not __import__('math').isfinite(distance) or distance>2.5:
            record('cloth_failure.json',dict(frame=f,garment=o.name,maximum_radius_m=distance,reason='Cloth diverged before freezing; failed attempt preserved, not quality-approved'))
            raise RuntimeError('Native cloth diverged outside body envelope')
        
        if f>=288:cloth_samples[o.name].append([e.matrix_world@v.co-Vector(setup['travel_world'])*2 for v in m.vertices])
        e.to_mesh_clear()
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
sc.frame_start=0;sc.frame_end=144;sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0
for obj in sc.objects:
    for mod in obj.modifiers:
        if mod.type=='COLLISION':mod.show_viewport=False;mod.show_render=False

bodycopy=OUT/'Varangian_Sword_Climb_Body_Overnight_R1.blend'
if not bodycopy.exists():bodycopy.write_bytes(BODY.read_bytes())
record('cloth_receipt.json',dict(simulated_frames=[0,432],displayed_final_cycle=[288,432],frozen_frames=[0,144],root_travel_removed=list(Vector(setup['travel_world'])*2),pin_counts={x['name']:len(x['pins']) for x in setup['source_cloth']},method='Fresh continuous native Blender Cloth, original guard topology/materials, sewn neck pins and body/shield/sword contacts; final cycle frozen. Loop seam and actual cloak/body contacts require visual review.'))
finish(GUARD,GUARD_SHA,144,manifest_record['method'],dict(cloth='fresh continuous native solve; final cycle frozen',body_candidate=bodycopy.name,body_candidate_sha256=sha(bodycopy),ground_shadow=False,preview_only_ladder='Overnight ladder preview only',shield_back_mount_fit=manifest_record.get('shield_back_mount_fit'),upright_carry_upperarm_xy_deg=manifest_record.get('lower_carry_upperarm_xy_deg')))

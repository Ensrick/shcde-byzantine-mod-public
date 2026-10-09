"""Separate current-kit fall; exact shared donor poses, protected native rig."""
from pathlib import Path
import sys,json,hashlib,math
import bpy,numpy as np
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text())
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r70');O.mkdir(parents=True,exist_ok=True)
R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(H.parent/'design_r67')]
import gear_kit as gk,render_sprites as rs,bulk_surface
spec=__import__('importlib.util',fromlist=['x'])
module_spec=spec.spec_from_file_location('preserve',R/'art/cataphract/candidates/rear_trim_r7/common.py')
c=spec.module_from_spec(module_spec);module_spec.loader.exec_module(c)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for who in ['donor','recipient']:assert sha(I[who]['path'])==I[who]['sha256']
gear_receipt=json.loads((H/'gear_capture.json').read_text());assert sha(gear_receipt['path'])==gear_receipt['sha256']
motion=np.load(I['donor_samples']);garment=np.load(gear_receipt['path'])
bpy.ops.wm.open_mainfile(filepath=I['recipient']['path']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];hp=horse.parent
names=I['donor_rider_names'];hnames=I['donor_horse_names']
base={b.name:b.matrix_basis.copy() for b in rig.pose.bones};original_modes={b.name:b.rotation_mode for b in rig.pose.bones}
finger=[n for n in base if any(t in n.lower() for t in ['thumb','index','middle','ring','pinky'])];assert finger
left=[n for n in base if n.startswith('MAM_R19_')];assert len(left)==5
skip=set(finger)|{'upperarm_l','lowerarm_l','hand_l'}
protected={o.name:c.mesh_hash(o) for o in s.objects if o.type=='MESH'}
materials={m.name:c.material_hash(m) for m in bpy.data.materials}
bindings={o.name:[(slot.link,slot.material.name if slot.material else None) for slot in o.material_slots] for o in s.objects if o.type in ['MESH','CURVE']}
rest={b.name:list(map(list,b.bone.matrix_local)) for b in rig.pose.bones}
constraint_snapshot={b.name:[(co.name,co.type,co.influence,co.mute) for co in b.constraints] for b in rig.pose.bones}
visible=[o for o in s.objects if o.type=='MESH' and not o.hide_render]
body_meshes=[o for o in visible if any(m.type=='ARMATURE' and m.object==rig for m in o.modifiers) or o.parent==rig]
body_meshes=[o for o in body_meshes if 'Shield' not in o.name and 'VikingShieldHandle' not in o.name and 'Sabre' not in o.name and '_R38_' not in o.name]
assert len(body_meshes)>5
world0={o.name:o.matrix_world.copy() for o in s.objects}
hand0=rig.matrix_world@rig.pose.bones['hand_r'].matrix
sabre=bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10'];sabre_mount=hand0.inverted()@sabre.matrix_world
lance=bpy.data.objects['Mameluke_Arabic_Lance_R42'];lance.hide_render=True
for o in s.objects:
    if o.animation_data:o.animation_data_clear()
    for m in o.modifiers:
        if m.type=='CLOTH':m.show_viewport=m.show_render=False

# Reuse the actual approved physics bake on the identical horse/control topology,
# preserving this unit's evaluated control UV/material/visible topology.
cloth_names=list(gear_receipt['control_surfaces'])
cloth=[];cloth_mapping=[]
for name in cloth_names:
    ob=bpy.data.objects[name];states={m.name:(m.show_viewport,m.show_render) for m in ob.modifiers}
    for m in ob.modifiers:
        if m.type not in ['ARMATURE','MASK']:m.show_viewport=m.show_render=False
    bpy.context.view_layer.update();ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me=ev.to_mesh(preserve_all_data_layers=True,depsgraph=bpy.context.evaluated_depsgraph_get());mesh=me.copy();ev.to_mesh_clear()
    q=np.array([ob.matrix_world@v.co for v in mesh.vertices]);values=garment[name]
    assert len(q)==values.shape[1],(name,len(q),values.shape)
    initial_difference=float(np.linalg.norm(q-values[0],axis=1).max())
    assert len(mesh.uv_layers)>0,(name,'missing original UV')
    original_mats=list(ob.data.materials)
    ob.parent=None;ob.matrix_world=Matrix.Identity(4);ob.data=mesh
    ob.data.materials.clear()
    for mat in original_mats:ob.data.materials.append(mat)
    for slot,(link,material) in zip(ob.material_slots,bindings[name]):
        slot.link=link;slot.material=bpy.data.materials[material] if material else None
    for m in list(ob.modifiers):
        if m.type in ['ARMATURE','MASK','SHRINKWRAP','SURFACE_DEFORM','CLOTH']:ob.modifiers.remove(m)
        else:m.show_viewport,m.show_render=states[m.name]
    ob.shape_key_clear();mesh.vertices.foreach_set('co',values[0].astype(np.float32).ravel());mesh.update()
    ob.shape_key_add(name='Basis')
    for j in range(0,385,2):
        f=1+j/2;key=ob.shape_key_add(name=f'Fall_{int(f):03d}');key.data.foreach_set('co',values[j].astype(np.float32).ravel())
        for t,v in [(f-1,0),(f,1),(f+1,0)]:key.value=v;key.keyframe_insert('value',frame=t)
    for fc in ob.data.shape_keys.animation_data.action.fcurves:
        for k in fc.keyframe_points:k.interpolation='LINEAR'
    cloth.append(ob);cloth_mapping.append({'name':name,'vertices':len(q),'original_control_uv_retained':True,'original_materials_retained':True,
        'standing_vs_donor_settled_difference_m':initial_difference,'motion':'Approved donor physics on common horse and matched control-vertex topology; candidate contacts still require review'})

# Underlap is attached to the actual torso frame, rather than retaining the old
# idle's world-space shape keys when the horse falls.
patch=bpy.data.objects['Mameluke_R56_Saddle_Rear_Coverage_Underlap']
source_patch=patch;patch_world0=patch.matrix_world.copy()
patch_states={m.name:(m.show_viewport,m.show_render) for m in source_patch.modifiers}
for m in source_patch.modifiers:m.show_viewport=m.show_render=False
bpy.context.view_layer.update();ev=source_patch.evaluated_get(bpy.context.evaluated_depsgraph_get())
control=ev.to_mesh(preserve_all_data_layers=True,depsgraph=bpy.context.evaluated_depsgraph_get());patch_mesh=control.copy();ev.to_mesh_clear()
for m in source_patch.modifiers:m.show_viewport,m.show_render=patch_states[m.name]
patch=source_patch.copy();patch.data=patch_mesh;patch.name='Mameluke_R70_Falling_Saddle_Underlap';s.collection.objects.link(patch)
for slot,(link,material) in zip(patch.material_slots,bindings[source_patch.name]):
    slot.link=link;slot.material=bpy.data.materials[material] if material else None
patch.animation_data_clear();source_patch.hide_render=True
torso0=horse.matrix_world@horse.pose.bones['Torso2'].matrix
patch_rel=torso0.inverted()@patch_world0
patch.parent=None;patch.matrix_world=patch_world0
for o in [rig,horse,hp,sabre,patch]:
    o.animation_data_create();o.animation_data.action=bpy.data.actions.new('Mameluke_R70_Fall_'+o.name)
    o.rotation_mode='QUATERNION'
previous={};rows=[]
def key_object(ob,f):
    if ob.name in previous and ob.rotation_quaternion.dot(previous[ob.name])<0:ob.rotation_quaternion.negate()
    previous[ob.name]=ob.rotation_quaternion.copy()
    for path in ['location','rotation_quaternion','scale']:ob.keyframe_insert(path,frame=f)
for j in range(0,385,2):
    f=1+j/2
    s.frame_set(int(f));bpy.context.view_layer.update()
    for n,m in base.items():rig.pose.bones[n].matrix_basis=m
    for k,n in enumerate(names):
        if n not in skip:rig.pose.bones[n].matrix_basis=Matrix(motion['rider_basis'][j,k])
    for k,n in enumerate(hnames):horse.pose.bones[n].matrix_basis=Matrix(motion['horse_basis'][j,k])
    hp.matrix_world=Matrix(motion[hp.name][j]);horse.matrix_world=Matrix(motion[horse.name][j]);rig.matrix_world=Matrix(motion[rig.name][j])
    bpy.context.view_layer.update()
    low=min(float(bulk_surface.surface(o)[0][:,2].min()) for o in body_meshes)
    lift=max(0,.004-low)
    if lift:rig.location.z+=lift;bpy.context.view_layer.update()
    sabre.parent=None;sabre.matrix_world=(rig.matrix_world@rig.pose.bones['hand_r'].matrix)@sabre_mount
    patch.matrix_world=(horse.matrix_world@horse.pose.bones['Torso2'].matrix)@patch_rel
    for ob in [rig,horse,hp,sabre,patch]:key_object(ob,f)
    for arm in [rig,horse]:
        for b in arm.pose.bones:
            rot='rotation_quaternion' if b.rotation_mode=='QUATERNION' else 'rotation_axis_angle' if b.rotation_mode=='AXIS_ANGLE' else 'rotation_euler'
            for path in ['location',rot,'scale']:b.keyframe_insert(path,frame=f,group=b.name)
    finger_error=max(float(np.max(np.abs(np.array(base[n])-np.array(rig.pose.bones[n].matrix_basis)))) for n in finger)
    assert finger_error<2e-6
    rows.append({'frame':f,'rider_floor_root_lift_m':lift,'initial_low_z_m':low,'fist_basis_error':finger_error})
    if f%24==1:print('## Mameluke whole fall baked',f,'floor lift',round(lift,5),flush=True)
for ob in [rig,horse,hp,sabre,patch]:
    for fc in ob.animation_data.action.fcurves:
        for k in fc.keyframe_points:k.interpolation='LINEAR'
assert all(c.material_hash(bpy.data.materials[n])==v for n,v in materials.items())
assert all([(slot.link,slot.material.name if slot.material else None) for slot in bpy.data.objects[n].material_slots]==slots for n,slots in bindings.items())
changed=[n for n,v in protected.items() if c.mesh_hash(bpy.data.objects[n])!=v]
assert set(changed)<=set(cloth_names),changed
assert all(float(np.max(np.abs(np.array(rig.data.bones[n].matrix_local)-np.array(m))))<2e-6 for n,m in rest.items())
s.frame_start=1;s.frame_end=193;s.render.fps=40;s.frame_set(1);bpy.context.view_layer.update()
for mat in bpy.data.materials:mat.use_fake_user=True
out=O/'Mameluke_R70_Ordinary_Death_Body_DRAFT.blend';bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
result={'scene':str(out),'sha256':sha(out),'source_scene_sha256':I['donor']['sha256'],'recipient_scene_sha256':I['recipient']['sha256'],
    'protected_meshes':protected,'materials':materials,'rest_bones':rest,'finger_bases':{n:list(map(list,base[n])) for n in finger},
    'material_bindings':{n:[{'link':link,'material':mat} for link,mat in slots] for n,slots in bindings.items()},
    'left_control_bases':{n:list(map(list,base[n])) for n in left},'original_bone_modes':original_modes,'constraints':constraint_snapshot,
    'cloth_mapping':cloth_mapping,'allowed_mesh_changes':cloth_names,'rider_floor_checks':rows,'sabre_fixed_hand_mount':list(map(list,sabre_mount)),
    'underlap':{'original_mesh_unchanged':source_patch.name,'derived_falling_mesh':patch.name,'binding':'Rigid actual torso frame with unchanged evaluated initial control surface/UV/materials; original idle shape keys retained hidden'},
    'datablock_lifetime_change':'Material fake users enabled for save/reopen retention; shader values unchanged',
    'status':'DRAFT body/garment probe; own shield/weapon drop not solved','installed':False}
(H/'body_receipt.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,6);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2
cam=gk.ensure_camera('Mameluke_R70_Fall_Probe')
for f in [1,25,49,73,193]:
    s.frame_set(f);bpy.context.view_layer.update()
    for view,direction in {'game':(-.65,1,-math.tan(math.radians(30))),'right':(1,0,-.38),'opposite':(-.7,-.7,-.38)}.items():
        gk.aim_camera(cam,(.75,-.05,1.05),direction,5.9);gk.render_png(cam,O/'body_probe'/f'{view}_{f:03d}.png',(540,540))
    print('## body probe rendered',f,flush=True)

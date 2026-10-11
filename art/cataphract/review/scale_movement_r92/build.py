"""Current scale appearance on approved gaits; default uses approved cape transfer."""
from pathlib import Path
import bpy,json,sys,math,hashlib,numpy as np
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';W.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/cataphract/candidates/varangian_torso_r1')]
import gear_kit as gk,common as c
from native_cloak import exterior_field
sys.path.insert(0,str(H));from native_keys import keys,helmet_similarity
gait=sys.argv[-1];assert gait in ['walk','canter'];P=128;FPS=20
base=json.loads((H.parent/('movement_shields_r77' if gait=='walk' else 'canter_shields_r78')/'scene_receipt.json').read_text());appearance=json.loads((H.parent/'horse_scale_r91/scene_receipt.json').read_text())
p=R/base['scene'];assert c.sha(p)==base['scene_sha256'];assert c.sha(R/appearance['scene'])==appearance['scene_sha256']
print('## R92 sources verified',gait,flush=True)
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update();before=set(bpy.data.objects)
print('## R92 source opened',gait,flush=True)
original_mesh={}
for i,o in enumerate(s.objects):
 if o.type=='MESH':original_mesh[o.name]=c.mesh_hash(o)
 if i%25==0:print('## R92 baseline mesh inventory',gait,i,flush=True)
original_material={m.name:c.material_hash(m) for m in bpy.data.materials}
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];helmet=bpy.data.objects['Cataphract_Helmet'];plume=bpy.data.objects['R50_Physics_Cataphract_Plume'];old_cloak=bpy.data.objects['R50_Physics_Cataphract_Native_Cloth_Cloak_R1']
donor=[];display_plume=[];oldhead=[];horse_samples=[];protected_bones=[];plume_mods=[(m,m.show_viewport,m.show_render) for m in plume.modifiers]
for f in range(0,P+1,2):
 s.frame_set(f);bpy.context.view_layer.update();display_plume.append(gk.world_mesh(plume)[0])
 for m,_,_ in plume_mods:m.show_viewport=m.show_render=False
 bpy.context.view_layer.update();donor.append(gk.world_mesh(plume)[0])
 for m,v,r in plume_mods:m.show_viewport=v;m.show_render=r
 oldhead.append(np.array(helmet.matrix_world));horse_samples.append(np.array([np.array(horse.matrix_world@b.matrix) for b in horse.pose.bones]));protected_bones.append({b.name:np.array(b.matrix_basis) for b in rig.pose.bones if b.name not in ['upperarm_l','lowerarm_l']})
assert np.array(donor).shape==(65,len(plume.data.vertices),3)
np.savez_compressed(W/(gait+'_source_motion.npz'),plume=np.array(donor),plume_display=np.array(display_plume),helmet=np.array(oldhead),horse=np.array(horse_samples))
names=['Cataphract_R83_Full_Original_Torso','Cataphract_R83_Full_Original_boots','Cataphract_Native_Cloth_Cloak_R1','Cataphract_Cloak_Brooch','Cataphract_Helmet']
with bpy.data.libraries.load(str(R/appearance['scene']),link=False) as (src,dst):dst.objects=list(names);dst.materials=list(appearance['new_material_hashes'])
imported=list(dst.objects);materials=list(dst.materials);keep=set(imported)
for n,o in zip(names,imported):
 s.collection.objects.link(o);o.name='R92_'+n;o.hide_set(False);o.hide_render=False
 if o.parent and o.parent.type=='ARMATURE':o.parent=rig
 for mod in o.modifiers:
  if mod.type=='ARMATURE':mod.object=rig
for o in list(bpy.data.objects):
 if o not in before and o not in keep:bpy.data.objects.remove(o,do_unlink=True)
torso,boots,cloak,clasp,newhelmet=imported
helmet.hide_render=True;old_cloak.hide_render=True;bpy.data.objects['Cataphract_Cloak_Brooch'].hide_render=True
for n in ['Cataphract_Varangian_Torso_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Male_Peasant_Head','CC0_Head_Only']:
 if bpy.data.objects.get(n):bpy.data.objects[n].hide_render=True
for m in materials:
 assert c.material_hash(m)==appearance['new_material_hashes'][m.name.rsplit('.00',1)[0]] if m.name not in appearance['new_material_hashes'] else c.material_hash(m)==appearance['new_material_hashes'][m.name]
horse_targets={'R50_Physics_Cataphract_R6_Front_Quarter_Armor':'body','R50_Physics_Cataphract_R7_Hind_Quarter_Armor':'body','Cataphract_R8_Fitted_Throat_Neck_Armor':'neck','Cataphract_R9_Joined_Poll_Face_Armor':'head','Cataphract_R13_Upper_Tail_Lamellar_Closure':'body'}
for n,suffix in horse_targets.items():
 ob=bpy.data.objects[n];mat=next(m for m in materials if m.name.startswith('Cataphract_R91_Matching_Scale_'+suffix));ob.material_slots[0].material=mat
# Keep the approved R81 bend plane and neutral wrist, driven by moving torso.
elbow=json.loads((H.parent/'shield_elbow_r81/scene_receipt.json').read_text());rig.animation_data.action=rig.animation_data.action.copy();rig.animation_data.action.name='R92_'+gait+'_Current_Shield_Arm'
act=rig.animation_data.action
for fc in list(act.fcurves):
 if any(('pose.bones["'+n+'"]') in fc.data_path for n in ['upperarm_l','lowerarm_l']):act.fcurves.remove(fc)
for n,k in [('upperarm_l','candidate_upper_basis'),('lowerarm_l','candidate_lower_basis')]:
 rig.pose.bones[n].matrix_basis=Matrix(elbow[k])
 for path in ['rotation_euler' if rig.pose.bones[n].rotation_mode!='QUATERNION' else 'rotation_quaternion','location','scale']:rig.pose.bones[n].keyframe_insert(path,frame=0)
carrier=bpy.data.objects['Cataphract_Shield'];carrier.animation_data_clear()
s.frame_set(0);bpy.context.view_layer.update()
# Use a primary-scene measurement, avoiding unevaluated appended rig parents.
mount=json.loads((H/'shield_mount_reference.json').read_text());assert mount['source_sha256']==appearance['scene_sha256']
ref_relative=Matrix(mount['forearm_relative'])
carrier.parent=rig;carrier.parent_type='BONE';carrier.parent_bone='lowerarm_l'
carrier.matrix_parent_inverse=Matrix.Translation((0,-rig.data.bones['lowerarm_l'].length,0));carrier.matrix_basis=ref_relative
bpy.context.view_layer.update();assert np.max(np.abs(np.array(carrier.matrix_world)-np.array(rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix@ref_relative)))<2e-6
# Carry the approved plume physics loop through the exact new helmet frame.
helm_delta,helm_fit=helmet_similarity(helmet,newhelmet)
samples=[]
for i,f in enumerate(range(0,P+1,2)):
 s.frame_set(f);bpy.context.view_layer.update();M=np.array(newhelmet.matrix_world)@helm_delta@np.linalg.inv(oldhead[i]);q=np.c_[donor[i],np.ones(len(donor[i]))]@M.T;samples.append(q[:,:3])
plume.shape_key_clear();plume.animation_data_clear();plume.parent=None;plume.matrix_world=Matrix.Identity(4);plume.data.vertices.foreach_set('co',np.array(samples[0],np.float32).ravel())
keys(plume,samples,list(range(0,P+1,2)),'R92_Transferred_Native_Plume_')
# Only show one retained small round shield during this outfit-motion review.
for v in base['variants']:
 for n in v['all_objects']:bpy.data.objects[n].hide_render=v['key']!='sentinel_round/flower_border';bpy.data.objects[n].hide_set(False)
NATIVE='--native-probe' in sys.argv
if NATIVE:
 # Fresh full-body cloak solve: current full scale armor, native horse motion,
 # exact rigid saddle contact and source cloak tailoring, with steady headwind.
 s.frame_set(0);bpy.context.view_layer.update();post=[(m,m.show_viewport,m.show_render) for m in cloak.modifiers if m.type!='CLOTH']
 for m in list(cloak.modifiers):
  if m.type=='CLOTH':cloak.modifiers.remove(m)
 for m,_,_ in post:m.show_viewport=m.show_render=False
 e=cloak.evaluated_get(bpy.context.evaluated_depsgraph_get());q=np.array([list(e.matrix_world@v.co) for v in e.data.vertices]);pins=q[:15].copy();flat=np.array([list(v.co) for v in cloak.data.shape_keys.key_blocks['Tailored_flat_rest_pattern'].data]);cloak.shape_key_clear();cloak.animation_data_clear();cloak.parent=None;cloak.matrix_world=Matrix.Identity(4);cloak.data.vertices.foreach_set('co',q.astype(np.float32).ravel());cloak.shape_key_add(name='Basis');rest=cloak.shape_key_add(name='Tailored_flat_rest_pattern');rest.data.foreach_set('co',flat.astype(np.float32).ravel());rest.value=0
 names_back=[torso.name,boots.name,newhelmet.name];names_top=['Kenchoo_Barding_Collider',*horse_targets.keys(),'Cataphract_R6_Curved_Cantle']
 capture={'back':[],'top':[],'cantle':[],'pins':[]};triangles={};frames=list(range(0,P,2))
 # Shape keys for colliders repeat the complete exact sampled action, no live
 # animation-time rescaling of the original protected rigs or armor caches.
 for f in frames:
  s.frame_set(f);bpy.context.view_layer.update()
  for kind,names_group in [('back',names_back),('top',names_top[:-1])]:
   a,t=exterior_field([bpy.data.objects[n] for n in names_group],kind);capture[kind].append(a);triangles[kind]=t
  a,t=gk.world_mesh(bpy.data.objects['Cataphract_R6_Curved_Cantle']);capture['cantle'].append(a);triangles['cantle']=t
  # Sewn neckline follows the exact approved static attachment through chest.
  delta=rig.matrix_world@rig.pose.bones['spine_03'].matrix
  if f==0:chest0=delta.copy()
  M=np.array(delta@chest0.inverted());capture['pins'].append((np.c_[pins,np.ones(15)]@M.T)[:,:3])
  if f%32==0:print('## R92 capture',gait,f,flush=True)
 collection=bpy.data.collections.new('R92 Current Outfit Cloth Colliders');s.collection.children.link(collection)
 def cyclic_keys(ob,points,prefix):
  ob.shape_key_add(name='Basis')
  for i,a in enumerate(points):
   k=ob.shape_key_add(name=prefix+str(i));k.data.foreach_set('co',a.astype(np.float32).ravel())
   for cycle in range(5):
    for j,f in enumerate(frames):k.value=float(i==j);k.keyframe_insert('value',frame=1+cycle*64+f/2)
  for fc in ob.data.shape_keys.animation_data.action.fcurves:
   for kp in fc.keyframe_points:kp.interpolation='LINEAR'
 for kind in ['back','top','cantle']:
  me=bpy.data.meshes.new('R92 '+kind);me.from_pydata(capture[kind][0].tolist(),[],triangles[kind].tolist());ob=bpy.data.objects.new('R92 '+kind,me);collection.objects.link(ob);ob.hide_render=True;cyclic_keys(ob,capture[kind],'Exact_equipped_motion_');ob.modifiers.new('Current equipped collision','COLLISION');ob.collision.thickness_outer=.006;ob.collision.thickness_inner=.002;ob.collision.use_culling=kind!='cantle';ob.collision.use_normal=True;ob.collision.damping=.6;ob.collision.cloth_friction=8
 # Animated rest input: only sewn roots move; all free points belong to physics.
 baseq=q.copy();cloak.shape_key_clear();cloak.shape_key_add(name='Basis');rest=cloak.shape_key_add(name='Tailored_flat_rest_pattern');rest.data.foreach_set('co',flat.astype(np.float32).ravel());rest.value=0
 for i,a in enumerate(capture['pins']):
  k=cloak.shape_key_add(name='R92_Neckline_'+str(i));v=baseq.copy();v[:15]=a;k.data.foreach_set('co',v.astype(np.float32).ravel())
  for cycle in range(5):
   for j,f in enumerate(frames):k.value=float(i==j);k.keyframe_insert('value',frame=1+cycle*64+f/2)
 for fc in cloak.data.shape_keys.animation_data.action.fcurves:
  for kp in fc.keyframe_points:kp.interpolation='LINEAR'
 pin=cloak.vertex_groups.new(name='R92 Moving Sewn Neckline');pin.add(list(range(15)),1,'REPLACE');exclude=cloak.vertex_groups.new(name='R92 Sewn Contact Exclusion');exclude.add(list(range(30)),1,'REPLACE')
 mod=cloak.modifiers.new('R92 Native Movement Cloth','CLOTH');bpy.context.view_layer.objects.active=cloak
 while list(cloak.modifiers).index(mod)>0:bpy.ops.object.modifier_move_up(modifier=mod.name)
 cs=mod.settings;cs.quality=16;cs.mass=.9/285;cs.air_damping=.06;cs.rest_shape_key=rest;cs.use_dynamic_mesh=False;cs.tension_stiffness=cs.compression_stiffness=80;cs.shear_stiffness=60;cs.bending_stiffness=.0001;cs.tension_damping=cs.compression_damping=cs.shear_damping=1;cs.bending_damping=.001;cs.vertex_group_mass=pin.name;cs.pin_stiffness=1;cs.effector_weights.wind=1;cs.effector_weights.force=cs.effector_weights.turbulence=0
 co=mod.collision_settings;co.use_collision=True;co.collection=collection;co.distance_min=.012;co.collision_quality=8;co.use_self_collision=True;co.self_distance_min=.003;co.self_friction=5;co.impulse_clamp=co.self_impulse_clamp=.15;co.vertex_group_object_collisions=co.vertex_group_self_collisions=exclude.name
 bpy.ops.object.effector_add(type='WIND',location=(0,-4,1));wind=bpy.context.object;wind.name='R92 Steady Forward Headwind';wind.rotation_euler=(-math.pi/2,0,0);wind.field.strength=80 if gait=='canter' else 35;wind.field.noise=0
 s.frame_start=1;s.frame_end=257;s.render.fps=20;s.gravity=(0,0,-9.81);s.use_gravity=True;mod.point_cache.frame_start=1;mod.point_cache.frame_end=257;s.frame_set(1);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(W/(gait+'_Native_Cloak_Setup.blend')),compress=True)
 raw=[]
 for f in range(1,258):
  s.frame_set(f);bpy.context.view_layer.update();e=cloak.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();a=np.array([list(e.matrix_world@v.co) for v in me.vertices]);e.to_mesh_clear();assert a.shape==(285,3) and np.isfinite(a).all();raw.append(a)
  if f%32==1:print('## R92 native cloak',gait,f,flush=True)
 raw=np.array(raw);np.savez_compressed(W/(gait+'_native_cloak_raw.npz'),raw=raw,pins=np.array(capture['pins']))
 mod.show_viewport=mod.show_render=False;cloak.shape_key_clear();cloak.data.vertices.foreach_set('co',raw[192].astype(np.float32).ravel());keys(cloak,raw[192:257],list(range(0,129,2)),'R92_Native_Cloth_')
 for m,v,r in post:m.show_viewport=v;m.show_render=r
 for o in list(collection.objects):bpy.data.objects.remove(o,do_unlink=True)
 bpy.data.collections.remove(collection);bpy.data.objects.remove(wind,do_unlink=True);s.frame_start=0;s.frame_end=127;s.render.fps=40;s.frame_set(0);bpy.context.view_layer.update()
# Gilding is a native metal-mask shader variant. Original steel/leather/maps
# remain untouched; roughness, normal and team material coverage stay identical.
goldrows=[];mapping={}
for ob in [torso,boots,newhelmet,*[bpy.data.objects[n] for n in horse_targets]]:
 for slot in ob.material_slots:
  old=slot.material
  if old.name not in mapping:
   gold=old.copy();gold.name='R92_Gilded_'+old.name;nt=gold.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');source=bs.inputs['Base Color'].links[0].from_socket if bs.inputs['Base Color'].is_linked else None
   if source is None:rgb=nt.nodes.new('ShaderNodeRGB');rgb.outputs[0].default_value=bs.inputs['Base Color'].default_value;source=rgb.outputs[0]
   mono=nt.nodes.new('ShaderNodeRGBToBW');mono.name='R92 Preserve Original Worn Luminance';nt.links.new(source,mono.inputs[0]);tint=nt.nodes.new('ShaderNodeMixRGB');tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1;tint.inputs[2].default_value=(1.65,1.04,.32,1);nt.links.new(mono.outputs[0],tint.inputs[1]);mix=nt.nodes.new('ShaderNodeMixRGB');mix.name='R92 Gold Metal Only Original Leather';mix.blend_type='MIX';nt.links.new(source,mix.inputs[1]);nt.links.new(tint.outputs[0],mix.inputs[2])
   if bs.inputs['Metallic'].is_linked:nt.links.new(bs.inputs['Metallic'].links[0].from_socket,mix.inputs[0])
   else:mix.inputs[0].default_value=bs.inputs['Metallic'].default_value
   nt.links.new(mix.outputs[0],bs.inputs['Base Color']);mapping[old.name]=gold;goldrows.append({'steel':old.name,'gold':gold.name,'metal_mask':True,'normals_roughness_source_images_unchanged':True})
 ob['R92_gilded_slots']=json.dumps([mapping[x.material.name].name for x in ob.material_slots])
if bpy.data.objects.get('Cataphract_Mace'):
 mace=bpy.data.objects['Cataphract_Mace'];gold_name=mace.get('cataphract_gilded_material')
 if gold_name and bpy.data.materials.get(gold_name):mace['R92_gilded_slots']=json.dumps([gold_name])
for m in bpy.data.materials:m.use_fake_user=True
for im in bpy.data.images:im.use_fake_user=True
assets={o.name:c.mesh_hash(o) for o in s.objects if o.type=='MESH'}
protected_ok=all(c.mesh_hash(bpy.data.objects[n])==v for n,v in original_mesh.items() if n!=plume.name)
assert protected_ok;assert all(c.material_hash(bpy.data.materials[n])==v for n,v in original_material.items())
drift=0
for i,f in enumerate(range(0,P+1,2)):
 s.frame_set(f);bpy.context.view_layer.update();now=np.array([np.array(horse.matrix_world@b.matrix) for b in horse.pose.bones]);assert np.max(np.abs(now-horse_samples[i]))<1e-6
 for b in rig.pose.bones:
  if b.name not in ['upperarm_l','lowerarm_l']:drift=max(drift,float(np.max(np.abs(np.array(b.matrix_basis)-protected_bones[i][b.name]))))
assert drift<1e-6
s.frame_set(0);bpy.context.view_layer.update();dest=W/('Cataphract_Scale_'+gait.title()+'_R92.blend');bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
receipt={'gait':gait,'scene':dest.relative_to(R).as_posix(),'scene_sha256':c.sha(dest),'appearance_source':appearance['scene'],'appearance_sha256':appearance['scene_sha256'],'motion_source':base['scene'],'motion_sha256':base['scene_sha256'],'period_frames':128,'fps':40,'horse_armor_objects':horse_targets,'appearance_objects':[o.name for o in imported],'gold_materials':goldrows,'all_saved_mesh_hashes':assets,'original_meshes_preserved_except_transferred_plume':protected_ok,'original_materials_preserved':True,'protected_horse_and_rider_except_two_left_arm_bones_drift':drift,'cape_solver':('Native Blender4.4 Cloth probe; not approved' if NATIVE else 'Static R90 placeholder; transfer approved gait cape dynamics before review'),'native_cloak_endpoint_gap_m':float(np.linalg.norm(raw[256]-raw[192],axis=1).max()) if NATIVE else None,'native_cloak_root_error_m':float(np.max(np.abs(raw[192:256,:15]-np.array(capture['pins'])))) if NATIVE else None,'plume':'Exact R77/R78 native cloth samples mapped through current helmet frame; not rigid plume or new hand-authored movement','limits':'Appearance-motion proposal. Source fractional canter armor contacts retained. Original shield handle offset remains. Further contact check/render/author acceptance required; no sprites/install.'}
receipt['helmet_mesh_similarity']=helm_delta.tolist();receipt['helmet_mesh_similarity_check']=helm_fit
receipt['plume']=('R52 cached native Blender Cloth/filtering' if gait=='walk' else 'R54 cached damped spring-chain')+' cage samples through current helmet frame and measured mesh-space resize; source display compared independently. Not a fresh native Cloth solve.'
(H/(gait+'_scene_receipt.json')).write_text(json.dumps(receipt,indent=2)+'\n');print('## R92 saved',gait,receipt['native_cloak_endpoint_gap_m'],flush=True)

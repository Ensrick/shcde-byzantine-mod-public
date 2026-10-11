"""Full R66 action with current scale appearance; original motion/geometry protected."""
from pathlib import Path
import bpy,json,sys,numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';P=100;frames=list(range(P+1))
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(H.parent/'scale_movement_r92')]
import gear_kit as gk,common as c
from native_keys import keys,helmet_similarity
base=json.loads((H.parent/'border_lance_r66/author_approval.json').read_text());app=json.loads((H.parent/'horse_scale_r91/scene_receipt.json').read_text())
p=Path(base['candidate_scene']);assert c.sha(p)==base['candidate_sha256'];assert c.sha(R/app['scene'])==app['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update();before=set(bpy.data.objects)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];oldhelm=bpy.data.objects['Cataphract_Helmet'];oldcape=bpy.data.objects['Cataphract_Native_Cloth_Cloak_R1'];plume=bpy.data.objects['Cataphract_Plume'];lance=bpy.data.objects['Cataphract_Lance'];socket=bpy.data.objects['Cataphract_Right_Palm_Socket_R1']
mesh0={o.name:c.mesh_hash(o) for o in s.objects if o.type=='MESH'};mat0={m.name:c.material_hash(m) for m in bpy.data.materials}
def raw(ob):
 mods=[(m,m.show_viewport,m.show_render) for m in ob.modifiers]
 for m,_,_ in mods:m.show_viewport=m.show_render=False
 bpy.context.view_layer.update();a=gk.world_mesh(ob)[0]
 for m,v,r in mods:m.show_viewport=v;m.show_render=r
 return a
caps=[];plumes=[];display=[];heads=[];chests=[];horses=[];bodies=[];lances=[];socket_basis=np.array(lance.matrix_basis)
for f in frames:
 s.frame_set(f);bpy.context.view_layer.update();caps.append(raw(oldcape));display.append(gk.world_mesh(plume)[0]);plumes.append(raw(plume));heads.append(np.array(oldhelm.matrix_world));chests.append(np.array(rig.matrix_world@rig.pose.bones['spine_03'].matrix));horses.append(np.array([np.array(horse.matrix_world@b.matrix) for b in horse.pose.bones]));bodies.append({b.name:np.array(b.matrix_basis) for b in rig.pose.bones if b.name not in ['upperarm_l','lowerarm_l']});lances.append(np.array(lance.matrix_world))
assert np.array(caps).shape==(101,285,3);assert np.array(plumes).shape==(101,52,3)
np.savez_compressed(W/'source_motion.npz',cape=caps,plume=plumes,plume_display=display,helmet=heads,chest=chests,horse=horses,lance=lances)
names=['Cataphract_R83_Full_Original_Torso','Cataphract_R83_Full_Original_boots','Cataphract_Native_Cloth_Cloak_R1','Cataphract_Cloak_Brooch','Cataphract_Helmet']
with bpy.data.libraries.load(str(R/app['scene']),link=False) as (src,dst):dst.objects=list(names);dst.materials=list(app['new_material_hashes'])
imported=list(dst.objects);materials=list(dst.materials);keep=set(imported)
for n,o in zip(names,imported):
 s.collection.objects.link(o);o.name='R93_'+n;o.hide_viewport=False;o.hide_set(False);o.hide_render=False
 if o.parent and o.parent.type=='ARMATURE':o.parent=rig
 for mod in o.modifiers:
  if mod.type=='ARMATURE':mod.object=rig
for o in list(bpy.data.objects):
 if o not in before and o not in keep:bpy.data.objects.remove(o,do_unlink=True)
torso,boots,cape,clasp,helm=imported
for ob in [oldhelm,oldcape,bpy.data.objects['Cataphract_Cloak_Brooch'],bpy.data.objects['Cataphract_Varangian_Torso_R1'],bpy.data.objects['Cataphract_Varangian_Bracers_Greaves_Boots_R2']]:ob.hide_render=True
for n in ['CC0_Head_Only','CC0_Eyes','CC0_Eyebrows']:bpy.data.objects[n].hide_render=True
targets={'Cataphract_R6_Front_Quarter_Armor':'body','Cataphract_R7_Hind_Quarter_Armor':'body','Cataphract_R8_Fitted_Throat_Neck_Armor':'neck','Cataphract_R9_Joined_Poll_Face_Armor':'head','Cataphract_R13_Upper_Tail_Lamellar_Closure':'body'}
for n,suffix in targets.items():bpy.data.objects[n].material_slots[0].material=next(m for m in materials if m.name.startswith('Cataphract_R91_Matching_Scale_'+suffix))
# Corrected coupled left chain, following unchanged torso. Original wrist/fist preserved.
el=json.loads((H.parent/'shield_elbow_r81/scene_receipt.json').read_text());rig.animation_data.action=rig.animation_data.action.copy();rig.animation_data.action.name='R93_Scale_Medium_Lance_Current_Left_Chain'
act=rig.animation_data.action
for fc in list(act.fcurves):
 if any('pose.bones["'+n+'"]' in fc.data_path for n in ['upperarm_l','lowerarm_l']):act.fcurves.remove(fc)
for n,k in [('upperarm_l','candidate_upper_basis'),('lowerarm_l','candidate_lower_basis')]:
 pb=rig.pose.bones[n];pb.matrix_basis=Matrix(el[k])
 for path in ['rotation_euler' if pb.rotation_mode!='QUATERNION' else 'rotation_quaternion','location','scale']:pb.keyframe_insert(path,frame=0)
carrier=bpy.data.objects['Cataphract_Shield'];carrier.animation_data_clear();mount=json.loads((H.parent/'scale_movement_r92/shield_mount_reference.json').read_text());relative=Matrix(mount['forearm_relative'])
carrier.parent=rig;carrier.parent_type='BONE';carrier.parent_bone='lowerarm_l';carrier.matrix_parent_inverse=Matrix.Translation((0,-rig.data.bones['lowerarm_l'].length,0));carrier.matrix_basis=relative
s.frame_set(0);bpy.context.view_layer.update();delta,fit=helmet_similarity(oldhelm,helm)
ref=np.load(W/'appearance_reference.npz');chest0=Matrix(chests[0]);qref=(np.c_[ref['cape'],np.ones(285)]@np.array(chest0@Matrix(ref['chest']).inverted()).T)[:,:3]
local=(qref-caps[0])@np.array(chest0.to_3x3().inverted()).T;weight=np.zeros(285);weight[:15]=1;weight[15:30]=.5;local*=weight[:,None]
cape_samples=[];plume_samples=[];plume_expected=[];drift=0;mount_error=0
for i,f in enumerate(frames):
 s.frame_set(f);bpy.context.view_layer.update();M=np.array(helm.matrix_world)@delta@np.linalg.inv(heads[i]);plume_samples.append((np.c_[plumes[i],np.ones(52)]@M.T)[:,:3]);plume_expected.append((np.c_[display[i],np.ones(len(display[i]))]@M.T)[:,:3]);cape_samples.append(caps[i]+local@np.array((rig.matrix_world@rig.pose.bones['spine_03'].matrix).to_3x3()).T)
 assert np.max(np.abs(np.array([np.array(horse.matrix_world@b.matrix) for b in horse.pose.bones])-horses[i]))<1e-6
 for b in rig.pose.bones:
  if b.name not in ['upperarm_l','lowerarm_l']:drift=max(drift,float(np.max(np.abs(np.array(b.matrix_basis)-bodies[i][b.name]))))
 assert np.max(np.abs(np.array(lance.matrix_world)-lances[i]))<1e-6
 mount_error=max(mount_error,float(np.max(np.abs(np.array(carrier.matrix_world)-np.array(rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix@relative)))))
assert drift<1e-6 and mount_error<2e-6
for ob,points in [(cape,cape_samples),(plume,plume_samples)]:
 ob.parent=None;ob.matrix_world=Matrix.Identity(4);ob.animation_data_clear();ob.data.vertices.foreach_set('co',np.array(points[0],np.float32).ravel());keys(ob,points,frames,'R93_Approved_Action_Cache_')
for m in cape.modifiers:
 if m.type=='CLOTH':m.show_viewport=m.show_render=False
np.savez_compressed(W/'candidate_expected.npz',cape=cape_samples,plume=plume_expected,horse=horses,lance=lances,weights=weight)
# Native metal-only gold, identical R92 recipe. Original PBR detail/leather retained.
goldmap={}
for ob in [torso,boots,helm,*[bpy.data.objects[n] for n in targets]]:
 for slot in ob.material_slots:
  old=slot.material
  if old.name not in goldmap:
   gold=old.copy();gold.name='R93_Gilded_'+old.name;nt=gold.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');src=bs.inputs['Base Color'].links[0].from_socket if bs.inputs['Base Color'].is_linked else None
   if src is None:rgb=nt.nodes.new('ShaderNodeRGB');rgb.outputs[0].default_value=bs.inputs['Base Color'].default_value;src=rgb.outputs[0]
   mono=nt.nodes.new('ShaderNodeRGBToBW');nt.links.new(src,mono.inputs[0]);tint=nt.nodes.new('ShaderNodeMixRGB');tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1;tint.inputs[2].default_value=(1.65,1.04,.32,1);nt.links.new(mono.outputs[0],tint.inputs[1]);mix=nt.nodes.new('ShaderNodeMixRGB');nt.links.new(src,mix.inputs[1]);nt.links.new(tint.outputs[0],mix.inputs[2])
   if bs.inputs['Metallic'].is_linked:nt.links.new(bs.inputs['Metallic'].links[0].from_socket,mix.inputs[0])
   else:mix.inputs[0].default_value=bs.inputs['Metallic'].default_value
   nt.links.new(mix.outputs[0],bs.inputs['Base Color']);goldmap[old.name]=gold
 ob['R93_gilded_slots']=json.dumps([goldmap[x.material.name].name for x in ob.material_slots])
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in mesh0.items() if n!=plume.name);assert all(c.material_hash(bpy.data.materials[n])==v for n,v in mat0.items())
for m in bpy.data.materials:m.use_fake_user=True
for im in bpy.data.images:im.use_fake_user=True
s.frame_start=0;s.frame_end=99;s.render.fps=40;s.frame_set(0);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0;dest=W/'Cataphract_Scale_Medium_Lance_R93.blend';assert not dest.exists();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
receipt={'status':'PROPOSED','scene':dest.relative_to(R).as_posix(),'scene_sha256':c.sha(dest),'motion_source':str(p),'motion_sha256':base['candidate_sha256'],'appearance_source':app['scene'],'appearance_sha256':app['scene_sha256'],'period_frames':100,'fps':40,'original_materials_preserved':True,'protected_source_meshes_preserved_except_transferred_plume':True,'protected_pose_drift':drift,'shield_mount_error_m':mount_error,'helmet_similarity':fit,'all_saved_mesh_hashes':{o.name:c.mesh_hash(o) for o in s.objects if o.type=='MESH'},'horse_targets':targets,'appearance_objects':[o.name for o in imported],'cloth':'Approved R66 PBD cape dynamics; only15 sewn shoulder vertices fitted plus15 half;255 free source points unchanged. Approved R66 helmet-local plume through85% current helmet. No new solve.','limits':'Full scale outfit on shown medium lance only. Inherited contacts retained; finite checks/render/author review separate. No sprites/install.'}
(H/'scene_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print('## R93 candidate saved',dest,flush=True)

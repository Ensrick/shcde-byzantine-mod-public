"""Separate complete Vanguard scale-outfit variant on the approved static rider."""
from pathlib import Path
import bpy,sys,json,hashlib,numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';W.mkdir(exist_ok=True)
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c
refs=json.loads((H/'source_probe.json').read_text(encoding='utf-8'));source,donor=[R/x['scene'] for x in refs]
for path,ref in zip([source,donor],refs):assert c.sha(path)==ref['sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];rig_hash=c.rig_hash(rig)
originals=set(bpy.data.objects);raw={o.name:c.mesh_hash(o) for o in scene.objects if o.type=='MESH'}
materials={m.name:c.material_hash(m) for m in bpy.data.materials};states={o.name:c.state(o) for o in scene.objects}
names=['Vanguard_Fantasy_Scale_Torso_Skirt_R17','Vanguard_Leather_Scale_Arms_R24_L','Vanguard_Leather_Scale_Arms_R24_R','Byzantine_Padded_Sleeve_L','Byzantine_Padded_Sleeve_R','Vanguard_Closed_Brown_Torso_Lining_R60','Male_Peasant_Legs','Male_Peasant_Feet']
with bpy.data.libraries.load(str(donor),link=False) as (src,dst):
 assert set(names).issubset(set(src.objects));dst.objects=list(names)
imported=list(dst.objects);records=[];weights_remapped=[]
for name,o in zip(names,imported):
 o.name='Cataphract_R82_'+name;scene.collection.objects.link(o);o.animation_data_clear()
 oldparent=o.parent;assert oldparent and oldparent.type=='ARMATURE',(name,'missing source skeleton')
 # All original source deformation bones match; only private twist helpers differ.
 armature_mods=[m for m in o.modifiers if m.type=='ARMATURE']
 for group in o.vertex_groups:
  used=sum(1 for v in o.data.vertices for g in v.groups if g.group==group.index and g.weight>1e-5)
  if not used:continue
  if group.name not in rig.data.bones:
   assert group.name=='VANGUARD_R55_ARM_R_Twist',(name,group.name,used)
   target='lowerarm_r';to=o.vertex_groups.get(target) or o.vertex_groups.new(name=target)
   for v in o.data.vertices:
    weights={g.group:g.weight for g in v.groups};value=weights.get(group.index,0)
    if value:to.add([v.index],min(1,weights.get(to.index,0)+value),'REPLACE')
   o.vertex_groups.remove(group);weights_remapped.append({'object':o.name,'source':'VANGUARD_R55_ARM_R_Twist','target':target,'vertices':used});break
  assert group.name in oldparent.data.bones
  assert max(abs(oldparent.data.bones[group.name].matrix_local[i][j]-rig.data.bones[group.name].matrix_local[i][j]) for i in range(4) for j in range(4))<2e-5,(name,group.name,'different bind frame')
 for m in armature_mods:m.object=rig
 # Native bind-space meshes need the receiving pose, never the donor's digging pose.
 basis=o.matrix_basis.copy();inverse=o.matrix_parent_inverse.copy();bone=o.parent_bone;ptype=o.parent_type
 o.parent=rig;o.matrix_basis=basis;o.matrix_parent_inverse=inverse
 o.hide_render=False;o.hide_viewport=False;o.hide_set(False)
 bpy.context.view_layer.update();v,t=gk.world_mesh(o);assert len(v)>100 and len(t)>50
 records.append({'source_object':name,'candidate_object':o.name,'source_parent':oldparent.name,'parent_type':ptype,'parent_bone':bone,'vertices':len(o.data.vertices),'faces':len(o.data.polygons),'raw_mesh_sha256':c.mesh_hash(o),'materials':[m.name for m in o.data.materials],'bounds':[v.min(axis=0).tolist(),v.max(axis=0).tolist()]})
# Preserve and retire original outfit only in this candidate; original file stays intact.
hidden=['Cataphract_Varangian_Torso_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2']
for name in hidden:
 bpy.data.objects[name].hide_render=True;bpy.data.objects[name].hide_viewport=True
# Remove imported donor dependencies only. No source actor or source actions are edited.
for ob in list(set(bpy.data.objects)-originals-set(imported)):bpy.data.objects.remove(ob,do_unlink=True)
bpy.context.view_layer.update()
# Current export donor stores neutral palettes. Sample red on imported shaders only.
for m in {m for o in imported for m in o.data.materials if m and m.get('team_colour')}:
 node=m.node_tree.nodes.get('R125_TeamTint');assert node,(m.name,'missing palette control')
 strength=float(m.get('team_mask_strength',.94))
 node.inputs[2].default_value=(*(((1-strength)+strength*v)**2.2 for v in (.80,.109,.219)),1)
assert c.rig_hash(rig)==rig_hash
assert all(c.mesh_hash(bpy.data.objects[n])==x for n,x in raw.items())
assert all(c.material_hash(bpy.data.materials[n])==x for n,x in materials.items())
for n,st in states.items():
 now=c.state(bpy.data.objects[n]);allowed=dict(st)
 if n in hidden:allowed['hide_render']=True;allowed['hide_viewport']=True
 assert now==allowed,(n,'original object state changed')
for m in bpy.data.materials:m.use_fake_user=True
for a in bpy.data.actions:a.use_fake_user=True
dest=W/'Cataphract_Vanguard_Scale_R82_Static.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
receipt={'status':'PROPOSED complete scale outfit static variant; visual review pending','source_scene':source.relative_to(R).as_posix(),'source_sha256':c.sha(source),'donor_scene':donor.relative_to(R).as_posix(),'donor_sha256':c.sha(donor),'donor_authority':'art/vanguard/dig_shared_r136/AUTHOR_APPROVAL_2026-10-10.json','scene':dest.relative_to(R).as_posix(),'scene_sha256':c.sha(dest),'outfit_parts':records,'private_helper_weights_remapped':weights_remapped,'old_outfit_hidden':hidden,'original_mesh_hashes':raw,'original_material_hashes':materials,'original_rig_hash':rig_hash,'original_object_states':states,'source_armor':'Fantasy scaled armor by nordwar, CC BY 4.0; original packed maps, current R125 steel and R134 team shaders. Existing CREDITS.md attribution retained.','protected':'All original Cataphract geometry, materials, joints, fists, horse armor, helmet, weapons, shield and source opening cloth. Only two old outfit objects hidden in render/viewport; donor meshes bound to receiving skeleton.','scope':'Static fit only; no action transfer, cloth solve, dynamic outfit fitting, sprite export or installation.'}
(H/'scene_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
print('## R82 saved complete outfit',len(records),'parts; private weight remap',weights_remapped,flush=True)

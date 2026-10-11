"""Source-matched shirt sleeves and modest armored-panel leg following."""
import bpy,sys,json,hashlib,collections
from pathlib import Path
import numpy as np
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);source=Path(bpy.data.filepath);s=bpy.context.scene;s.frame_set(240);bpy.context.view_layer.update()
rig=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig'];arm=bpy.data.objects['Lord_R26_Original_Quaternius_Arms'];oldbody=bpy.data.objects['Male_Peasant_Body']
def sleeves(o):
 names={g.index:g.name for g in o.vertex_groups};weight=[sum(g.weight for g in v.groups if names[g.group].startswith(('upperarm_','lowerarm_','hand_','clavicle_','VG_ANAT_ARM'))) for v in o.data.vertices]
 return [bool(sum(weight[i] for i in p.vertices)/len(p.vertices)>.1 and np.mean([abs(o.data.vertices[i].co.x) for i in p.vertices])>.13) for p in o.data.polygons]
oldmask=sleeves(oldbody);oldbody.data.attributes['R28_obsolete_old_rig_sleeves'].data.foreach_set('value',oldmask)
before=set(bpy.data.objects);before_actions=set(bpy.data.actions);before_mats=set(bpy.data.materials);before_images=set(bpy.data.images);before_meshes=set(bpy.data.meshes);before_rigs=set(bpy.data.armatures)
for name,digest in [('Male_Peasant.gltf','8f5a6cf6c1cf96e0a0f8e1a861b4245d42b7f88d44e5076da3d48f3fc52f4e76'),('Male_Peasant.bin','e46bde795f7b69b351d322d7a5628e07131cfb48ed0afe366293f1b3f530433c')]:
 assert hashlib.sha256((repo/'art/shared_humanoid/assets'/name).read_bytes()).hexdigest()==digest,'Original CC0 sleeve source changed'
bpy.ops.import_scene.gltf(filepath=str(repo/'art/shared_humanoid/assets/Male_Peasant.gltf'))
added=[o for o in bpy.data.objects if o not in before];donor=next(o for o in added if o.type=='MESH' and o.name.startswith('Male_Peasant_Body'));selected=sleeves(donor);faces=[p for p in donor.data.polygons if selected[p.index]];ids=sorted({i for p in faces for i in p.vertices});remap={i:j for j,i in enumerate(ids)}
assert len(faces)>200
mesh=bpy.data.meshes.new('R28 original Quaternius shirt sleeve caps');mesh.from_pydata([donor.data.vertices[i].co for i in ids],[],[[remap[i] for i in p.vertices] for p in faces]);mesh.update()
names={g.index:g.name for g in arm.vertex_groups};aw=[sum(g.weight for g in v.groups if names[g.group].startswith('upperarm_')) for v in arm.data.vertices]
counts=collections.Counter(p.material_index for p in arm.data.polygons if sum(aw[i] for i in p.vertices)/len(p.vertices)>.6);matindex=counts.most_common(1)[0][0];material=arm.material_slots[matindex].material;mesh.materials.append(material)
uv=mesh.uv_layers.new(name='UVMap')
for p,q in zip(mesh.polygons,faces):
 p.use_smooth=True
 for li,oldli in zip(p.loop_indices,q.loop_indices):uv.data[li].uv=donor.data.uv_layers.active.data[oldli].uv
ob=bpy.data.objects.new('Lord_R28_Original_Quaternius_Sleeves',mesh);s.collection.objects.link(ob)
for g in donor.vertex_groups:ob.vertex_groups.new(name=g.name)
for i in ids:
 for g in donor.data.vertices[i].groups:ob.vertex_groups[g.group].add([remap[i]],g.weight,'REPLACE')
ob.parent=rig;ob.matrix_world=arm.matrix_world.copy();mod=ob.modifiers.new('Original source body sleeve skin, matching restored arms','ARMATURE');mod.object=rig;mod.use_deform_preserve_volume=True
# Preserve source garment attributes used by the existing sleeve dye shader.
for n in material.node_tree.nodes if material.use_nodes else []:
 if n.bl_idname=='ShaderNodeAttribute' and n.attribute_name and n.attribute_name not in mesh.attributes:
  attr=mesh.attributes.new(n.attribute_name,'FLOAT','POINT');attr.data.foreach_set('value',[1.]*len(mesh.vertices))
for o in added:bpy.data.objects.remove(o,do_unlink=True)
for data in list(bpy.data.meshes):
 if data not in before_meshes and data!=mesh and data.users==0:bpy.data.meshes.remove(data)
for data in list(bpy.data.armatures):
 if data not in before_rigs and data.users==0:bpy.data.armatures.remove(data)
for a in list(bpy.data.actions):
 if a not in before_actions:bpy.data.actions.remove(a)
for m in list(bpy.data.materials):
 if m not in before_mats and m.users==0:bpy.data.materials.remove(m)
for image in list(bpy.data.images):
 if image not in before_images and image.users==0:bpy.data.images.remove(image)
sk=bpy.data.objects['Lord_R12_Articulated_Lamellar_Skirt'];sk.data=sk.data.copy();changes=0
for v in sk.data.vertices:
 w={sk.vertex_groups[g.group].name:g.weight for g in v.groups};total=sum(x for n,x in w.items() if n.startswith('thigh_'))
 if total>.15:
  lost=total-.15
  for n,x in w.items():
   if n.startswith('thigh_'):sk.vertex_groups[n].add([v.index],x*.15/total,'REPLACE')
  sk.vertex_groups['spine_01'].add([v.index],w.get('spine_01',0)+lost,'REPLACE');changes+=1
bpy.context.view_layer.update();candidate=out/'Lord_R28_Carry_Skirt.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
(out/'refine.json').write_text(json.dumps(dict(source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),candidate=str(candidate),candidate_sha256=hashlib.sha256(candidate.read_bytes()).hexdigest(),old_sleeve_faces_hidden=sum(oldmask),new_original_source_sleeve_faces=len(faces),new_sleeve_material=material.name,skirt_thigh_weight_cap=.15,skirt_vertices_changed=changes,scope='Source CC0 shirt sleeves match untouched original source arm rig. Old-body sleeve caps hidden, torso retained. Skirt thigh following limited for armor, no raw skirt/hand/mace geometry edit.'),indent=2))
print('## R28 source sleeve and modest skirt follow',sum(oldmask),len(faces),material.name,changes,flush=True)

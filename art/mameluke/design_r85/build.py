"""Separate scale-mail torso material from actual Nordwar PBR maps, no limb edit."""
from pathlib import Path
import bpy,numpy as np,json,sys,hashlib
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text());O=Path(I['output']);sys.path.insert(0,str(H.parent/'design_r74'));import idle as old
sha=old.sha;c=old.c
assert sha(I['source_scene'])==I['source_sha256'];sel=json.loads((H/'selection.json').read_text())
for p,h in sel['donor_sources'].items():assert sha(p)==h,p
bpy.ops.wm.open_mainfile(filepath=I['source_scene']);bpy.context.preferences.filepaths.save_version=0;s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
armor=bpy.data.objects[sel['object']];original_mat=armor.material_slots[0].material
meshes={o.name:c.mesh_hash(o) for o in s.objects if o.type=='MESH'};materials={m.name:c.material_hash(m) for m in bpy.data.materials}
states={o.name:c.state(o) for o in s.objects if o.type in ['MESH','ARMATURE','CURVE']}
actions={a.name:c.digest([(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in f.keyframe_points]) for f in a.fcurves]) for a in bpy.data.actions}
for a in bpy.data.actions:a.use_fake_user=True
for m in bpy.data.materials:m.use_fake_user=True
frames=[1,19,37,55,73];snap=[]
for f in frames:
 s.frame_set(f);bpy.context.view_layer.update()
 snap.append(dict(frame=f,rigs={o.name:c.rig_hash(o) for o in s.objects if o.type=='ARMATURE'},surfaces={o.name:c.digest([list(v) for v in old.bulk_surface.surface(o)[0]]) for o in s.objects if o.type=='MESH' and not o.hide_render}))
s.frame_set(1)
# The two separate original chest/back cuirass islands only. Exclude the third
# collar component explicitly; no changes to sleeves, shoulder caps, sash/trim.
uv=armor.data.uv_layers.active;selected=[]
for p in armor.data.polygons:
 cs=[uv.data[l].uv for l in p.loop_indices];u,v=np.mean(cs,axis=0)
 if p.index in sel['selected_faces'] and (u<.36 or u>.394) and len(p.vertices):
  # Original collar is a disconnected 99-face component; resolve by its bounds.
  if min(armor.data.vertices[i].co.z for i in p.vertices)>1.35:continue
  selected.append(p.index)
assert len(selected)>100
original_indices=[p.material_index for p in armor.data.polygons]
armor.data=armor.data.copy();armor.data.name='Mameluke_R85_Scale_Torso_Original_Skin'
mat=original_mat.copy();mat.name='Mameluke_R85_Nordwar_Scale_Mail';armor.data.materials.append(mat);newslot=len(armor.data.materials)-1
for p in selected:armor.data.polygons[p].material_index=newslot
nt=mat.node_tree;out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL');original_shader=out.inputs['Surface'].links[0].from_socket
def math(op,a,b):
 n=nt.nodes.new('ShaderNodeMath');n.operation=op
 for j,v in enumerate([a,b]):
  if isinstance(v,(int,float)):n.inputs[j].default_value=v
  else:nt.links.new(v,n.inputs[j])
 return n.outputs[0]
tex=nt.nodes.new('ShaderNodeTexCoord');tex.name='R85_Original_Torso_UV';xy=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(tex.outputs['UV'],xy.inputs[0]);U,V=xy.outputs['X'],xy.outputs['Y']
back=math('GREATER_THAN',U,.38)
front_u=math('DIVIDE',math('SUBTRACT',U,.02899),.329191)
back_u=math('DIVIDE',math('SUBTRACT',U,.394428),.292062)
u=math('ADD',front_u,math('MULTIPLY',back,math('SUBTRACT',back_u,front_u)))
v=math('DIVIDE',math('SUBTRACT',V,.660),.326)
coords=nt.nodes.new('ShaderNodeCombineXYZ');coords.name='R85_Scale_Field_UV_Mapping'
nt.links.new(math('ADD',.063,math('MULTIPLY',u,.163)),coords.inputs['X']);nt.links.new(math('ADD',.613,math('MULTIPLY',v,.21)),coords.inputs['Y'])
maps={}
for p in sel['donor_sources']:
 path=Path(p);key=path.stem.split('_',1)[1];im=bpy.data.images.load(str(path),check_existing=True)
 if key!='albedo':im.colorspace_settings.name='Non-Color'
 im.pack();n=nt.nodes.new('ShaderNodeTexImage');n.name='R85_Nordwar_'+key;n.image=im;n.extension='EXTEND';nt.links.new(coords.outputs[0],n.inputs['Vector']);maps[key]=n
scale=nt.nodes.new('ShaderNodeBsdfPrincipled');scale.name='R85_Scale_Metal_Surface';scale.inputs['Coat Weight'].default_value=.025;scale.inputs['Coat Roughness'].default_value=.4
bw=nt.nodes.new('ShaderNodeRGBToBW');nt.links.new(maps['albedo'].outputs['Color'],bw.inputs[0]);r=nt.nodes.new('ShaderNodeMapRange');r.clamp=True;nt.links.new(bw.outputs[0],r.inputs['Value']);r.inputs['From Min'].default_value=.07;r.inputs['From Max'].default_value=.43
tint=nt.nodes.new('ShaderNodeMixRGB');tint.name='R85_Scale_Armor_Finish_Low_High'
for k,color in enumerate(sel['palette'],1):tint.inputs[k].default_value=color
nt.links.new(r.outputs[0],tint.inputs[0]);nt.links.new(tint.outputs[0],scale.inputs['Base Color'])
nt.links.new(math('ADD',.32,math('MULTIPLY',maps['roughness'].outputs['Color'],.24)),scale.inputs['Roughness']);scale.inputs['Metallic'].default_value=.88
nm=nt.nodes.new('ShaderNodeNormalMap');nm.name='R85_Actual_Donor_Scale_Normal';nt.links.new(maps['normal'].outputs['Color'],nm.inputs['Color']);nt.links.new(nm.outputs['Normal'],scale.inputs['Normal'])
# Preserve the current gold ornament and original shader outside the plate field.
raw=nt.nodes['Image Texture'].outputs['Color'];channels=nt.nodes.new('ShaderNodeSeparateColor');channels.mode='RGB';nt.links.new(raw,channels.inputs[0])
gold=math('MULTIPLY',math('GREATER_THAN',channels.outputs['Red'],.25),math('MULTIPLY',math('GREATER_THAN',channels.outputs['Red'],math('MULTIPLY',channels.outputs['Blue'],1.8)),math('GREATER_THAN',channels.outputs['Green'],math('MULTIPLY',channels.outputs['Red'],.32))))
mix=nt.nodes.new('ShaderNodeMixShader');mix.name='R85_Preserve_Gold_Original_Shader';nt.links.new(gold,mix.inputs[0]);nt.links.new(scale.outputs[0],mix.inputs[1]);nt.links.new(original_shader,mix.inputs[2]);nt.links.new(mix.outputs[0],out.inputs['Surface'])
mat['source']='Fantasy scaled armor by nordwar, CC BY 4.0; original Armor001 maps remapped onto original fitted chest/back only, tinted to approved armor finish.'
mat['method']='PBR texture relief on original skinned shell, not independently meshed individual scales; no displacement.'
expected_indices=[newslot if i in set(selected) else v for i,v in enumerate(original_indices)]
def verify():
 a=bpy.data.objects[sel['object']];assert [p.material_index for p in a.data.polygons]==expected_indices
 for o in bpy.context.scene.objects:
  if o.type!='MESH':continue
  if o.name==a.name:
   current=[p.material_index for p in o.data.polygons]
   for p,v in zip(o.data.polygons,original_indices):p.material_index=v
   assert c.mesh_hash(o)==meshes[o.name]
   for p,v in zip(o.data.polygons,current):p.material_index=v
  else:assert c.mesh_hash(o)==meshes[o.name],o.name
 for name,h in materials.items():assert c.material_hash(bpy.data.materials[name])==h,name
 for name,h in actions.items():assert c.digest([(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in f.keyframe_points]) for f in bpy.data.actions[name].fcurves])==h,name
 for z in snap:
  bpy.context.scene.frame_set(z['frame']);bpy.context.view_layer.update()
  assert {o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'}==z['rigs']
  for name,h in z['surfaces'].items():assert c.digest([list(v) for v in old.bulk_surface.surface(bpy.data.objects[name])[0]])==h,name
 # State includes keyed rigid-prop matrix_basis. Compare at the captured phase,
 # not the last phase of the separate equipped-surface sampling loop.
 bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
 for name,v in states.items():
  now=c.state(bpy.data.objects[name]);v=dict(v)
  if name==a.name:now.pop('materials');v.pop('materials')
  assert now==v,name
 return dict(meshes_geometry_uvs_weights_shape_keys_preserved=len(meshes),original_shaders_preserved=len(materials),original_actions_preserved=len(actions),actual_whole_equipped_pose_geometry_samples=len(snap),selected_scale_faces=len(selected),material_index_only_change=newslot)
checks=verify();bpy.context.scene.frame_set(1);bpy.ops.file.pack_all();dest=O/'Mameluke_R85_Scale_Mail_Ruddy_Gold_Review.blend';bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(dest));reopened=verify();bpy.context.scene.frame_set(1)
(H/'scene_receipt.json').write_text(json.dumps(dict(scene=str(dest),scene_sha256=sha(dest),source_scene=I['source_scene'],source_sha256=I['source_sha256'],checks=checks,reopened_checks=reopened,selected_faces=selected,source_texture_hashes=sel['donor_sources'],shader_hash=c.material_hash(bpy.data.materials[mat.name if False else 'Mameluke_R85_Nordwar_Scale_Mail']),scope='Rider chest/back scale-mail material variant only; exact original surface/skin/animations/attachments and all original materials retained. New material slot on selected faces; original gold shader retained within scale field. Normal-map scale relief, unchanged silhouette. No horse armor edit, no whole-unit new contact or all-action visual certification.',author_review='pending',installed=False),indent=2))
print('## R85 saved scale-mail variant; original geometry, pose, shaders and actions verified',reopened,flush=True)

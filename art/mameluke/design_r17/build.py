"""Bounded 3D textile material edit; original body, rig and equipment intact."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path[:0]=[str(H.parent/'design_r15'),str(R/'art/tools')]
import preservation as pv,gear_kit as gk
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
probe=json.loads((H/'probe.json').read_text());source=Path(probe['source']);assert sha(source)==probe['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.preferences.filepaths.save_version=0;bpy.context.view_layer.update()
geom=pv.geometry_snapshot();pose=pv.poses();world={o.name:o.matrix_world.copy() for o in bpy.context.scene.objects}
bindings={o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.context.scene.objects if o.type=='MESH'}
ob=bpy.data.objects['Mameluke_Dark_Metal_Lamellar_R8'];me=ob.data;src=ob.material_slots[0].material
mat=src.copy();mat.name='Mameluke_Arabic_Woven_Team_Padding_R17';nt=mat.node_tree
# An explicit anatomical face tag prevents UV-overlapping boots/cuffs/hardware from changing.
attr=me.attributes.new('Mameluke_Padded_Fabric_R17','FLOAT','FACE');parts={p['id']:set(p['vertices']) for p in probe['armor_components']};counts={}
for p in me.polygons:
 tag=1 if any(p.vertices[0] in parts[i] for i in (5,7,8,9,10)) else (2 if p.vertices[0] in parts[0] or p.vertices[0] in parts[1] else 0)
 attr.data[p.index].value=tag;counts[tag]=counts.get(tag,0)+1
def math(op,a,b):
 n=nt.nodes.new('ShaderNodeMath');n.operation=op
 for i,val in enumerate((a,b)):
  if isinstance(val,(int,float)):n.inputs[i].default_value=val
  else:nt.links.new(val,n.inputs[i])
 return n.outputs[0]
tag=nt.nodes.new('ShaderNodeAttribute');tag.attribute_name=attr.name;tag.name='Verified padded torso and sleeves R17'
uv=nt.nodes.new('ShaderNodeTexCoord');xy=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(uv.outputs['UV'],xy.inputs[0])
sleeve=math('MULTIPLY',math('GREATER_THAN',tag.outputs['Fac'],.5),math('LESS_THAN',tag.outputs['Fac'],1.5))
hem=math('MULTIPLY',math('GREATER_THAN',tag.outputs['Fac'],1.5),math('LESS_THAN',xy.outputs['Y'],.645))
mask=math('MAXIMUM',sleeve,hem)
metal=next(n for n in nt.nodes if n.type=='TEX_IMAGE' and n.image and 'metallic' in n.image.name.lower())
mask=math('MULTIPLY',mask,math('LESS_THAN',metal.outputs['Color'],.35))
mask=math('MULTIPLY',mask,math('SUBTRACT',1,nt.nodes['Verified leather armor bindings mask R15'].outputs[0]))
masknode=nt.nodes.new('ShaderNodeMath');masknode.name='Verified padded fabric mask R17';masknode.operation='MULTIPLY';nt.links.new(mask,masknode.inputs[0]);masknode.inputs[1].default_value=1;mask=masknode.outputs[0]
image=bpy.data.images.load(str(H/'textures/woven_cloth_overlay.png'),check_existing=False);image.name='Mameluke_AI_Plain_Woven_Overlay_R17';image.colorspace_settings.name='sRGB';image.pack()
pattern=bpy.data.images.load(str(H/'textures/arabic_textile_reference.png'),check_existing=False);pattern.name='Mameluke_User_Arabic_Geometric_Textile_R17';pattern.colorspace_settings.name='sRGB';pattern.pack()
# Physical material-data map, derived from AI yarn values, not painted sprite artwork.
pixels=np.empty(image.size[0]*image.size[1]*4,dtype=np.float32);image.pixels.foreach_get(pixels);pixels=pixels.reshape(-1,4)
lum=pixels[:,:3].mean(axis=1);rough=np.clip(.94-.12*lum,.80,.94)
roughmap=bpy.data.images.new('Mameluke_Woven_Matte_Roughness_R17',width=image.size[0],height=image.size[1],alpha=False);roughmap.colorspace_settings.name='Non-Color'
data=np.ones_like(pixels);data[:,:3]=rough[:,None];roughmap.pixels.foreach_set(data.ravel());roughmap.filepath_raw=str(H/'textures/arabic_woven_pattern_roughness.png');roughmap.file_format='PNG';roughmap.save();roughmap.pack()
mapping=nt.nodes.new('ShaderNodeVectorMath');mapping.operation='MULTIPLY';mapping.name='Fine weave scale R17';nt.links.new(uv.outputs['UV'],mapping.inputs[0]);mapping.inputs[1].default_value=(8,8,1)
tex=nt.nodes.new('ShaderNodeTexImage');tex.name='AI Arabic weave R17';tex.image=image;nt.links.new(mapping.outputs[0],tex.inputs['Vector'])
rt=nt.nodes.new('ShaderNodeTexImage');rt.name='Physical matte roughness map R17';rt.image=roughmap;nt.links.new(mapping.outputs[0],rt.inputs['Vector'])
bw=nt.nodes.new('ShaderNodeRGBToBW');nt.links.new(tex.outputs['Color'],bw.inputs[0])
motifmap=nt.nodes.new('ShaderNodeVectorMath');motifmap.operation='MULTIPLY';motifmap.name='Original geometric pattern scale R17';nt.links.new(uv.outputs['UV'],motifmap.inputs[0]);motifmap.inputs[1].default_value=(2,2,1)
frac=nt.nodes.new('ShaderNodeVectorMath');frac.operation='FRACTION';nt.links.new(motifmap.outputs[0],frac.inputs[0])
crop=nt.nodes.new('ShaderNodeVectorMath');crop.operation='MULTIPLY';crop.name='Reference textile image field only R17';nt.links.new(frac.outputs[0],crop.inputs[0]);crop.inputs[1].default_value=(1,256/280,1)
offset=nt.nodes.new('ShaderNodeVectorMath');offset.operation='ADD';nt.links.new(crop.outputs[0],offset.inputs[0]);offset.inputs[1].default_value=(0,20/280,0)
pattex=nt.nodes.new('ShaderNodeTexImage');pattex.name='Actual user geometric textile R17';pattex.image=pattern;nt.links.new(offset.outputs[0],pattex.inputs['Vector'])
patbw=nt.nodes.new('ShaderNodeRGBToBW');nt.links.new(pattex.outputs['Color'],patbw.inputs[0])
remap=nt.nodes.new('ShaderNodeMapRange');remap.clamp=True;nt.links.new(patbw.outputs[0],remap.inputs['Value']);remap.inputs['From Min'].default_value=.02;remap.inputs['From Max'].default_value=.80;remap.inputs['To Min'].default_value=.32;remap.inputs['To Max'].default_value=1.05
weave=nt.nodes.new('ShaderNodeMapRange');weave.clamp=True;nt.links.new(bw.outputs[0],weave.inputs['Value']);weave.inputs['From Min'].default_value=.02;weave.inputs['From Max'].default_value=.7;weave.inputs['To Min'].default_value=.88;weave.inputs['To Max'].default_value=1.08
woven_value=math('MULTIPLY',remap.outputs[0],weave.outputs[0])
team=nt.nodes.new('ShaderNodeRGB');team.name='SHCDE_Team_Color';team.outputs[0].default_value=(.32,.045,.065,1);mat['team_colour']=True
tint=nt.nodes.new('ShaderNodeMixRGB');tint.name='All ornament shades follow team color R17';tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1;nt.links.new(team.outputs[0],tint.inputs[1]);nt.links.new(woven_value,tint.inputs[2])
cloth=nt.nodes.new('ShaderNodeBsdfPrincipled');cloth.name='Matte padded woven cloth R17';nt.links.new(tint.outputs[0],cloth.inputs['Base Color']);nt.links.new(rt.outputs['Color'],cloth.inputs['Roughness']);cloth.inputs['Metallic'].default_value=0;cloth.inputs['Coat Weight'].default_value=0;cloth.inputs['Specular IOR Level'].default_value=.22;cloth.inputs['Sheen Weight'].default_value=.06
original=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED' and n!=cloth)
bump=nt.nodes.new('ShaderNodeBump');bump.name='Fine yarn over original quilt normal R17';bump.inputs['Strength'].default_value=.18;bump.inputs['Distance'].default_value=.0003;nt.links.new(bw.outputs[0],bump.inputs['Height'])
if original.inputs['Normal'].is_linked:nt.links.new(original.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
nt.links.new(bump.outputs[0],cloth.inputs['Normal'])
output=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL');old=output.inputs['Surface'].links[0].from_socket
mix=nt.nodes.new('ShaderNodeMixShader');mix.name='Cloth only on verified padded fabric R17';nt.links.new(mask,mix.inputs[0]);nt.links.new(old,mix.inputs[1]);nt.links.new(cloth.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],output.inputs['Surface'])
ob.material_slots[0].link='OBJECT';ob.material_slots[0].material=mat
# Nonzero source UV face coverage; no helmet, gold, shield or horse regions tagged.
uvdata=me.uv_layers.active.data;eligible=[]
for p in me.polygons:
 t=attr.data[p.index].value;v=sum(uvdata[i].uv.y for i in p.loop_indices)/len(p.loop_indices)
 if t==1 or (t==2 and v<.645):eligible.append(p.index)
assert len(eligible)>100
def verify():
 assert pv.geometry_snapshot()==geom and pv.poses()==pose
 for name,w in world.items():assert gk.matrix_error(bpy.data.objects[name].matrix_world,w)<1e-6,name
 for name,val in bindings.items():
  now=[s.material.name if s.material else None for s in bpy.data.objects[name].material_slots]
  if name==ob.name:assert now[1:]==val[1:] and now[0]==mat.name
  else:assert now==val,name
verify();(H/'_work').mkdir(exist_ok=True);candidate=H/'_work/Mameluke_Arabic_Woven_Team_Padding_R17.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
out={'source':str(source),'source_sha256':probe['source_sha256'],'candidate':str(candidate),'candidate_sha256':sha(candidate),'changed_object':ob.name,'changed_material':mat.name,'original_material':src.name,'tagged_faces':counts,'eligible_uv_faces':len(eligible),'anatomy':'Components 5/7/8/9/10 padded collar, upper sleeves and elbow cuffs; components 0/1 padded lower torso hem below source UV v .645. Source metal map further excludes plate metal. All other components excluded.','geometry_uv_weights_preserved':len(geom),'all_poses_and_transforms_preserved':True,'texture_dimensions':list(image.size),'roughness_range':[float(rough.min()),float(rough.max())],'coverage':'Static 3D material candidate; no animation edits, sprite packing or deployment','author_review':'pending'}
(H/'manifest.json').write_text(json.dumps(out,indent=2))
# Reopen saved file, with no stale datablock pointers.
name=ob.name;matname=mat.name;bpy.ops.wm.open_mainfile(filepath=str(candidate));bpy.context.view_layer.update();ob=bpy.data.objects[name];mat=bpy.data.materials[matname];verify()
(H/'verified.json').write_text(json.dumps({'candidate_sha256':sha(candidate),'saved_scene_reopened':True,'geometry_uv_weights':len(geom),'rig_poses_exact':True,'world_transforms':len(world),'unrelated_material_bindings_exact':True,'cloth_images_packed':all(n.image.packed_file for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.name in ('AI Arabic weave R17','Physical matte roughness map R17'))},indent=2));print('## R17 saved and verified',json.dumps(out),flush=True)

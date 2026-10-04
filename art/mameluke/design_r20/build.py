"""Pattern actual trouser faces; preserve accepted torso and R19 elbow rig."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(H.parent/'design_r15'),str(R/'art/tools')]
import preservation as pv,gear_kit as gk
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
base=json.loads((H.parent/'design_r19/manifest.json').read_text());src=Path(base['candidate']);assert sha(src)==base['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.preferences.filepaths.save_version=0;bpy.context.view_layer.update()
geo=pv.geometry_snapshot();poses=pv.poses();world={o.name:o.matrix_world.copy() for o in bpy.context.scene.objects}
ob=bpy.data.objects['Mameluke_Dark_Metal_Lamellar_R8'];original=ob.material_slots[0].material
mat=original.copy();mat.name='Mameluke_Ivory_Yellow_Team_Trousers_R20';nt=mat.node_tree
parts=json.loads((H.parent/'design_r17/probe.json').read_text())['armor_components'];selected={i:parts[i] for i in (36,38)}
assert all(any(n.startswith('thigh_') for n,_ in p['dominant_bones']) for p in selected.values())
attr=ob.data.attributes.new('Mameluke_Trouser_Regions_R20','FLOAT','FACE');tags={i:set(p['vertices']) for i,p in selected.items()};counts={}
for p in ob.data.polygons:
 tag=1 if all(v in tags[36] for v in p.vertices) else (2 if all(v in tags[38] for v in p.vertices) else 0)
 attr.data[p.index].value=tag;counts[tag]=counts.get(tag,0)+1
assert counts[1]==selected[36]['faces'] and counts[2]==selected[38]['faces']
def math(op,a,b):
 n=nt.nodes.new('ShaderNodeMath');n.operation=op
 for i,v in enumerate((a,b)):
  if isinstance(v,(int,float)):n.inputs[i].default_value=v
  else:nt.links.new(v,n.inputs[i])
 return n.outputs[0]
def ramp(value,lo,hi,tolo=0,tohi=1):
 n=nt.nodes.new('ShaderNodeMapRange');n.clamp=True;nt.links.new(value,n.inputs['Value']);n.inputs['From Min'].default_value=lo;n.inputs['From Max'].default_value=hi;n.inputs['To Min'].default_value=tolo;n.inputs['To Max'].default_value=tohi;return n.outputs[0]
at=nt.nodes.new('ShaderNodeAttribute');at.attribute_name=attr.name;at.name='Verified actual trouser anatomy R20'
mask=math('GREATER_THAN',at.outputs['Fac'],.5);left=math('GREATER_THAN',at.outputs['Fac'],1.5)
uv=nt.nodes.new('ShaderNodeTexCoord');axis=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(uv.outputs['UV'],axis.inputs[0])
def component_uv(i):
 low,high=selected[i]['uv_bounds'];return [math('DIVIDE',math('SUBTRACT',axis.outputs[k],low[j]),high[j]-low[j]) for j,k in enumerate(('X','Y'))]
coords={i:component_uv(i) for i in selected};xy=[]
for j in range(2):xy.append(math('ADD',math('MULTIPLY',coords[36][j],math('SUBTRACT',1,left)),math('MULTIPLY',coords[38][j],left)))
vec=nt.nodes.new('ShaderNodeCombineXYZ');nt.links.new(xy[0],vec.inputs['X']);nt.links.new(xy[1],vec.inputs['Y'])
scale=nt.nodes.new('ShaderNodeVectorMath');scale.operation='MULTIPLY';scale.name='Pattern repeats across each original trouser UV island R20';nt.links.new(vec.outputs[0],scale.inputs[0]);scale.inputs[1].default_value=(.8,.9,1)
frac=nt.nodes.new('ShaderNodeVectorMath');frac.operation='FRACTION';nt.links.new(scale.outputs[0],frac.inputs[0])
# Keep the exact supplied image packed; use its upper repeat field without
# regenerating or painting its ornament. UV origin is the bottom of the image.
field=nt.nodes.new('ShaderNodeVectorMath');field.operation='MULTIPLY';nt.links.new(frac.outputs[0],field.inputs[0]);field.inputs[1].default_value=(1,.58,1)
offset=nt.nodes.new('ShaderNodeVectorMath');offset.operation='ADD';nt.links.new(field.outputs[0],offset.inputs[0]);offset.inputs[1].default_value=(0,.42,0)
reference=json.loads((H/'texture_source.json').read_text());im=bpy.data.images.load(reference['converted'],check_existing=False);im.name='Mameluke_User_Arabian_Trouser_Textile_R20';im.colorspace_settings.name='sRGB';im.pack()
tex=nt.nodes.new('ShaderNodeTexImage');tex.name='Actual latest downloaded trouser pattern R20';tex.image=im;nt.links.new(offset.outputs[0],tex.inputs['Vector'])
rgb=nt.nodes.new('ShaderNodeSeparateColor');rgb.mode='RGB';nt.links.new(tex.outputs['Color'],rgb.inputs[0]);r,g,b=[rgb.outputs[n] for n in ('Red','Green','Blue')]
white=math('MULTIPLY',ramp(math('DIVIDE',math('MINIMUM',g,b),math('MAXIMUM',r,.001)),.65,.92),ramp(math('MINIMUM',g,b),.12,.5))
ratio=math('DIVIDE',g,math('MAXIMUM',r,.001))
yellow=math('MULTIPLY',ramp(ratio,.25,.58),math('SUBTRACT',1,ramp(ratio,.88,1.12)))
yellow=math('MULTIPLY',yellow,math('SUBTRACT',1,ramp(math('DIVIDE',b,math('MAXIMUM',g,.001)),.20,.55)))
yellow=math('MULTIPLY',yellow,math('SUBTRACT',1,white))
for name,val in [('Trouser ivory coverage R20',white),('Trouser yellow coverage R20',yellow)]:
 n=nt.nodes.new('ShaderNodeMath');n.name=name;n.operation='MULTIPLY';nt.links.new(val,n.inputs[0]);n.inputs[1].default_value=1
white=nt.nodes['Trouser ivory coverage R20'].outputs[0];yellow=nt.nodes['Trouser yellow coverage R20'].outputs[0]
lum=nt.nodes.new('ShaderNodeRGBToBW');nt.links.new(tex.outputs['Color'],lum.inputs['Color'])
shade=ramp(lum.outputs[0],.02,.65,.30,1.04)
# Reuse packed R17 yarn and physical roughness, keeping the new trousers matte.
yarnbw=nt.nodes.new('ShaderNodeRGBToBW');nt.links.new(nt.nodes['AI Arabic weave R17'].outputs['Color'],yarnbw.inputs[0])
yarn=ramp(yarnbw.outputs[0],.02,.7,.88,1.08)
def tint(name,value):
 n=nt.nodes.new('ShaderNodeMixRGB');n.name=name;n.blend_type='MULTIPLY';n.inputs[0].default_value=1
 if isinstance(value,tuple):n.inputs[1].default_value=value
 else:nt.links.new(value,n.inputs[1])
 nt.links.new(yarn,n.inputs[2]);return n.outputs[0]
ground=nt.nodes.new('ShaderNodeMixRGB');ground.name='All non-accent trouser colors follow team R20';ground.blend_type='MULTIPLY';ground.inputs[0].default_value=1;nt.links.new(nt.nodes['SHCDE_Team_Color'].outputs[0],ground.inputs[1]);nt.links.new(shade,ground.inputs[2])
gold=nt.nodes.new('ShaderNodeMixRGB');nt.links.new(yellow,gold.inputs[0]);nt.links.new(tint('Woven trouser team ground R20',ground.outputs[0]),gold.inputs[1]);nt.links.new(tint('Muted yellow trouser yarn R20',(.52,.33,.07,1)),gold.inputs[2])
ivory=nt.nodes.new('ShaderNodeMixRGB');nt.links.new(white,ivory.inputs[0]);nt.links.new(gold.outputs[0],ivory.inputs[1]);nt.links.new(tint('Warm white trouser yarn R20',(.72,.68,.58,1)),ivory.inputs[2])
cloth=nt.nodes.new('ShaderNodeBsdfPrincipled');cloth.name='Matte woven trouser cloth R20';nt.links.new(ivory.outputs[0],cloth.inputs['Base Color']);nt.links.new(nt.nodes['Physical matte roughness map R17'].outputs['Color'],cloth.inputs['Roughness']);cloth.inputs['Metallic'].default_value=0;cloth.inputs['Specular IOR Level'].default_value=.22;cloth.inputs['Coat Weight'].default_value=0;cloth.inputs['Sheen Weight'].default_value=.06
originalbs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED' and n.name!='Matte padded woven cloth R17' and n!=cloth)
bump=nt.nodes.new('ShaderNodeBump');bump.name='Trouser yarn over original textile normal R20';bump.inputs['Strength'].default_value=.18;bump.inputs['Distance'].default_value=.0003;nt.links.new(yarnbw.outputs[0],bump.inputs['Height'])
if originalbs.inputs['Normal'].is_linked:nt.links.new(originalbs.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
nt.links.new(bump.outputs[0],cloth.inputs['Normal'])
output=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL');old=output.inputs['Surface'].links[0].from_socket
mix=nt.nodes.new('ShaderNodeMixShader');mix.name='Only verified trouser faces R20';nt.links.new(mask,mix.inputs[0]);nt.links.new(old,mix.inputs[1]);nt.links.new(cloth.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],output.inputs['Surface'])
team=nt.nodes.new('ShaderNodeMath');team.name='Verified torso and trousers team mask R20';team.operation='MAXIMUM';nt.links.new(nt.nodes['Verified team cloth mask R18'].outputs[0],team.inputs[0]);nt.links.new(math('MULTIPLY',mask,math('MULTIPLY',math('SUBTRACT',1,white),math('SUBTRACT',1,yellow))),team.inputs[1])
ob.material_slots[0].link='OBJECT';ob.material_slots[0].material=mat
assert pv.geometry_snapshot()==geo and pv.poses()==poses
for name,w in world.items():assert gk.matrix_error(bpy.data.objects[name].matrix_world,w)<1e-6,name
dest=H/'_work/Mameluke_Patterned_Trousers_R20.blend';dest.parent.mkdir(exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
manifest={'source':str(src),'source_sha256':base['candidate_sha256'],'candidate':str(dest),'candidate_sha256':sha(dest),'changed_object':ob.name,'original_material':original.name,'changed_material':mat.name,'added_attribute':attr.name,'pants_components':[36,38],'tagged_faces':counts,'pants_uv_bounds':{i:p['uv_bounds'] for i,p in selected.items()},'source_texture':reference,'team_mask_node':team.name,'accent_colors_linear':{'ivory':[.72,.68,.58,1],'yellow':[.52,.33,.07,1]},'geometry_uv_weights_and_all_poses_preserved':True,'original_material_output_node':old.node.name,'original_material_output_socket':old.name,'coverage':'Static trouser material review only; no new pose, action, sprites or deployment. R19 arm pending author review; Seljuk shield unresolved.','author_review':'pending'}
(H/'manifest.json').write_text(json.dumps(manifest,indent=2));print('## R20 saved',json.dumps(manifest),flush=True)

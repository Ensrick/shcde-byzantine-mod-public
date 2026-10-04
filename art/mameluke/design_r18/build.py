"""Add ivory/yellow woven motifs; preserve R17 model and matte finish."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(H.parent/'design_r15'),str(R/'art/tools')]
import preservation as pv,gear_kit as gk
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
old=json.loads((H.parent/'design_r17/manifest.json').read_text());src=Path(old['candidate']);assert sha(src)==old['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.preferences.filepaths.save_version=0;bpy.context.view_layer.update()
geom=pv.geometry_snapshot();poses=pv.poses();world={o.name:o.matrix_world.copy() for o in bpy.context.scene.objects}
bindings={o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.context.scene.objects if o.type=='MESH'}
ob=bpy.data.objects[old['changed_object']];original=ob.material_slots[0].material;mat=original.copy();mat.name='Mameluke_Arabic_Cloth_Ivory_Yellow_Team_R18';nt=mat.node_tree
def math(op,a,b):
 n=nt.nodes.new('ShaderNodeMath');n.operation=op
 for i,val in enumerate((a,b)):
  if isinstance(val,(int,float)):n.inputs[i].default_value=val
  else:nt.links.new(val,n.inputs[i])
 return n.outputs[0]
def ramp(value,lo,hi):
 n=nt.nodes.new('ShaderNodeMapRange');n.clamp=True;nt.links.new(value,n.inputs['Value']);n.inputs['From Min'].default_value=lo;n.inputs['From Max'].default_value=hi
 return n.outputs[0]
rgb=nt.nodes.new('ShaderNodeSeparateColor');rgb.mode='RGB';rgb.name='Original textile ornament color classes R18';nt.links.new(nt.nodes['Actual user geometric textile R17'].outputs['Color'],rgb.inputs[0]);r,g,b=[rgb.outputs[x] for x in ('Red','Green','Blue')]
# Smooth ratios retain antialiased edges; the original red ground remains team color.
white=math('MULTIPLY',ramp(math('DIVIDE',math('MINIMUM',g,b),math('MAXIMUM',r,.001)),.55,.92),ramp(math('MINIMUM',g,b),.08,.40))
yellow=math('MULTIPLY',ramp(math('DIVIDE',g,math('MAXIMUM',r,.001)),.16,.55),math('SUBTRACT',1,ramp(math('DIVIDE',b,math('MAXIMUM',g,.001)),.18,.50)))
yellow=math('MULTIPLY',yellow,math('SUBTRACT',1,white))
for name,sock in [('Ivory motif coverage R18',white),('Yellow motif coverage R18',yellow)]:
 n=nt.nodes.new('ShaderNodeMath');n.operation='MULTIPLY';n.name=name;nt.links.new(sock,n.inputs[0]);n.inputs[1].default_value=1
white=nt.nodes['Ivory motif coverage R18'].outputs[0];yellow=nt.nodes['Yellow motif coverage R18'].outputs[0]
tint=nt.nodes['All ornament shades follow team color R17'];weave=tint.inputs[2].links[0].from_node.inputs[1].links[0].from_socket
colors={'yellow':(.52,.33,.07,1),'ivory':(.72,.68,.58,1)}
def woven_accent(name,color):
 n=nt.nodes.new('ShaderNodeMixRGB');n.name=name;n.blend_type='MULTIPLY';n.inputs[0].default_value=1;n.inputs[1].default_value=color;nt.links.new(weave,n.inputs[2]);return n.outputs[0]
gold=nt.nodes.new('ShaderNodeMixRGB');gold.name='Muted yellow thread over team ground R18';nt.links.new(yellow,gold.inputs[0]);nt.links.new(tint.outputs[0],gold.inputs[1]);nt.links.new(woven_accent('Yellow woven yarn R18',colors['yellow']),gold.inputs[2])
ivory=nt.nodes.new('ShaderNodeMixRGB');ivory.name='Warm white woven motifs R18';nt.links.new(white,ivory.inputs[0]);nt.links.new(gold.outputs[0],ivory.inputs[1]);nt.links.new(woven_accent('Ivory woven yarn R18',colors['ivory']),ivory.inputs[2]);nt.links.new(ivory.outputs[0],nt.nodes['Matte padded woven cloth R17'].inputs['Base Color'])
accent=math('SUBTRACT',1,math('MULTIPLY',math('SUBTRACT',1,white),math('SUBTRACT',1,yellow)))
team_mask=nt.nodes.new('ShaderNodeMath');team_mask.name='Verified team cloth mask R18';team_mask.operation='MULTIPLY';nt.links.new(nt.nodes['Verified padded fabric mask R17'].outputs[0],team_mask.inputs[0]);nt.links.new(math('SUBTRACT',1,accent),team_mask.inputs[1])
ob.material_slots[0].link='OBJECT';ob.material_slots[0].material=mat
# Verify selection is nonempty using original packed textile samples (not sprite pixels).
im=nt.nodes['Actual user geometric textile R17'].image;px=np.empty(im.size[0]*im.size[1]*4,dtype=np.float32);im.pixels.foreach_get(px);px=px.reshape(im.size[1],im.size[0],4)[20:276,:,:3].reshape(-1,3);rr,gg,bb=px.T
clamp=lambda x:np.clip(x,0,1)
w=clamp((np.minimum(gg,bb)/np.maximum(rr,.001)-.55)/(.92-.55))*clamp((np.minimum(gg,bb)-.08)/(.4-.08))
y=clamp((gg/np.maximum(rr,.001)-.16)/(.55-.16))*(1-clamp((bb/np.maximum(gg,.001)-.18)/(.5-.18)))*(1-w)
assert (w>.5).sum()>100 and (y>.5).sum()>100
def check():
 assert pv.geometry_snapshot()==geom and pv.poses()==poses
 for name,v in world.items():assert gk.matrix_error(bpy.data.objects[name].matrix_world,v)<1e-6,name
 for name,v in bindings.items():
  now=[s.material.name if s.material else None for s in bpy.data.objects[name].material_slots]
  assert now==([mat.name]+v[1:] if name==ob.name else v),name
check();(H/'_work').mkdir(exist_ok=True);path=H/'_work/Mameluke_Ivory_Yellow_Woven_Team_Cloth_R18.blend';bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
m={'source':str(src),'source_sha256':old['candidate_sha256'],'candidate':str(path),'candidate_sha256':sha(path),'changed_object':ob.name,'original_material':original.name,'changed_material':mat.name,'accent_colors_linear':colors,'source_textile_coverage':{'white_fraction':float((w>.5).mean()),'yellow_fraction':float((y>.5).mean())},'team_mask_node':team_mask.name,'geometry_uv_weights_preserved':len(geom),'all_poses_transforms_preserved':True,'roughness_bump_metallic_unchanged':True,'coverage':'Static multi-angle material review only; no animation/sprites/deployment','author_review':'pending'}
(H/'manifest.json').write_text(json.dumps(m,indent=2));name=ob.name;matname=mat.name;bpy.ops.wm.open_mainfile(filepath=str(path));bpy.context.view_layer.update();ob=bpy.data.objects[name];mat=bpy.data.materials[matname];check();print('## R18 saved',json.dumps(m),flush=True)

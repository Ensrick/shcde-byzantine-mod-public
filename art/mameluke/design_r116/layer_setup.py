"""Native face-weight partition and camera-only isolation for layer proofs.

 No image segmentation/repainting. Mixed armor follows its actual skin weights.
 Rendering/composite verification is a separate required gate.
"""
from pathlib import Path
import sys,json
import bpy,numpy as np
H=Path(__file__).parent;sys.path.insert(0,str(H));import independent as motion
ATTRIBUTE='R116_Upper_Face'
def partition(x):
 upper={'spine_01'}|{b.name for b in x['rig'].pose.bones['spine_01'].children_recursive};gear=set(x['gear']);kit={x['bow'],x['string'],x['arrow'],x['new_lance'],*x['support']};report=[]
 for ob in bpy.context.scene.objects:
  if ob.type not in ['MESH','CURVE'] or ob.hide_render or not ob.visible_camera:continue
  if ob in gear:constant=0;why='Exact lower horse/armor/tack surface'
  elif ob in kit:constant=1;why='Exact upper bow/back-lance support'
  elif ob.parent_type=='BONE':constant=int(ob.parent_bone in upper);why='Actual bone attachment '+ob.parent_bone
  elif ob.type=='MESH' and any(m.type=='ARMATURE' and m.object==x['rig'] for m in ob.modifiers):constant=None;why='Actual native deform weights, face-average upper subtree > 0.5'
  else:raise RuntimeError('Unclassified visible layer object: '+ob.name)
  if ob.type=='CURVE':
   assert constant is not None;report.append({'object':ob.name,'constant':constant,'reason':why});ob['R116_constant_upper']=constant;continue
  original=ob.data;ob.data=original.copy();m=ob.data
  forced=0
  if constant is None:
   valid={g.index for g in ob.vertex_groups if g.name in x['rig'].data.bones and x['rig'].data.bones[g.name].use_deform};groups={g.index for g in ob.vertex_groups if g.name in upper and g.index in valid};weight=np.array([sum(g.weight for g in v.groups if g.group in groups)/max(1e-12,sum(g.weight for g in v.groups if g.group in valid)) for v in m.vertices]);values=np.array([float(np.mean(weight[list(p.vertices)])>.5) for p in m.polygons],np.float32)
   # Skin weights are not anatomical labels. The imported scale suit includes
   # small neck/chest surfaces assigned to pelvis. Preserve those accepted weights
   # and geometry, but put all human faces above the bind-waist in the upper layer.
   transform=x['rig'].matrix_world.inverted()@ob.matrix_world;rest=np.array([transform@v.co for v in m.vertices]);waist=x['rig'].data.bones['spine_01'].head_local.z;anatomy=np.array([rest[list(p.vertices),2].mean()>=waist for p in m.polygons]);forced=int(((values==0)&anatomy).sum());values[anatomy]=1;assert np.all(values[anatomy]==1)
  else:values=np.full(len(m.polygons),constant,np.float32)
  attr=m.attributes.get(ATTRIBUTE) or m.attributes.new(ATTRIBUTE,'FLOAT','FACE');attr.data.foreach_set('value',values);m.update();report.append({'object':ob.name,'upper_faces':int(values.sum()),'lower_faces':int(len(values)-values.sum()),'forced_anatomical_upper_faces':forced,'reason':why,'anatomical_rule':'Human deform meshes above spine_01 bind-waist belong to upper, regardless of inherited pelvis weights; no vertex/weight edits.' if constant is None else None})
 assert sum(r.get('upper_faces',0) for r in report)>1000 and sum(r.get('lower_faces',0) for r in report)>1000
 return report

def materials(mode):
 assert mode in ['full','lower','upper','semantic_lower'];bindings=[]
 bpy.context.scene.cycles.transparent_max_bounces=64
 for ob in bpy.context.scene.objects:
  if ob.type not in ['MESH','CURVE'] or ob.hide_render or not ob.visible_camera:continue
  if mode in ['lower','semantic_lower']:
   fully_upper=(all(v.value>.5 for v in ob.data.attributes[ATTRIBUTE].data) if ob.type=='MESH' else ob['R116_constant_upper']==1)
   if fully_upper:
    # Fully upper meshes remain visible to shadow/GI rays. Camera visibility
    # avoids exhausting transparent bounces through nested helmet/cloth layers.
    ob.visible_camera=False;bindings.append({'object':ob.name,'camera_excluded_fully_upper':True,'shadow_and_GI_preserved':True});continue
  used={p.material_index for p in ob.data.polygons} if ob.type=='MESH' else {p.material_index for p in ob.data.splines}
  for index,slot in enumerate(ob.material_slots):
   if index not in used:continue
   source=slot.material;assert source,(ob.name,'Missing assigned native material');m=source.copy();m.name='R116_'+mode+'_'+source.name;slot.link='OBJECT';slot.material=m
   if not m.use_nodes:
    # Legacy diffuse material is explicitly normalized in ALL proof passes,
    # including the full reference. This is proof setup only, never a source edit.
    m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=source.diffuse_color;p.inputs['Metallic'].default_value=source.metallic;p.inputs['Roughness'].default_value=source.roughness
   nt=m.node_tree;output=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output);surface=output.inputs['Surface'];assert surface.is_linked;original=surface.links[0].from_socket
   if ob.type=='MESH':
    attribute=nt.nodes.new('ShaderNodeAttribute');attribute.attribute_name=ATTRIBUTE;mask=nt.nodes.new('ShaderNodeMath');mask.operation='GREATER_THAN';mask.inputs[1].default_value=.5;nt.links.new(attribute.outputs['Fac'],mask.inputs[0]);value=mask.outputs[0]
   else:
    mask=nt.nodes.new('ShaderNodeValue');mask.outputs[0].default_value=ob['R116_constant_upper'];value=mask.outputs[0]
   if mode=='semantic_lower':
    color=nt.nodes.new('ShaderNodeMixRGB');color.inputs[1].default_value=(0,0,1,1);color.inputs[2].default_value=(1,0,0,1);nt.links.new(value,color.inputs[0]);emission=nt.nodes.new('ShaderNodeEmission');nt.links.new(color.outputs[0],emission.inputs[0]);original=emission.outputs[0]
   if mode in ['lower','semantic_lower']:
    camera=nt.nodes.new('ShaderNodeLightPath');factor=nt.nodes.new('ShaderNodeMath');factor.operation='MULTIPLY';nt.links.new(camera.outputs['Is Camera Ray'],factor.inputs[0]);nt.links.new(value,factor.inputs[1]);hidden=nt.nodes.new('ShaderNodeBsdfTransparent')
   elif mode=='upper':
    invert=nt.nodes.new('ShaderNodeMath');invert.operation='SUBTRACT';invert.inputs[0].default_value=1;nt.links.new(value,invert.inputs[1]);camera=nt.nodes.new('ShaderNodeLightPath');factor=nt.nodes.new('ShaderNodeMath');factor.operation='MULTIPLY';nt.links.new(camera.outputs['Is Camera Ray'],factor.inputs[0]);nt.links.new(invert.outputs[0],factor.inputs[1]);hidden=nt.nodes.new('ShaderNodeHoldout')
   else:continue
   mix=nt.nodes.new('ShaderNodeMixShader');nt.links.new(factor.outputs[0],mix.inputs[0]);nt.links.new(original,mix.inputs[1]);nt.links.new(hidden.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],surface);bindings.append({'object':ob.name,'original':source.name,'derived':m.name,'legacy_surface_normalized_for_proof':not source.use_nodes})
 return bindings

if __name__=='__main__':
 rows=[]
 for style in ['scale','lamellar']:
  n=json.loads((H/(style+'_audit.json')).read_text());x,base=motion.c.load(style,'riding',n['scene']);up,br,offset,support=motion.r.action(x,base,6);phases=list(up['indices']);pose=motion.apply(x,up,base,br,support,phases.index(55),phases.index(9),offset,'lance');parts=partition(x);bindings=materials('lower');rows.append({'style':style,'native_sha256':n['sha256'],'pose':pose,'partition':parts,'shader_bindings':bindings,'rendered':False});print('## native layer partition',style,flush=True)
 (H/'layer_source_probe.json').write_text(json.dumps(rows,indent=2)+'\n')

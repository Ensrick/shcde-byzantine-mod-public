"""Source-UV/material selection for gold armor bindings; no atlas edits."""
import bpy
def math(nt,op,a,b):
 n=nt.nodes.new('ShaderNodeMath');n.operation=op
 for i,value in enumerate((a,b)):
  if isinstance(value,(int,float)):n.inputs[i].default_value=value
  else:nt.links.new(value,n.inputs[i])
 return n.outputs[0]
def make_mask(mat,kind):
 nt=mat.node_tree;tex=next(n for n in nt.nodes if n.type=='TEX_IMAGE' and n.image and 'metallic' in n.image.name.lower());color=next(n for n in nt.nodes if n.type=='TEX_IMAGE' and n.image and ('albedo' in n.image.name.lower() or 'gold_trim' in n.image.name.lower()))
 uv=nt.nodes.new('ShaderNodeTexCoord');uv.name='Armor trim source UV';xyz=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(uv.outputs['UV'],xyz.inputs[0]);u,v=xyz.outputs['X'],xyz.outputs['Y']
 if kind=='torso':
  chest=math(nt,'MULTIPLY',math(nt,'GREATER_THAN',v,.64),math(nt,'LESS_THAN',u,.70))
  shoulder=math(nt,'MULTIPLY',math(nt,'MULTIPLY',math(nt,'GREATER_THAN',v,.31),math(nt,'LESS_THAN',v,.53)),math(nt,'LESS_THAN',u,.38));fields=math(nt,'MAXIMUM',chest,shoulder)
 else:
  lower=math(nt,'LESS_THAN',v,.38);upper=math(nt,'MULTIPLY',math(nt,'GREATER_THAN',u,.695),math(nt,'GREATER_THAN',v,.64));fields=math(nt,'MAXIMUM',lower,upper)
 ch=nt.nodes.new('ShaderNodeSeparateColor');ch.mode='RGB';nt.links.new(color.outputs['Color'],ch.inputs[0])
 # Linear shader values: warm brown bindings, not gray steel, black holes,
 # existing gold studs, or the separate padded-cloth islands.
 brown=math(nt,'MULTIPLY',math(nt,'GREATER_THAN',ch.outputs['Red'],math(nt,'MULTIPLY',ch.outputs['Blue'],1.45)),math(nt,'GREATER_THAN',ch.outputs['Green'],math(nt,'MULTIPLY',ch.outputs['Blue'],1.12)))
 brown=math(nt,'MULTIPLY',brown,math(nt,'GREATER_THAN',ch.outputs['Red'],.006))
 nonmetal=math(nt,'LESS_THAN',tex.outputs['Color'],.40)
 nearest=tex.outputs['Color']
 for dx,dy in ((.012,0),(-.012,0),(0,.012),(0,-.012),(.009,.009),(-.009,.009),(.009,-.009),(-.009,-.009)):
  add=nt.nodes.new('ShaderNodeVectorMath');add.operation='ADD';nt.links.new(uv.outputs['UV'],add.inputs[0]);add.inputs[1].default_value=(dx,dy,0)
  t=nt.nodes.new('ShaderNodeTexImage');t.name='Adjacent plate metallic for trim';t.image=tex.image;nt.links.new(add.outputs[0],t.inputs['Vector']);nearest=math(nt,'MAXIMUM',nearest,t.outputs['Color'])
 near=math(nt,'GREATER_THAN',nearest,.52)
 mask=math(nt,'MULTIPLY',math(nt,'MULTIPLY',fields,brown),math(nt,'MULTIPLY',nonmetal,near))
 label=nt.nodes.new('ShaderNodeMath');label.operation='MULTIPLY';label.name='Verified leather armor bindings mask R15';nt.links.new(mask,label.inputs[0]);label.inputs[1].default_value=1
 return label.outputs[0],color.outputs['Color']
def apply(mat,kind,proof=False):
 nt=mat.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');mask,source=make_mask(mat,kind)
 original=bs.inputs['Base Color'].links[0].from_socket
 if proof:
  out=nt.nodes.new('ShaderNodeMixRGB');nt.links.new(mask,out.inputs[0]);nt.links.new(original,out.inputs[1]);out.inputs[2].default_value=(.8,.008,.003,1);nt.links.new(out.outputs[0],bs.inputs['Base Color']);return mask
 # Subtle source luminance variation preserves the imported worn surface.
 bw=nt.nodes.new('ShaderNodeRGBToBW');nt.links.new(source,bw.inputs[0]);remap=nt.nodes.new('ShaderNodeMapRange');remap.clamp=True;nt.links.new(bw.outputs[0],remap.inputs['Value']);remap.inputs['From Min'].default_value=.006;remap.inputs['From Max'].default_value=.12
 gold=nt.nodes.new('ShaderNodeMixRGB');gold.name='Warm aged gold trim R15';nt.links.new(remap.outputs[0],gold.inputs[0]);gold.inputs[1].default_value=(.22,.105,.018,1);gold.inputs[2].default_value=(.58,.34,.065,1)
 mix=nt.nodes.new('ShaderNodeMixRGB');mix.name='Gold only on leather armor bindings R15';nt.links.new(mask,mix.inputs[0]);nt.links.new(original,mix.inputs[1]);nt.links.new(gold.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
 for name,value in (('Metallic',.95),('Roughness',.32),('Coat Weight',0)):
  old=bs.inputs[name].links[0].from_socket if bs.inputs[name].is_linked else float(bs.inputs[name].default_value)
  delta=math(nt,'SUBTRACT',value,old);out=math(nt,'ADD',old,math(nt,'MULTIPLY',mask,delta));nt.links.new(out,bs.inputs[name])
 return mask

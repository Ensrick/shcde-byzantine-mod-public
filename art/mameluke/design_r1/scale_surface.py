"""Readable overlapping scale relief on original donor armor, no raster painting."""
import bpy
def apply(armor):
 mat=armor.data.materials[0];nt=mat.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 original=nt.nodes['Image Texture'].outputs['Color'];uv=nt.nodes.new('ShaderNodeTexCoord').outputs['UV'];split=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(uv,split.inputs[0])
 old_metal=bs.inputs['Metallic'].links[0].from_socket;old_rough=bs.inputs['Roughness'].links[0].from_socket
 def math(op,a,b=None):
  n=nt.nodes.new('ShaderNodeMath');n.operation=op
  for i,v in enumerate([a,b] if b is not None else [a]):
   if isinstance(v,(int,float)):n.inputs[i].default_value=v
   else:nt.links.new(v,n.inputs[i])
  return n.outputs[0]
 u=math('MULTIPLY',split.outputs['X'],46);v=math('MULTIPLY',split.outputs['Y'],42)
 shift=math('MULTIPLY',math('PINGPONG',math('FLOOR',v),1),.5)
 x=math('SUBTRACT',math('MULTIPLY',math('FRACT',math('ADD',u,shift)),2),1)
 arc=math('SQRT',math('MAXIMUM',math('SUBTRACT',1,math('MULTIPLY',x,x)),0))
 h=math('FRACT',math('ADD',v,math('MULTIPLY',arc,.32)))
 groove=math('GREATER_THAN',h,.075)
 tone=math('MULTIPLY',math('ADD',math('MULTIPLY',h,.36),.58),groove)
 color=nt.nodes.new('ShaderNodeMixRGB');color.inputs[1].default_value=(.035,.041,.048,1);color.inputs[2].default_value=(.23,.26,.29,1);nt.links.new(tone,color.inputs[0])
 # Dilate the actual source metal field across lace holes and tiny plate seams.
 image=nt.nodes['Image Texture.001'].image;mask=None
 for dx,dy in [(0,0),(.007,0),(-.007,0),(0,.007),(0,-.007),(.006,.006),(-.006,-.006)]:
  add=nt.nodes.new('ShaderNodeVectorMath');add.operation='ADD';nt.links.new(uv,add.inputs[0]);add.inputs[1].default_value=(dx,dy,0)
  tex=nt.nodes.new('ShaderNodeTexImage');tex.image=image;nt.links.new(add.outputs['Vector'],tex.inputs[0]);value=tex.outputs['Color'];mask=value if mask is None else math('MAXIMUM',mask,value)
 mask=math('GREATER_THAN',mask,.5)
 # Restrict replacement to the verified front/back cuirass and shoulder islands.
 # Gold buttons, straps and all other atlas islands keep their original finish.
 U=split.outputs['X'];V=split.outputs['Y']
 chest=math('MULTIPLY',math('GREATER_THAN',V,.665),math('LESS_THAN',U,.687))
 shoulder=math('MULTIPLY',math('MULTIPLY',math('GREATER_THAN',V,.32),math('LESS_THAN',V,.52)),math('LESS_THAN',U,.37))
 mask=math('MULTIPLY',mask,math('MAXIMUM',chest,shoulder))
 mix=nt.nodes.new('ShaderNodeMixRGB');nt.links.new(mask,mix.inputs[0]);nt.links.new(original,mix.inputs[1]);nt.links.new(color.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
 bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.6;bump.inputs['Distance'].default_value=.003;nt.links.new(h,bump.inputs['Height'])
 normal=nt.nodes.new('ShaderNodeMixRGB');nt.links.new(mask,normal.inputs[0]);nt.links.new(nt.nodes['Normal Map'].outputs[0],normal.inputs[1]);nt.links.new(bump.outputs['Normal'],normal.inputs[2]);nt.links.new(normal.outputs[0],bs.inputs['Normal'])
 nt.links.new(math('ADD',old_metal,math('MULTIPLY',mask,math('SUBTRACT',.8,old_metal))),bs.inputs['Metallic'])
 nt.links.new(math('ADD',old_rough,math('MULTIPLY',mask,math('SUBTRACT',.4,old_rough))),bs.inputs['Roughness'])
 mat['mameluke_scale_method']='Procedural UV staggered rounded scale relief; original leather/color/normal outside source metal field. No raster image edit.'

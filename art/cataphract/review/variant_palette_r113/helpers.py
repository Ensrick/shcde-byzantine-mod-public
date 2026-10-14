"""Scoped temporary shader copies; no source graph, UV or mask painting."""
from pathlib import Path
import bpy,sys
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path.insert(0,str(H.parent/'shield_masks_r101'));from adapter import mask_copy
NEUTRAL=.67;DEPTH=.56
def neutral_copy(source):
 m=source.copy();m.name='R113_Neutral_'+source.name
 if not m.use_nodes:
  # Native legacy flat material: preserve its actual declared surface values
  # in the temporary PBR copy before neutralizing its team-only albedo.
  m.use_nodes=True;bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
  bs.inputs['Base Color'].default_value=source.diffuse_color
  bs.inputs['Metallic'].default_value=source.metallic;bs.inputs['Roughness'].default_value=source.roughness
 nt=m.node_tree
 if source.get('team_colour'):
  tint=nt.nodes.get('tint');named=nt.nodes.get(source.get('team_colour_tint_node',''))
  if tint and len(tint.inputs)>7:
   assert not tint.inputs[7].is_linked;tint.inputs[7].default_value=(NEUTRAL*DEPTH,)*3+(1,)
  elif named and named.type=='RGB':named.outputs[0].default_value=(NEUTRAL,)*3+(1,)
  elif nt.nodes.get('R36_Team_Depth'):
   depth=nt.nodes['R36_Team_Depth'];assert tuple(round(x,2) for x in depth.inputs[1].default_value)==(DEPTH,)*3
   if depth.inputs[0].is_linked:
    parent=depth.inputs[0].links[0].from_node;assert parent.type=='VECT_MATH' and parent.operation=='MULTIPLY'
    unlinked=[i for i in [0,1] if not parent.inputs[i].is_linked];assert len(unlinked)==1;parent.inputs[unlinked[0]].default_value=(NEUTRAL,)*3
   else:depth.inputs[0].default_value=(NEUTRAL,)*3
  else:
   bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');assert not bs.inputs['Base Color'].is_linked,('Unknown team tint',source.name)
   bs.inputs['Base Color'].default_value=(NEUTRAL*DEPTH,)*3+(1,)
 elif source.get('team_color_region'):
  rgb=nt.nodes.get('SHCDE_Team_Color');assert rgb;rgb.outputs[0].default_value=(NEUTRAL*DEPTH,)*3+(1,)
 return m

def gild_copy(source):
 """Exact R92 metal-mask gold graph recipe on current native PBR albedo."""
 m=source.copy();m.name='R113_Gilded_'+source.name;nt=m.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');base=bs.inputs['Base Color']
 src=base.links[0].from_socket if base.links else None
 if src is None:rgb=nt.nodes.new('ShaderNodeRGB');rgb.outputs[0].default_value=base.default_value;src=rgb.outputs[0]
 mono=nt.nodes.new('ShaderNodeRGBToBW');nt.links.new(src,mono.inputs[0]);tint=nt.nodes.new('ShaderNodeMixRGB');tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1;tint.inputs[2].default_value=(1.65,1.04,.32,1);nt.links.new(mono.outputs[0],tint.inputs[1])
 mix=nt.nodes.new('ShaderNodeMixRGB');nt.links.new(src,mix.inputs[1]);nt.links.new(tint.outputs[0],mix.inputs[2]);metal=bs.inputs['Metallic']
 if metal.is_linked:nt.links.new(metal.links[0].from_socket,mix.inputs[0])
 else:mix.inputs[0].default_value=metal.default_value
 nt.links.new(mix.outputs[0],base);return m

"""Native shield mask sockets and preserved transparency; isolated export helper."""
import bpy

def replace_principled(material,color_socket=None,color=(0,0,0,1)):
 nt=material.node_tree;opaque=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'];assert opaque,material.name
 emission=nt.nodes.new('ShaderNodeEmission');emission.inputs['Strength'].default_value=1;emission.inputs['Color'].default_value=color
 if color_socket is not None:nt.links.new(color_socket,emission.inputs['Color'])
 for n in opaque:
  targets=[l.to_socket for l in nt.links if l.from_socket==n.outputs['BSDF']]
  assert targets,(material.name,n.name,'unconnected opaque branch')
  for target in targets:nt.links.new(emission.outputs[0],target)
 return emission

def mask_copy(source):
 m=source.copy();m.name='R101_Mask_'+source.name;m.use_fake_user=False;nt=m.node_tree
 eligible=[n for n in nt.nodes if n.name.startswith('Sprite_Team_Mask_R')];assert len(eligible)<=1,source.name
 if eligible:
  channel=nt.nodes.new('ShaderNodeCombineColor');nt.links.new(eligible[0].outputs[0],channel.inputs['Red']);sock=channel.outputs[0];kind=eligible[0].name
 elif source.get('team_colour'):
  sock=None;kind='native team_colour material';replace_principled(m,color=(1,0,0,1));return m,kind
 elif any(n.get('team_preview') for n in nt.nodes):
  attr=nt.nodes.new('ShaderNodeAttribute');attr.attribute_type='GEOMETRY';attr.attribute_name='sprite_team';channel=nt.nodes.new('ShaderNodeCombineColor');nt.links.new(attr.outputs['Fac'],channel.inputs['Red']);sock=channel.outputs[0];kind='native sprite_team face attribute'
 else:sock=None;kind='fixed material'
 replace_principled(m,sock);return m,kind

def flat_copy(source,rgb):
 m=source.copy();m.name='R101_Flat_'+source.name;nt=m.node_tree
 if source.get('team_colour'):
  tint=nt.nodes.get('tint');assert tint and len(tint.inputs)>7,(source.name,'unsupported team tint');tint.inputs[7].default_value=(*rgb,1)
 field=nt.nodes.get('SHCDE_Team_Color')
 if field:field.outputs[0].default_value=(*rgb,1)
 # Replace only opaque shader output; preserve native transparent decal branches.
 opaque=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'];assert len(opaque)==1,source.name
 base=opaque[0].inputs['Base Color'];sock=base.links[0].from_socket if base.links else None
 replace_principled(m,sock,tuple(base.default_value));return m

def legacy_copy(source):
 # Exact R96 eligibility choice, extended onto this isolated geometry only.
 m=source.copy();nt=m.node_tree;eligible=nt.nodes.get('Sprite_Team_Mask_R11');attr=nt.nodes.new('ShaderNodeAttribute');attr.attribute_type='GEOMETRY';attr.attribute_name='sprite_team';channel=nt.nodes.new('ShaderNodeCombineColor');nt.links.new(eligible.outputs[0] if eligible else attr.outputs['Fac'],channel.inputs['Red']);em=nt.nodes.new('ShaderNodeEmission');nt.links.new(channel.outputs[0],em.inputs['Color']);em.inputs['Strength'].default_value=1;out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output);nt.links.new(em.outputs[0],out.inputs['Surface']);return m

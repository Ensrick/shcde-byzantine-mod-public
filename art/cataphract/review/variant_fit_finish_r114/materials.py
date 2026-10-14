"""Model-authored conditional team materials and calibrated fire-gilded copies."""
from pathlib import Path
import sys,bpy
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'variant_palette_r113'));from helpers import neutral_copy,gild_copy,mask_copy
BLACK_LINEAR_DEPTH=.43

def team_depth_copy(source,black=False):
 m=neutral_copy(source);m.name='R114_'+('Black_' if black else 'Neutral_')+source.name
 if black and (source.get('team_colour') or source.get('team_color_region')):
  nt=m.node_tree;bs=next(x for x in nt.nodes if x.type=='BSDF_PRINCIPLED');socket=bs.inputs['Base Color'];links=list(socket.links)
  # Separate mask-only surface excludes fixed art. Mixed-pattern materials need
  # shader eligibility, not a blanket multiply of their white/gold decoration.
  eligibility=nt.nodes.get('Sprite_Team_Mask_R11')
  if eligibility is None:eligibility=next((x for x in nt.nodes if x.name.startswith('Sprite_Team_Mask_R')),None)
  if eligibility is not None:
   mix=nt.nodes.new('ShaderNodeMixRGB');mix.name='R114_Black_Only_Team_Depth';mix.blend_type='MULTIPLY';mix.inputs[2].default_value=(BLACK_LINEAR_DEPTH,)*3+(1,)
   nt.links.new(eligibility.outputs[0],mix.inputs[0])
  else:
   mix=nt.nodes.new('ShaderNodeMixRGB');mix.name='R114_Black_Only_Team_Depth';mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;mix.inputs[2].default_value=(BLACK_LINEAR_DEPTH,)*3+(1,)
  if links:nt.links.new(links[0].from_socket,mix.inputs[1])
  else:mix.inputs[1].default_value=socket.default_value
  nt.links.new(mix.outputs[0],socket)
 return m

def calibrated_gold(source,role):
 if role=='scale':return gild_copy(source) # Accepted scale gold appearance retained.
 m=gild_copy(source);m.name='R114_Gilded_'+role+'_'+source.name;nt=m.node_tree;bs=next(x for x in nt.nodes if x.type=='BSDF_PRINCIPLED');mix=bs.inputs['Base Color'].links[0].from_node
 if role=='lamellar':
  factor=mix.inputs[0]
  if factor.is_linked:
   old=factor.links[0].from_socket;boost=nt.nodes.new('ShaderNodeMath');boost.name='R114_Gold_Metal_Eligibility';boost.operation='MULTIPLY';boost.use_clamp=True;boost.inputs[1].default_value=2.5;nt.links.new(old,boost.inputs[0]);nt.links.new(boost.outputs[0],factor)
  elif factor.default_value>.1:factor.default_value=1
 elif role=='helmet':
  # Helmet's source has a different metallic fraction and darker gray texture.
  # A paler gold albedo and gentle luma lift align it with accepted scale gold.
  tint=mix.inputs[2].links[0].from_node;mono=tint.inputs[1].links[0].from_socket
  lift=nt.nodes.new('ShaderNodeMath');lift.name='R114_Helmet_Gold_Midtone';lift.operation='ADD';lift.inputs[1].default_value=.018;nt.links.new(mono,lift.inputs[0]);nt.links.new(lift.outputs[0],tint.inputs[1]);tint.inputs[2].default_value=(1.55,1.10,.47,1)
 return m

def yellow_white_paint(source):
 m=source.copy();m.name='R114_Yellow_White_Paint_'+source.name;nt=m.node_tree
 # Only explicitly gold-painted heraldry, not gold metal/buckles/rims.
 assert any(x in source.name.lower() for x in ['paint','pattern'])
 changed=[]
 def whiten(socket):
  original=socket.links[0].from_socket if socket.is_linked else None
  if original is None:
   rgb=nt.nodes.new('ShaderNodeRGB');rgb.outputs[0].default_value=socket.default_value;original=rgb.outputs[0]
  channels=nt.nodes.new('ShaderNodeSeparateColor');channels.mode='RGB';nt.links.new(original,channels.inputs[0])
  # Shader-local gold eligibility on the fixed artwork branch, never a rendered
  # image threshold/mask. Blue/white/black source detail and alpha stay native.
  def greater(a,b,factor):
   scale=nt.nodes.new('ShaderNodeMath');scale.operation='MULTIPLY';scale.inputs[1].default_value=factor;nt.links.new(b,scale.inputs[0])
   test=nt.nodes.new('ShaderNodeMath');test.operation='GREATER_THAN';nt.links.new(a,test.inputs[0]);nt.links.new(scale.outputs[0],test.inputs[1]);return test.outputs[0]
  red=greater(channels.outputs[0],channels.outputs[2],1.15);green=greater(channels.outputs[1],channels.outputs[2],1.10)
  key=nt.nodes.new('ShaderNodeMath');key.name='R114_Fixed_Gold_Pigment_Only';key.operation='MULTIPLY';nt.links.new(red,key.inputs[0]);nt.links.new(green,key.inputs[1])
  mono=nt.nodes.new('ShaderNodeRGBToBW');nt.links.new(original,mono.inputs[0]);lift=nt.nodes.new('ShaderNodeMath');lift.operation='MULTIPLY';lift.use_clamp=True;lift.inputs[1].default_value=2.6;nt.links.new(mono.outputs[0],lift.inputs[0])
  mix=nt.nodes.new('ShaderNodeMixRGB');mix.name='R114_Yellow_White_Fixed_Artwork';nt.links.new(key.outputs[0],mix.inputs[0]);nt.links.new(original,mix.inputs[1]);nt.links.new(lift.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],socket)
 fixed=nt.nodes.get('Fixed_pattern_over_team_field')
 if fixed and fixed.inputs[2].is_linked:
  whiten(fixed.inputs[2]);changed.append('Gold pigment in fixed texture artwork only; team/white/blue/alpha unchanged')
 else:
  for bs in [x for x in nt.nodes if x.type=='BSDF_PRINCIPLED']:
   whiten(bs.inputs['Base Color']);changed.append(bs.name+' fixed painted pigment')
 # The texture artwork's team/white eligibility and UVs remain unchanged.
 assert changed,('No explicit fixed gold-paint albedo control',source.name)
 m['R114_yellow_exception_controls']='; '.join(changed)
 return m

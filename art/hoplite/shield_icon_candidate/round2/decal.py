"""Direct downloaded-image projection: equal physical scale on X and Z."""
import bpy
MATERIAL='Hoplite_Shield_Downloaded_Gold_Chi_Rho'
IMAGE='Hoplite_Downloaded_Chi_Rho_Source'
CANVAS_M=.7
KEY_GREEN_LINEAR=(.025,.055)
def nodes(nt,image):
 uv=nt.nodes.new('ShaderNodeUVMap');uv.uv_map='UVMap'
 scale=nt.nodes.new('ShaderNodeVectorMath');scale.operation='MULTIPLY';scale.name='Uniform_Physical_Scale';scale.inputs[1].default_value=(1.23/CANVAS_M,1.107/CANVAS_M,1)
 offset=nt.nodes.new('ShaderNodeVectorMath');offset.operation='ADD';offset.inputs[1].default_value=(.5-.3075/CANVAS_M,.5-.5535/CANVAS_M,0)
 nt.links.new(uv.outputs['UV'],scale.inputs[0]);nt.links.new(scale.outputs[0],offset.inputs[0])
 tex=nt.nodes.new('ShaderNodeTexImage');tex.name='Downloaded_Chi_Rho_Original';tex.image=image;tex.extension='CLIP';nt.links.new(offset.outputs[0],tex.inputs['Vector'])
 split=nt.nodes.new('ShaderNodeSeparateColor');split.mode='RGB';nt.links.new(tex.outputs['Color'],split.inputs[0])
 key=nt.nodes.new('ShaderNodeMapRange');key.clamp=True;key.name='Red_Background_Shader_Key';key.inputs['From Min'].default_value=KEY_GREEN_LINEAR[0];key.inputs['From Max'].default_value=KEY_GREEN_LINEAR[1];nt.links.new(split.outputs['Green'],key.inputs['Value'])
 return tex.outputs['Color'],key.outputs['Result']

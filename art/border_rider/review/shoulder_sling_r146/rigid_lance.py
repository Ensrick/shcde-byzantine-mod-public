"""Pure Blender node attachment: rigid UV-preserving lance on a sampled guide.

Guide endpoints share the native upper-body clock. Their interpolated direction
is normalized by Align Euler to Vector; the actual mesh is never shape-blended.
No custom Python driver namespace or rider/horse mutation is required.
"""
import bpy,numpy as np
from mathutils import Matrix

def attach(lance,guide,local):
 lance.matrix_world=Matrix.Identity(4);lance.data.vertices.foreach_set('co',np.asarray(local,dtype=np.float32).ravel());lance.data.update()
 assert lance.data.shape_keys is None
 group=bpy.data.node_groups.new('R146_Rigid_Carry_From_Upper_Clock','GeometryNodeTree')
 group.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
 group.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
 nodes=group.nodes;links=group.links;inp=nodes.new('NodeGroupInput');out=nodes.new('NodeGroupOutput');position=nodes.new('GeometryNodeInputPosition');info=nodes.new('GeometryNodeObjectInfo');info.transform_space='ORIGINAL';info.inputs['Object'].default_value=guide
 sample=[]
 for index in (0,1):
  node=nodes.new('GeometryNodeSampleIndex');node.data_type='FLOAT_VECTOR';node.domain='POINT';node.inputs['Index'].default_value=index
  links.new(info.outputs['Geometry'],node.inputs['Geometry']);links.new(position.outputs['Position'],node.inputs['Value']);sample.append(node)
 delta=nodes.new('ShaderNodeVectorMath');delta.operation='SUBTRACT';links.new(sample[1].outputs['Value'],delta.inputs[0]);links.new(sample[0].outputs['Value'],delta.inputs[1])
 align=nodes.new('FunctionNodeAlignEulerToVector');align.axis='Z';align.pivot_axis='AUTO';align.inputs['Factor'].default_value=1.;links.new(delta.outputs['Vector'],align.inputs['Vector'])
 rotate=nodes.new('ShaderNodeVectorRotate');rotate.rotation_type='EULER_XYZ';links.new(position.outputs['Position'],rotate.inputs['Vector']);links.new(align.outputs['Rotation'],rotate.inputs['Rotation'])
 add=nodes.new('ShaderNodeVectorMath');add.operation='ADD';links.new(rotate.outputs['Vector'],add.inputs[0]);links.new(sample[0].outputs['Value'],add.inputs[1])
 setpos=nodes.new('GeometryNodeSetPosition');links.new(inp.outputs['Geometry'],setpos.inputs['Geometry']);links.new(add.outputs['Vector'],setpos.inputs['Position']);links.new(setpos.outputs['Geometry'],out.inputs['Geometry'])
 mod=lance.modifiers.new('R146_Rigid_Clock_Attachment','NODES');mod.node_group=group
 lance['R146_rigid_guide']=guide.name

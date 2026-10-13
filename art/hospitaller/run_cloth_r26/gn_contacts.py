"""Source-evaluated world geometry as unscaled, native collision inputs."""
import bpy


def create(source,collection,points,faces,outer=.003):
    mesh=bpy.data.meshes.new('R26 contact carrier '+source.name)
    mesh.from_pydata(points,[],faces)
    mesh.update()
    obj=bpy.data.objects.new('R26 | actual contact '+source.name,mesh)
    collection.objects.link(obj)
    obj.hide_render=True
    tree=bpy.data.node_groups.new('R26 | actual geometry '+source.name,'GeometryNodeTree')
    tree.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    tree.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    info=tree.nodes.new('GeometryNodeObjectInfo')
    info.transform_space='RELATIVE'
    info.inputs['Object'].default_value=source
    info.inputs['As Instance'].default_value=False
    group_input=tree.nodes.new('NodeGroupInput')
    position=tree.nodes.new('GeometryNodeInputPosition')
    index=tree.nodes.new('GeometryNodeInputIndex')
    sample=tree.nodes.new('GeometryNodeSampleIndex')
    sample.data_type='FLOAT_VECTOR'
    sample.domain='POINT'
    sample.clamp=False
    set_position=tree.nodes.new('GeometryNodeSetPosition')
    tree.links.new(info.outputs['Geometry'],sample.inputs['Geometry'])
    tree.links.new(position.outputs['Position'],sample.inputs['Value'])
    tree.links.new(index.outputs['Index'],sample.inputs['Index'])
    tree.links.new(group_input.outputs['Geometry'],set_position.inputs['Geometry'])
    tree.links.new(sample.outputs['Value'],set_position.inputs['Position'])
    output=tree.nodes.new('NodeGroupOutput')
    tree.links.new(set_position.outputs['Geometry'],output.inputs['Geometry'])
    mod=obj.modifiers.new('R26 | source geometry','NODES')
    mod.node_group=tree
    mod=obj.modifiers.new('R26 | actual surface collision','COLLISION')
    obj.collision.thickness_outer=outer
    obj.collision.thickness_inner=.003
    obj.collision.cloth_friction=.2
    obj.collision.use_culling=False
    obj.collision.use_normal=True
    return obj

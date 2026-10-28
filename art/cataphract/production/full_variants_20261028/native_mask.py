"""Preserve native Principled alpha as well as external transparent branches.

The historical R101 helper replaces Principled closures with opaque emission.
Here the original Alpha socket controls a transparent/emission mix in3D; no
mask is inferred from sprite RGB and no original shader graph is edited.
"""
import bpy
from materials import mask_copy
def copy_mask(source):
    m,route=mask_copy(source);nt=m.node_tree;wrapped=[]
    for original in [v for v in source.node_tree.nodes if v.type=='BSDF_PRINCIPLED']:
        current=nt.nodes[original.name];alpha=current.inputs['Alpha']
        if not alpha.is_linked and alpha.default_value>=.999999:continue
        targets=[l.to_socket for l in source.node_tree.links if l.from_socket==original.outputs['BSDF']]
        for target in targets:
            index=next(i for i,s in enumerate(target.node.inputs) if s==target)
            destination=nt.nodes[target.node.name].inputs[index];assert len(destination.links)==1
            replacement=destination.links[0].from_socket
            transparent=nt.nodes.new('ShaderNodeBsdfTransparent');mix=nt.nodes.new('ShaderNodeMixShader')
            if alpha.is_linked:nt.links.new(alpha.links[0].from_socket,mix.inputs[0])
            else:mix.inputs[0].default_value=alpha.default_value
            nt.links.new(transparent.outputs[0],mix.inputs[1]);nt.links.new(replacement,mix.inputs[2]);nt.links.new(mix.outputs[0],destination)
        wrapped.append(original.name)
    return m,{'eligibility':route,'principled_alpha_preserved':wrapped}

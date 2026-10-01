"""Paint artwork on the verified existing UV island, alpha excludes team tint."""
import bpy
MATERIAL='Hoplite_Shield_Reference_Pattern'
IMAGE='Hoplite_Shield_Reference_Artwork'
def nodes(nt,image):
    uv=nt.nodes.new('ShaderNodeUVMap');uv.uv_map='UVMap'
    tex=nt.nodes.new('ShaderNodeTexImage');tex.name='Reference_Vector_Artwork';tex.image=image;tex.extension='CLIP';nt.links.new(uv.outputs['UV'],tex.inputs['Vector'])
    return tex.outputs['Color'],tex.outputs['Alpha']

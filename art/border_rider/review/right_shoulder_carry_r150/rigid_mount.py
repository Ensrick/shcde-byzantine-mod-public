"""Normalize the lance about its support, not about its lower endpoint."""
import sys
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path.insert(0,str(R/'art/border_rider/review/shoulder_sling_r146'))
import rigid_lance

def attach(pole,guide,local,below):
    rigid_lance.attach(pole,guide,local)
    group=pole.modifiers[-1].node_group;nodes=group.nodes;links=group.links
    sample=next(n for n in nodes if n.bl_idname=='GeometryNodeSampleIndex' and n.inputs['Index'].default_value==0)
    delta=next(n for n in nodes if n.bl_idname=='ShaderNodeVectorMath' and n.operation=='SUBTRACT')
    add=next(n for n in nodes if n.bl_idname=='ShaderNodeVectorMath' and n.operation=='ADD')
    normal=nodes.new('ShaderNodeVectorMath');normal.operation='NORMALIZE';links.new(delta.outputs['Vector'],normal.inputs[0])
    scale=nodes.new('ShaderNodeVectorMath');scale.operation='SCALE';scale.inputs['Scale'].default_value=below;links.new(normal.outputs['Vector'],scale.inputs[0])
    bottom=nodes.new('ShaderNodeVectorMath');bottom.operation='SUBTRACT';links.new(sample.outputs['Value'],bottom.inputs[0]);links.new(scale.outputs['Vector'],bottom.inputs[1]);links.new(bottom.outputs['Vector'],add.inputs[1])
    pole['R150_support_centered']=True

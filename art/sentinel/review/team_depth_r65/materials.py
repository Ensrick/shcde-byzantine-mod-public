"""Persistent source-albedo depth, applied after existing team setup helpers."""
import json
from pathlib import Path
import bpy
HERE=Path(__file__).resolve().parent
CONFIG=json.loads((HERE/'material_depth.json').read_text())
def apply(materials=None):
    edits=[]
    for mat in materials if materials is not None else bpy.data.materials:
        if not mat.use_nodes:continue
        nt=mat.node_tree
        garments=[n for n in nt.nodes if n.get('team_preview')]
        for preview in garments:
            name='Team_Cloth_Depth_R65_'+preview.name
            assert name not in nt.nodes, 'Apply to protected source once, not an existing candidate'
            inlet=preview.inputs[1]
            assert len(inlet.links)==1
            source=inlet.links[0].from_socket
            mul=nt.nodes.new('ShaderNodeMixRGB');mul.name=name;mul.label='Team cloth source depth'
            mul.blend_type='MULTIPLY';mul.inputs[0].default_value=1
            factor=CONFIG['cloth_linear_factor'];mul.inputs[2].default_value=(factor,factor,factor,1)
            nt.links.new(source,mul.inputs[1]);nt.links.new(mul.outputs[0],inlet)
            edits.append({'material':mat.name,'region':'team cloth branch','linear_factor':factor,'node':name})
        field=nt.nodes.get('SHCDE_Team_Color')
        if field:
            name='Team_Shield_Depth_R65'
            assert name not in nt.nodes
            output=field.outputs[0];destinations=[l.to_socket for l in output.links]
            if not destinations:continue
            mul=nt.nodes.new('ShaderNodeMixRGB');mul.name=name;mul.label='Shield field source depth'
            mul.blend_type='MULTIPLY';mul.inputs[0].default_value=1
            factor=CONFIG['shield_linear_albedo']/CONFIG['original_shield_linear_albedo']
            mul.inputs[2].default_value=(factor,factor,factor,1)
            nt.links.new(output,mul.inputs[1])
            for socket in destinations:nt.links.new(mul.outputs[0],socket)
            edits.append({'material':mat.name,'region':'shield field before fixed motif mix','linear_factor':factor,'node':name})
    return edits

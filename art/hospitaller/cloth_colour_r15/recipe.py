"""Reversible, team-mask-only dye balance; never replace native palette RGB."""
import json
from pathlib import Path

import bpy

HERE=Path(__file__).resolve().parent
PALETTE=HERE.parents[1]/'sentinel/review/team_palette_r64/native_palette.json'
RED_GAIN=1.25
OUTER_GAIN=1.12


def linear(v):
    return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4


def profile(rgb):
    colours=json.loads(PALETTE.read_text())['colours']
    red=next(c['rgb'] for c in colours if c['index']==1)
    black=next(c['rgb'] for c in colours if c['index']==6)
    close=lambda a,b:max(abs(x-y) for x,y in zip(a,b))<1e-6
    return dict(red=close(rgb,red),black=close(rgb,black))


def layer(original,role,balance=True):
    assert original.get('r11_team_mask_node')
    mat=original.copy()
    mat.name='Foot R15 | '+role+' | '+original.name
    mat.use_fake_user=True
    nodes,links=mat.node_tree.nodes,mat.node_tree.links
    shader=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
    source=shader.inputs['Base Color'].links[0].from_socket
    mask=nodes[mat['r11_team_mask_node']].outputs[0]
    gain=nodes.new('ShaderNodeValue')
    gain.name='R15 | selected native dye gain'
    gain.outputs[0].default_value=RED_GAIN
    outer=nodes.new('ShaderNodeMath')
    outer.name='R15 | cloak mantle balance'
    outer.operation='MULTIPLY'
    links.new(gain.outputs[0],outer.inputs[0])
    outer.inputs[1].default_value=OUTER_GAIN if balance and role in ('cloak','mantle') else 1
    dye=nodes.new('ShaderNodeMixRGB')
    dye.name='R15 | linear dye layer'
    dye.blend_type='MULTIPLY'
    dye.inputs[0].default_value=1
    links.new(source,dye.inputs[1])
    links.new(outer.outputs[0],dye.inputs[2])
    masked=nodes.new('ShaderNodeMixRGB')
    masked.name='R15 | protected cross and noncloth'
    links.new(mask,masked.inputs[0])
    links.new(source,masked.inputs[1])
    links.new(dye.outputs[0],masked.inputs[2])
    links.new(masked.outputs[0],shader.inputs['Base Color'])
    mat['r15_original_material']=original.name
    mat['r15_role']=role
    mat['r15_balance']=balance
    return mat


def select(mat,rgb,baseline=False):
    p=profile(rgb)
    # The existing approved dye uses0.13 for black,0.32 for coloured teams.
    black=linear(.13)/linear(.32) if p['black'] else 1
    red=RED_GAIN if p['red'] and not baseline else 1
    mat.node_tree.nodes['R15 | selected native dye gain'].outputs[0].default_value=black*red
    mat.node_tree.nodes['R15 | cloak mantle balance'].inputs[1].default_value=(
        OUTER_GAIN if mat['r15_balance'] and mat['r15_role'] in ('cloak','mantle') and not baseline else 1)


def targets(scene):
    roles={'Foot R1 | body':'coat','R12 | frozen native mantle':'mantle',
        'R12 | frozen native cloak':'cloak','R9 board | templar_heater':'shield'}
    found={}
    for name,role in roles.items():
        obj=bpy.data.objects[name]
        for index,mat in enumerate(obj.data.materials):
            if mat and mat.get('r11_team_mask_node'):
                assert role=='shield' or mat.name.startswith('R16 clean cloth | hospitaller/white_on_team')
                found[name]=dict(role=role,slot=index,original=mat.name)
    assert set(found)==set(roles),found
    return found

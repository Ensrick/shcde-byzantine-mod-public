"""Opt-in 3D team dye for padded torso and patterned saddle blanket.

No texture baking, sprite painting, geometry edits or production integration.
Blanket ID is a shader mask, not a whole-material white Workbench override.
"""
from contextlib import contextmanager
import hashlib, json
import bpy, numpy as np

NEUTRAL = .34
TINT_NODE = 'BR_R29_Team_Tint'
FIELD_NODE = 'BR_R29_Blanket_Field'


def geometry_digest(obj):
    """Positions, topology, weights and UVs; material assignments excluded."""
    me = obj.data
    record = [
        [list(v.co) for v in me.vertices],
        [[(g.group, g.weight) for g in v.groups] for v in me.vertices],
        [list(p.vertices) for p in me.polygons],
        [[list(uv.uv) for uv in layer.data] for layer in me.uv_layers],
    ]
    return hashlib.sha256(json.dumps(record).encode()).hexdigest()


def install(stage, base):
    import warrior_textures_r4 as maps
    src = base.warrior._STATE['source']
    depth = base.warrior._STATE['depth']
    mail_i = next(i for i, m in enumerate(src.data.materials)
                  if m.name.split('.')[0] == 'Warrior_Mail')
    mail = src.data.materials[mail_i]
    torso = mail.copy()
    torso.name = 'BR_R29_Padded_Torso_Team'
    torso['team_colour'] = True
    torso['br_r29_region'] = 'padded_torso'
    nt = torso.node_tree
    bs = nt.nodes.get('Principled BSDF')
    shade = bs.inputs['Base Color'].links[0].from_node
    assert shade.type == 'MIX_RGB' and shade.blend_type == 'MULTIPLY'
    assert np.allclose(list(shade.inputs[1].default_value), (.11, .052, .024, 1))
    tint = nt.nodes.new('ShaderNodeRGB'); tint.name = TINT_NODE
    scale = NEUTRAL / base.cs.TEAM_BASE
    dyed = maps._mix(nt, tint.outputs[0], (scale, scale, scale, 1.))
    nt.links.new(dyed, shade.inputs[1])

    targets = [(src, np.arange(len(src.data.vertices))),
               (base.warrior._STATE['display'], np.arange(len(depth)))]
    targets += [(obj, ids) for obj, ids in base.warrior._STATE['parts'].values()]
    selected = {}
    for obj, ids in targets:
        index = len(obj.data.materials)
        obj.data.materials.append(torso)
        faces = [p for p in obj.data.polygons if p.material_index == mail_i
                 and max(depth[ids[v]] for v in p.vertices) < 1e-6]
        selected[obj.name] = [p.index for p in faces]
        for p in faces:
            p.material_index = index
    assert selected[src.name] and selected[base.warrior._STATE['display'].name]
    assert sum(len(selected[obj.name]) for obj, _ in base.warrior._STATE['parts'].values()) == len(selected[src.name])

    tack = stage.kit['tack']
    blanket_i = next(i for i, m in enumerate(tack.data.materials)
                     if m and m.name == 'BR_R11_TrouserPattern_Blanket')
    blanket = tack.data.materials[blanket_i].copy()
    blanket.name = 'BR_R29_Pattern_Blanket_Team'
    blanket['team_colour'] = True
    blanket['br_r29_region'] = 'blanket_green_field'
    blanket['team_colour_mask_node'] = FIELD_NODE
    blanket['team_colour_mask_socket'] = 0
    nt = blanket.node_tree
    image = nt.nodes['Warrior_Original_base']
    channels = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(image.outputs['Color'], channels.inputs['Color'])
    # In linear space, original green B/G is about .1; cream/gold is about .58.
    # Retain intermediate edge coverage instead of a binary painted mask.
    ratio = maps._math(nt, 'DIVIDE', channels.outputs['Blue'],
                       maps._math(nt, 'MAXIMUM', channels.outputs['Green'], 1e-6))
    field = maps._math(nt, 'MINIMUM', 1., maps._math(nt, 'MAXIMUM', 0.,
            maps._math(nt, 'DIVIDE', maps._math(nt, 'SUBTRACT', .45, ratio), .17)))
    field.node.name = FIELD_NODE
    gray = nt.nodes.new('ShaderNodeRGBToBW')
    nt.links.new(image.outputs['Color'], gray.inputs['Color'])
    tint = nt.nodes.new('ShaderNodeRGB'); tint.name = TINT_NODE
    dyed = maps._mix(nt, tint.outputs[0],
                    maps._math(nt, 'MULTIPLY', gray.outputs[0], NEUTRAL / .075 / base.cs.TEAM_BASE))
    color = maps._mix(nt, image.outputs['Color'], dyed, field, kind='MIX')
    bs = nt.nodes.get('Principled BSDF')
    ao = bs.inputs['Base Color'].links[0].from_node
    assert ao.type == 'MIX_RGB' and ao.blend_type == 'MULTIPLY'
    assert ao.inputs[1].links[0].from_node.name == image.name
    nt.links.new(color, ao.inputs[1])
    tack.data.materials[blanket_i] = blanket
    counts = {'torso_faces': len(selected[src.name]),
              'blanket_faces': sum(p.material_index == blanket_i for p in tack.data.polygons)}
    assert counts['torso_faces'] > 0 and counts['blanket_faces'] > 0
    return {'materials': (torso, blanket), 'torso_faces': selected,
            'counts': counts, 'blanket_slot': blanket_i,
            'mask_rule': 'linear original albedo B/G: 1 at <=.28, 0 at >=.45, linear edge coverage',
            'neutral_albedo': NEUTRAL, 'source_maps': [n.image.filepath for n in nt.nodes if n.type == 'TEX_IMAGE']}


def tint(state, base, team):
    """Match the existing cloth palette; preserve all texture/quilt modulation."""
    base.rr.tint_all(team)
    rgb = base.cs.tint_of(team)
    for mat in state['materials']:
        mat.node_tree.nodes[TINT_NODE].outputs[0].default_value = (*rgb, 1.)


@contextmanager
def new_region_mask():
    """Cycles emission ID for ONLY R29 additions; reusable for atlas merging.

    Existing team cloth must still use the exporter's existing mask pass. Never
    treat the entire blanket as white: that would recolor its cream/gold pattern.
    """
    saved = []
    try:
        for mat in bpy.data.materials:
            if not mat.use_nodes:
                continue
            nt = mat.node_tree
            for output in [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL']:
                previous = [(l.from_socket, l.to_socket) for l in output.inputs['Surface'].links]
                emission = nt.nodes.new('ShaderNodeEmission')
                region = mat.get('br_r29_region')
                if region == 'blanket_green_field':
                    nt.links.new(nt.nodes[FIELD_NODE].outputs[0], emission.inputs['Color'])
                else:
                    value = 1. if region == 'padded_torso' else 0.
                    emission.inputs['Color'].default_value = (value, value, value, 1.)
                nt.links.new(emission.outputs[0], output.inputs['Surface'])
                saved.append((nt, emission, output, previous))
        yield
    finally:
        for nt, emission, output, previous in saved:
            nt.nodes.remove(emission)
            for a, b in previous:
                nt.links.new(a, b)

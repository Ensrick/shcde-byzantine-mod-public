"""Material-bank choices use fabric-bound glyphs and the native pixel tint."""
import bpy
import numpy as np
_spans = {}


def linear(v):
    return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4


def math(nodes, links, operation, a, b=None):
    n = nodes.new('ShaderNodeMath')
    n.operation = operation
    for i, value in enumerate((a, b)):
        if value is None:
            continue
        if hasattr(value, 'node'):
            links.new(value, n.inputs[i])
        else:
            n.inputs[i].default_value = value
    return n.outputs[0]


def mix(nodes, links, factor, a, b, blend='MIX'):
    n = nodes.new('ShaderNodeMixRGB')
    n.blend_type = blend
    for socket, value in zip(n.inputs, (factor, a, b)):
        if hasattr(value, 'node'):
            links.new(value, socket)
        elif isinstance(value, (int, float)):
            socket.default_value = value
        else:
            socket.default_value = tuple(value)
    return n.outputs[0]


def span(image):
    key = image.as_pointer()
    if key in _spans:
        return _spans[key]
    p = np.array(image.pixels[:], np.float32).reshape(image.size[1], image.size[0], 4)
    y, x = np.where(p[:, :, :3].max(2) > .5)
    assert len(x)
    result = max((int(x.max()) - int(x.min()) + 1) / image.size[0],
                 (int(y.max()) - int(y.min()) + 1) / image.size[1])
    _spans[key] = result
    return result


def replace_glyph(mat, image):
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    count = 0
    for n in list(nodes):
        if n.type != 'TEX_IMAGE' or not n.image or 'Cross_of_the_Knights_Hospitaller' not in n.image.name:
            continue
        ratio = span(image) / span(n.image)
        vector = n.inputs['Vector'].links[0].from_socket
        subtract = nodes.new('ShaderNodeVectorMath')
        subtract.operation = 'SUBTRACT'
        subtract.inputs[1].default_value = (.5, .5, 0)
        links.new(vector, subtract.inputs[0])
        scale = nodes.new('ShaderNodeVectorMath')
        scale.operation = 'SCALE'
        scale.inputs['Scale'].default_value = ratio
        links.new(subtract.outputs[0], scale.inputs[0])
        add = nodes.new('ShaderNodeVectorMath')
        add.operation = 'ADD'
        add.inputs[1].default_value = (.5, .5, 0)
        links.new(scale.outputs[0], add.inputs[0])
        links.new(add.outputs[0], n.inputs['Vector'])
        n.image = image
        count += 1
    return count


def quarter(nodes, links):
    uv = nodes.new('ShaderNodeUVMap')
    uv.uv_map = 'Jerusalem quarter UV'
    sep = nodes.new('ShaderNodeSeparateXYZ')
    links.new(uv.outputs[0], sep.inputs[0])
    a = math(nodes, links, 'GREATER_THAN', sep.outputs['X'], .5)
    b = math(nodes, links, 'GREATER_THAN', sep.outputs['Y'], .5)
    return math(nodes, links, 'COMPARE', a, b)


def team_field(nodes, links, pattern, glyph):
    if pattern == 'white_on_team':
        return math(nodes, links, 'SUBTRACT', 1, glyph)
    if pattern == 'team_on_white':
        return glyph
    if pattern != 'quartered':
        raise ValueError(pattern)
    q = quarter(nodes, links)
    return math(nodes, links, 'ADD',
                math(nodes, links, 'MULTIPLY', q, math(nodes, links, 'SUBTRACT', 1, glyph)),
                math(nodes, links, 'MULTIPLY', math(nodes, links, 'SUBTRACT', 1, q), glyph))


def mask_node(mat, signal):
    n = mat.node_tree.nodes.new('ShaderNodeMath')
    n.name = 'R12 native team coverage'
    n.operation = 'MULTIPLY'
    n.use_clamp = True
    n.inputs[1].default_value = 1
    if hasattr(signal, 'node'):
        mat.node_tree.links.new(signal, n.inputs[0])
    else:
        n.inputs[0].default_value = signal
    mat['r11_team_mask_node'] = n.name
    mat['r12_mask_node'] = n.name


def rider(base, cross, pattern, glyph, neutral=.32):
    mat = base.copy()
    mat.name = 'R12 rider | ' + base.name.split('|')[-1].strip() + ' | ' + cross + ' | ' + pattern
    if 'mantle' in base.name.lower() and pattern == 'quartered':
        pattern = 'white_on_team'
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    old = shader.inputs['Base Color'].links[0].from_node
    diffuse = nodes['Image Texture'].outputs['Color']
    cloth = next(n.outputs['Color'] for n in nodes if n.type == 'TEX_IMAGE' and n.image
                 and 'cloth UV mask candidate' in n.image.name)
    replace_glyph(mat, glyph)
    black = 'black' in base.name
    previous = .13 if black else .26
    neutral = .13 if black else neutral
    dark = mix(nodes, links, 1, diffuse, (linear(neutral) / linear(previous),) * 3 + (1,), 'MULTIPLY')
    white = mix(nodes, links, 1, diffuse, (linear(.72) / linear(previous),) * 3 + (1,), 'MULTIPLY')
    white.node.use_clamp = True
    if old.type == 'MIX_RGB':
        glyph_mask = old.inputs[0].links[0].from_socket
        pigment = tuple(old.inputs[2].default_value)
        if pattern == 'white_on_team':
            cloth_color = dark
            print_color = pigment
        elif pattern == 'team_on_white':
            cloth_color = white
            print_color = (linear(neutral),) * 3 + (1,)
        else:
            q = quarter(nodes, links)
            cloth_color = mix(nodes, links, q, white, dark)
            print_color = mix(nodes, links, q, (linear(neutral),) * 3 + (1,), pigment)
        surface = mix(nodes, links, cloth, diffuse, cloth_color)
        color = mix(nodes, links, math(nodes, links, 'MULTIPLY', glyph_mask, cloth), surface, print_color)
        coverage = math(nodes, links, 'MULTIPLY', cloth, team_field(nodes, links, pattern, glyph_mask))
    else:
        # The cape stays solid, matching the mantle's field rather than quartering.
        color = mix(nodes, links, cloth, diffuse, white if pattern == 'team_on_white' else dark)
        coverage = 0 if pattern == 'team_on_white' else cloth
    links.new(color, shader.inputs['Base Color'])
    mask_node(mat, coverage)
    return mat


def kit(base, cross, pattern, glyph, neutral=.32):
    mat = base.copy()
    mat.name = 'R12 kit | ' + cross + ' | ' + pattern
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    replace_glyph(mat, glyph)
    shader = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    old = shader.inputs['Base Color'].links[0].from_node
    g = old.inputs[0].links[0].from_socket
    field = team_field(nodes, links, pattern, g)
    color = mix(nodes, links, field, (.8, .8, .8, 1), (linear(neutral),) * 3 + (1,))
    links.new(color, shader.inputs['Base Color'])
    mask_node(mat, field)
    return mat


def plain(base, pattern, neutral=.32):
    mat = base.copy()
    mat.name = 'R12 plain | ' + pattern
    shader = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    white = pattern == 'team_on_white'
    for link in list(shader.inputs['Base Color'].links):
        mat.node_tree.links.remove(link)
    shader.inputs['Base Color'].default_value = (.8, .8, .8, 1) if white else (linear(neutral),) * 3 + (1,)
    mask_node(mat, 0 if white else 1)
    return mat


def select(scene, cross, pattern, shield='kite', finish='steel', ornaments=False):
    import json
    bank = json.loads(scene['r12_bank'])
    key = cross + '/' + pattern
    if key not in bank['patterns'] or shield not in bank['shields'] or finish not in bank['helmet_finish'] or type(ornaments) is not bool:
        raise ValueError('Unknown cosmetic selection')
    for name, slots in bank['patterns'][key].items():
        obj = bpy.data.objects[name]
        for index, material in slots.items():
            obj.data.materials[int(index)] = bpy.data.materials[material]
    for shape, name in bank['shields'].items():
        obj = bpy.data.objects[name]
        obj.hide_render = shape != shield
    if shield != 'kite':
        obj = bpy.data.objects[bank['shields'][shield]]
        obj.data.materials[bank['shield_paint_slots'][shield]] = bpy.data.materials[bank['kit'][key]]
    bpy.data.objects[bank['helmet']].data.materials[0] = bpy.data.materials[bank['helmet_finish'][finish]]
    for name in bank['clasps']:
        bpy.data.objects[name].data.materials[0] = bpy.data.materials[bank['fitting_finish'][finish]]
    for name in bank['ornaments']:
        obj = bpy.data.objects[name]
        obj.hide_render = not ornaments
        obj.data.materials[0] = bpy.data.materials[bank['fitting_finish'][finish]]
    scene['r12_selection'] = json.dumps(dict(cross=cross, pattern=pattern, shield=shield, finish=finish, ornaments=ornaments))
    bpy.context.view_layer.update()

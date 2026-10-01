"""Opt-in original Warrior PBR maps on retained UVs; no mesh/rig edits or saves."""
import hashlib
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parents[3] / 'border_rider_warrior' / '_source' / 'textures' / 'Textures' / 'Warrior' / '4K'
FILES = {'base': ROOT / 'WarriorbaseColor.png', 'normal': ROOT / 'WarriorNORMAL.png',
         'rmao': ROOT / 'WarriorbaseRMAO.png'}

def _math(nt, op, a, b):
    node = nt.nodes.new('ShaderNodeMath')
    node.operation = op
    for i, value in enumerate((a, b)):
        if isinstance(value, (float, int)):
            node.inputs[i].default_value = value
        else:
            nt.links.new(value, node.inputs[i])
    return node.outputs[0]

def _mix(nt, a, b, fac=1.0, kind='MULTIPLY'):
    node = nt.nodes.new('ShaderNodeMixRGB')
    node.blend_type = kind
    node.inputs[0].default_value = fac if isinstance(fac, (float, int)) else 0
    if not isinstance(fac, (float, int)):
        nt.links.new(fac, node.inputs[0])
    for i, value in enumerate((a, b), 1):
        if isinstance(value, tuple):
            node.inputs[i].default_value = value
        else:
            nt.links.new(value, node.inputs[i])
    return node.outputs[0]

def apply(warrior):
    """All source maps original; team red cloth recolored in the 3D shader only."""
    obj = warrior._STATE['source']
    uv = obj.data.uv_layers.get('UVMap')
    assert uv and len(uv.data) > 0, 'Missing retained original UVs'
    images = {}
    for kind, path in FILES.items():
        assert path.is_file(), f'Missing original map: {path}'
        images[kind] = bpy.data.images.load(str(path), check_existing=True)
        images[kind].colorspace_settings.name = 'sRGB' if kind == 'base' else 'Non-Color'
    report = []
    for mat in obj.data.materials:
        assert mat and mat.use_nodes
        if mat.get('warrior_original_maps'):
            continue
        nt = mat.node_tree
        bsdf = nt.nodes.get('Principled BSDF')
        assert bsdf
        textures = {}
        for kind, im in images.items():
            tex = nt.nodes.new('ShaderNodeTexImage')
            tex.name = 'Warrior_Original_' + kind
            tex.image = im
            textures[kind] = tex
        packed = nt.nodes.new('ShaderNodeSeparateColor')
        nt.links.new(textures['rmao'].outputs['Color'], packed.inputs['Color'])
        # RMAO: R roughness, G metalness, B baked ambient occlusion.
        nt.links.new(packed.outputs['Red'], bsdf.inputs['Roughness'])
        nt.links.new(packed.outputs['Green'], bsdf.inputs['Metallic'])
        normal = nt.nodes.new('ShaderNodeNormalMap')
        normal.uv_map = 'UVMap'
        nt.links.new(textures['normal'].outputs['Color'], normal.inputs['Color'])
        nt.links.new(normal.outputs['Normal'], bsdf.inputs['Normal'])
        base = textures['base'].outputs['Color']
        role = mat.name.split('.')[0].split('_', 1)[-1].lower()
        if mat.get('team_colour'):
            channels = nt.nodes.new('ShaderNodeSeparateColor')
            nt.links.new(base, channels.inputs['Color'])
            r, g, b = [channels.outputs[c] for c in ('Red','Green','Blue')]
            red_mask = _math(nt, 'MULTIPLY',
                _math(nt, 'GREATER_THAN', r, _math(nt,'MULTIPLY',g,3.0)),
                _math(nt, 'GREATER_THAN', r, _math(nt,'MULTIPLY',b,4.0)))
            tint = nt.nodes.new('ShaderNodeRGB')
            tint.name = 'Warrior_Team_Tint'
            tint.outputs[0].default_value = mat.diffuse_color
            level = _math(nt, 'MINIMUM', _math(nt,'MULTIPLY',r,1.5), 1.0)
            dyed = _mix(nt, tint.outputs[0], level)
            # Leave original gold hem and motif pixels intact.
            base = _mix(nt, base, dyed, red_mask, kind='MIX')
        elif role == 'beard':
            gray = nt.nodes.new('ShaderNodeRGBToBW')
            nt.links.new(base, gray.inputs['Color'])
            base = _mix(nt, tuple(bsdf.inputs['Base Color'].default_value),
                        _math(nt, 'MULTIPLY', gray.outputs[0], 2.0))
        base = _mix(nt, base, packed.outputs['Blue'])
        nt.links.new(base, bsdf.inputs['Base Color'])
        mat['warrior_original_maps'] = True
        report.append({'material': mat.name, 'role': role, 'team': bool(mat.get('team_colour'))})
    original_tint = warrior.tint
    def tint_with_maps(team):
        original_tint(team)
        import chi_rho_shield as cs
        rgb = cs.tint_of(team)
        for mat in warrior.team_materials():
            node = mat.node_tree.nodes.get('Warrior_Team_Tint')
            if node:
                node.outputs[0].default_value = (*rgb, 1.0)
    warrior.tint = tint_with_maps
    return {'materials': report, 'uv_loop_count': len(uv.data),
            'maps': {k: {'file': str(p), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest(),
                         'size': list(images[k].size), 'color_space': images[k].colorspace_settings.name}
                     for k,p in FILES.items()},
            'channel_interpretation': 'RMAO=roughness/metallic/AO; tangent normal uses Blender/OpenGL convention'}

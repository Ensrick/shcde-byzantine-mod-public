"""Restore original Hospitaller materials on copies of the protected R10 kit."""
import hashlib
import json
import sys
from pathlib import Path
import bpy
import numpy as np

here = Path(__file__).resolve().parent
cfg = json.loads((here / 'settings.json').read_text())
source, donor, palette, out = map(Path, sys.argv[sys.argv.index('--') + 1:][:4])
team = sys.argv[sys.argv.index('--') + 5]
spec = cfg['teams'][team]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(source) == cfg['source_sha256']
assert sha(donor) == spec['donor_sha256']
assert sha(palette) == cfg['palette_sha256']
rgb = next(p['rgb'] for p in json.loads(palette.read_text())['colours'] if p['index'] == spec['index'])
out.mkdir(parents=True, exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(source))
names = list(cfg['rider_materials'].values())
with bpy.data.libraries.load(str(donor), link=False) as (available, appended):
    assert all(n in available.materials for n in names)
    appended.materials = names
donors = dict(zip(cfg['rider_materials'], appended.materials))
glyph = next(n.image for n in appended.materials[0].node_tree.nodes
             if n.type == 'TEX_IMAGE' and n.image and 'Cross_of_the_Knights_Hospitaller' in n.image.name)

def glyph_span(image):
    pixels = np.array(image.pixels[:], np.float32).reshape(image.size[1], image.size[0], 4)
    ys, xs = np.where(pixels[:, :, :3].max(2) > .5)
    assert len(xs)
    return max((int(xs.max()) - int(xs.min()) + 1) / image.size[0],
               (int(ys.max()) - int(ys.min()) + 1) / image.size[1])

old_kit = bpy.data.objects['Crusader R10 | front cloth equal larger print'].data.materials[0]
old_glyph = next(n.image for n in old_kit.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image)
uv_ratio = glyph_span(glyph) / glyph_span(old_glyph)
linear = lambda value: value / 12.92 if value <= .04045 else ((value + .055) / 1.055) ** 2.4
neutral = linear(spec['neutral_base_srgb'])
kit = old_kit.copy()
kit.name = 'R11 original Hospitaller cross | neutral ' + team + ' barding'
nodes, links = kit.node_tree.nodes, kit.node_tree.links
cross = next(n for n in nodes if n.type == 'TEX_IMAGE' and n.image)
cross.image = glyph
shader = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
paint = shader.inputs['Base Color'].links[0].from_node
assert paint.type == 'MIX_RGB' and not paint.inputs[1].is_linked and not paint.inputs[2].is_linked
paint.inputs[1].default_value = (neutral, neutral, neutral, 1)
paint.inputs[2].default_value = (.8, .8, .8, 1)
coverage = nodes.new('ShaderNodeMath')
coverage.name = 'R11 native team coverage'
coverage.operation = 'SUBTRACT'
coverage.use_clamp = True
coverage.inputs[0].default_value = 1
links.new(cross.outputs['Color'], coverage.inputs[1])
kit['r11_team_mask_node'] = coverage.name

copies = []
for name, new_name in cfg['copies'].items():
    old = bpy.data.objects[name]
    assert not old.hide_render
    obj = old.copy()
    obj.data = old.data.copy()
    obj.name = new_name
    bpy.context.scene.collection.objects.link(obj)
    obj.hide_render = obj.hide_viewport = False
    obj.hide_set(False)
    old.hide_render = old.hide_viewport = True
    if name in donors:
        material = donors[name].copy()
        material.name = 'R11 original Hospitaller ' + team + ' | ' + name
        nodes, links = material.node_tree.nodes, material.node_tree.links
        uv = nodes.new('ShaderNodeUVMap')
        uv.uv_map = obj.data.uv_layers[0].name
        for node in nodes:
            if node.type == 'TEX_IMAGE' and not node.inputs['Vector'].is_linked:
                links.new(uv.outputs[0], node.inputs['Vector'])
            elif node.type == 'NORMAL_MAP' and not node.uv_map:
                node.uv_map = uv.uv_map
        reflectance = nodes['R4 common cloth reflectance (garment mask only)']
        signal = reflectance.inputs[0].links[0].from_socket
        mask = nodes.new('ShaderNodeMath')
        mask.name = 'R11 native team coverage'
        mask.operation = 'MULTIPLY'
        mask.use_clamp = True
        mask.inputs[1].default_value = 1
        links.new(signal, mask.inputs[0])
        material['r11_team_mask_node'] = mask.name
        obj.data.materials[0] = material
    elif old_kit in obj.data.materials[:]:
        for index, material in enumerate(obj.data.materials):
            if material == old_kit:
                obj.data.materials[index] = kit
        uv = obj.data.uv_layers['Emblem UV']
        for item in uv.data:
            # Back-wrap sentinel UVs must stay outside the original packed glyph.
            if tuple(item.uv) != (-2.0, -2.0):
                item.uv = (.5 + (item.uv.x - .5) * uv_ratio,
                           .5 + (item.uv.y - .5) * uv_ratio)
    else:
        assert name in {'Crusader R5 | plain head cloth hood', 'Crusader R5 | neck seam turned lips'}
        material = obj.data.materials[0].copy()
        material.name = 'R11 plain neutral ' + team + ' | ' + name
        nodes, links = material.node_tree.nodes, material.node_tree.links
        shader = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
        for link in list(shader.inputs['Base Color'].links):
            links.remove(link)
        shader.inputs['Base Color'].default_value = (neutral, neutral, neutral, 1)
        mask = nodes.new('ShaderNodeValue')
        mask.name = 'R11 native team coverage'
        mask.outputs[0].default_value = 1
        material['r11_team_mask_node'] = mask.name
        obj.data.materials[0] = material
    copies.append({'source': name, 'candidate': obj.name, 'points': len(obj.data.vertices)})

scene = bpy.context.scene
scene['r11_native_rgb'] = rgb
scene['r11_native_team_index'] = spec['index']
scene['r11_neutral_base_srgb'] = spec['neutral_base_srgb']
scene['r11_contract'] = 'Render neutral Cycles beauty plus garment-only mask, then apply original native RGB pixel multiplication'
bpy.context.view_layer.update()
path = out / ('hospitaller_' + team + '_current_barding_r11.blend')
bpy.ops.wm.save_as_mainfile(filepath=str(path))
receipt = {'state': 'PROPOSED', 'source_sha256': sha(source), 'donor_sha256': sha(donor),
           'palette_sha256': sha(palette), 'candidate_sha256': sha(path), 'team': team,
           'native_index': spec['index'], 'native_rgb': rgb, 'neutral_base_srgb': spec['neutral_base_srgb'],
           'copies': copies, 'glyph_span_uv': glyph_span(glyph), 'emblem_uv_ratio': uv_ratio,
           'visible_cross_width_m': .36,
           'render_contract': scene['r11_contract']}
(out / 'build_receipt.json').write_text(json.dumps(receipt, indent=2))
assert sha(source) == cfg['source_sha256'] and sha(donor) == spec['donor_sha256']
print('R11 BUILT', team, flush=True)

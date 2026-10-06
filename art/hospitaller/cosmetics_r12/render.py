"""Static option review through the inherited Cycles/native-tint render path."""
import hashlib
import json
import math
import sys
from pathlib import Path
import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import appearance

source, out = [Path(p).resolve() for p in sys.argv[sys.argv.index('--') + 1:][:2]]
mode = sys.argv[sys.argv.index('--') + 3]
device_type = sys.argv[sys.argv.index('--') + 4] if len(sys.argv) > sys.argv.index('--') + 4 else 'GPU'
out.mkdir(parents=True, exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(source))
scene = bpy.context.scene
for obj in scene.objects:
    obj.hide_viewport = False
    obj.hide_set(False)
assert device_type in ('GPU', 'CPU')
if device_type == 'GPU':
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'CUDA'
    prefs.get_devices()
    for device in prefs.devices:
        device.use = device.type == 'CUDA'
scene.cycles.device = device_type
scene.cycles.samples = 32
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.dither_intensity = 0
assert scene.render.engine == 'CYCLES'
assert scene.view_settings.view_transform == 'Standard'
assert scene.view_settings.look == 'None'
assert scene.view_settings.exposure == 0

views = {
    'mounted': (.72, (0, -.2, 1.4), 3.15, 18, (850, 850), False),
    'side': (math.pi / 2, (0, -.35, 1.02), 2.45, 8, (850, 850), True),
    'shield_front': (.72, (.33, -.08, 1.62), 1.35, 12, (850, 850), False),
    'shield_back': (-1.7, (.33, -.08, 1.62), 1.35, 12, (850, 850), False),
    'helm': (.18, (0, -.04, 2.22), .7, 0, (850, 850), False),
    'neck': (1.35, (0, -1.03, 1.48), 1.02, 5, (850, 850), True),
    'rider': (-.22, (0, -.02, 1.88), 1.45, 8, (850, 850), False),
}
base_visibility = {o.name: o.hide_render for o in scene.objects}
jobs = []
if mode in ('smoke', 'matrix', 'brightness'):
    crosses = ('hospitaller', 'templar', 'jerusalem') if mode == 'matrix' else ('hospitaller',)
    patterns = ('white_on_team', 'team_on_white', 'quartered') if mode != 'brightness' else ('white_on_team',)
    for cross in crosses:
        for pattern in patterns:
            for view in ('mounted', 'side'):
                jobs.append((cross + '_' + pattern + '_' + view, cross, pattern, 'kite', 'steel', False, view))
elif mode == 'details':
    for shield in ('kite', 'heater', 'cataphract_kite_no_boss'):
        for view in ('shield_front', 'shield_back', 'mounted'):
            jobs.append((shield + '_' + view, 'hospitaller', 'white_on_team', shield, 'steel', False, view))
    for finish in ('steel', 'gold'):
        for view in ('helm', 'neck', 'mounted'):
            jobs.append((finish + '_' + view, 'hospitaller', 'white_on_team', 'heater', finish, True, view))
elif mode == 'riders':
    for cross in ('hospitaller', 'templar', 'jerusalem'):
        for pattern in ('white_on_team', 'team_on_white', 'quartered'):
            jobs.append((cross + '_' + pattern + '_rider', cross, pattern, 'kite', 'steel', False, 'rider'))
else:
    raise ValueError(mode)


def draw(name, view, stage, visibility):
    angle, target, scale, elevation, size, construction = views[view]
    for obj in scene.objects:
        obj.hide_render = visibility[obj.name]
        if view in ('helm', 'rider') and obj.name in json.loads(scene['r12_bank'])['shields'].values():
            obj.hide_render = True
        if view == 'rider' and 'lance' in obj.name.lower():
            obj.hide_render = True
        if construction and obj.type == 'MESH' and (
            obj.name in {'Body', 'Helmet', 'Shield', 'Belt_Buckle'}
            or 'Hospitaller' in obj.name or 'lance' in obj.name.lower()
            or obj.name.startswith('R12 | rider') or obj.name.startswith('R12 | shoulder')
            or obj.name.startswith('R12 | back') or 'shield' in obj.name.lower()
            or obj.name == json.loads(scene['r12_bank'])['helmet']):
            obj.hide_render = True
    target = Vector(target)
    direction = Vector((math.sin(angle), -math.cos(angle), math.tan(math.radians(elevation)))).normalized()
    scene.camera.location = target + direction * 16
    scene.camera.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
    scene.camera.data.ortho_scale = scale
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.filepath = str(out / (stage + '_' + name + '.png'))
    bpy.ops.render.render(write_still=True)


for name, cross, pattern, shield, finish, ornaments, view in jobs:
    for obj in scene.objects:
        obj.hide_render = base_visibility[obj.name]
    appearance.select(scene, cross, pattern, shield, finish, ornaments)
    visibility = {o.name: o.hide_render for o in scene.objects}
    draw(name, view, 'neutral', visibility)
    saved = []
    for material in bpy.data.materials:
        if not material.use_nodes:
            continue
        nodes, links = material.node_tree.nodes, material.node_tree.links
        output = next((n for n in nodes if n.type == 'OUTPUT_MATERIAL'), None)
        if not output or not output.inputs['Surface'].is_linked:
            continue
        original = output.inputs['Surface'].links[0].from_socket
        emission = nodes.new('ShaderNodeEmission')
        emission.inputs['Color'].default_value = (0, 0, 0, 1)
        if material.get('r11_team_mask_node'):
            links.new(nodes[material['r11_team_mask_node']].outputs[0], emission.inputs['Color'])
        links.new(emission.outputs[0], output.inputs['Surface'])
        saved.append((material, output, original, emission))
    draw(name, view, 'mask', visibility)
    for material, output, original, emission in saved:
        material.node_tree.links.new(original, output.inputs['Surface'])
        material.node_tree.nodes.remove(emission)

receipt = {'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(), 'mode': mode,
           'engine': 'CYCLES', 'device': device_type, 'samples': scene.cycles.samples, 'inherited_lighting': True,
           'view_transform': scene.view_settings.view_transform, 'look': scene.view_settings.look,
           'exposure': scene.view_settings.exposure, 'paired_jobs': len(jobs),
           'jobs': jobs, 'camera_views': views, 'state': 'PROPOSED'}
(out / 'render_receipt.json').write_text(json.dumps(receipt, indent=2))
print(json.dumps({'paired_jobs': len(jobs), 'mode': mode}), flush=True)

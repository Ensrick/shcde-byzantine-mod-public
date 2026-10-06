"""Paired Cycles beauties and cloth-only masks for the established native tint."""
import math
import sys
from pathlib import Path
import bpy
from mathutils import Vector

source, out = map(Path, sys.argv[sys.argv.index('--') + 1:][:2])
out.mkdir(parents=True, exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(source))
scene = bpy.context.scene
visibility = {o.name: o.hide_render for o in scene.objects}
for obj in scene.objects:
    if not obj.hide_render:
        obj.hide_viewport = False
        obj.hide_set(False)
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'CUDA'
prefs.get_devices()
for device in prefs.devices:
    device.use = device.type == 'CUDA'
scene.cycles.device = 'GPU'
scene.cycles.samples = 64
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.dither_intensity = 0
views = [
    ('mounted_quarter', .72, (0, -.25, 1.85), 4.5, 30, (1000, 900), False),
    ('mounted_opposite', -.72, (0, -.25, 1.85), 4.5, 30, (1000, 900), False),
    ('mounted_close', .72, (0, -.2, 1.4), 3.15, 18, (1000, 1000), False),
    ('construction_front', 0, (0, -.78, 1.02), 2.2, 8, (1000, 1000), True),
    ('construction_left', math.pi / 2, (0, -.35, 1.02), 2.45, 8, (1000, 1000), True),
    ('construction_right', -math.pi / 2, (0, -.35, 1.02), 2.45, 8, (1000, 1000), True),
    ('construction_rear', math.pi, (0, -.35, 1.02), 2.45, 15, (1000, 1000), True),
    ('rear_quarter', 2.35, (0, .24, 1), 1.7, 18, (1000, 1000), True),
    ('print_side', math.pi / 2, (0, -.17, .9), 1.8, 0, (1000, 1000), True),
]

def render_views(stage):
    for name, angle, target, scale, elevation, size, construction in views:
        for obj in scene.objects:
            obj.hide_render = visibility[obj.name]
            if construction and obj.type == 'MESH' and (obj.name in {'Body', 'Helmet', 'Shield', 'Belt_Buckle'}
                                                       or 'Hospitaller' in obj.name or 'lance' in obj.name.lower()):
                obj.hide_render = True
        target = Vector(target)
        direction = Vector((math.sin(angle), -math.cos(angle), math.tan(math.radians(elevation)))).normalized()
        scene.camera.location = target + direction * 16
        scene.camera.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
        scene.camera.data.ortho_scale = scale
        scene.render.resolution_x, scene.render.resolution_y = size
        scene.render.filepath = str(out / (stage + '_' + name + '.png'))
        bpy.ops.render.render(write_still=True)

render_views('neutral')
saved = []
for material in bpy.data.materials:
    if not material.use_nodes:
        continue
    nodes, links = material.node_tree.nodes, material.node_tree.links
    output = next((n for n in nodes if n.type == 'OUTPUT_MATERIAL'), None)
    if output is None or not output.inputs['Surface'].is_linked:
        continue
    original = output.inputs['Surface'].links[0].from_socket
    emission = nodes.new('ShaderNodeEmission')
    emission.inputs['Color'].default_value = (0, 0, 0, 1)
    if material.get('r11_team_mask_node'):
        links.new(nodes[material['r11_team_mask_node']].outputs[0], emission.inputs['Color'])
    links.new(emission.outputs[0], output.inputs['Surface'])
    saved.append((material, output, original, emission))
render_views('mask')
for material, output, original, emission in saved:
    material.node_tree.links.new(original, output.inputs['Surface'])
    material.node_tree.nodes.remove(emission)
print('R11 PAIRED RENDERS DONE', flush=True)

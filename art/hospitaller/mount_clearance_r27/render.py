"""Production Cycles and the inherited emission-mask path at fixed cameras."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import bpy
from mathutils import Vector

p = argparse.ArgumentParser()
p.add_argument('--scene', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--frames', type=int, nargs='+')
p.add_argument('--step', type=int, default=3)
p.add_argument('--views', nargs='+', default=['front_left', 'left', 'back_left', 'right'])
p.add_argument('--device', choices=['CPU', 'GPU'], default='CPU')
p.add_argument('--samples', type=int, default=16)
p.add_argument('--unobstructed', action='store_true')
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
a.out.mkdir(parents=True, exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(a.scene))
scene = bpy.context.scene
assert scene.render.engine == 'CYCLES'
assert scene.view_settings.view_transform == 'Standard' and scene.view_settings.look == 'None'
assert scene.view_settings.exposure == 0
for o in scene.objects:
    o.hide_viewport = False
    o.hide_set(False)
if a.unobstructed:
    bank = json.loads(scene['r12_bank'])
    for role in ('shoulder mantle', 'back cape'):
        bpy.data.objects[bank['copies']['Hospitaller R11 | ' + role]].hide_render = True
    for o in scene.objects:
        if o.name.startswith('R21 transfer | ') and not any(word in o.name.lower() for word in ('lance', 'pennon', 'pennant', 'swallowtail')):
            o.hide_render = True
scene.render.resolution_x = 400
scene.render.resolution_y = 440
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.dither_intensity = 0
scene.render.use_persistent_data = True
scene.render.compositor_device = 'CPU'
scene.cycles.samples = a.samples
scene.cycles.seed = 0
scene.cycles.use_adaptive_sampling = False
scene.cycles.use_denoising = True
scene.cycles.device = a.device
devices = []
if a.device == 'GPU':
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'CUDA'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == 'CUDA'
        if d.use:
            devices.append(d.name)
    assert devices
slots = {o.name: [slot.material for slot in o.material_slots] for o in scene.objects if o.type == 'MESH'}
masks = {}
for materials in slots.values():
    for material in materials:
        if not material or material.name in masks:
            continue
        copy = material.copy()
        nodes, links = copy.node_tree.nodes, copy.node_tree.links
        output = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
        emission = nodes.new('ShaderNodeEmission')
        emission.inputs['Color'].default_value = (0, 0, 0, 1)
        if copy.get('r11_team_mask_node'):
            links.new(nodes[copy['r11_team_mask_node']].outputs[0], emission.inputs['Color'])
        links.new(emission.outputs[0], output.inputs['Surface'])
        masks[material.name] = copy
angles = dict(front_left=45, left=90, back_left=135, right=270)
frames = a.frames or list(range(scene.frame_start, scene.frame_end + 1, a.step))
if not a.frames and frames[-1] != scene.frame_end:
    frames.append(scene.frame_end)
images = []
for view in a.views:
    angle = math.radians(angles[view])
    target = Vector((.20, -.22, 1.91))
    direction = Vector((math.sin(angle), -math.cos(angle), math.tan(math.radians(18)))).normalized()
    scene.camera.location = target + direction * 16
    scene.camera.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
    scene.camera.data.ortho_scale = 4.6
    for stage in ('neutral', 'mask'):
        for name, materials in slots.items():
            for slot, material in zip(bpy.data.objects[name].material_slots, materials):
                slot.material = masks[material.name] if stage == 'mask' and material else material
        scene.cycles.use_denoising = stage != 'mask'
        for frame in frames:
            scene.frame_set(frame)
            path = a.out / f'{stage}_{view}_{frame:03d}.png'
            scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
            images.append(dict(name=path.name, sha256=sha(path)))
            print('REVIEW', view, stage, frame, flush=True)
(a.out / 'render.json').write_text(json.dumps(dict(candidate_sha256=sha(a.scene), renderer='CYCLES', production=True,
    inherited_lighting=True, device=a.device, devices=devices, samples=a.samples, frames=frames, views=a.views,
    unobstructed=a.unobstructed,
    fps=scene.render.fps, game_timing_verified=False, resolution=[400, 440], target=[.20, -.22, 1.91], ortho_scale=4.6,
    mask='Inherited unlit emission-mask path, identical samples and seed', images=images), indent=2))

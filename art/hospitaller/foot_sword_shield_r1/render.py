"""Production Cycles body/cloth review with a paired native team-coverage pass."""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1]
sys.path.insert(0, str(ART / 'hoplite/sprites'))
import render_sprites as atlas

args = sys.argv[sys.argv.index('--') + 1:]
source, out = map(Path, args[:2])
grips = '--grips' in args
still = '--still' in args or grips
out.mkdir(parents=True, exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(source))
scene = bpy.context.scene
cfg = json.loads((ART / 'hoplite/sprites/sprite_config.json').read_text())
cfg['render']['threads'] = 8
cfg['render']['persistent_data'] = False
lights = cfg['lighting']['presets'][cfg['lighting']['preset']]
for name in ('key', 'fill'):
    lights[name]['offset_m'] = [v * 2.5 for v in lights[name]['offset_m']]
    lights[name]['size_m'] *= 2.5
    lights[name]['energy_w'] *= 6.25
cfg['lighting']['target_m'] = [0, 0, 2.1]
atlas.setup_render(cfg, 32 if still else 20)
atlas.setup_lights(cfg, cfg['lighting']['preset'])
scene.render.resolution_x, scene.render.resolution_y = (560, 560) if grips else (440, 560) if still else (320, 400)
scene.render.resolution_percentage = 100
scene.render.dither_intensity = 0
scene.cycles.seed = 0
scene.cycles.use_adaptive_sampling = False
for obj in scene.objects:
    if not obj.hide_render:
        obj.hide_viewport = False
        obj.hide_set(False)
cam = bpy.data.objects.new('Foot shield review camera', bpy.data.cameras.new('Foot shield review camera'))
scene.collection.objects.link(cam)
cam.data.type = 'ORTHO'
cam.data.ortho_scale = 1.4 if grips else 7.4
scene.camera = cam
views = {'front_left': 45, 'right': 270, 'back_left': 135, 'left': 90}
if grips:
    views = {'sword_right': 270, 'sword_front': 0, 'shield_back': 180, 'shield_right': 270}
start, end = scene.frame_start, scene.frame_end
frames = [start] if still else list(range(start, end, 2)) + [end]
if '--frame' in args:
    assert still
    frames = [int(args[args.index('--frame') + 1])]
visible = [obj for obj in scene.objects if obj.type == 'MESH' and not obj.hide_render]
base = {obj.name: list(obj.data.materials) for obj in visible}
masks = {}
light_frames = []
helmet_bounds = []


def mask_material(material):
    if material.name in masks:
        return masks[material.name]
    mat = material.copy()
    mat.name = 'Foot review mask | ' + material.name
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    output = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
    emission = nodes.new('ShaderNodeEmission')
    emission.inputs['Color'].default_value = (0, 0, 0, 1)
    if mat.get('r11_team_mask_node'):
        links.new(nodes[mat['r11_team_mask_node']].outputs[0], emission.inputs['Color'])
    links.new(emission.outputs[0], output.inputs['Surface'])
    masks[material.name] = mat
    return mat


for stage in ('neutral', 'mask'):
    for obj in visible:
        for slot, material in zip(obj.material_slots, base[obj.name]):
            slot.material = mask_material(material) if stage == 'mask' else material
    scene.cycles.use_denoising = stage == 'neutral'
    for frame in frames:
        scene.frame_set(frame)
        light_frames.append(dict(stage=stage, frame=frame,
            lights=[dict(name=o.name, energy=o.data.energy, location=list(o.location))
                    for o in scene.objects if o.type == 'LIGHT' and not o.hide_render],
            world=[list(n.inputs['Color'].default_value), n.inputs['Strength'].default_value]
                   if (n := next(n for n in scene.world.node_tree.nodes if n.type == 'BACKGROUND')) else None))
        for view, degrees in views.items():
            angle = math.radians(degrees)
            target = Vector((0, 0, 2.2))
            if grips:
                rig = bpy.data.objects['Templar']
                bone = 'mixamorig:' + ('RightHand' if view.startswith('sword') else 'LeftHand')
                target = rig.matrix_world @ rig.pose.bones[bone].head
            direction = Vector((math.sin(angle), -math.cos(angle), .15)).normalized()
            cam.location = target + direction * 16
            cam.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
            if stage == 'neutral' and not grips:
                bpy.context.view_layer.update()
                helmet = bpy.data.objects['Helmet'].evaluated_get(bpy.context.evaluated_depsgraph_get())
                mesh = helmet.to_mesh()
                projected = [world_to_camera_view(scene, cam, helmet.matrix_world @ v.co) for v in mesh.vertices]
                helmet.to_mesh_clear()
                helmet_bounds.append(dict(view=view, frame=frame,
                    bounds=[min(p.x for p in projected), 1 - max(p.y for p in projected),
                            max(p.x for p in projected), 1 - min(p.y for p in projected)]))
            scene.render.filepath = str(out / f'{stage}_{view}_{frame:03d}.png')
            bpy.ops.render.render(write_still=True)
        print('RENDERED', stage, frame, flush=True)
report = dict(candidate_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
              production=True, renderer='CYCLES', samples=scene.cycles.samples,
              lighting_preset=cfg['lighting']['preset'], view_transform=scene.view_settings.view_transform,
              look=scene.view_settings.look, exposure=scene.view_settings.exposure,
              frames=frames, views=list(views), fps=30, preview_sample_step=2,
              dimensions=[scene.render.resolution_x, scene.render.resolution_y],
              complete_action=not still, cloth_baked=source.name == 'foot_shield_frozen.blend')
report['grip_detail_only'] = grips
report['light_frames'] = light_frames
report['helmet_bounds'] = helmet_bounds
report['persistent_data'] = scene.render.use_persistent_data
(out / 'render.json').write_text(json.dumps(report, indent=2))

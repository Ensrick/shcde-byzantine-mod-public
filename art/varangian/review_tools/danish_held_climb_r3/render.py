"""Render the full ascent with fixed cameras and a preview ladder."""
import importlib.util
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *

manifest = json.loads((WORK / 'manifest.json').read_text())
checks = json.loads((WORK / 'checks.json').read_text())
assert checks['candidate_sha256'] == manifest['candidate_sha256'] == sha(manifest['candidate'])
assert not checks['failures'] and checks['protected_motion_max_error'] < 5e-6
bpy.ops.wm.open_mainfile(filepath=manifest['candidate'], load_ui=False)
source = ROOT / 'art/varangian/composite_review/render.py'
spec = importlib.util.spec_from_file_location('production', source)
production = importlib.util.module_from_spec(spec)
spec.loader.exec_module(production)
production.setup_camera(320, 4)
scene = bpy.context.scene
scene.cycles.device = 'CPU'
scene.render.use_motion_blur = False
scene.render.use_persistent_data = True
production.rs.set_view(scene, production.CFG['render']['view_transform'], production.CFG['render']['look'])
scene.render.image_settings.color_mode = 'RGBA'
scene.render.image_settings.compression = 35
turn = bpy.data.objects[TURN]
turn.rotation_euler.z = 0
ladder = bpy.data.objects[manifest['ladder']]
ladder.hide_render = False
if ground := bpy.data.objects.get('Ground'):
    ground.hide_render = True
body = [obj for obj in scene.objects if obj.type == 'MESH' and not obj.hide_render
        and obj.visible_get() and obj != ladder]
bounds = []
for frame in range(1, 290, 12):
    scene.frame_set(frame)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for obj in body:
        evaluated = obj.evaluated_get(depsgraph)
        bounds.extend(evaluated.matrix_world @ Vector(corner) for corner in evaluated.bound_box)
bounds = np.array(bounds)
renders = {}
for name, facing, elevation in [('game', 2, 30), ('side', 1, 12)]:
    rotation = math.radians((3-facing)*45)
    angle = math.radians(elevation)
    points = bounds @ np.array(Matrix.Rotation(rotation, 3, 'Z')).T
    up = np.array((0, math.sin(angle), math.cos(angle)))
    depth = np.array((0, math.cos(angle), -math.sin(angle)))
    x = points[:,0]
    y = points @ up
    focus = Vector(np.array(((x.min()+x.max())/2, 0, 0)) + (y.min()+y.max())/2*up + (points.mean(axis=0)@depth)*depth)
    turn.rotation_euler.z = rotation
    scene.camera.location = focus - 6 * Vector(depth)
    scene.camera.rotation_euler = (focus-scene.camera.location).to_track_quat('-Z','Y').to_euler()
    scene.camera.data.ortho_scale = max(float(np.ptp(x)), float(np.ptp(y))) * 1.12
    destination = MEDIA / 'frames' / name
    destination.mkdir(parents=True, exist_ok=False)
    frames = {}
    for index, frame in enumerate(range(1, 290, 2)):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        path = destination / f'{index:03d}.png'
        production.shot(path)
        frames[path.name] = sha(path)
        if index % 24 == 0:
            print('RENDER', name, index, flush=True)
    renders[name] = dict(frames=frames, facing=facing, elevation=elevation,
                         scale=scene.camera.data.ortho_scale, focus=list(focus))
write('render.json', dict(candidate_sha256=manifest['candidate_sha256'], views=renders,
                          fps=30, dimensions=[320, 320], source_frame_range=[1,289,2],
                          renderer_sha256=sha(source), ladder=ladder.name, ground_visible=False))

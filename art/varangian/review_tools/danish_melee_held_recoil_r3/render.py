"""Render the full death, including the settled hold, with fixed cameras."""
import importlib.util
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *

manifest = read(WORK/'manifest.json')
checks = read(WORK/'checks.json')
assert checks['candidate_sha256'] == manifest['candidate_sha256'] == sha(manifest['candidate'])
assert checks['protected_max_error']<3e-6 and checks['joined_max_error']<3e-6
assert checks['grip_max_error']<.0015 and checks['grip_basis_error']<.006
for side in 'rl':
    assert checks['contacts'][side]['floor_min_m']['after_min'] > .02
bpy.ops.wm.open_mainfile(filepath=manifest['candidate'],load_ui=False)
renderer = ROOT/'art/varangian/composite_review/render.py'
spec = importlib.util.spec_from_file_location('production',renderer)
production = importlib.util.module_from_spec(spec)
spec.loader.exec_module(production)
production.setup_camera(360,4)
scene = bpy.context.scene
scene.cycles.device = 'CPU'
scene.render.use_motion_blur = False
scene.render.use_persistent_data = True
scene.render.image_settings.color_mode = 'RGBA'
scene.render.image_settings.compression = 35
production.rs.set_view(scene,production.CFG['render']['view_transform'],production.CFG['render']['look'])
turn = bpy.data.objects[TURN]
cameras = read(BASE/'camera_motion.json')
assert all(camera['candidate_sha256']==CAMERA_SOURCE_HASH for camera in cameras.values())
views = {}
for name in ('game','side'):
    camera = cameras[name]
    assert scene.camera.data.type == 'ORTHO'
    scene.render.resolution_x,scene.render.resolution_y = (400,400)
    scene.camera.data.ortho_scale = camera['orthographic_scale']
    scene.camera.matrix_world = Matrix(camera['matrix'])
    turn.rotation_euler.z = camera['turn_radians']
    output = MEDIA/'frames'/name
    output.mkdir(parents=True,exist_ok=False)
    files = {}
    for index, frame in enumerate(range(0,163,2)):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        path = output/f'{index:03d}.png'
        production.shot(path)
        files[path.name] = sha(path)
        if index%16==0:
            print('FALL_RENDER',name,index,flush=True)
    views[name]=files
write('render.json',dict(candidate_sha256=manifest['candidate_sha256'],views=views,dimensions=[400,400],
      fps=15,source_step=2,renderer_sha256=sha(renderer),source_camera_sha256=sha(BASE/'camera_motion.json')))

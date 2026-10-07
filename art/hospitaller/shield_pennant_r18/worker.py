"""Persistent headless Cycles worker for bounded, enumerated local review jobs."""
import json
import math
from pathlib import Path
import sys
import time
import traceback
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
from mathutils import Vector
from common import VIEWS, select, sha, validated

source, root = map(Path, sys.argv[sys.argv.index('--')+1:][:2])
bpy.ops.wm.open_mainfile(filepath=str(source))
scene = bpy.context.scene
assert scene.render.engine == 'CYCLES'
assert scene.view_settings.view_transform == 'Standard'
assert scene.view_settings.look == 'None' and scene.view_settings.exposure == 0
for obj in scene.objects:
    obj.hide_viewport = False
    obj.hide_set(False)
preferences = bpy.context.preferences.addons['cycles'].preferences
preferences.compute_device_type = 'CUDA'
preferences.get_devices()
gpu = []
for device in preferences.devices:
    device.use = device.type == 'CUDA'
    if device.use:
        gpu.append(device.name)
assert gpu, 'CUDA GPU unavailable; do not silently change render method'
scene.cycles.device = 'GPU'
scene.cycles.samples = 32
scene.cycles.seed = 0
scene.cycles.use_adaptive_sampling = False
scene.render.use_persistent_data = True
scene.render.film_transparent = True
scene.render.dither_intensity = 0
scene.render.resolution_x = scene.render.resolution_y = 512
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.image_settings.color_depth = '8'
mask_materials = {}
base_slots = {obj.name:[slot.material for slot in obj.material_slots]
              for obj in scene.objects if obj.type == 'MESH'}


def atomic(path, value):
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(value, indent=2))
    temp.replace(path)


def camera(index):
    angle = index*math.pi/4
    target = Vector((0, -.22, 1.95))
    direction = Vector((math.sin(angle), -math.cos(angle), math.tan(math.radians(18)))).normalized()
    scene.camera.location = target + direction*16
    scene.camera.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
    scene.camera.data.ortho_scale = 4.8


def emission_mask(material):
    if material.name in mask_materials:
        return mask_materials[material.name]
    mat = material.copy()
    mat.name = 'R18 render-only coverage | ' + material.name
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    output = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
    emission = nodes.new('ShaderNodeEmission')
    emission.inputs['Color'].default_value = (0, 0, 0, 1)
    if mat.get('r11_team_mask_node'):
        links.new(nodes[mat['r11_team_mask_node']].outputs[0], emission.inputs['Color'])
    links.new(emission.outputs[0], output.inputs['Surface'])
    mask_materials[material.name] = mat
    return mat


def render_job(request, out):
    values = validated(request['selection'])
    out.mkdir(parents=True, exist_ok=True)
    for stage in ('neutral', 'mask', 'black'):
        for name, materials in base_slots.items():
            for slot, material in zip(bpy.data.objects[name].material_slots, materials):
                slot.material = material
        select(scene, values, black=stage == 'black')
        if stage == 'mask':
            for obj in scene.objects:
                if obj.type == 'MESH' and not obj.hide_render:
                    for slot in obj.material_slots:
                        if slot.material:
                            slot.material = emission_mask(slot.material)
        scene.cycles.use_denoising = stage != 'mask'
        for index, view in enumerate(VIEWS):
            camera(index)
            scene.render.filepath = str(out/f'{stage}_{view}.png')
            bpy.ops.render.render(write_still=True)
            atomic(out/'status.json', dict(state='rendering', selection=values,
                completed=8*('neutral', 'mask', 'black').index(stage)+index+1, total=24))
    atomic(out/'complete.json', dict(state='rendered', selection=values,
        candidate_sha256=sha(source), cache_identity=request['cache_identity'],
        engine='CYCLES', gpu=gpu, samples=32, inherited_lighting=True, view_transform='Standard',
        look='None', exposure=0, seed=0, views=VIEWS, scale=4.8, target=[0,-.22,1.95], resolution=512,
        stages=['neutral', 'mask', 'black'], images={p.name:sha(p) for p in out.glob('*.png')}))


(root/'pending').mkdir(parents=True, exist_ok=True)
(root/'raw').mkdir(parents=True, exist_ok=True)
atomic(root/'worker.json', dict(state='ready', candidate_sha256=sha(source), gpu=gpu))
while not (root/'stop').exists():
    jobs = sorted((root/'pending').glob('*.json'), key=lambda p:p.stat().st_mtime)
    if not jobs:
        time.sleep(.5)
        continue
    path = jobs[0]
    try:
        request = json.loads(path.read_text())
        out = root/'raw'/path.stem
        render_job(request, out)
    except Exception:
        out = root/'raw'/path.stem
        out.mkdir(parents=True, exist_ok=True)
        atomic(out/'error.json', dict(state='failed', error=traceback.format_exc()))
    finally:
        path.unlink(missing_ok=True)
atomic(root/'worker.json', dict(state='stopped'))

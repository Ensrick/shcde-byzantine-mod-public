"""Fixed-camera Cycles beauty/native-mask pairs for this cosmetic correction."""
import hashlib
import json
import math
import sys
from pathlib import Path
import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'cosmetics_r12'))
import appearance

source, out = [Path(p).resolve() for p in sys.argv[sys.argv.index('--')+1:][:2]]
mode = sys.argv[sys.argv.index('--')+3] if len(sys.argv) > sys.argv.index('--')+3 else 'details'
assert mode in ('details','native')
out.mkdir(parents=True, exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(source))
scene = bpy.context.scene
for obj in scene.objects:
    obj.hide_viewport = False
    obj.hide_set(False)
scene.cycles.device = 'CPU'
scene.cycles.samples = 32
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.dither_intensity = 0
assert scene.render.engine == 'CYCLES'
assert scene.view_settings.view_transform == 'Standard'
assert scene.view_settings.look == 'None' and scene.view_settings.exposure == 0
views = {
    'helm': (.18, (0, -.04, 2.22), .7, 0, False),
    'helm_front': (0, (0, -.04, 2.22), .7, 0, False),
    'helm_quarter': (.72, (0, -.04, 2.22), .7, 0, False),
    'helm_profile': (math.pi/2, (0, -.04, 2.22), .7, 0, False),
    'helm_back': (math.pi, (0, -.04, 2.22), .7, 0, False),
    'neck': (1.35, (0, -1.03, 1.48), 1.02, 5, True),
    'neck_other': (-1.35, (0, -1.03, 1.48), 1.02, 5, True),
    'neck_front': (0, (0, -1.03, 1.48), 1.02, 5, True),
    'mounted': (.72, (0, -.2, 1.4), 3.15, 18, False),
    'native': (.72, (0, -.04, 2.22), 300/57.37, 30, False),
}
if mode == 'details':
    jobs = [(f'gold_{view}', 'gold', view) for view in views if view != 'native']
    jobs.extend((f'steel_{view}', 'steel', view) for view in ('helm', 'neck'))
else:
    jobs = [(f'{finish}_native',finish,'native') for finish in ('steel','gold')]
base = {o.name: o.hide_render for o in scene.objects}
bank = json.loads(scene['r12_bank'])


def draw(name, view, stage, visibility):
    angle, target, scale, elevation, construction = views[view]
    for obj in scene.objects:
        obj.hide_render = visibility[obj.name]
        if view == 'native' and obj.type == 'MESH':
            obj.hide_render = obj.name != bank['helmet']
        if view.startswith('helm') and obj.name in bank['shields'].values():
            obj.hide_render = True
        if construction and obj.type == 'MESH' and (
            obj.name in {'Body', 'Helmet', 'Shield', 'Belt_Buckle', bank['helmet']}
            or 'Hospitaller' in obj.name or 'lance' in obj.name.lower()
            or obj.name.startswith(('R12 | rider', 'R12 | shoulder', 'R12 | back'))
            or 'shield' in obj.name.lower()):
            obj.hide_render = True
    target = Vector(target)
    direction = Vector((math.sin(angle), -math.cos(angle), math.tan(math.radians(elevation)))).normalized()
    scene.camera.location = target + direction * 16
    scene.camera.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
    scene.camera.data.ortho_scale = scale
    scene.render.resolution_x = scene.render.resolution_y = 300 if view == 'native' else 850
    scene.render.filepath = str(out / f'{stage}_{name}.png')
    bpy.ops.render.render(write_still=True)


for name, finish, view in jobs:
    for obj in scene.objects:
        obj.hide_render = base[obj.name]
    appearance.select(scene, 'hospitaller', 'white_on_team', 'heater', finish, True)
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

receipt = dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
               engine='CYCLES', device='CPU', samples=32, inherited_lighting=True,
               view_transform='Standard', look='None', exposure=0,
               size=[300,300] if mode == 'native' else [850,850],
               mode=mode, native_pixels_per_metre=57.37 if mode == 'native' else None,
               paired_jobs=len(jobs), jobs=jobs, camera_views=views, state='PROPOSED',
               limits='Static cosmetic views; not riding/contact or runtime acceptance')
(out/'render_receipt.json').write_text(json.dumps(receipt, indent=2))
print(json.dumps(receipt), flush=True)

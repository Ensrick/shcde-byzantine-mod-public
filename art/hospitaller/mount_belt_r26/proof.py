"""Read-only matched hip-relative camera proof with the actual Cycles materials."""
import argparse
import json
import math
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import bpy
from mathutils import Vector

p = argparse.ArgumentParser()
p.add_argument('--standing', type=Path, required=True)
p.add_argument('--candidate', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
a.out.mkdir(parents=True, exist_ok=False)
outputs = []
for name, path, frame in (('standing', a.standing, 241), ('mounted', a.candidate, 144)):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    scene = bpy.context.scene
    for o in scene.objects:
        o.hide_viewport = False
        o.hide_set(False)
        for m in o.modifiers:
            if m.type in ('CLOTH', 'COLLISION'):
                m.show_viewport = m.show_render = False
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    rig = bpy.data.objects['Templar']
    hip = rig.matrix_world @ rig.pose.bones['mixamorig:Hips'].matrix
    keep = {'Body', 'Helmet', 'Scabbard'} if name == 'standing' else {
        'R21 | transfer body and dependent drape', 'Helmet', 'R21 | sheathed longsword carrier',
        'R21 | sheathed SwordBlade_low', 'R21 | sheathed SwordGrip_low',
        'R21 | sheathed SwordGuard_low', 'R21 | sheathed SwordPommel_low'}
    if name == 'mounted':
        keep.add(json.loads(scene['r12_bank'])['helmet'])
    for o in scene.objects:
        if o.type == 'MESH' and o.name not in keep:
            o.hide_render = True
    scale = 1 if name == 'standing' else .4
    target = hip.translation + Vector((0, 0, .35 * scale))
    side = (hip.to_3x3() @ Vector((1, 0, 0))).normalized()
    forward = (hip.to_3x3() @ Vector((0, 0, 1))).normalized()
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 16
    scene.cycles.use_denoising = True
    scene.cycles.seed = 0
    scene.render.resolution_x = 480
    scene.render.resolution_y = 540
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.use_persistent_data = True
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = 0
    slots = {o.name: [s.material for s in o.material_slots] for o in scene.objects if o.type == 'MESH' and not o.hide_render}
    masks = {}
    for materials in slots.values():
        for material in materials:
            if not material or material.name in masks:
                continue
            mat = material.copy()
            nodes, links = mat.node_tree.nodes, mat.node_tree.links
            output = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
            emission = nodes.new('ShaderNodeEmission')
            emission.inputs['Color'].default_value = (0, 0, 0, 1)
            if mat.get('r11_team_mask_node'):
                links.new(nodes[mat['r11_team_mask_node']].outputs[0], emission.inputs['Color'])
            links.new(emission.outputs[0], output.inputs['Surface'])
            masks[material.name] = mat
    for view, yaw in (('side', 0), ('threequarter', 35)):
        direction = (side * math.cos(math.radians(yaw)) + forward * math.sin(math.radians(yaw)) + Vector((0, 0, .20))).normalized()
        scene.camera.location = target + direction * 16 * scale
        scene.camera.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
        scene.camera.data.ortho_scale = 3.9 * scale
        for stage in ('neutral', 'mask'):
            for obj, materials in slots.items():
                for slot, mat in zip(bpy.data.objects[obj].material_slots, materials):
                    slot.material = masks[mat.name] if stage == 'mask' and mat else mat
            scene.cycles.use_denoising = stage == 'neutral'
            output = a.out / f'{name}_{view}_{stage}.png'
            scene.render.filepath = str(output)
            bpy.ops.render.render(write_still=True)
            outputs.append(output.name)
            print('PROOF', output.name, flush=True)
(a.out / 'proof.json').write_text(json.dumps(dict(renderer='Cycles CPU', samples=16,
    frames={'standing': 241, 'mounted': 144}, views=['side', 'threequarter'],
    cameras='Matched physical framing in each source hip orientation',
    hidden='Cloaks, shields and horse omitted only for attachment inspection',
    state='UNAPPROVED endpoint diagnostic; mounting clearance is not complete', images=outputs), indent=2))

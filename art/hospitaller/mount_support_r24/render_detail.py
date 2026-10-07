"""Production-material close views; cloth/shields hidden only to expose support."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import bpy
from mathutils import Vector

p=argparse.ArgumentParser()
p.add_argument('--scene',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
a.out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(a.scene))
scene=bpy.context.scene
for obj in scene.objects:
    obj.hide_viewport=False;obj.hide_set(False)
bank=json.loads(scene['r12_bank'])
for role in ('shoulder mantle','back cape'):
    bpy.data.objects[bank['copies']['Hospitaller R11 | '+role]].hide_render=True
for obj in scene.objects:
    if obj.name.startswith('R21 transfer') and 'lance' not in obj.name.lower() and 'swallowtail' not in obj.name.lower():
        obj.hide_render=True
assert scene.render.engine=='CYCLES'
assert scene.view_settings.view_transform=='Standard' and scene.view_settings.look=='None'
assert scene.view_settings.exposure==0
scene.render.resolution_x=640
scene.render.resolution_y=600
scene.render.resolution_percentage=100
scene.render.film_transparent=True
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.render.dither_intensity=0
scene.render.use_persistent_data=True
scene.cycles.samples=16
scene.cycles.seed=0
scene.cycles.use_adaptive_sampling=False
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='CUDA'
prefs.get_devices()
gpu=[]
for device in prefs.devices:
    device.use=device.type=='CUDA'
    if device.use:
        gpu.append(device.name)
assert gpu
scene.cycles.device='GPU'
slots={obj.name:[s.material for s in obj.material_slots] for obj in scene.objects if obj.type=='MESH'}
masks={}
for materials in slots.values():
    for material in materials:
        if not material or material.name in masks:
            continue
        copy=material.copy()
        nodes,links=copy.node_tree.nodes,copy.node_tree.links
        output=next(n for n in nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
        emission=nodes.new('ShaderNodeEmission')
        emission.inputs['Color'].default_value=(0,0,0,1)
        if copy.get('r11_team_mask_node'):
            links.new(nodes[copy['r11_team_mask_node']].outputs[0],emission.inputs['Color'])
        links.new(emission.outputs[0],output.inputs['Surface'])
        masks[material.name]=copy
views=dict(front_left=45,left=90,right=270)
frames=[24,48,69,144]
for view,degrees in views.items():
    angle=math.radians(degrees)
    direction=Vector((math.sin(angle),-math.cos(angle),math.tan(math.radians(30)))).normalized()
    scene.camera.location=Vector((.22,-.05,1.80))+direction*16
    scene.camera.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
    scene.camera.data.ortho_scale=1.75
    for stage in ('neutral','mask'):
        for name,materials in slots.items():
            for slot,material in zip(bpy.data.objects[name].material_slots,materials):
                slot.material=material if stage=='neutral' or not material else masks[material.name]
        for f in frames:
            scene.frame_set(f)
            scene.render.filepath=str(a.out/f'{stage}_{view}_{f:03d}.png')
            scene.render.use_compositing=stage=='neutral'
            bpy.ops.render.render(write_still=True)
            print('DETAIL',view,stage,f,flush=True)
(a.out/'render.json').write_text(json.dumps(dict(candidate_sha256=hashlib.sha256(a.scene.read_bytes()).hexdigest(),
    production=True,renderer='CYCLES',gpu=gpu,frames=frames,views=list(views),resolution=[640,600],
    visibility='Cloth and transfer shields hidden only in this close contact proof; complete clothed action rendered separately',
    camera=dict(target=[.22,-.05,1.80],scale=1.75,elevation_degrees=30)),indent=2))

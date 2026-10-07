"""Fixed-camera finite-action review using inherited production Cycles lighting."""
import argparse
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'shield_pennant_r18'))
import bpy
from mathutils import Vector
from common import sha

parser=argparse.ArgumentParser()
parser.add_argument('--scene',type=Path,required=True)
parser.add_argument('--out',type=Path,required=True)
parser.add_argument('--frames',nargs='+',type=int)
parser.add_argument('--step',type=int,default=2)
parser.add_argument('--views',nargs='+',default=['front_left','left','back_left'])
parser.add_argument('--diagnostic',action='store_true')
parser.add_argument('--unobstructed',action='store_true')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
args.out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(args.scene))
scene=bpy.context.scene
for obj in scene.objects:
    obj.hide_viewport=False
    obj.hide_set(False)
if args.unobstructed:
    bank=json.loads(scene['r12_bank'])
    for role in ('Hospitaller R11 | shoulder mantle','Hospitaller R11 | back cape'):
        bpy.data.objects[bank['copies'][role]].hide_render=True
    for obj in scene.objects:
        if obj.name.startswith('R21 transfer') and 'lance' not in obj.name.lower() and 'swallowtail' not in obj.name.lower():
            obj.hide_render=True
assert scene.render.engine=='CYCLES'
assert scene.view_settings.view_transform=='Standard'
assert scene.view_settings.look=='None' and scene.view_settings.exposure==0
scene.render.resolution_x=400
scene.render.resolution_y=440
scene.render.resolution_percentage=100
scene.render.film_transparent=True
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.render.dither_intensity=0
scene.render.use_persistent_data=True
scene.cycles.samples=16
scene.cycles.seed=0
scene.cycles.use_adaptive_sampling=False
gpu=[]
if args.diagnostic:
    scene.render.engine='BLENDER_WORKBENCH'
    scene.display.shading.light='STUDIO'
    scene.display.shading.color_type='MATERIAL'
    scene.display.shading.show_cavity=True
else:
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='CUDA'
    prefs.get_devices()
    for d in prefs.devices:
        d.use=d.type=='CUDA'
        if d.use:
            gpu.append(d.name)
    assert gpu,'Do not silently replace Cycles/CUDA review'
    scene.cycles.device='GPU'
slots={o.name:[s.material for s in o.material_slots] for o in scene.objects if o.type=='MESH'}
masks={}
for materials in slots.values():
    for material in materials:
        if not material or material.name in masks:
            continue
        mat=material.copy()
        nodes,links=mat.node_tree.nodes,mat.node_tree.links
        output=next(n for n in nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
        emission=nodes.new('ShaderNodeEmission')
        emission.inputs['Color'].default_value=(0,0,0,1)
        if mat.get('r11_team_mask_node'):
            links.new(nodes[mat['r11_team_mask_node']].outputs[0],emission.inputs['Color'])
        links.new(emission.outputs[0],output.inputs['Surface'])
        masks[material.name]=mat
angles=dict(front_left=45,left=90,back_left=135,right=270)
frames=args.frames or list(range(scene.frame_start,scene.frame_end+1,args.step))
if not args.frames and frames[-1]!=scene.frame_end:
    frames.append(scene.frame_end)
images=[]
for view in args.views:
    angle=math.radians(angles[view])
    target=Vector((.20,-.22,1.91))
    direction=Vector((math.sin(angle),-math.cos(angle),math.tan(math.radians(18)))).normalized()
    scene.camera.location=target+direction*16
    scene.camera.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
    scene.camera.data.ortho_scale=4.6
    for stage in (('diagnostic',) if args.diagnostic else ('neutral','mask')):
        for name,materials in slots.items():
            for slot,mat in zip(bpy.data.objects[name].material_slots,materials):
                slot.material=masks[mat.name] if stage=='mask' and mat else mat
        scene.cycles.use_denoising=stage!='mask'
        for frame in frames:
            scene.frame_set(frame)
            path=args.out/f'{stage}_{view}_{frame:03d}.png'
            scene.render.filepath=str(path)
            bpy.ops.render.render(write_still=True)
            images.append(dict(name=path.name,sha256=sha(path)))
            print('REVIEW',view,stage,frame,flush=True)
receipt=dict(candidate_sha256=sha(args.scene),motion=json.loads(scene['r21_motion']),
    renderer=scene.render.engine,gpu=gpu,samples=16,production=not args.diagnostic,
    inherited_lighting=True,unobstructed=args.unobstructed,view_transform='Standard',look='None',exposure=0,
    frames=frames,views=args.views,resolution=[400,440],target=[.20,-.22,1.91],ortho_scale=4.6,images=images)
(args.out/'render.json').write_text(json.dumps(receipt,indent=2))

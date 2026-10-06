"""Matched Cycles review; hide rider-only accessories in construction views."""
import json
import math
import sys
from pathlib import Path
import bpy
from mathutils import Vector

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from tack import selection

source,out=map(Path,sys.argv[sys.argv.index('--')+1:][:2])
diagnostic='--selection' in sys.argv
out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(source))
scene=bpy.context.scene
for o in scene.objects:
    if not o.hide_render:
        o.hide_viewport=False
        o.hide_set(False)
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='CUDA'
prefs.get_devices()
for d in prefs.devices:
    d.use=d.type=='CUDA'
scene.cycles.device='GPU'
scene.cycles.samples=64
scene.render.film_transparent=True
scene.render.image_settings.file_format='PNG'

def render(name,angle,target,scale,elevation=10,size=(1000,1000)):
    target=Vector(target)
    direction=Vector((math.sin(angle),-math.cos(angle),math.tan(math.radians(elevation)))).normalized()
    scene.camera.location=target+direction*16
    scene.camera.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
    scene.camera.data.ortho_scale=scale
    scene.render.resolution_x,scene.render.resolution_y=size
    scene.render.filepath=str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)

if not diagnostic:
    render('mounted_quarter',.72,(0,-.25,1.85),4.5,30,(1000,900))
    render('mounted_opposite',-.72,(0,-.25,1.85),4.5,30,(1000,900))
for o in scene.objects:
    if o.type=='MESH' and (o.name in {'Body','Helmet','Shield','Belt_Buckle'} or
                          'Hospitaller' in o.name or 'lance' in o.name.lower()):
        o.hide_render=True
if diagnostic:
    cfg=json.loads((here/'settings.json').read_text())
    tack=bpy.data.objects[cfg['tack_object']]
    indices,chosen=selection(tack,cfg)
    material=bpy.data.materials.new('DIAGNOSTIC ONLY | rear harness selection')
    material.use_nodes=True
    shader=material.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(.8,.08,.025,1)
    shader.inputs['Emission Color'].default_value=(.6,.06,.01,1)
    shader.inputs['Emission Strength'].default_value=.4
    tack.data.materials.append(material)
    for p in tack.data.polygons:
        if any(i in indices for i in p.vertices):
            p.material_index=len(tack.data.materials)-1
    render('selection_side',math.pi/2,(0,-.35,1.02),2.45,8)
    render('selection_rear',math.pi,(0,-.35,1.02),2.45,15)
else:
    render('construction_front',0,(0,-.78,1.02),2.20,8)
    render('construction_left',math.pi/2,(0,-.35,1.02),2.45,8)
    render('construction_right',-math.pi/2,(0,-.35,1.02),2.45,8)
    render('construction_rear',math.pi,(0,-.35,1.02),2.45,15)
    render('rear_quarter',2.35,(0,.24,1.00),1.70,18)
print('R8 RENDER DONE',out,flush=True)

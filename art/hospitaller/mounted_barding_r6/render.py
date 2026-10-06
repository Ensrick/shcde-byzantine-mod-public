"""Matched full-mounted views and rider-hidden saddle/rump fitting proofs."""
import math
import sys
from pathlib import Path
import bpy
from mathutils import Vector

source,out=map(Path,sys.argv[sys.argv.index('--')+1:][:2])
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

render('mounted_quarter',.72,(0,-.25,1.85),4.5,30,(1000,900))
render('mounted_opposite',-.72,(0,-.25,1.85),4.5,30,(1000,900))
for o in scene.objects:
    if o.type=='MESH' and (o.name in {'Body','Helmet','Shield'} or
                          'Hospitaller' in o.name or 'lance' in o.name.lower()):
        o.hide_render=True
render('construction_front',0,(0,-.78,1.02),2.20,8)
render('construction_left',math.pi/2,(0,-.35,1.02),2.45,8)
render('construction_right',-math.pi/2,(0,-.35,1.02),2.45,8)
render('construction_quarter',.75,(0,-.64,1.10),2.05,22)
render('construction_rear',math.pi,(0,-.35,1.02),2.45,15)
render('saddle_quarter',.85,(0,-.14,1.22),1.20,25)
render('saddle_side',math.pi/2,(0,-.14,1.22),1.20,12)
render('rump_front',0,(0,.18,1.11),1.30,18)
render('rump_rear',math.pi,(0,.30,1.13),1.35,28)
print('R6 RENDER DONE',out,flush=True)

"""Render eight facings of idle/walk/canter at the project's 57.37 px/m."""
import bpy
import math
import sys
from pathlib import Path
from mathutils import Vector

sys.path.insert(0,str(Path('art/horse').resolve()))
import horse_common as hc

OUT=Path(__file__).resolve().parent / '_work'
rig=bpy.data.objects['AnimalArmature']
scene=bpy.context.scene
scene.render.engine='BLENDER_WORKBENCH'
scene.display.shading.light='STUDIO'
scene.display.shading.color_type='OBJECT'
scene.display.shading.show_shadows=True
scene.display.shading.show_cavity=True
scene.display.shading.cavity_type='BOTH'
scene.render.film_transparent=True
scene.render.resolution_x=170
scene.render.resolution_y=170
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
cam=bpy.data.objects['ProbeCam']
scene.camera=cam
cam.data.ortho_scale=170/57.37
at=Vector((0,-.24,1.0))
for label,action,frame in [('idle','Horse_Idle_Phases',1),
                           ('walk','Horse_Walk',8),('canter','Horse_Canter',16)]:
    hc.play(rig,bpy.data.actions[action])
    scene.frame_set(frame)
    for facing in range(8):
        theta=facing*math.pi/4
        dist=10.0
        cam.location=at+Vector((math.sin(theta)*math.cos(math.pi/6)*dist,
                                -math.cos(theta)*math.cos(math.pi/6)*dist,
                                math.sin(math.pi/6)*dist))
        cam.rotation_euler=(at-cam.location).to_track_quat('-Z','Y').to_euler()
        scene.render.filepath=str((OUT/f'native_{label}_{facing}.png').resolve())
        bpy.ops.render.render(write_still=True)
print('NATIVE_24_DONE')

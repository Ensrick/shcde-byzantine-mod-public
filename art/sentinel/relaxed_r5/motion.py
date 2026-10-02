import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import idle_common as c
import bpy
from mathutils import Vector
rig,cam=c.setup('after');bpy.context.scene.cycles.samples=16
for view in ['game','close']:
    target=Vector((0,0,.96));cam.data.ortho_scale=2.10
    cam.location=(0,-8,5.58) if view=='game' else (0,-8,2.1)
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.scene.render.resolution_x=360;bpy.context.scene.render.resolution_y=440
    for i,frame in enumerate(range(1,121,3)):
        bpy.context.scene.frame_set(frame);c.h.render.render(f'{view}_{i:03}',45)
print('## idle loops rendered',flush=True)

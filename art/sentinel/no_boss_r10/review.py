import sys
from pathlib import Path
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
import boss_common as c
def close(cam):
    cam.data.ortho_scale=.74;cam.location=(0,-8,2.2);target=Vector((0,0,1.11));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.scene.render.resolution_x=440;bpy.context.scene.render.resolution_y=440
mode=sys.argv[sys.argv.index('--')+1]
rig,cam=c.setup_after();c.r9.team(c.r9.RED if mode=='red' else c.r9.BLUE)
for label,angle in [('back',180),('side',90),('front',0),('threequarter',135)]:c.h.render.render(mode+'_'+label,angle)
close(cam);c.h.render.render(mode+'_close',180)

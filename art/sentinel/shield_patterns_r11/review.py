import sys
from pathlib import Path
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
import pattern_common as c
key,color=sys.argv[sys.argv.index('--')+1:sys.argv.index('--')+3]
rig,cam=c.setup_after(key);c.team(c.r9.RED if color=='red' else c.r9.BLUE)
for label,angle in [('full',180),('threequarter',135),('side',90)]:c.h.render.render(color+'_'+label,angle)
cam.data.ortho_scale=.70;cam.location=(0,-8,2.2);target=Vector((0,0,1.11));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
bpy.context.scene.render.resolution_x=440;bpy.context.scene.render.resolution_y=440
c.h.render.render(color+'_close',180)

import sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import idle_common as c
import bpy
from mathutils import Vector
rig,cam=c.setup('after')
bpy.context.scene.render.resolution_x=480;bpy.context.scene.render.resolution_y=560
for label,angle in [('front',0),('side',90),('threequarter',45),('back',180)]:c.h.render.render('after_'+label,angle)
print('## relaxed standing views complete',flush=True)

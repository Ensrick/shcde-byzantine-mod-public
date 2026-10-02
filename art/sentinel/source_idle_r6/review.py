import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import source_common as c
import bpy
rig,cam=c.setup_after();bpy.context.scene.render.resolution_x=480;bpy.context.scene.render.resolution_y=560
for label,angle in [('front',0),('side',90),('threequarter',45),('back',180)]:c.h.render.render('after_'+label,angle)
for n in ['Sentinel_Hip_Quiver','Hip_Quiver_Strap','Sentinel_Shield_Back']:bpy.data.objects[n].hide_render=True
c.h.render.render('unobstructed_arm',45)
for n in ['Sentinel_Bow_Low_Carry','Sentinel_Bowstring_Low_Carry']:bpy.data.objects[n].hide_render=True
for label,angle in [('front',0),('side',90)]:c.h.render.render('body_only_'+label,angle)
print('## neutral standing preview ready',flush=True)

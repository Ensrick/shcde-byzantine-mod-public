"""Reuse matched R8 views and show actual boots and quarter-turned irons."""
import math
import runpy
import sys
from pathlib import Path
import bpy
from mathutils import Vector

bpy.ops.wm.open_mainfile(filepath=sys.argv[sys.argv.index('--')+1])
visibility={o.name:o.hide_render for o in bpy.context.scene.objects}
state=runpy.run_path(str(Path(__file__).resolve().parent.parent/'mounted_barding_r8'/'render.py'))
render=state['render']
render('print_side',math.pi/2,(0,-.17,.90),1.80,0)
for o in bpy.context.scene.objects:
    o.hide_render=visibility[o.name]
    if 'Hospitaller' in o.name and ('cape' in o.name.lower() or 'mantle' in o.name.lower()):
        o.hide_render=True
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE' and 'mixamorig:LeftFoot' in o.pose.bones)
for side,angle in (('left',math.pi/2),('right',-math.pi/2)):
    foot=rig.pose.bones['mixamorig:'+side.title()+'Foot']
    target=rig.matrix_world@foot.head+Vector((0,-.05,-.03))
    print('BOOT',side,list(target),flush=True)
    render('boot_'+side,angle,target,.65,8)
    render('boot_'+side+'_quarter',angle-.6 if side=='left' else angle+.6,target,.65,12)
print('R9 DETAILS DONE',flush=True)

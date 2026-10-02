import sys,math
from pathlib import Path
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
import paint_common as c
def close(cam):
    cam.data.ortho_scale=.74;cam.location=(0,-8,2.2);target=Vector((0,0,1.11));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.scene.render.resolution_x=440;bpy.context.scene.render.resolution_y=440
mode=sys.argv[sys.argv.index('--')+1]
# One source reopen/dressing per Blender process: borrowed mesh caches cannot
# survive a second file open in the same process.
if mode=='before':
    rig,cam,objects=c.r8.setup_after();c.h.render.HERE=c.HERE
    c.h.render.render('before_back',180);close(cam);c.h.render.render('before_close',180)
else:
    rig,cam,objects=c.setup_after();c.team(c.RED if mode=='red' else c.BLUE)
    for label,angle in [('back',180),('side',90),('front',0),('threequarter',135)]:c.h.render.render(mode+'_'+label,angle)
    close(cam);c.h.render.render(mode+'_close',180)
    cfg=c.h.render.json.loads((c.h.render.ART/'hoplite/game_ready_r1/sprite_config.json').read_text())
    c.h.render.rs.setup_render(cfg,24)
    camera=c.h.render.rs.Camera(cfg)
    c.h.render.render(mode+'_native',180)

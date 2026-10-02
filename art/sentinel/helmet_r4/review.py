import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import helmet_common as c
import bpy
which=sys.argv[-1];assert which in ['selection','before','after']
rig,cam,helmet=c.setup(which=='after')
if which=='selection':
    proof=c.h.render.diagnostic([helmet.SKIRT_NAME])
    (c.HERE/'selection.json').write_text(json.dumps(proof,indent=2))
c.close_camera(cam)
for name,angle in c.VIEWS:c.h.render.render(which+'_'+name,angle)
if which!='selection':
    cam.data.ortho_scale=2.12
    from mathutils import Vector
    cam.location=(0,-8,3.9);cam.rotation_euler=(Vector((0,0,.95))-cam.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.scene.render.resolution_y=560
    c.h.render.render(which+'_whole',72.2)
print('## helmet review complete',which,flush=True)

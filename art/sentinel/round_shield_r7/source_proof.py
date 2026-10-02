import sys,json,math
from pathlib import Path
import bpy
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'source_idle_r6'))
import source_common as r6
h=r6.h
bpy.ops.wm.open_mainfile(filepath='C:/Users/danjo/Downloads/Medieval+shields.blend')
shield=bpy.data.objects['Round shield']
for o in list(bpy.data.objects):
    if o!=shield:bpy.data.objects.remove(o,do_unlink=True)
# Neutral source material avoids misleading the missing texture as a real finish.
mat=bpy.data.materials.new('Source_geometry_neutral');mat.use_nodes=True
bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.32,.38,.44,1);bs.inputs['Roughness'].default_value=.7
shield.data.materials.clear();shield.data.materials.append(mat)
h.render.HERE=HERE;cfg,cam=h.render.setup();cam.data.ortho_scale=.65
bpy.context.scene.render.resolution_x=500;bpy.context.scene.render.resolution_y=500
for label,loc in [('source_front',(0,-3,0)),('source_back',(0,3,0)),('source_side',(3,-.01,0)),('source_threequarter',(2,-3,1))]:
    cam.location=loc;target=Vector((0,-.06,0));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.scene.render.filepath=str(HERE/'out'/f'{label}.png');bpy.ops.render.render(write_still=True)
# Sample radial board profile without changing the donor mesh.
profile=[]
for lo,hi in [(0,.04),(.08,.12),(.18,.21),(.23,.25)]:
    vals=[v.co.y for v in shield.data.vertices if lo<=math.hypot(v.co.x,v.co.z)<hi]
    profile.append(dict(radius=[lo,hi],count=len(vals),min_y=min(vals),max_y=max(vals)))
(HERE/'source_profile.json').write_text(json.dumps(profile,indent=2))

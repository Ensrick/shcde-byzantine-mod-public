"""Compare original skirt topology in bind and mounted spaces without editing."""
import json
from pathlib import Path
import sys
import bpy
from mathutils import Vector
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here));sys.path.insert(1,str(here.parent/'cosmetics_r12'))
import fit
source=sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.open_mainfile(filepath=source)
for o in bpy.context.scene.objects:
    o.hide_viewport=False;o.hide_set(False)
fit.update()
bank=json.loads(bpy.context.scene['r12_bank'])
obj=bpy.data.objects[bank['copies']['Hospitaller R11 | rider body']]
p,f,ids=fit.body_regions(obj)
for name in ('outer_skirt','mail_skirt'):
    raw=[obj.matrix_world@obj.data.vertices[i].co for i in ids[name]]
    print(name,json.dumps(dict(bounds=[[min(v[j] for v in raw) for j in range(3)],[max(v[j] for v in raw) for j in range(3)]],
          sample=[dict(i=i,rest=list(obj.matrix_world@obj.data.vertices[i].co),posed=list(p[i])) for i in sorted(ids[name])[:12]])))
rig=bpy.data.objects['Templar']
print('rest hip',list(rig.matrix_world@rig.data.bones['mixamorig:Hips'].head_local))

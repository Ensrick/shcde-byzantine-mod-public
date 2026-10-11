"""Actual unsimulated template/body intersections on the new source pose."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common_r17 import *
from common import GARMENTS
source=ROOT/'body_n/inspection_precloth.blend'
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
for o in bpy.context.scene.objects:
    for m in o.modifiers:
        if m.type in ('CLOTH','COLLISION'):
            m.show_viewport=False
frame(1)
body=bpy.data.objects['Foot R1 | body']
body.hide_viewport=False
body.hide_set(False)
surface=fit.evaluated(body)
rows=[]
for role,name in zip(('mantle','cloak'),GARMENTS):
    obj=bpy.data.objects[name]
    obj.hide_viewport=False
    obj.hide_set(False)
    enabled=[m for m in obj.modifiers if m.show_viewport]
    for m in enabled:
        m.show_viewport=False
    fit.update()
    shape=fit.evaluated(obj)
    pairs=fit.crossings(*shape,*surface)
    points=shape[0]
    repair=fit.clear_surface(points,shape[1],*surface,Vector((0,1,0)),step=.01,iterations=80)
    rows.append(dict(role=role,vertices=len(points),source_crossings=len(pairs),initial_backfit=repair,
        intersecting_height_range=[min(shape[0][v].z for i,j in pairs for v in shape[1][i]),
            max(shape[0][v].z for i,j in pairs for v in shape[1][i])] if pairs else None))
dump(ROOT/'cloth_rest_diagnostic.json',dict(source_sha256=sha(source),rows=rows))
print(json.dumps(rows),flush=True)

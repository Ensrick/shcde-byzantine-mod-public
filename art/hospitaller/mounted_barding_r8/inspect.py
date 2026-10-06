"""Inventory the actual visible tack and coincident-seam-connected components."""
import json
import sys
from pathlib import Path
import bpy
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from tack import parts

source,report=map(Path,sys.argv[sys.argv.index('--')+1:][:2])
bpy.ops.wm.open_mainfile(filepath=str(source))
inventory=[]
for o in bpy.context.scene.objects:
    if o.type!='MESH' or o.hide_render:
        continue
    if not any(word in o.name.lower() for word in ('naminoff','bridle','strap','tack','saddle')):
        p=np.array([list(o.matrix_world@v.co) for v in o.data.vertices])
        print('OTHER',o.name,len(p),p.min(0).tolist(),p.max(0).tolist(),flush=True)
        continue
    o.hide_viewport=False
    o.hide_set(False)
    p=np.array([list(o.matrix_world@v.co) for v in o.data.vertices])
    inventory.append({'name':o.name,'vertices':len(p),'faces':len(o.data.polygons),
                      'parent':o.parent.name if o.parent else None,'parent_bone':o.parent_bone,
                      'materials':[m.name if m else None for m in o.data.materials],
                      'modifiers':[(m.name,m.type,m.show_render) for m in o.modifiers],
                      'parts':parts(o)})
report.parent.mkdir(parents=True,exist_ok=True)
assert not report.exists()
report.write_text(json.dumps(inventory,indent=2))
for o in inventory:
    print(o['name'],o['vertices'],o['faces'],flush=True)
    for p in o['parts']:
        print(' ',p['id'],p['vertices'],p['minimum'],p['maximum'],flush=True)

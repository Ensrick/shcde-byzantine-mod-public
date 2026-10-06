"""Read-only baseline geometry and available horse action inventory."""
import json
import sys
from collections import Counter
from pathlib import Path
import bpy

source, out = [Path(p) for p in sys.argv[sys.argv.index('--')+1:][:2]]
bpy.ops.wm.open_mainfile(filepath=str(source))
report = {'actions': [{ 'name': a.name, 'range': list(a.frame_range)} for a in bpy.data.actions],
          'bones': {b.name: list(b.head) for b in bpy.data.objects['AnimalArmature'].pose.bones}, 'meshes': {}}
for name in ('Crusader R3 | full neck cloth drape', 'Mounted front cloth caparison'):
    if name not in bpy.data.objects:
        continue
    o = bpy.data.objects[name]
    ec = Counter(tuple(sorted((a,b))) for f in o.data.polygons
                 for a,b in zip(list(f.vertices), list(f.vertices)[1:]+list(f.vertices)[:1]))
    boundary = sorted({i for e,n in ec.items() if n==1 for i in e})
    report['meshes'][name] = {'vertices': len(o.data.vertices), 'boundary': [[i, list(o.matrix_world@o.data.vertices[i].co)] for i in boundary],
                            'first_ring': [[i,list(o.matrix_world@o.data.vertices[i].co)] for i in range(min(100,len(o.data.vertices)))]}
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(report,indent=2))

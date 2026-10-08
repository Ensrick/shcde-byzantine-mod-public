"""Read-only inventory of the actual R28 cloth, original cages and contacts."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent/'mounted_posture_r14'))
import fit
import bpy
import numpy as np

p = argparse.ArgumentParser()
p.add_argument('--scene', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
assert hashlib.sha256(a.scene.read_bytes()).hexdigest() == '0e4ced71adf2b8018adc267924f518dc79adedf33444019f7883c22ea413384d'
assert not a.out.exists()
bpy.ops.wm.open_mainfile(filepath=str(a.scene))
s = bpy.context.scene
for obj in s.objects:
    obj.hide_viewport = False
    obj.hide_set(False)
bank = json.loads(s['r12_bank'])
roles = ('shoulder mantle', 'back cape')
names = [bank['copies']['Hospitaller R11 | '+r] for r in roles]
names += ['R14 | fitted '+r for r in roles]
names += ['Hospitaller '+r for r in roles]
rows = []
for name in names:
    o = bpy.data.objects[name]
    mod = [dict(name=m.name, type=m.type, viewport=m.show_viewport, render=m.show_render,
                object=getattr(getattr(m, 'object', None), 'name', None)) for m in o.modifiers]
    groups = {}
    for v in o.data.vertices:
        for g in v.groups:
            label = o.vertex_groups[g.group].name
            item = groups.setdefault(label, dict(count=0, minimum=1., maximum=0.))
            item['count'] += 1
            item['minimum'] = min(item['minimum'], g.weight)
            item['maximum'] = max(item['maximum'], g.weight)
    phases = []
    for frame in (1,48,69,83,95,103,106,111,144):
        s.frame_set(frame)
        co, faces = fit.evaluated(o)
        arr = np.array(co)
        phases.append(dict(frame=frame, vertices=len(co), triangles=len(faces),
                           minimum=arr.min(axis=0).tolist(), maximum=arr.max(axis=0).tolist()))
    rows.append(dict(name=name, base_vertices=len(o.data.vertices), parent=getattr(o.parent,'name',None),
                     matrix=[list(r) for r in o.matrix_world], groups=groups, modifiers=mod,
                     keys=len(o.data.shape_keys.key_blocks) if o.data.shape_keys else 0,
                     attributes=[dict(name=t.name,type=t.data_type,domain=t.domain) for t in o.data.attributes],
                     materials=[m.name for m in o.data.materials], phases=phases))
visible = [o for o in s.objects if o.type=='MESH' and not o.hide_render and o.name not in names[:2]]
baseline = []
for frame in (1,48,69,83,95,103,106,111,144):
    s.frame_set(frame)
    surfaces = {o.name: fit.evaluated(o) for o in visible}
    for name in names[:2]:
        points, faces = fit.evaluated(bpy.data.objects[name])
        contacts = {}
        for target,(other,triangles) in surfaces.items():
            count = len(fit.crossings(points,faces,other,triangles))
            if count:
                contacts[target] = count
        baseline.append(dict(frame=frame,garment=name,contacts=contacts))
inventory = dict(source_sha256=hashlib.sha256(a.scene.read_bytes()).hexdigest(),
                 bank=bank,cloth=rows,visible_meshes=[o.name for o in visible],contacts=baseline,
                 fields=[dict(name=o.name,type=o.field.type,strength=o.field.strength,noise=o.field.noise)
                         for o in s.objects if o.field and o.field.type!='NONE'])
a.out.parent.mkdir(parents=True,exist_ok=True)
a.out.write_text(json.dumps(inventory,indent=2))
print(json.dumps(dict(cloth=[dict(name=r['name'],vertices=r['base_vertices'],keys=r['keys'],modifiers=r['modifiers'])
                             for r in rows],baseline=baseline),indent=2))

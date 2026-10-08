"""Read-only cape contact attribution; no containment or collision-clean claim."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'mounted_posture_r14'))
import bpy
import fit
import numpy as np
from mathutils import Vector

p = argparse.ArgumentParser()
p.add_argument('--scene',type=Path,required=True)
p.add_argument('--samples',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
assert not a.out.exists()
bpy.ops.wm.open_mainfile(filepath=str(a.scene))
s = bpy.context.scene
bank = json.loads(s['r12_bank'])
mantle = bpy.data.objects[bank['copies']['Hospitaller R11 | shoulder mantle']]
control = bpy.data.objects['R30 free native back cape']
control.data.calc_loop_triangles()
triangles = [tuple(t.vertices) for t in control.data.loop_triangles]
surfaces = list(bpy.data.collections['R29 actual equipped surfaces'].objects)
assert mantle in surfaces
for o in surfaces:
    o.hide_viewport = False
    o.hide_set(False)
    for m in o.modifiers:
        if m.type in ('CLOTH','COLLISION'):
            m.show_viewport = m.show_render = False
data = np.load(a.samples)
rows = []
for frame in (1,49,103,144):
    s.frame_set(frame)
    for kind in ('anchors','raw'):
        points = [Vector(co) for co in data['back cape::'+kind][frame-1]]
        contacts = {}
        for o in surfaces:
            other,faces = fit.evaluated(o)
            pairs = fit.crossings(points,triangles,other,faces)
            if pairs:
                vertices = {v for i,j in pairs for v in triangles[i]}
                contacts[o.name] = dict(triangle_pairs=len(pairs),
                    cape_triangles=len({i for i,j in pairs}),
                    cape_vertices=len(vertices),
                    cape_row_extent=[min(v//41 for v in vertices),max(v//41 for v in vertices)])
        rows.append(dict(frame=frame,kind=kind,contacts=contacts))
        print('CAPE_CONTACTS',frame,kind,json.dumps(contacts),flush=True)
a.out.parent.mkdir(parents=True,exist_ok=True)
a.out.write_text(json.dumps(dict(scene_sha256=hashlib.sha256(a.scene.read_bytes()).hexdigest(),
    samples_sha256=hashlib.sha256(a.samples.read_bytes()).hexdigest(),phases=rows,
    limitations=['Segment/triangle crossings, not containment or continuous substep certification',
                 'Intentional sewn/overlapped regions remain unclassified']),indent=2)+'\n')

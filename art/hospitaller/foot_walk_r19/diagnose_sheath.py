"""Actual sheath topology and initial/frozen cape contacts, without a rebake."""
import argparse
import sys
from pathlib import Path

import bmesh
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import *

p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
bake=json.loads(a.source.with_name('bake.json').read_text())
assert sha(a.source)==bake['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
sheath=bpy.data.objects['Foot R1 | short sheath']
sheath.hide_viewport=False
sheath.hide_set(False)
rows=[]
for f in (1,121,161,201,241):
    frame(f)
    surface=fit.evaluated(sheath)
    bm=bmesh.new()
    vertices=[bm.verts.new(p) for p in surface[0]]
    for face in surface[1]:
        bm.faces.new([vertices[i] for i in face])
    topology=dict(vertices=len(vertices),faces=len(surface[1]),boundary_edges=sum(e.is_boundary for e in bm.edges),
        nonmanifold_edges=sum(not e.is_manifold for e in bm.edges))
    bm.free()
    cape=bpy.data.objects[next(g['display'] for g in bake['garments'] if g['role']=='cloak')]
    on=[m for m in cape.modifiers if m.show_viewport]
    visible=fit.evaluated(cape)
    for m in on:
        m.show_viewport=False
    fit.update()
    raw=fit.evaluated(cape)
    for m in on:
        m.show_viewport=True
    fit.update()
    rows.append(dict(frame=f,sheath_topology=topology,raw=len(fit.crossings(*raw,*surface)),
        visible=len(fit.crossings(*visible,*surface)),sheath_bounds=[[min(p[i] for p in surface[0]),
            max(p[i] for p in surface[0])] for i in range(3)]))
dump(a.out,dict(candidate_sha256=bake['candidate_sha256'],rows=rows))
print('SHEATH DIAGNOSTIC',rows,flush=True)

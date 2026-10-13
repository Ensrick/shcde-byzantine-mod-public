"""Bounded shoulder-fit/lift observations; not physical or visual acceptance."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import fit,frame,sha,dump

source=Path(sys.argv[sys.argv.index('--source')+1])
out=Path(sys.argv[sys.argv.index('--out')+1])
r=json.loads(source.with_name('bake.json').read_text())
assert sha(source)==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
g=next(x for x in r['garments'] if x['role']=='mantle')
native=bpy.data.objects[g['object']]
display=bpy.data.objects[g['display']]
assert not display.hide_render
display.hide_viewport=False
display.hide_set(False)
cloth=next(m for m in native.modifiers if m.type=='CLOTH')
pin=native.vertex_groups[cloth.settings.vertex_group_mass].index
weights=np.array([next((x.weight for x in v.groups if x.group==pin),0.) for v in native.data.vertices])
for mod in display.modifiers:
    mod.show_viewport=False
raw=np.load(source.with_name('native_cloth.npz'))['mantle']
goals=np.array([list(v.co) for v in native.data.vertices])
assert len(goals)==len(weights)==raw.shape[1]
rows=[]
for phase in range(121,242):
    frame(phase)
    matrix=np.array(native.matrix_world)
    def world(coords):
        return coords@matrix[:3,:3].T+matrix[:3,3]
    delta=world(raw[phase-1])-world(goals)
    distance=np.linalg.norm(delta,axis=1)
    rows.append(dict(frame=phase,hard_goal_max=float(distance[weights>.99].max()),
        free_above_005=int((delta[weights==0,2]>.05).sum()),
        free_z_median=float(np.median(delta[weights==0,2])),
        free_z_max=float(delta[weights==0,2].max()),
        graded_displacement_median=float(np.median(distance[(weights>0)&(weights<=.99)]))))
dump(out,dict(source_sha256=sha(source),mantle=g['display'],native=g['object'],
    hard_pins=int((weights>.99).sum()),graded_pins=int(((weights>0)&(weights<=.99)).sum()),free_vertices=int((weights==0).sum()),rows=rows,
    maximum_hard_goal_error=max(x['hard_goal_max'] for x in rows),
    limitation='Positive world-Z relative to transformed fitted initial cloth, not a requirement to preserve rest pose. Lower lift is not proof of shoulder coverage, material quality or contact clearance.'))
print('R25 SHAPE OBSERVATIONS',len(rows),rows[65],flush=True)

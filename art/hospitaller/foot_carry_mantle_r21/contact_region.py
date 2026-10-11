"""Identify actual mesh regions touched by the rejected sprint pommel."""
import sys
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import *
source=Path(sys.argv[sys.argv.index('--source')+1])
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
frame(133)
body=bpy.data.objects['Foot R1 | body']
body.hide_viewport=False
body.hide_set(False)
points,faces=fit.evaluated(body)
pommel=bpy.data.objects['Foot R6 | R4 | Arming Sword D octagonal pommel']
pairs=fit.crossings(*fit.evaluated(pommel),points,faces)
ids={v for _,f in pairs for v in faces[f]}
groups=Counter()
for i in ids:
    weights=body.data.vertices[i].groups
    if weights:
        g=max(weights,key=lambda g:g.weight)
        groups[body.vertex_groups[g.group].name]+=1
print('ACTUAL POMMEL CONTACT REGIONS',groups,flush=True)
print('POMMEL BOUNDS',[[min(v[i] for v in fit.evaluated(pommel)[0]),max(v[i] for v in fit.evaluated(pommel)[0])] for i in range(3)],flush=True)

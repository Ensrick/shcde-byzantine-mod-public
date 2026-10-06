"""R51d helper: export the Kenchoo body's per-vertex bone weights (read only).

The Border Rider reference .blend does not hold the horse (the pipeline appends it), so this opens the R42 Mameluke
scene read-only and uses its 'Kenchoo_Body_CC0_Gaits_PROOF', asserting that its face list is identical to the captured
horse collider (capture_topology.json), i.e. the same mesh and vertex order. Summed weight per bone family:
tail (Tail*), lower legs (*LowerLeg*, FF*, FFB*), upper legs (*UpperLeg*, BackLeg*), head+neck (Head, Neck*, Ear*).
Output: D:/CodexArt/shcde-mameluke-design/design_r51/horse_weights.npz
    pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend <R42 Mameluke .blend> -Script <this> -Tag claude_mameluke_r51_hweights
"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import bpy
import numpy as np
W = Path('D:/CodexArt/shcde-mameluke-design/design_r51')
import json
body = bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
faces = [list(p.vertices) for p in body.data.polygons]
cap_faces = json.loads((W / 'capture_topology.json').read_text())['collider_faces']['Horse']
assert faces == cap_faces, 'R42 horse body differs from the captured horse'
names = [g.name for g in body.vertex_groups]
fam = {'tail': lambda n: n.startswith('Tail'),
       'lower_leg': lambda n: 'LowerLeg' in n or n.startswith('FF'),
       'upper_leg': lambda n: 'UpperLeg' in n or n.startswith('BackLeg'),
       'head_neck': lambda n: n.startswith(('Head', 'Neck', 'Ear'))}
out = {k: np.zeros(len(body.data.vertices)) for k in fam}
for v in body.data.vertices:
    for g in v.groups:
        n = names[g.group]
        for k, f in fam.items():
            if f(n): out[k][v.index] += g.weight
np.savez_compressed(W / 'horse_weights.npz', **out, groups=np.array(names))
print('## horse weights', len(body.data.vertices), {k: int((v > .5).sum()) for k, v in out.items()}, flush=True)

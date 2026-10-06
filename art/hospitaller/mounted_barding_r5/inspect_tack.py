"""Welded-component bounds identify straps separately from reins and bridle."""
import json
import sys
from pathlib import Path
from collections import defaultdict
import bpy
import numpy as np

source,out=map(Path,sys.argv[sys.argv.index('--')+1:][:2])
bpy.ops.wm.open_mainfile(filepath=str(source))
o=bpy.data.objects['Crusader R4 | forepart-cleared straps']
points=[o.matrix_world@v.co for v in o.data.vertices]
by_key=defaultdict(list)
for i,p in enumerate(points):
    by_key[tuple(round(v,5) for v in p)].append(i)
adj=[set() for _ in points]
for ids in by_key.values():
    for i in ids:
        adj[i].update(ids)
for e in o.data.edges:
    a,b=e.vertices
    adj[a].add(b)
    adj[b].add(a)
seen=set()
components=[]
for i in range(len(points)):
    if i in seen:
        continue
    ids=[]
    seen.add(i)
    stack=[i]
    while stack:
        j=stack.pop()
        ids.append(j)
        for k in adj[j]:
            if k not in seen:
                seen.add(k)
                stack.append(k)
    p=np.array([points[j][:] for j in ids])
    components.append({'index':len(components),'vertices':ids,'count':len(ids),
                       'minimum':p.min(0).tolist(),'maximum':p.max(0).tolist(),
                       'mean':p.mean(0).tolist()})
out.write_text(json.dumps({'components':components},indent=2))
print(json.dumps([{k:v for k,v in c.items() if k!='vertices'} for c in components]),flush=True)

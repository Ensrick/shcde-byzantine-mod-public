"""Read original prepared Nordwar asset, identify disconnected chest components."""
import bpy,json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
SOURCE=ROOT/'art/varangian/gear/_source/prepared/varangian_armour.blend'
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
out={'source':str(SOURCE),'sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'objects':[]}
for o in bpy.data.objects:
 if o.type!='MESH':continue
 adj={v.index:set() for v in o.data.vertices}
 for e in o.data.edges:a,b=e.vertices;adj[a].add(b);adj[b].add(a)
 remaining=set(adj);cs=[]
 while remaining:
  stack=[min(remaining)];remaining.remove(stack[0]);seen=set(stack)
  while stack:
   for v in adj[stack.pop()]:
    if v not in seen:seen.add(v);remaining.discard(v);stack.append(v)
  ps=[p for p in o.data.polygons if p.vertices[0] in seen];vs=[o.data.vertices[i].co for i in seen]
  cs.append({'id':len(cs),'vertices':len(vs),'faces':len(ps),'materials':sorted(set(p.material_index for p in ps)),
   'min':[min(v[k] for v in vs) for k in range(3)],'max':[max(v[k] for v in vs) for k in range(3)]})
 out['objects'].append({'name':o.name,'matrix':[list(row) for row in o.matrix_world],'materials':[m.name for m in o.data.materials],
  'modifiers':[(m.name,m.type) for m in o.modifiers],'components':cs})
(HERE/'chest_probe.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out),flush=True)

import bpy,json,numpy as np
from pathlib import Path
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_no_boss_r20'
source=R/'art/cataphract/review/shield_emblems_r19/_work/cataphract_chi_rho_r19.blend'
bpy.ops.wm.open_mainfile(filepath=str(source));ob=bpy.data.objects['Cataphract_Shield'];me=ob.data
# Weld by coordinate only for connected-island identification; original remains untouched.
keys=[tuple(round(x,6) for x in v.co) for v in me.vertices];edges={k:set() for k in keys}
for e in me.edges:
 a,b=[keys[i] for i in e.vertices];edges[a].add(b);edges[b].add(a)
seen=set();components=[]
for key in edges:
 if key in seen:continue
 stack=[key];part=set()
 while stack:
  k=stack.pop()
  if k in part:continue
  part.add(k);stack.extend(edges[k]-part)
 seen.update(part);ids={i for i,k in enumerate(keys) if k in part};faces=[p for p in me.polygons if all(i in ids for i in p.vertices)]
 coords=np.array([v.co[:] for v in me.vertices if v.index in ids])
 components.append({'vertices':len(ids),'faces':len(faces),'material_indices':sorted({p.material_index for p in faces}),'min':coords.min(0).tolist(),'max':coords.max(0).tolist(),'center':coords.mean(0).tolist()})
OUT.mkdir(parents=True,exist_ok=True);rec={'materials':[(s.material.name) for s in ob.material_slots],'modifiers':[(m.name,m.type) for m in ob.modifiers],'components':components}
(OUT/'probe.json').write_text(json.dumps(rec,indent=2));print('## shield components',json.dumps(rec),flush=True)

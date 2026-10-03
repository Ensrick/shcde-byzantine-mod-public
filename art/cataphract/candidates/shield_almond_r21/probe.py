import bpy,json,numpy as np
from pathlib import Path
R=Path(__file__).resolve().parents[4]
with bpy.data.libraries.load(str(R/'art/vanguard/gear/_source/prepared/kite_shield.blend'),link=False) as (src,dst):dst.meshes=['Kite_Shield_Model']
me=dst.meshes[0];keys=[tuple(round(x,6) for x in v.co) for v in me.vertices];edges={k:set() for k in keys}
for e in me.edges:
 a,b=[keys[i] for i in e.vertices];edges[a].add(b);edges[b].add(a)
seen=set();pieces=[]
for key in edges:
 if key in seen:continue
 stack=[key];part=set()
 while stack:
  k=stack.pop()
  if k in part:continue
  part.add(k);stack.extend(edges[k]-part)
 seen.update(part);ids={i for i,k in enumerate(keys) if k in part};faces=[p for p in me.polygons if all(i in ids for i in p.vertices)]
 if not faces or not all(p.material_index==0 for p in faces):continue
 co=np.array([me.vertices[i].co[:] for i in ids]);pieces.append({'vertices':len(ids),'faces':len(faces),'center':co.mean(0).tolist(),'lo':co.min(0).tolist(),'hi':co.max(0).tolist(),'max_xz_radius':float(np.linalg.norm(co[:,[0,2]],axis=1).max())})
print('## boss components',json.dumps(pieces),flush=True)
(R/'art/cataphract/review/shield_almond_r21/boss_inventory.json').write_text(json.dumps(pieces,indent=2))

"""Calibrate unchanged torso islands and human-authored scale texture donor."""
from pathlib import Path
import json,hashlib,bpy,numpy as np
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text());bpy.ops.wm.open_mainfile(filepath=I['source_scene']);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
o=bpy.data.objects['Mameluke_Dark_Metal_Lamellar_R8'];m=o.material_slots[0].material;uv=o.data.uv_layers.active
selected=[];ids=set();uvs=[]
for p in o.data.polygons:
 cs=[uv.data[l].uv for l in p.loop_indices];u,v=np.mean(cs,axis=0)
 if p.material_index==0 and v>.665 and u<.687:
  selected.append(p.index);ids.update(p.vertices);uvs.extend([list(c) for c in cs])
assert len(selected)>100
adj={i:set() for i in ids}
for e in o.data.edges:
 a,b=e.vertices
 if a in ids and b in ids:adj[a].add(b);adj[b].add(a)
parts=[];todo=set(ids)
while todo:
 stack=[min(todo)];part=set()
 while stack:
  k=stack.pop()
  if k in part:continue
  part.add(k);stack.extend(adj[k]-part)
 todo-=part;ps=[p for p in selected if o.data.polygons[p].vertices[0] in part];co=np.array([o.data.vertices[i].co for i in part]);tex=np.array([uv.data[l].uv for pi in ps for l in o.data.polygons[pi].loop_indices])
 parts.append(dict(vertices=len(part),faces=len(ps),local_bounds=[co.min(0).tolist(),co.max(0).tolist()],uv_bounds=[tex.min(0).tolist(),tex.max(0).tolist()] if len(tex) else None))
field=m.node_tree.nodes['Original_Plate_Detail_Helmet_Dark_Metal_R8']
donor=H.parents[2].parent/'shcde-byzantine-mod/art/mameluke/asset_review_r2/_source/H9/source/model/model/textures'
sources={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in donor.glob('Armor001_*')}
result=dict(object=o.name,selected_faces=selected,selected_vertices=sorted(ids),parts=parts,palette=[list(field.inputs[k].default_value) for k in [1,2]],donor_sources=sources)
(H/'selection.json').write_text(json.dumps(result,indent=2));print('## calibrated torso fields',len(selected),len(ids),parts,'palette',result['palette'],flush=True)

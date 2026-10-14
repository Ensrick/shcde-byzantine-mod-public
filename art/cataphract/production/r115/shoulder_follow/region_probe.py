"""Resolve the complete faulty skin islands instead of cutting at an arbitrary height."""
from pathlib import Path
import bpy,sys,json
import numpy as np
H=Path(__file__).resolve().parent;R=H.parents[4];sys.path.insert(0,str(R/'art/cataphract/review/relaxed_idle_r109'))
import native as n
rec=n.read(H.parent/'forward_cuff_D_receipt.json');path=R/rec['scene'];assert n.sha(path)==rec['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
ob=next(o for o in s.objects if not o.hide_render and o.name.endswith('Full_Original_Torso'));q,t=n.gk.world_mesh(ob);names={g.index:g.name for g in ob.vertex_groups};weights=[{names[g.group]:g.weight for g in v.groups} for v in ob.data.vertices]
bad={i for i,w in enumerate(weights) if w.get('pelvis',0)>.999};adj={i:set() for i in bad}
for e in ob.data.edges:
 a,b=e.vertices
 if a in bad and b in bad:adj[a].add(b);adj[b].add(a)
bins={}
for i in bad:bins.setdefault(tuple(np.round(q[i],5)),[]).append(i)
for ids in bins.values():
 for i in ids:adj[i].update(set(ids)-{i})
regions=[];todo=set(bad)
while todo:
 seed=todo.pop();seen={seed};queue=[seed]
 while queue:
  for j in adj[queue.pop()]-seen:seen.add(j);todo.discard(j);queue.append(j)
 if max(q[list(seen),2])>1.96:
  regions.append({'ids':sorted(seen),'bounds':[q[list(seen)].min(0).tolist(),q[list(seen)].max(0).tolist()]})
out={'source_sha256':rec['scene_sha256'],'faulty_upper_skin_regions':regions,'weights':weights,'selection':'Complete graph-connected hip-only islands seeded at actual upper collar, with welded duplicate positions; inspect their anatomical bounds before fitting'}
(H/'region_probe.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8');print('## Shoulder complete islands',json.dumps([{k:v for k,v in x.items() if k!='ids'}|{'vertices':len(x['ids'])} for x in regions]),flush=True)

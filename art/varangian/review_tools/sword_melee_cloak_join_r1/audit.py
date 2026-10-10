"""Read-only native baseline cloth boundary and full motion capture."""
import bpy, sys, json, numpy as np
from pathlib import Path
from collections import Counter, defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
assert sha(SOURCE)==SOURCE_SHA
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
sc=bpy.context.scene
bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
inventory={}
for name in (WRAP,CAPE):
 o=bpy.data.objects[name]; edges=Counter(tuple(sorted((a,b))) for p in o.data.polygons for a,b in zip(p.vertices,list(p.vertices)[1:]+list(p.vertices)[:1]))
 boundary=[e for e,n in edges.items() if n==1]; adj=defaultdict(list)
 for a,b in boundary:adj[a].append(b);adj[b].append(a)
 paths=[];unused=set(adj)
 while unused:
  start=min(unused);path=[start];prev=None;cur=start
  while True:
   unused.discard(cur);choices=[x for x in adj[cur] if x!=prev and x in unused]
   if not choices:break
   nxt=min(choices);path.append(nxt);prev,cur=cur,nxt
  paths.append(path)
 samples=[]
 for f in range(163):
  sc.frame_set(f);bpy.context.view_layer.update()
  samples.append(np.array([o.matrix_world@v.co for v in o.data.shape_keys.key_blocks[f'Native cloth {f:03}'].data]))
 samples=np.array(samples)
 np.savez_compressed(OUT/('wrap_baseline.npz' if name==WRAP else 'cape_baseline.npz'),positions=samples,faces=np.array([list(p.vertices) for p in o.data.polygons]),boundary=np.array(boundary))
 inventory[name]={'vertices':len(o.data.vertices),'faces':len(o.data.polygons),'boundary_paths':paths,'boundary_frame0':[[i,*samples[0,i].tolist()] for i in sorted(adj)],'modifiers':[{'name':m.name,'type':m.type,'viewport':m.show_viewport,'render':m.show_render} for m in o.modifiers],'material_names':[m.name for m in o.data.materials],'bounds0':[samples[0].min(0).tolist(),samples[0].max(0).tolist()]}
record('baseline_inventory.json',{'candidate_sha256':SOURCE_SHA,'cloth':inventory,'original_visible_meshes':[o.name for o in sc.objects if o.type=='MESH' and not o.hide_render],'coverage':'Original frozen base vertices at each native integer frame; cloth boundaries exclude Solidify shell. No contact or continuity pass implied.'})
record('failed_evidence_inventory.json',{'author_report':'Looks like the cloak is cut into two pieces','source_sha256':SOURCE_SHA,'source_preserved':True,'installed_state':'Preview only; no game installation','files':{p.relative_to(ROOT).as_posix():sha(p) for p in sorted(FAILED.iterdir()) if p.is_file()},'shared_workers':'No owned Varangian runner active at inspection; other sessions left untouched'})
print('AUDITED',[(n,d['vertices'],d['faces'],[len(p) for p in d['boundary_paths']]) for n,d in inventory.items()],flush=True)

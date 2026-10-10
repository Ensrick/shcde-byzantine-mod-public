"""Same connected-component regression on frozen baseline and saved candidate."""
import bpy,sys,json
from pathlib import Path
from collections import defaultdict,Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
def measure(objects):
 adj=defaultdict(set);edges=Counter();off=0
 for o in objects:
  for p in o.data.polygons:
   for a,b in zip(p.vertices,list(p.vertices)[1:]+list(p.vertices)[:1]):
    a+=off;b+=off;adj[a].add(b);adj[b].add(a);edges[tuple(sorted((a,b)))]+=1
  off+=len(o.data.vertices)
 unused=set(adj);counts=[]
 while unused:
  start=unused.pop();stack=[start];count=0
  while stack:
   i=stack.pop();count+=1
   for j in adj[i]&unused:unused.remove(j);stack.append(j)
  counts.append(count)
 return {'connected_surface_components':len(counts),'component_vertices':counts,'nonmanifold_edge_count':sum(n>2 for n in edges.values()),'used_vertices':off}
assert sha(SOURCE)==SOURCE_SHA;bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
red=measure([bpy.data.objects[WRAP],bpy.data.objects[CAPE]]);assert red['connected_surface_components']>1
r=json.loads((OUT/'manifest.json').read_text());assert sha(OUT/r['candidate'])==r['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(OUT/r['candidate']),load_ui=False)
green=measure([bpy.data.objects[r['garment']]]);passed=green['connected_surface_components']==1 and green['nonmanifold_edge_count']==0
record('structure_regression.json',{'source_sha256':SOURCE_SHA,'candidate_sha256':r['candidate_sha256'],'baseline_red':red,'candidate':green,'passed':passed,'scope':'Actual saved garment topology connectivity; no visual, contact or naturalness certification'})
assert passed,green;print('STRUCTURE_REGRESSION',red,green,flush=True)

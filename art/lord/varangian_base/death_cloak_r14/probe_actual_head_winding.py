"""Check whether convex-core witnesses are inside the actual source head skin."""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
from collections import Counter
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;witnesses=json.loads((folder/'head_core_probe.json').read_text())
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];head=bpy.data.objects['CC0_Head_Only']
for ob in bpy.context.scene.objects:
 for m in ob.modifiers:
  if m.type=='CLOTH':m.show_viewport=m.show_render=False
rows=[]
for row in witnesses['observations']:
 bpy.context.scene.frame_set(row['frame']);bpy.context.view_layer.update();v,t=gk.world_mesh(head);q,_=gk.world_mesh(cloth)
 edges=Counter(tuple(sorted((int(a),int(b)))) for tri in t for a,b in zip(tri,list(tri[1:])+[tri[0]]));tree=gk.world_bvh(head);samples=[]
 for witness in row['inside_pins']:
  index=witness['index'];p=q[index];r=v[t]-p;length=np.linalg.norm(r,axis=2);a,b,c=r[:,0],r[:,1],r[:,2]
  determinant=(a*np.cross(b,c)).sum(1);denom=length.prod(1)+(a*b).sum(1)*length[:,2]+(b*c).sum(1)*length[:,0]+(c*a).sum(1)*length[:,1]
  winding=float(np.arctan2(determinant,denom).sum()/(2*np.pi));samples.append(dict(index=index,winding=winding,nearest_surface_distance_m=float(tree.find_nearest(p)[3])))
 rows.append(dict(frame=row['frame'],boundary_edges=sum(n==1 for n in edges.values()),nonmanifold_edges=sum(n>2 for n in edges.values()),samples=samples))
result=dict(setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),observations=rows,
 scope='Actual source head triangle solid-angle winding at9 witness poses. Closed outward mesh magnitude1 denotes inside; holes/inconsistent normals limit that interpretation. Does not replace complete containment or cloth review.')
(folder/'actual_head_winding.json').write_text(json.dumps(result,indent=2));print('## Actual head witnesses',[(r['frame'],r['boundary_edges'],[(s['index'],round(s['winding'],3)) for s in r['samples']]) for r in rows],flush=True)

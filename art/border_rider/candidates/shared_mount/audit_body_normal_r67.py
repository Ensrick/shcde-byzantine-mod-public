import sys,json
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import bow_elbow_r67 as e
s=e.setup();rows=json.loads((e.c.OUT/'fit_probe.json').read_text());out=[]
for i in (0,3,7,24,31):
 for kind in ('before','after'):
  f,r=(e.old.apply(s,i,rows) if kind=='before' else e.apply(s,i,rows));p=f['pose']
  obj=e.base.warrior._STATE['display'];me=obj.data;co,tr=e.base.hc.ac.world_mesh(obj);co=np.array(co);tr=np.array(tr)
  roles=np.array([me.materials[me.polygons[t.polygon_index].material_index].name.split('.')[0] for t in me.loop_triangles])
  mask=(np.max(s['arm_weights']['all'][tr],axis=1)<.1)&(roles=='BR_R29_Padded_Torso_Team')
  cent=co[tr[mask]].mean(axis=(0,1));tree=BVHTree.FromPolygons(co.tolist(),tr[mask].tolist(),all_triangles=True)
  for side in 'lr':
   el=p.head('lowerarm_'+side);point,normal,idx,dist=tree.find_nearest(el)
   out.append(dict(phase=i+1,kind=kind,side=side,elbow=list(el),point=list(point),normal=list(normal),center=list(cent),distance=dist,sign=(el-point).dot(normal),normal_radial=normal.dot(point-e.Vector(cent))))
print('## NORMAL_AUDIT',json.dumps(out),flush=True)
(e.OUT/'_work/normal_audit.json').write_text(json.dumps(out,indent=2))

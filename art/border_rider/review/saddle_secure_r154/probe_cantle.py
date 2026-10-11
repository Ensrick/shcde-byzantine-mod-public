import json
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;q=np.load(O/'_work/saddle_geometry.npz');p=q['points'];t=q['triangles'];ids=json.loads((O/'saddle_inventory.json').read_bytes())['tack_components'][7]['vertices'];mask=np.all(np.isin(t,ids),axis=1);tree=BVHTree.FromPolygons(p,t[mask],all_triangles=True)
rows=[]
for x in (-.11,-.125,-.13,-.135):
 for y in (.005,.015,.025,.03):
  hit=tree.ray_cast(Vector((x,y,2)),Vector((0,0,-1)),1)
  if hit[0]:rows.append({'x':x,'y':y,'surface':list(hit[0]),'normal':list(hit[1])})
(O/'saddle_top_contacts.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8');print('## TOP CONTACTS',json.dumps(rows))

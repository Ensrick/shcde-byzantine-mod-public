"""Bounded geometry evidence for projected-collider collar stretching."""
from pathlib import Path
import json,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/lance_thrust_r65')
cap=np.load(W/'capture.npz');meta=json.loads((W/'capture_meta.json').read_text());probe=json.loads((H/'cloth_failure_probe6.json').read_text());f=probe['frame'];rows=[]
for n in ['Rider','Helmet','Lamellar_Front','Lamellar_Hind','Horse','Saddle']:
 tr=BVHTree.FromPolygons(cap['collider_'+n][f].tolist(),meta['faces']['collider_'+n]);row={'collider':n,'vertices':len(cap['collider_'+n][f]),'points':[]}
 for p in probe['positions']:
  v=Vector(p);nearest=tr.find_nearest(v);hit=tr.ray_cast(Vector((p[0],2,p[2])),Vector((0,-1,0)))
  row['points'].append({'position':p,'nearest':list(nearest[0]),'distance_m':nearest[3],'normal':list(nearest[1]),'signed_normal_distance_m':(v-nearest[0]).dot(nearest[1]),'rear_ray':list(hit[0]) if hit[0] else None})
 rows.append(row)
(H/'collar_geometry_diagnosis.json').write_text(json.dumps({'probe':probe,'colliders':rows,'coverage':'Actual captured meshes and nearest/ray observations at the worst edge; nearest normals are not a watertight containment test.'},indent=2))
print('## collar geometry',json.dumps(rows),flush=True)

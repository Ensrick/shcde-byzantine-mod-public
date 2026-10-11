import sys,json
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(P),str(R/'art/border_rider/review/stowed_lance_r144')]
import inspect_fitting as read,geometry_reader as geo,body_frame,build_sling as shapes,body_sling_c as sling
row=json.loads((O/'fitting_manifest.json').read_bytes())['sources'][0];bpy.ops.wm.open_mainfile(filepath=str(R/row['candidate']));read.frame(691);ref=np.load(P/'_work/body_reference.npz')['points'];chest,_=geo.world(bpy.data.objects['BR_R89_Chest_Clasp']);rot,off,_=body_frame.fit(ref,chest);g,_=geo.world(bpy.data.objects[row['guide']]);axis=g[1]-g[0];axis/=np.linalg.norm(axis);p,t,_,_,info=sling.fit(g[0],axis,rot,off,bpy.data.objects,geo.world,shapes);triangles=np.array([(f[0],f[i],f[i+1]) for f in t for i in range(1,len(f)-1)]);tree=BVHTree.FromPolygons(p,triangles,all_triangles=True);records=[]
for name in sling.BODY_NAMES:
 q,u=geo.world(bpy.data.objects[name]);other=BVHTree.FromPolygons(q,u,all_triangles=True);hits=tree.overlap(other);indices=sorted({int(i) for a,b in hits for i in triangles[a]});sections=sorted({int(i)//4 for i in indices});bad=[]
 for i in indices[:40]:
  point=p[i];near,n,k,d=other.find_nearest(Vector(point));local=rot.T@(point-off);bad.append({'vertex':i,'section':i//4,'local':local.tolist(),'nearest_world':list(near),'distance':d,'signed':float((point-np.array(near))@np.array(n))})
 records.append({'part':name,'pairs':len(hits),'sections':sections,'points':bad});print('## R152C SECTIONS',name,sections,flush=True)
np.savez_compressed(O/'_work/strap_c_static.npz',points=p,triangles=triangles)
(O/'diagnosis_c.json').write_text(json.dumps({'records':records,'centerline':info['centerline']},indent=2)+'\n')
print('## R152C FIRST',json.dumps(records[0]['points'][:8]),flush=True)

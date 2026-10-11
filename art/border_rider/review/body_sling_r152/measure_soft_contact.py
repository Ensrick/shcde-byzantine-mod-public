"""Quantify the actual remaining padded-garment contact, not just pair counts."""
import sys,json
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(P),str(R/'art/border_rider/review/stowed_lance_r144')]
import inspect_fitting as read,geometry_reader as geo,body_frame,build_sling as shapes,body_sling_l as sling
bank=json.loads((O/'fitting_manifest.json').read_bytes());ref=np.load(P/'_work/body_reference.npz')['points'];records=[]
for row in bank['sources']:
 bpy.ops.wm.open_mainfile(filepath=str(R/row['candidate']));poses=[]
 for frame in (691,706,721,736,751,766,781,796,811):
  read.frame(frame);chest,_=geo.world(bpy.data.objects['BR_R89_Chest_Clasp']);rot,off,_=body_frame.fit(ref,chest);guide,_=geo.world(bpy.data.objects[row['guide']]);axis=guide[1]-guide[0];axis/=np.linalg.norm(axis);p,f,_,_,_=sling.fit(guide[0],axis,rot,off,bpy.data.objects,geo.world,shapes);t=np.array([(face[0],face[i],face[i+1]) for face in f for i in range(1,len(face)-1)]);tree=BVHTree.FromPolygons(p,t,all_triangles=True);contacts=[]
  for name in ('BR_R89_Display_Warrior_Part_Upper','BR_R89_Loop_Fitted_Cloth'):
   q,u=geo.world(bpy.data.objects[name]);other=BVHTree.FromPolygons(q,u,all_triangles=True);pairs=tree.overlap(other)
   if not pairs:continue
   fs=sorted({int(a) for a,b in pairs});v=p[t[fs]];samples=np.concatenate([v.reshape(-1,3),v.mean(1),(v[:,0]+v[:,1])/2,(v[:,1]+v[:,2])/2,(v[:,2]+v[:,0])/2]);depth=0.
   for point in samples:
    near,n,i,d=other.find_nearest(Vector(point));depth=max(depth,max(0.,-float((point-np.array(near))@np.array(n))))
   contacts.append({'part':name,'triangle_pairs':len(pairs),'sampled_inward_depth_m':depth,'surface_samples':len(samples)})
  poses.append({'frame':frame,'contacts':contacts});print('## R152L SOFT CONTACT',row['id'],frame,contacts,flush=True)
 records.append({'id':row['id'],'source_sha256':row['candidate_sha256'],'poses':poses})
(O/'soft_contact_measurements.json').write_text(json.dumps({'method':'Nearest original garment-face normal on crossing-triangle vertices, edge middles and centroid; not clinical tissue penetration or closed-solid containment','records':records},indent=2)+'\n')

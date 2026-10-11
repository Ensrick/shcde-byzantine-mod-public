"""Measure corrected ribbon from the actual already-fitted native pole guides."""
import sys,json
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(R/'art/border_rider/review/flank_anchor_r151'),str(P),str(R/'art/border_rider/review/stowed_lance_r144')]
import probe,inspect_fitting as read,geometry_reader as geo,body_frame,build_sling as shapes,body_sling_clean as sling
bank=json.loads((O/'fitting_manifest.json').read_bytes());ref=np.load(P/'_work/body_reference.npz')['points'];records=[]
for row in bank['sources']:
 bpy.ops.wm.open_mainfile(filepath=str(R/row['candidate']));poses=[]
 for f in (691,706,721,736,751,766,781,796,811):
  read.frame(f);chest,_=geo.world(bpy.data.objects['BR_R89_Chest_Clasp']);rot,off,_=body_frame.fit(ref,chest);guide,_=geo.world(bpy.data.objects[row['guide']]);axis=guide[1]-guide[0];axis/=np.linalg.norm(axis);p,t,rp,rf,info=sling.fit(guide[0],axis,rot,off,bpy.data.objects,geo.world,shapes);parts=[]
  for ob in bpy.context.scene.objects:
   if ob.type=='MESH' and not ob.hide_render and ob.visible_camera and ob.name not in row['new_parts']:
    q,u=geo.world(ob)
    if len(u):parts.append((ob.name,q.min(0),q.max(0),BVHTree.FromPolygons(q,u,all_triangles=True)))
  triangles=[(face[0],face[i],face[i+1]) for face in t for i in range(1,len(face)-1)];hit=probe.collisions(p,triangles,parts);poses.append({'frame':f,'hits':hit});print('## R152 CLEAN PROBE',row['id'],f,hit,flush=True)
 records.append({'id':row['id'],'source_sha256':row['candidate_sha256'],'poses':poses})
(O/'probe_clean.json').write_text(json.dumps({'records':records},indent=2)+'\n')

"""Identify actual ribbon triangle crossings without excusing body contact."""
import sys,json
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/border_rider/review/stowed_lance_r144')]
import inspect_fitting as read,geometry_reader as geo
bank=json.loads((O/'fitting_manifest.json').read_bytes());records=[]
for row in bank['sources']:
 bpy.ops.wm.open_mainfile(filepath=str(R/row['candidate']));poses=[]
 for f in (691,721,751,781):
  read.frame(f);p,t=geo.world(bpy.data.objects[row['new_parts'][2]]);tree=BVHTree.FromPolygons(p,t,all_triangles=True);lo=p.min(0);hi=p.max(0);hits=[]
  for ob in bpy.context.scene.objects:
   if ob.type!='MESH' or ob.hide_render or not ob.visible_camera or ob.name in row['new_parts']:continue
   q,u=geo.world(ob)
   if not len(u) or np.any(hi<q.min(0)) or np.any(lo>q.max(0)):continue
   pairs=tree.overlap(BVHTree.FromPolygons(q,u,all_triangles=True))
   if pairs:
    faces=sorted({a for a,b in pairs});verts=sorted({v for a in faces for v in t[a]});sections=sorted({v//4 for v in verts});hits.append({'part':ob.name,'pairs':len(pairs),'strap_sections':sections,'bounds':[p[verts].min(0).tolist(),p[verts].max(0).tolist()]})
  poses.append({'frame':f,'hits':hits});print('## R152 DIAGNOSE',row['id'],f,hits,flush=True)
 records.append({'id':row['id'],'candidate_sha256':row['candidate_sha256'],'poses':poses})
(O/'strap_diagnosis_a.json').write_text(json.dumps({'records':records},indent=2)+'\n')

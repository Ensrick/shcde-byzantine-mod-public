import sys,json
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146';sys.path[:0]=[str(R/'art/border_rider/review/stowed_lance_r144')]
import inspect_fitting as read,geometry_reader as geo
raw=np.load(P/'_work/canonical_lance.npz');bank=json.loads((R/'art/border_rider/review/bow_invisible_r147/inputs.json').read_bytes());out=[]
for ident,f in (('standing_aim_0',702),('standing_aim_3',691),('standing_aim_4',696)):
 row=next(x for x in bank['actions'] if x['id']==ident);src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));read.frame(f)
 for bottom,label in ((np.array([-.03,.03,1.558604]),'cantle_top'),(np.array([-.148347,.06428,1.493]),'right_rear_socket')):
  hits=[];p=raw['points']+bottom;pt=BVHTree.FromPolygons(p,raw['triangles'],all_triangles=True)
  for ob in bpy.context.scene.objects:
   if ob.type!='MESH' or ob.hide_render or not ob.visible_camera:continue
   q,t=geo.world(ob)
   if np.any(p.max(0)<q.min(0)) or np.any(p.min(0)>q.max(0)):continue
   pairs=pt.overlap(BVHTree.FromPolygons(q,t,all_triangles=True))
   if pairs:hits.append({'object':ob.name,'pairs':len(pairs),'pole_z_range':[float(p[np.unique(np.array(raw['triangles'])[np.unique([a for a,b in pairs])])][:,2].min()),float(p[np.unique(np.array(raw['triangles'])[np.unique([a for a,b in pairs])])][:,2].max())]})
  out.append({'id':ident,'frame':f,'anchor':label,'hits':hits})
(O/'blockage_diagnostic.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8');print('## BLOCKAGE',json.dumps(out))

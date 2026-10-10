"""Read-only bounded saddle carry fitting search; never saves a scene."""
import sys,json
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path.insert(0,str(O))
import fit_carry as fit
import inspect_fitting as read

bank=json.loads((R/'art/border_rider/game_ready_r138/inputs.json').read_bytes())
with bpy.data.libraries.load(str(O/'_work/Approved_R143_Lance.blend'),link=False) as (a,b):b.objects=['R144_Canonical_Lance']
ob=b.objects[0];points=np.array([tuple(v.co) for v in ob.data.vertices]);ob.data.calc_loop_triangles();tri=[tuple(t.vertices) for t in ob.data.loop_triangles]
_,_,axes=np.linalg.svd(points-points.mean(0),full_matrices=False);oldaxis=axes[0];oldaxis*=1 if oldaxis[2]>0 else -1
q=points@oldaxis;butt=points[np.abs(q-q.min())<.015].mean(0)
reference=np.load(O/'_work/standing_aim_0_BR_Tack.npz')['points']
options=[]
for x in (-.425,-.49,-.55):
 for y in (.02,.16,.3):
  for dx,dy in ((0.,.16),(-.08,.28),(0.,.32)):
   axis=np.array([dx,dy,(1-dx*dx-dy*dy)**.5]);position=np.array([x,y,.75]);rotation=np.array(Vector(oldaxis).rotation_difference(Vector(axis)).to_matrix())
   options.append(dict(butt=position.tolist(),axis=axis.tolist(),points=fit.apply(points-butt,rotation,position),counts={},peak=0))
for row in (a for a in bank['actions'] if '_aim_' in a['id']):
 p=R/row['candidate'];assert read.sha(p)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));parts={n:read.obj(n) for n in ('Kenchoo_Body_CC0_Gaits_PROOF','Warrior_Part_Upper','Male_Peasant_Arms','BR_Quiver','VikingShieldWood')}
 for f in range(691,812,4):
  read.frame(f);tack,_=read.world(read.obj('BR_Tack'));rot,off,_=fit.rigid(reference,tack)
  trees={n:BVHTree.FromPolygons(*read.world(o),all_triangles=True) for n,o in parts.items()}
  for option in options:
   a=fit.apply(option['points'],rot,off);tree=BVHTree.FromPolygons(a,tri,all_triangles=True)
   counts={n:len(tree.overlap(target)) for n,target in trees.items()};option['peak']=max(option['peak'],*counts.values())
   for n,count in counts.items():option['counts'][n]=option['counts'].get(n,0)+count
 print('## PROBE',row['id'],'zero-contact positions',sum(o['peak']==0 for o in options),flush=True)
assert all(read.sha(R/a['candidate'])==a['candidate_sha256'] for a in bank['actions'] if '_aim_' in a['id'])
for option in options:del option['points']
(O/'fitting_search.json').write_text(json.dumps({'read_only':True,'frames':list(range(691,812,4)),'options':options},indent=2)+'\n',encoding='utf-8',newline='\n')
print('## ZERO CONTACT OPTIONS',json.dumps([o for o in options if o['peak']==0]),flush=True)

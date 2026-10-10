"""Bounded read-only complete independent phase fitting before any revision."""
import sys,json,shutil
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];sys.path.insert(0,str(O))
import inspect_fitting as read
import fit_carry as fit
from mathutils import Vector
D=O/'rejected_fit_b'
if not D.exists():
 D.mkdir()
 for name in ('fit_carry.py','audit_pairing.py','fitting_manifest.json','independent_pairing.json'):
  shutil.copyfile(O/name,D/name)
 for ext in ('.log','.err'):shutil.copyfile(R/('art/varangian/_scratch/logs/br_r144_pairing'+ext),D/('br_r144_pairing'+ext))
bank=json.loads((O/'fitting_manifest.json').read_bytes());reference=np.load(O/'_work/standing_aim_0_BR_Tack.npz')['points']
with bpy.data.libraries.load(str(O/'_work/Approved_R143_Lance.blend'),link=False) as (a,b):b.objects=['R144_Canonical_Lance']
ob=b.objects[0];points=np.array([tuple(v.co) for v in ob.data.vertices]);ob.data.calc_loop_triangles();tri=[tuple(t.vertices) for t in ob.data.loop_triangles]
_,_,axes=np.linalg.svd(points-points.mean(0),full_matrices=False);oldaxis=axes[0];oldaxis*=1 if oldaxis[2]>0 else -1;proj=points@oldaxis;bottom=points[np.abs(proj-proj.min())<.015].mean(0)
options=[]
for x in (-.425,-.49):
 for y in (.3,.4):
  for dx,dy in ((0.,.16),(-.08,.28),(0.,.32)):
   axis=np.array([dx,dy,(1-dx*dx-dy*dy)**.5]);butt=np.array([x,y,.75]);rot=np.array(Vector(oldaxis).rotation_difference(Vector(axis)).to_matrix());options.append({'butt':butt.tolist(),'axis':axis.tolist(),'points':fit.apply(points-bottom,rot,butt),'parts':{},'peak':0})
ordered=sorted(bank['sources'],key=lambda r:r['id']!='moving_aim_3')
for row in ordered:
 p=R/row['candidate'];assert read.sha(p)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));read.frame(691)
 cloth=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o.visible_camera and ('Cloth' in o.name or 'Mantle' in o.name)];assert cloth
 upper=[read.obj(n) for n in ('Warrior_Part_Upper','Male_Peasant_Arms','BR_Quiver','VikingShieldWood')]+cloth
 phases=[]
 for f in range(691,811,5):
  read.frame(f);a,_=read.world(read.obj('BR_Tack'));rot,off,_=fit.rigid(reference,a);phases.append((rot,off))
 carry=[]
 for option in options:
  if option['peak']:carry.append([]);continue
  arrays=[fit.apply(option['points'],rot,off) for rot,off in phases];carry.append([(BVHTree.FromPolygons(a,tri,all_triangles=True),a.min(0),a.max(0)) for a in arrays])
 for f in range(691,812,2):
  read.frame(f);trees=[]
  for ob in upper:
   a,t=read.world(ob);trees.append((ob.name,BVHTree.FromPolygons(a,t,all_triangles=True),a.min(0),a.max(0)))
  for option,gears in zip(options,carry):
   if option['peak']:continue
   for gt,lo,hi in gears:
    for name,tree,tlo,thi in trees:
     if np.any(hi<tlo) or np.any(lo>thi):continue
     count=len(gt.overlap(tree))
     if count:option['peak']=max(option['peak'],count);option['parts'][row['id']+'/'+name]=count
 print('## R144 INDEPENDENT FIT',row['id'],'surviving positions',sum(o['peak']==0 for o in options),flush=True)
for option in options:del option['points']
(O/'independent_fitting_search.json').write_text(json.dumps({'read_only':True,'lower_phases':24,'upper_phases':61,'options':options},indent=2)+'\n',encoding='utf-8',newline='\n')
print('## R144 independent fit survivors',json.dumps([o for o in options if o['peak']==0]),flush=True)

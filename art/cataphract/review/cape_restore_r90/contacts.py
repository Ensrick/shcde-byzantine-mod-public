from pathlib import Path
import bpy,sys,json,hashlib,numpy as np
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[3];sys.path.insert(0,str(R/'art/tools'))
import gear_kit as gk
r=json.loads((H/'scene_receipt.json').read_text());p=R/r['scene'];assert hashlib.sha256(p.read_bytes()).hexdigest()==r['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
a=bpy.data.objects['Cataphract_Native_Cloth_Cloak_R1'];b=bpy.data.objects['Cataphract_R83_Full_Original_Torso'];q,t=gk.world_mesh(a);v,f=gk.world_mesh(b)
x=BVHTree.FromPolygons(q.tolist(),t.tolist(),all_triangles=True);y=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True);pairs=x.overlap(y);ids=sorted(set(i for i,j in pairs));co=q[t[ids].ravel()];centers=q[t[ids]].mean(axis=1)
report={'scene':r['scene'],'scene_sha256':r['scene_sha256'],'scope':'Saved static full-scale cape, evaluated Solidify/Subsurf against actual torso','pairs':len(pairs),'unique_cape_triangles':len(ids),'cape_contact_bounds_min':co.min(0).tolist(),'cape_contact_bounds_max':co.max(0).tolist(),'centroid_height_range':np.quantile(centers[:,2],[0,.25,.5,.75,1]).tolist(),'below_1_9m_triangles':int((centers[:,2]<1.9).sum()),'triangles':ids,'interpretation':'Contact locations require visual review; no collision-free claim.'}
allrows=[]
for ob in bpy.context.scene.objects:
 if ob==a or ob.type!='MESH' or ob.hide_render:continue
 v,f=gk.world_mesh(ob)
 if not len(v) or np.any(v.max(0)<q.min(0)) or np.any(v.min(0)>q.max(0)):continue
 z=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True);cross=x.overlap(z)
 if cross:
  cc=q[t[sorted(set(i for i,j in cross))]].reshape(-1,3)
  allrows.append({'object':ob.name,'pairs':len(cross),'bounds_min':cc.min(0).tolist(),'bounds_max':cc.max(0).tolist()})
report['all_visible_surface_pairs']=allrows
(H/'contact_locations.json').write_text(json.dumps(report,indent=2)+'\n');print(report['pairs'],report['cape_contact_bounds_min'],report['cape_contact_bounds_max'],report['below_1_9m_triangles'],flush=True)

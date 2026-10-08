"""Measure actual inward-facing triangle dimensions on rigid private supports."""
import bpy,sys,json,numpy as np
from pathlib import Path
P=Path(__file__).parent.parent;sys.path.insert(0,str(P.parents[1]/'tools'))
import gear_kit as gk
cape=bpy.data.objects['Lord_R10_Native_Free_Cloak'];next(m for m in cape.modifiers if m.type=='CLOTH').show_viewport=False
bpy.context.scene.frame_set(120);bpy.context.view_layer.update();rows=[]
for name in ['R8H9 solid torso support','R10 active collision Lord_Helmet_Plane']:
 v,t=gk.world_mesh(bpy.data.objects[name]);q=v[t]-v.mean(0);n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);a=np.linalg.norm(n,axis=1)/2
 inward=np.einsum('ij,ij->i',n,q.mean(1))< -1e-12
 rows.append(dict(name=name,vertices=len(v),triangles=len(t),area_percentiles_m2=np.percentile(a,[0,1,10,50,90,100]).tolist(),inward_faces=[dict(triangle=int(i),area_m2=float(a[i]),vertices=t[i].tolist()) for i in np.flatnonzero(inward)],below_one_square_millimeter=int((a<1e-6).sum())))
Path(sys.argv[-1]).write_text(json.dumps(rows,indent=2));print('## Proxy sliver dimensions',[(r['name'],r['area_percentiles_m2'],len(r['inward_faces'])) for r in rows],flush=True)

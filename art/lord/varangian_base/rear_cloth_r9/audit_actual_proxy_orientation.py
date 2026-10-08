"""Check actual native collider winding, without reorienting test normals.

ClosedSurfaceClearance uses absolute winding for containment and reorients
individual plane normals for a diagnostic. Neither verifies native Collision
normals. Read actual evaluated triangle order and signed enclosed volume.
"""
import bpy,sys,json,numpy as np
from pathlib import Path
P=Path(__file__).parent.parent;sys.path[:0]=[str(P.parents[1]/'tools')]
import gear_kit as gk
cape=bpy.data.objects['Lord_R10_Native_Free_Cloak'];next(m for m in cape.modifiers if m.type=='CLOTH').show_viewport=False
names=['R10 active collision Lord_Helmet_Cylinder.001','R10 active collision Lord_Helmet_Plane','R8H9 solid torso support','R8H14 closed upper sleeve r','R8H14 closed upper sleeve l']
rows=[]
for f in [120,150,170,180,240,300]:
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update()
 for name in names:
  ob=bpy.data.objects[name];v,t=gk.world_mesh(ob);center=v.mean(0);q=v[t]-center
  n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);length=np.linalg.norm(n,axis=1);valid=length>1e-12
  signs=np.einsum('ij,ij->i',n[valid],q[valid].mean(1))
  volume=float(np.einsum('ij,ij->i',q[:,0],np.cross(q[:,1],q[:,2])).sum()/6)
  rows.append(dict(frame=f,name=name,signed_volume_m3=volume,centroid_inward_faces=int((signs< -1e-12).sum()),faces=len(t),zero_area_triangles=int((~valid).sum()),use_normal=ob.collision.use_normal,use_culling=ob.collision.use_culling))
Path(sys.argv[-1]).write_text(json.dumps(dict(observations=rows,scope='Actual native evaluated triangle winding, no absolute-winding or normal-flip correction. Centroid inward count is diagnostic only for concave moving surfaces.'),indent=2))
print('## Actual closed proxy orientation',[(r['frame'],r['name'],r['signed_volume_m3'],r['centroid_inward_faces']) for r in rows],flush=True)

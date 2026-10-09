"""Actual helmet containment; UV-seam duplicate vertices are not geometric holes."""
import bpy,bmesh,json,sys,hashlib,numpy as np
from pathlib import Path
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cl=next(m for m in cloth.modifiers if m.type=='CLOTH');g=cloth.vertex_groups[cl.settings.vertex_group_mass]
ids=[v.index for v in cloth.data.vertices for x in v.groups if x.group==g.index and x.weight>0]
for ob in bpy.context.scene.objects:
 for m in ob.modifiers:
  if m.type=='CLOTH':m.show_viewport=m.show_render=False
helmet=bpy.data.objects['Lord_Helmet_Cylinder.001'];rows=[]
for f in [120,150,160,180,190,200,220,280,444]:
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update();v,t=gk.world_mesh(helmet);q,_=gk.world_mesh(cloth);used=np.unique(t.ravel())
 mesh=bpy.data.meshes.new('R14 read-only welded helmet probe');mesh.from_pydata(v.tolist(),[],t.tolist());mesh.update();bm=bmesh.new();bm.from_mesh(mesh)
 bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-6)
 closed=all(len(e.link_faces)==2 for e in bm.edges);boundary=sum(len(e.link_faces)==1 for e in bm.edges);volume=bm.calc_volume(signed=True);bm.free();bpy.data.meshes.remove(mesh)
 samples=[]
 for index in ids:
  r=v[t]-q[index];length=np.linalg.norm(r,axis=2);a,b,c=r[:,0],r[:,1],r[:,2]
  determinant=(a*np.cross(b,c)).sum(1);denom=length.prod(1)+(a*b).sum(1)*length[:,2]+(b*c).sum(1)*length[:,0]+(c*a).sum(1)*length[:,1]
  winding=float(np.arctan2(determinant,denom).sum()/(2*np.pi))
  if abs(winding)>.5:samples.append(dict(index=index,winding=winding))
 rows.append(dict(frame=f,used_vertices=len(used),unused_vertices=len(v)-len(used),used_bounds=[v[used].min(0).tolist(),v[used].max(0).tolist()],welded_closed=closed,welded_boundary_edges=boundary,signed_volume_m3=volume,inside_targets=samples))
result=dict(setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),pins=len(ids),observations=rows,
 scope='Actual helmet surface solid-angle winding at9 poses, plus world-welded1micrometre geometric closure and used-vertex bounds. Raw UV seam boundaries alone cannot prove holes. No original mesh edits or full continuous containment claim.')
(folder/'helmet_winding_probe.json').write_text(json.dumps(result,indent=2));print('## Actual helmet containment',[(r['frame'],r['welded_closed'],len(r['inside_targets'])) for r in rows],flush=True)

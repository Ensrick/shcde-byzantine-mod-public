"""Verify source-weight split hulls following their actual source vertices.

This avoids both the original mixed-bone hull and an inflated all-motion
rigid envelope. Refuse source-coverage, pin or nonadjacent-contact failures.
"""
import bpy,sys,json,numpy as np,bmesh
from pathlib import Path
from mathutils.bvhtree import BVHTree
P=Path(__file__).parent.parent;sys.path[:0]=[str(P),str(P.parents[1]/'tools')]
import gear_kit as gk
from closed_surface_clearance_r8h import ClosedSurfaceClearance
out=Path(sys.argv[-1]);assert not out.exists();out.mkdir(parents=True)
selections=json.loads(Path('D:/CodexArtBackups/lord-varangian/cloth_repair_r9/split_sleeve_survey/survey.json').read_text())['results']
sc=bpy.context.scene;cape=bpy.data.objects['Lord_R10_Native_Free_Cloak'];next(m for m in cape.modifiers if m.type=='CLOTH').show_viewport=False
group=cape.vertex_groups[0];pins=[v.index for v in cape.data.vertices if any(q.group==group.index and q.weight>.99 for q in v.groups)]
frames={};goals=[]
for f in range(120,301):
 sc.frame_set(f);bpy.context.view_layer.update()
 frames[f]={name:gk.world_mesh(bpy.data.objects[name])[0] for name in {n for r in selections for n in r['source_selection']}}
 v,_=gk.world_mesh(cape);goals.append(v[pins])
results=[]
for item in selections:
 bone=item['bone'];selected=item['source_selection'];clouds=[np.concatenate([frames[f][name][ids] for name,ids in selected.items()]) for f in range(120,301)]
 if np.linalg.matrix_rank(clouds[0]-clouds[0].mean(0),tol=1e-6)<3:
  # A planar patch cannot form a closed volume. Verify it is already inside
  # the existing torso support, instead of inventing a thickness or dropping it.
  coverage=[]
  for j,cloud in enumerate(clouds):
   sc.frame_set(120+j);bpy.context.view_layer.update();q,t=gk.world_mesh(bpy.data.objects['R8H9 solid torso support'])
   a,b,c=q[t[:,0]],q[t[:,1]],q[t[:,2]];norm=np.cross(b-a,c-a);norm/=np.linalg.norm(norm,axis=1)[:,None]
   maximum=float(((cloud[:,None,:]-a[None,:,:])*norm[None,:,:]).sum(2).max())
   if maximum>1e-5:coverage.append(dict(frame=120+j,maximum_outside_plane_m=maximum))
  results.append(dict(bone=bone,source_selection=selected,vertices=0,triangles=0,covered_by='R8H9 solid torso support',pin_conflicts=[],self_contacts=[],coverage_failures=coverage))
  continue
 bm=bmesh.new()
 for point in clouds[0]:bm.verts.new(point)
 hull=bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False)
 unused=[x for x in hull['geom_unused'] if isinstance(x,bmesh.types.BMVert)]
 if unused:bmesh.ops.delete(bm,geom=unused,context='VERTS')
 me=bpy.data.meshes.new('Read-only split deforming sleeve');bm.to_mesh(me);bm.free();me.calc_loop_triangles()
 v=np.array([x.co[:] for x in me.vertices]);tri=np.array([list(x.vertices) for x in me.loop_triangles])
 ids=np.array([np.linalg.norm(clouds[0]-point,axis=1).argmin() for point in v]);assert np.linalg.norm(v-clouds[0][ids],axis=1).max()<1e-5
 positions=np.array([cloud[ids] for cloud in clouds]);conflicts=[];self_contacts=[];coverage=[];min_pin=999.
 for j,p in enumerate(positions):
  support=ClosedSurfaceClearance(p,tri)
  pairs=sorted({tuple(sorted((a,b))) for a,b in support.tree.overlap(support.tree) if a!=b and not(set(tri[a])&set(tri[b]))})
  if pairs:self_contacts.append(dict(frame=120+j,pairs=pairs[:20],count=len(pairs)))
  a,b,c=p[tri[:,0]],p[tri[:,1]],p[tri[:,2]];norm=np.cross(b-a,c-a);norm/=np.linalg.norm(norm,axis=1)[:,None]
  # Every original selected point must remain behind the outward hull planes.
  # This also refuses concavity; no ambiguous winding classification shortcut.
  violations=((clouds[j][:,None,:]-a[None,:,:])*norm[None,:,:]).sum(2)
  maximum=float(violations.max())
  if maximum>1e-5:coverage.append(dict(frame=120+j,maximum_outside_plane_m=maximum))
  for pin,point in zip(pins,goals[j]):
   d=support.signed(point);min_pin=min(min_pin,d)
   if d<.012:conflicts.append(dict(frame=120+j,pin=pin,signed_m=float(d)))
 np.savez_compressed(out/f'{bone}.npz',positions=positions,triangles=tri,source_cloud_ids=ids)
 results.append(dict(bone=bone,source_selection=selected,vertices=len(v),triangles=len(tri),minimum_pin_clearance_m=float(min_pin),pin_conflicts=conflicts,self_contacts=self_contacts,coverage_failures=coverage))
passed=all(not(r['pin_conflicts'] or r['self_contacts'] or r['coverage_failures']) for r in results)
(out/'survey.json').write_text(json.dumps(dict(passed=passed,results=results,scope='Full181-sample source-weight-split hull preflight. All source points enclosed by oriented face planes; no nonadjacent triangle overlap; pin12mm clearance. No solver/body edits or author approval.'),indent=2))
print('## Deforming split hull preflight',passed,[(r['bone'],len(r['pin_conflicts']),len(r['self_contacts']),len(r['coverage_failures'])) for r in results],flush=True)

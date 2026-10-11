"""Read-only native source + emitted fitting receipt triangle-quality audition."""
from pathlib import Path
from collections import Counter
import bpy,sys,json,hashlib,numpy as np
from mathutils.bvhtree import BVHTree

H=Path(__file__).resolve().parent;R=H.parent;C=R/'pose_audit/collar_audit'
sys.path[:0]=[str(R),str(R/'pose_audit')]
import fit,append_authored_neck
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
receipt_path=C/'trial_v1_receipt.json';receipt=json.loads(receipt_path.read_text())
inputs=[Path(fit.__file__),Path(append_authored_neck.__file__),receipt_path]
hashes={str(p):sha(p) for p in inputs}
fit.open_source();fit.restore_original_neck_and_skull()
append_authored_neck.apply(bpy.data.objects[fit.HEAD],1.49);fit.upright_native_neck(.015)
head=bpy.data.objects[fit.HEAD];e=head.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles()
before=np.array([e.matrix_world@v.co for v in me.vertices],float)
tri=np.array([list(t.vertices) for t in me.loop_triangles],int)
polys=np.array([t.polygon_index for t in me.loop_triangles],int);e.to_mesh_clear()
assert before.shape==(1684,3) and len(tri)==3036
after=before.copy();max_before_error=0.
for row in receipt['world_displacements']:
 i=row['id'];max_before_error=max(max_before_error,float(np.max(np.abs(before[i]-row['before']))));after[i]=row['after']
assert max_before_error<2e-6,('Source/receipt reconstruction drift',max_before_error)
selected=set(receipt['selected_vertex_ids']);active=[i for i,v in enumerate(tri) if any(int(q) in selected for q in v)]
def metric(co):
 t=co[tri];cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);length=np.linalg.norm(cross,axis=1)
 normal=cross/np.maximum(length[:,None],1e-30);area=length*.5
 edge=np.stack([t[:,1]-t[:,0],t[:,2]-t[:,1],t[:,0]-t[:,2]],1);sum_squared=(edge*edge).sum((1,2))
 quality=4*np.sqrt(3)*area/np.maximum(sum_squared,1e-30)
 return area,normal,quality
old_area,old_n,old_q=metric(before);area,norm,q=metric(after);dot=np.clip((old_n*norm).sum(1),-1,1)
ratio=area/np.maximum(old_area,1e-30)
degenerate=[i for i in active if old_area[i]>1e-12 and area[i]<1e-12]
collapsed=[i for i in active if old_area[i]>1e-12 and ratio[i]<1e-3]
turned=[i for i in active if dot[i]<0]
frame=np.array(json.loads((C/'lower_neck_selection.json').read_text())['head_frame']);inv=np.linalg.inv(frame)
to_local=lambda p:(inv[:3,:3]@np.asarray(p).T).T+inv[:3,3]
lipmax=max(np.array(receipt['collar_lip_ordered_head_local'])[:,2])
def info(i):
 points=after[tri[i]];local=to_local(points)
 return dict(triangle=i,polygon=int(polys[i]),vertices=tri[i].tolist(),source_area_m2=float(old_area[i]),area_m2=float(area[i]),area_ratio=float(ratio[i]),normal_dot=float(dot[i]),normal_rotation_deg=float(np.degrees(np.arccos(dot[i]))),shape_quality=float(q[i]),centroid_world=points.mean(0).tolist(),all_vertices_above_highest_collar_lip=bool(local[:,2].min()>lipmax+.001))

# Source-space welding is for adjacency recognition only; no native vertices,
# normals, weights, UVs or triangles are edited or welded.
groups={};weld=[]
for p in before:
 key=tuple(np.round(p,5));groups.setdefault(key,len(groups));weld.append(groups[key])
weld=np.array(weld);tri_weld=[set(weld[v]) for v in tri]
def segment_triangle(a,b,t):
 d=b-a;e1=t[1]-t[0];e2=t[2]-t[0];p=np.cross(d,e2);det=float(np.dot(e1,p))
 if abs(det)<1e-14:return None
 v=a-t[0];u=float(np.dot(v,p)/det);w=np.cross(v,e1);vv=float(np.dot(d,w)/det);tt=float(np.dot(e2,w)/det)
 # Strict interior contacts exclude shared edge/point and numerical UV seams.
 if u>1e-6 and vv>1e-6 and u+vv<1-1e-6 and 1e-6<tt<1-1e-6:return a+tt*d
 return None
def clip_area(a,b):
 # Positive-area coplanar overlap via convex polygon clipping in dominant plane.
 axis=int(np.argmax(abs(np.cross(a[1]-a[0],a[2]-a[0]))));aa=np.delete(a,axis,1);bb=np.delete(b,axis,1)
 cross2=lambda x,y:float(x[0]*y[1]-x[1]*y[0])
 if cross2(aa[1]-aa[0],aa[2]-aa[0])<0:aa=aa[::-1]
 poly=[p.copy() for p in bb]
 for i in range(3):
  x,y=aa[i],aa[(i+1)%3];edge=y-x;out=[]
  if not poly:return 0.
  for j,p in enumerate(poly):
   z=poly[(j+1)%len(poly)];dp=cross2(edge,p-x);dz=cross2(edge,z-x);ip=dp>=-1e-12;iz=dz>=-1e-12
   if ip:out.append(p)
   if ip!=iz:out.append(p+(z-p)*(dp/(dp-dz)))
  poly=out
 if len(poly)<3:return 0.
 return abs(sum(cross2(poly[i],poly[(i+1)%len(poly)]) for i in range(len(poly))))*.5
def intersections(co):
 small=BVHTree.FromPolygons(co.tolist(),tri[active].tolist(),all_triangles=True,epsilon=0.)
 whole=BVHTree.FromPolygons(co.tolist(),tri.tolist(),all_triangles=True,epsilon=0.)
 broad=small.overlap(whole);seen=set();hits=[];shared=0;coplanar_candidates=0
 for ia,j in broad:
  i=active[ia];pair=tuple(sorted((i,j)))
  if i==j or pair in seen:continue
  seen.add(pair)
  if tri_weld[i]&tri_weld[j]:shared+=1;continue
  a,b=co[tri[i]],co[tri[j]];na=np.cross(a[1]-a[0],a[2]-a[0]);nb=np.cross(b[1]-b[0],b[2]-b[0]);la=np.linalg.norm(na);lb=np.linalg.norm(nb)
  if min(la,lb)<2e-12:continue
  normal_dot=float(np.dot(na,nb)/(la*lb));planedist=float(np.max(abs((b-a[0])@(na/la))))
  if abs(normal_dot)>1-1e-8 and planedist<1e-7:
   coplanar_candidates+=1;overlap=clip_area(a,b)
   if overlap>1e-10:hits.append(dict(pair=pair,type='positive_area_coplanar',overlap_projected_area_m2=overlap,point_world=((a.mean(0)+b.mean(0))*.5).tolist()))
   continue
  point=None
  for t,u in [(a,b),(b,a)]:
   for k in range(3):
    point=segment_triangle(t[k],t[(k+1)%3],u)
    if point is not None:break
   if point is not None:break
  if point is not None:hits.append(dict(pair=pair,type='strict_nonadjacent_triangle_crossing',point_world=point.tolist()))
 return dict(broad_phase_pairs=len(broad),unique_nonself_pairs=len(seen),shared_source_weld_vertex_pairs_excluded=shared,coplanar_numerical_candidates=coplanar_candidates,intersections=hits)
original=intersections(before);candidate=intersections(after);old_pairs={tuple(r['pair']) for r in original['intersections']};new=[r for r in candidate['intersections'] if tuple(r['pair']) not in old_pairs]
for r in new:r['above_highest_collar_lip']=bool(to_local(np.array([r['point_world']]))[0,2]>lipmax+.001)
out=dict(schema='r93_read_only_triangle_quality_audit_v1',source_scene_sha256=fit.SOURCE['scene_sha256'],recipe_hashes=hashes,source_reconstructed_max_world_error_m=max_before_error,triangle_count=len(tri),selected_vertex_count=len(selected),affected_triangle_count=len(active),new_numerical_degenerate_triangles=[info(i) for i in degenerate],area_collapse_triangles=[info(i) for i in collapsed],normal_dot_negative_triangles=[info(i) for i in turned],area_ratio_range=[float(min(ratio[active])),float(max(ratio[active]))],minimum_shape_quality_source=float(min(old_q[active])),minimum_shape_quality_after=float(min(q[active])),source_intersections=original,candidate_intersections=candidate,new_nonadjacent_intersections=new,all_geometry_sources_unchanged=all(sha(p)==hashes[str(p)] for p in inputs),scope='Actual native before-fit source mesh and unchanged topology evaluated read-only. After-world positions reconstructed from hash-pinned emitted fitting receipt, not a new fitting solve. Adjacent/shared source-weld vertex pairs excluded; strict interior segment intersections and positive-area coplanar overlaps tested. Negative old/new normal dot records rotation, not automatically inversion. Above-lip means potentially exposed, not renderer visibility. No native source, geometry, normals, game or saved model modified.',review='pending actual findings interpretation; no overall unit or motion approval',installed=False)
assert out['all_geometry_sources_unchanged'],'Source recipe changed during own read-only audit'
(H/'triangle_quality_receipt.json').write_text(json.dumps(out,indent=2))
print('## TRIANGLE_AUDIT',json.dumps({k:out[k] for k in ['source_reconstructed_max_world_error_m','triangle_count','selected_vertex_count','affected_triangle_count','area_ratio_range','minimum_shape_quality_after']}),flush=True)
print('## COUNTS',len(degenerate),len(collapsed),len(turned),len(original['intersections']),len(candidate['intersections']),len(new),sum(r['above_highest_collar_lip'] for r in new),flush=True)

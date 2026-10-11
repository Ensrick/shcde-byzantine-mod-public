"""Fit only the proven authored lower-neck surface inside the native collar.

No new faces/tube, no armor or skull edits, no detached head translation. The
original topology, UVs, weights and packed custom normals remain unchanged.
Call only after source neck/scalp restoration, authored-neck recovery and the
approved upright native pose. This helper uses the actual torso opening IDs.
"""
from pathlib import Path
from collections import defaultdict
import json,numpy as np,bpy
from mathutils import Vector
H=Path(__file__).resolve().parent
S=json.loads((H/'lower_neck_selection.json').read_text())
Q=json.loads((H/'actual_opening.json').read_text())

def world_vertices(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
 try:return np.array([e.matrix_world@v.co for v in me.vertices])
 finally:e.to_mesh_clear()

def ordered_opening(torso,frame):
 """Actual 14-node welded opening, including duplicate raw UV-corner IDs."""
 world=world_vertices(torso);iv=np.linalg.inv(np.asarray(frame));to_local=lambda pts:(iv[:3,:3]@pts.T).T+iv[:3,3]
 loop=[q for q in Q['torso_boundaries'] if q['nodes']==14 and q['closed']][0]
 points=[]
 for e in loop['boundary_edges']:
  for side in ['raw_a','raw_b']:points.append(world[e[side][0]])
 # Each endpoint is represented twice in the edge inventory. Deduplicate by
 # the original actual welded point IDs, then order its convex XY envelope.
 by={tuple(np.round(p,5)):p for p in points}
 points=to_local(np.array(list(by.values())));assert len(points)==14
 center=points[:,:2].mean(0);order=np.argsort(np.arctan2(points[:,1]-center[1],points[:,0]-center[0]));points=points[order]
 assert len(points)==14
 turns=[]
 for i in range(14):
  a,b,c=points[(i-1)%14,:2],points[i,:2],points[(i+1)%14,:2];turns.append(float(np.cross(b-a,c-b)))
 assert min(turns)>-1e-6,('Actual opening envelope is not convex',turns)
 return points,center,to_local

def ray_on_opening(points,center,direction):
 d=np.array(direction,dtype=float,copy=True);d/=np.linalg.norm(d);hits=[]
 for i in range(len(points)):
  a,b=points[i],points[(i+1)%len(points)];e=b[:2]-a[:2]
  A=np.column_stack((d,-e));det=np.linalg.det(A)
  if abs(det)<1e-12:continue
  ray_t,edge_t=np.linalg.solve(A,a[:2]-center)
  if ray_t>0 and -1e-7<=edge_t<=1+1e-7:hits.append((ray_t,edge_t,i,a+edge_t*(b-a)))
 assert hits,('No opening ray intersection',d)
 ray_t,edge_t,i,p=min(hits,key=lambda q:q[0]);return p,i,float(edge_t),float(ray_t)

def apply(head,torso,head_frame,inset_m=.004,depth_m=.007):
 assert .003<=inset_m<=.006 and .005<=depth_m<=.010
 assert len(head.data.vertices)==1684 and len(head.data.polygons)==3036
 assert not any(m.type=='MASK' and (m.show_render or m.show_viewport) for m in head.modifiers)
 frame=np.asarray(head_frame);inv=np.linalg.inv(frame);selected=set(S['selected_ids']);base=set(S['base_ids']);assert base<=selected
 me=head.data;raw=np.array([v.co[:] for v in me.vertices]);world=world_vertices(head)
 assert len(world)==len(raw)
 for row in S['neck_points']:assert np.max(np.abs(raw[row['id']]-np.array(row['raw'])))<1e-7,'Expected original source lower neck, not a repeated fit'
 before_encoded=np.array([v.value[:] for v in me.attributes['custom_normal'].data]);before_normals=np.array([v.vector[:] for v in me.corner_normals]);faces=[tuple(p.vertices) for p in me.polygons];uvs={uv.name:np.array([v.uv[:] for v in uv.data]) for uv in me.uv_layers};weights=[tuple((w.group,w.weight) for w in v.groups) for v in me.vertices]
 points,center,to_local=ordered_opening(torso,frame);local=to_local(world)
 base_center=local[sorted(base),:2].mean(0)
 target_by_id={};boundary_rows=[]
 for i in sorted(base):
  direction=local[i,:2]-base_center;length=np.linalg.norm(direction);assert length>.02
  lip,edge,edge_t,radius=ray_on_opening(points,center,direction)
  d=direction/length;target=lip.copy();target[:2]-=d*inset_m;target[2]-=depth_m
  target_by_id[i]=frame[:3,:3]@target+frame[:3,3]
  boundary_rows.append(dict(id=i,source_id=S['selected_source_ids'][S['selected_ids'].index(i)],opening_edge=edge,opening_edge_t=edge_t,source_world=world[i].tolist(),lip_local=lip.tolist(),target_local=target.tolist(),radial_inset_m=inset_m,depth_under_lip_m=depth_m))
 # Build a read-only welded graph across real UV seam duplicates. All raw
 # vertices and UV islands stay separate in the actual production mesh.
 used=sorted({i for p in faces for i in p});by={};gid={};groups=[]
 for i in used:
  key=tuple(np.round(world[i],5))
  if key not in by:by[key]=len(groups);groups.append([])
  gid[i]=by[key];groups[by[key]].append(i)
 for group in groups:
  assert max(np.max(np.abs(world[i]-world[group[0]])) for i in group)<2e-5
  if set(group)&selected:assert set(group)<=selected,'A proposed lower-neck duplicate shares protected face geometry'
 adj=defaultdict(set)
 for vv in faces:
  for a,b in zip(vv,vv[1:]+vv[:1]):
   a,b=gid[a],gid[b]
   if a!=b:adj[a].add(b);adj[b].add(a)
 gpos=np.array([world[group].mean(0) for group in groups]);active={gid[i] for i in selected};fixed={}
 for i in base:
  k=gid[i];delta=target_by_id[i]-world[i]
  if k in fixed:assert np.max(np.abs(fixed[k]-delta))<2e-5
  fixed[k]=delta
 unknown=sorted(active-set(fixed));cols={v:j for j,v in enumerate(unknown)};A=np.zeros((len(unknown),len(unknown)));B=np.zeros((len(unknown),3))
 for g in unknown:
  j=cols[g]
  for q in adj[g]:
   w=1/max(np.linalg.norm(gpos[g]-gpos[q]),.002);A[j,j]+=w
   if q in cols:A[j,cols[q]]-=w
   elif q in fixed:B[j]+=w*fixed[q]
  assert A[j,j]>0
 D=np.linalg.solve(A,B);displacement={**fixed,**{g:D[j] for j,g in enumerate(unknown)}}
 desired=world.copy()
 for i in selected:desired[i]+=displacement[gid[i]]
 # Fixed-weight native armature deformation is affine in each vertex's raw
 # coordinates, including preserve-volume skinning. Measure its actual local
 # Jacobian rather than guessing an inverse bone rotation or scaling the neck.
 epsilon=.010;ids=sorted(selected);J=np.zeros((len(ids),3,3))
 for axis in range(3):
  for i in ids:me.vertices[i].co=raw[i]+np.eye(3)[axis]*epsilon
  me.update();bpy.context.view_layer.update();perturbed=world_vertices(head)
  J[:,:,axis]=(perturbed[ids]-world[ids])/epsilon
  for i in ids:me.vertices[i].co=raw[i]
  me.update();bpy.context.view_layer.update()
 determinants=np.linalg.det(J);assert np.min(np.abs(determinants))>.1
 for j,i in enumerate(ids):me.vertices[i].co=raw[i]+np.linalg.solve(J[j],desired[i]-world[i])
 me.update();bpy.context.view_layer.update();after=world_vertices(head)
 initial_residual=float(np.max(np.abs(after[ids]-desired[ids])))
 # World float32 positions near2m quantize finite-difference measurements.
 # Re-evaluate and correct that measured residual instead of accepting a
 # loose placement tolerance or claiming exact matrix-derived skinning.
 correction_passes=0
 while np.max(np.abs(after[ids]-desired[ids]))>=4e-7 and correction_passes<3:
  for j,i in enumerate(ids):me.vertices[i].co=np.array(me.vertices[i].co[:])+np.linalg.solve(J[j],desired[i]-after[i])
  me.update();bpy.context.view_layer.update();after=world_vertices(head);correction_passes+=1
 after_raw=np.array([v.co[:] for v in me.vertices]);residual=float(np.max(np.abs(after[ids]-desired[ids])));assert residual<3e-6,('Native target residual',residual)
 fixed_ids=sorted(set(range(len(raw)))-selected);assert np.array_equal(raw[fixed_ids],after_raw[fixed_ids]);assert np.array_equal(before_encoded,np.array([v.value[:] for v in me.attributes['custom_normal'].data]));assert faces==[tuple(p.vertices) for p in me.polygons];assert weights==[tuple((w.group,w.weight) for w in v.groups) for v in me.vertices]
 for name,p in uvs.items():assert np.array_equal(p,np.array([v.uv[:] for v in me.uv_layers[name].data]))
 local_after=to_local(after)
 for row in boundary_rows:
  i=row['id'];ray=local_after[i,:2]-center;lip,edge,t,r=ray_on_opening(points,center,ray)
  row.update(actual_local=local_after[i].tolist(),actual_radial_inset_m=float(r-np.linalg.norm(ray)),actual_depth_under_lip_m=float(lip[2]-local_after[i,2]),target_residual_m=float(np.max(np.abs(after[i]-target_by_id[i]))))
  assert row['actual_radial_inset_m']>=inset_m-3e-6 and row['actual_depth_under_lip_m']>=depth_m-3e-6,('Actual source base target',row,'frame axis norms',np.linalg.norm(frame[:3,:3],axis=0).tolist())
 normal_after=np.array([v.vector[:] for v in me.corner_normals]);hg=head.vertex_groups['Head'].index;strong={v.index for v in me.vertices if any(w.group==hg and w.weight>.8 for w in v.groups)};strong_corners=[l.index for l in me.loops if l.vertex_index in strong];strong_error=float(np.max(np.abs(normal_after[strong_corners]-before_normals[strong_corners])))
 changed=[i for i in ids if np.max(np.abs(after_raw[i]-raw[i]))>1e-7]
 return dict(method='Actual source lower-neck face topology retained. Harmonic native world displacements from34node skin cut toactual14node collar boundary; allupperface/skullvertices outside verifiedsemanticneckselectionfixed. ActualskinJacobianinverted; norig/armorchanges.',selected_vertex_ids=ids,allowed_existing_source_vertex_ids=[i for i in ids if i<1603],actually_changed_existing_source_vertex_ids=[i for i in changed if i<1603],actually_changed_vertex_ids=changed,selected_original_gltf_source_ids=S['selected_source_ids'],source_selection_proof='collar_audit/lower_neck_selection.json',boundary_correspondence=boundary_rows,collar_lip_ordered_head_local=points.tolist(),base_center_local_before=base_center.tolist(),collar_center_local=center.tolist(),opening_inset_m=inset_m,opening_depth_m=depth_m,actual_native_target_residual_m=residual,native_skin_jacobian_min_abs_det=float(np.min(np.abs(determinants))),native_skin_jacobian_epsilon_m=epsilon,initial_native_target_residual_m=initial_residual,native_residual_correction_passes=correction_passes,world_displacements=[dict(id=i,before=world[i].tolist(),after=after[i].tolist(),delta=(after[i]-world[i]).tolist(),raw_before=raw[i].tolist(),raw_after=after_raw[i].tolist()) for i in changed],protected_vertex_coordinates_exact=True,original_packed_custom_normals_exact=True,protected_strong_head_decoded_normal_max_error=strong_error,all_decoded_normal_max_error=float(np.max(np.abs(normal_after-before_normals))),all_faces_uv_skin_weights_unchanged=True,scope='Static neck fit audition only; no whole-unit or motion acceptance. Native multi-angle review still required.')

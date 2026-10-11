"""Repair only the actual authored neck/fan corner normals after collar fit.

Geometry and rig pose remain unchanged. Original face/scalp corner normals are
preserved as absolute native evaluated directions, not merely packed bytes.
"""
from pathlib import Path
import json,numpy as np,bpy
H=Path(__file__).resolve().parent
S=json.loads((H/'lower_neck_selection.json').read_text())
N=json.loads((H/'normal_scope_receipt.json').read_text())
D=json.loads((H/'normal_diagnose_receipt.json').read_text())

def snapshot(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
 try:
  co=np.array([e.matrix_world@v.co for v in me.vertices]);normal_matrix=e.matrix_world.to_3x3().inverted().transposed();normals=np.array([(normal_matrix@n.vector).normalized() for n in me.corner_normals]);return co,normals
 finally:e.to_mesh_clear()

def apply(head):
 me=head.data;assert len(me.vertices)==1684 and len(me.polygons)==3036
 assert not any(m.type=='MASK' and (m.show_viewport or m.show_render) for m in head.modifiers)
 lower=set(S['selected_ids'])|{r['vertex'] for r in N['changed_strong_head_rows']};assert len(lower)==384
 nape={r['id']:r for r in D['rows'] if r['source_original'][2]<1.675 and r['source_original'][1]>-.018 and abs(r['source_original'][0])<.085 and r['neck_weight']>.045}
 selected=lower|set(nape);assert len(selected)>384
 raw=np.array([v.co[:] for v in me.vertices]);world,before_world_normals=snapshot(head);before=np.array([n.vector[:] for n in me.corner_normals]);encoded=np.array([d.value[:] for d in me.attributes['custom_normal'].data]);loops=[(l.vertex_index,l.edge_index) for l in me.loops];faces=[tuple(p.vertices) for p in me.polygons];uvs={u.name:np.array([p.uv[:] for p in u.data]) for u in me.uv_layers};weights=[tuple((q.group,q.weight) for q in v.groups) for v in me.vertices]
 # Anatomical lower-neck source and its eight shared side fan vertices. The
 # fan vertices are verified originalsourceZ1.6299–1.6339, under jaw/ears.
 fan=N['changed_strong_head_rows'];assert all(r['source_original'][2]<1.6341 and r['coordinate_unchanged'] for r in fan)
 selected_corners=[l.index for l in me.loops if l.vertex_index in selected];protected_corners=sorted(set(range(len(me.loops)))-set(selected_corners));assert len(protected_corners)>6000
 # Area-weighted normals over the actual evaluated surface. Read-only welded
 # UV-seam groups give both copies one consistent surface direction.
 groups={};key={}
 for i,p in enumerate(world):
  k=tuple(np.round(p,5));key[i]=k;groups.setdefault(k,[]).append(i)
 sums={k:np.zeros(3) for k in groups}
 for face in faces:
  pp=world[list(face)];cross=np.zeros(3)
  for j in range(1,len(pp)-1):cross+=np.cross(pp[j]-pp[0],pp[j+1]-pp[0])
  for k in set(key[i] for i in face):sums[k]+=cross
 desired={i:sums[key[i]]/np.linalg.norm(sums[key[i]]) for i in selected};assert all(np.linalg.norm(sums[key[i]])>1e-8 for i in selected)
 # The failed first patch ended below the visible nape band. Additional
 # posterior neck fan vertices have actual source neck influence and are
 # under jaw/ears. Fade before the scalp and toward the front facial skin.
 nape_blend={}
 for i,r in nape.items():
  if i in lower:continue
  x,y,z=r['source_original'];w=np.clip((1.675-z)/.025,0,1)*np.clip((y+.018)/.025,0,1);w=w*w*(3-2*w);nape_blend[i]=float(w)
 # Convert world surface normals through the actual fixed-weight native
 # skinning Jacobian. This is a transient measurement only: every original
 # raw coordinate is restored before setting normals or rendering.
 ids=sorted(selected);J=np.zeros((len(ids),3,3));epsilon=.010
 for axis in range(3):
  for i in ids:me.vertices[i].co=raw[i]+np.eye(3)[axis]*epsilon
  me.update();bpy.context.view_layer.update();perturbed,_=snapshot(head);J[:,:,axis]=(perturbed[ids]-world[ids])/epsilon
  for i in ids:me.vertices[i].co=raw[i]
  me.update();bpy.context.view_layer.update()
 targets={}
 for j,i in enumerate(ids):
  n=J[j].T@desired[i];targets[i]=n/np.linalg.norm(n)
 normals=before.copy()
 for c in selected_corners:
  i=me.loops[c].vertex_index
  if i not in nape_blend:normals[c]=targets[i]
  else:
   j=ids.index(i);blend=nape_blend[i];target_world=desired[i]*blend+before_world_normals[c]*(1-blend);target_world/=np.linalg.norm(target_world);v=J[j].T@target_world;normals[c]=v/np.linalg.norm(v)
 edge_attr=me.attributes.get('sharp_edge');old_sharp=np.array([d.value for d in edge_attr.data]) if edge_attr else None
 me.normals_split_custom_set(normals.tolist())
 # Blender re-encodes the entire array. Restore every protected face/scalp
 # packed entry exactly, then verify its absolute decoded native direction.
 packed=me.attributes['custom_normal']
 for c in protected_corners:packed.data[c].value=encoded[c].tolist()
 new_sharp=me.attributes.get('sharp_edge')
 if old_sharp is None and new_sharp:me.attributes.remove(new_sharp)
 elif old_sharp is not None:
  assert new_sharp is not None
  for d,value in zip(new_sharp.data,old_sharp):d.value=bool(value)
 me.update();bpy.context.view_layer.update();after_world,after_world_normals=snapshot(head);after_raw=np.array([v.co[:] for v in me.vertices]);after=np.array([n.vector[:] for n in me.corner_normals]);after_encoded=np.array([d.value[:] for d in me.attributes['custom_normal'].data])
 assert np.array_equal(raw,after_raw) and np.array_equal(world,after_world),'Normal repair changed geometry'
 assert faces==[tuple(p.vertices) for p in me.polygons] and loops==[(l.vertex_index,l.edge_index) for l in me.loops]
 assert weights==[tuple((q.group,q.weight) for q in v.groups) for v in me.vertices]
 for name,u in uvs.items():assert np.array_equal(u,np.array([p.uv[:] for p in me.uv_layers[name].data]))
 protected_raw_error=float(np.max(np.abs(after[protected_corners]-before[protected_corners])));protected_world_error=float(np.max(np.abs(after_world_normals[protected_corners]-before_world_normals[protected_corners])));assert protected_raw_error==0.0 and protected_world_error==0.0,('Absolute protected face/scalp normals changed',protected_raw_error,protected_world_error)
 assert np.array_equal(encoded[protected_corners],after_encoded[protected_corners])
 angular=[];before_angular=[]
 for c in selected_corners:
  target=desired[me.loops[c].vertex_index];angular.append(float(np.degrees(np.arccos(np.clip(after_world_normals[c]@target,-1,1)))));before_angular.append(float(np.degrees(np.arccos(np.clip(before_world_normals[c]@target,-1,1)))))
 return dict(method='Area-weighted smoothactualevaluatednecksurface normals, weldedUVseam fans; native skin-Jacobian transpose convertsworldtargettobindnormals. Surgical normalcornerselection plus posteriorupperneckfanwithsmoothfadeunderjaw/ears, actualface/scalp directionsprotected.',anatomical_neck_vertex_ids=ids,original_shared_neck_fan_vertex_ids=[r['vertex'] for r in fan],posterior_nape_vertex_blend=nape_blend,posterior_nape_source_rows=[r for i,r in nape.items() if i not in lower],selected_corner_ids=selected_corners,protected_face_scalp_corner_ids=protected_corners,selected_corner_count=len(selected_corners),protected_corner_count=len(protected_corners),absolute_protected_bind_normal_max_error=protected_raw_error,absolute_protected_native_normal_max_error=protected_world_error,protected_packed_normals_exact=True,all_geometry_topology_uv_weights_exact=True,actual_selected_normal_angle_target_median_before=float(np.median(before_angular)),actual_selected_normal_angle_target_median_after=float(np.median(angular)),actual_selected_normal_angle_target_max_before=max(before_angular),actual_selected_normal_angle_target_max_after=max(angular),changed_neck_packed_corner_ids=np.flatnonzero(np.max(np.abs(after_encoded.astype(int)-encoded.astype(int)),axis=1)>0).tolist(),raw_normal_delta_max_neck=float(np.max(np.abs(after[selected_corners]-before[selected_corners]))),native_normal_delta_max_neck=float(np.max(np.abs(after_world_normals[selected_corners]-before_world_normals[selected_corners]))),scope='Static source-neck normal audition; no geometrychange, noface/scalprecoloring, noallmotionacceptance. Actualnativeimage reviewrequired.')

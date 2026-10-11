"""Append actual CC0 lower-neck faces without changing surviving head anatomy.

Owner applies this helper only after restoring R92's170 stretched vertices and
auditing/removing the stale scalp visibility mask. This helper changes no rig,
object transform, material, existing face/coordinate/UV/skin value or mask.
"""
from pathlib import Path
import json,math,bpy,numpy as np
H=Path(__file__).resolve().parent
def select_authored_neck(P,source_floor=1.49,source_half_width=.145):
 """Bound original face selection to central neck and its real head seam.

 Height alone includes T-pose arms at neck height. Exact source preservation
 does not establish anatomical selection. Require all source vertices within
 the neck width and reject actual arm weights, then retain only native topology
 connected to the existing head across original source vertex IDs.
 """
 V={int(v['id']):v for v in P['vertices']};existing=set(P['existing_to_source']);candidates=[]
 for idx,f in enumerate(P['faces']):
  if f['min_source_z']<source_floor:continue
  points=[V[int(s)] for s in f['vertices']]
  if any(abs(v['original'][0])>source_half_width for v in points):continue
  if any(sum(w for n,w in v['weights'].items() if n.startswith(('upperarm','lowerarm','hand_')))>.05 for v in points):continue
  candidates.append((idx,f))
 known=set(existing);accepted=[];pending=candidates
 while pending:
  batch=[row for row in pending if set(row[1]['vertices']) & known]
  if not batch:break
  accepted.extend(batch);ids={row[0] for row in batch};pending=[row for row in pending if row[0] not in ids];known.update(s for _,f in batch for s in f['vertices'])
 return sorted(accepted,key=lambda row:row[0])
def apply(head,source_floor=1.49,payload_path=None):
 P=json.loads(Path(payload_path or H/'original_neck_payload.json').read_text());me=head.data
 assert head.type=='MESH' and me.shape_keys is None
 assert len(me.vertices)==P['validation']['vertex_count'] and len(me.polygons)==P['validation']['face_count']
 assert P['source_floor_available']<=source_floor<1.535
 before=np.array([v.co[:] for v in me.vertices],np.float64);assert np.max(np.abs(before-np.array(P['existing_coords'])))<1e-7,'Restore original R92 lower-neck coordinates first'
 oldcounts=(len(me.vertices),len(me.edges),len(me.loops),len(me.polygons));oldfaces=[tuple(p.vertices) for p in me.polygons];oldstarts=[p.loop_start for p in me.polygons];oldtotals=[p.loop_total for p in me.polygons];oldloops=[(l.vertex_index,l.edge_index) for l in me.loops];old_uvs={uv.name:np.array([x.uv[:] for x in uv.data]) for uv in me.uv_layers}
 oldweights=[{q.group:q.weight for q in v.groups} for v in me.vertices];old_normals=[list(n.vector) for n in me.corner_normals] if me.has_custom_normals else None
 encoded_attr=me.attributes.get('custom_normal');encoded_before=np.array([n.value[:] for n in encoded_attr.data]) if encoded_attr else None
 oldattrs={a.name:dict(domain=a.domain,data_type=a.data_type,values=np.array([x.color[:] for x in a.data])) for a in me.color_attributes}
 assert set(P['uv_layers'])<=set(old_uvs),'Native source UV layers missing'
 selected=select_authored_neck(P,source_floor);assert selected
 mapping={int(sid):i for i,sid in enumerate(P['existing_to_source'])};needed=sorted({int(sid) for _,f in selected for sid in f['vertices']} -set(mapping));assert needed
 vertices={int(v['id']):v for v in P['vertices']};newfaces=[]
 for sid in needed:mapping[sid]=oldcounts[0]+len(newfaces);newfaces.append(vertices[sid])
 me.vertices.add(len(newfaces))
 for j,v in enumerate(newfaces):me.vertices[oldcounts[0]+j].co=v['baked']
 edges={tuple(sorted(e.vertices)):e.index for e in me.edges};newedges=[]
 for _,f in selected:
  vv=[mapping[int(s)] for s in f['vertices']]
  for a,b in zip(vv,vv[1:]+vv[:1]):
   key=tuple(sorted((a,b)))
   if key not in edges:edges[key]=oldcounts[1]+len(newedges);newedges.append(key)
 me.edges.add(len(newedges))
 for j,e in enumerate(newedges):me.edges[oldcounts[1]+j].vertices=e
 me.loops.add(sum(len(f['vertices']) for _,f in selected));me.polygons.add(len(selected));at=oldcounts[2]
 totals=[len(f['vertices']) for _,f in selected];starts=np.cumsum([oldcounts[2]]+totals[:-1]).tolist();me.polygons.foreach_set('loop_start',oldstarts+starts);me.polygons.foreach_set('loop_total',oldtotals+totals)
 face_dest=[]
 for j,(srcidx,f) in enumerate(selected):
  vv=[mapping[int(s)] for s in f['vertices']];p=me.polygons[oldcounts[3]+j];p.material_index=0;p.use_smooth=f['smooth'];face_dest.append((srcidx,f,list(range(at,at+len(vv)))))
  for l,a,b in zip(range(at,at+len(vv)),vv,vv[1:]+vv[:1]):me.loops[l].vertex_index=a;me.loops[l].edge_index=edges[tuple(sorted((a,b)))]
  for uvname,uvs in f['uv'].items():
   for l,uv in zip(range(at,at+len(vv)),uvs):me.uv_layers[uvname].data[l].uv=uv
  at+=len(vv)
 for j,v in enumerate(newfaces):
  for name,w in v['weights'].items():
   g=head.vertex_groups.get(name);assert g is not None,('Missing actual source bone group',name);g.add([oldcounts[0]+j],float(w),'REPLACE')
 for name,a in P['color_attributes'].items():
  dest=me.color_attributes.get(name)
  if dest is None:continue # Do not introduce a new layer over the protected face.
  assert (dest.domain,dest.data_type)==(a['domain'],a['data_type'])
  for srcidx,f,loops in face_dest:
   targets=loops if a['domain']=='CORNER' else [mapping[int(s)] for s in f['vertices']]
   for target,value in zip(targets,a['faces'][srcidx]):
    # Already-existing shared vertices keep their actual original layer values.
    if a['domain']=='POINT' and target<oldcounts[0]:continue
    dest.data[target].color=value
 me.update(calc_edges=False,calc_edges_loose=False)
 # Keep original packed custom-normal data. Re-encoding decoded direction
 # vectors would needlessly change every old face's encoded values. Native
 # default values on appended corners use newly computed smoothing normals.
 if encoded_before is not None:assert np.array_equal(encoded_before,np.array([n.value[:] for n in me.attributes['custom_normal'].data[:oldcounts[2]]]))
 normal_count=len(me.corner_normals);assert normal_count==len(me.loops)
 old_normal_error=float(np.max(np.abs(np.array(old_normals)-np.array([n.vector[:] for n in me.corner_normals[:oldcounts[2]]])))) if old_normals else None
 strong_head=head.vertex_groups.get('Head');strong_ids={v.index for v in me.vertices[:oldcounts[0]] if strong_head and any(q.group==strong_head.index and q.weight>.8 for q in v.groups)}
 face_loops=[i for i,(vertex,edge) in enumerate(oldloops) if vertex in strong_ids]
 face_normal_error=float(np.max(np.abs(np.array(old_normals)[face_loops]-np.array([me.corner_normals[i].vector[:] for i in face_loops])))) if old_normals and face_loops else None
 assert face_normal_error is None or face_normal_error==0.0,('Protected strongest-head face normals changed',face_normal_error)
 assert np.array_equal(before,np.array([v.co[:] for v in me.vertices[:oldcounts[0]]])),'Existing anatomy moved'
 assert oldfaces==[tuple(p.vertices) for p in me.polygons[:oldcounts[3]]]
 assert oldloops==[(l.vertex_index,l.edge_index) for l in me.loops[:oldcounts[2]]]
 assert oldweights==[{q.group:q.weight for q in v.groups} for v in me.vertices[:oldcounts[0]]]
 for name,uv in old_uvs.items():assert np.array_equal(uv,np.array([d.uv[:] for d in me.uv_layers[name].data[:oldcounts[2]]]))
 for name,a in oldattrs.items():assert np.array_equal(a['values'],np.array([x.color[:] for x in me.color_attributes[name].data[:len(a['values'])]]))
 return dict(source_asset_sha256=P['source_sha256'],source_binary_sha256=P['source_bin_sha256'],historical_bake_scene_sha256=P['legacy_sha256'],source_floor=source_floor,source_half_width=.145,source_selection='All actual source face vertices within neck half-width145mm; no arm skin influence>5%; connected through original topology to existing head.',original_counts=oldcounts,new_vertices=len(needed),new_faces=len(selected),new_edges=len(newedges),source_original_vertex_ids=needed,source_original_face_ids=[f['id'] for _,f in selected],existing_face_coordinates_uv_skin_colors_exact=True,original_encoded_custom_normals_exact=encoded_before is not None,corner_normal_count=normal_count,original_corner_normal_max_coordinate_error=old_normal_error,strong_head_face_normal_max_coordinate_error=face_normal_error,strong_head_face_corner_count=len(face_loops),new_normals='Original custom_normal packed values retained exactly; appended corners use native defaults. Lower-neck seam decoded normals change with adjacent source geometry; protected strongest-head face directions exact.',rig_or_props_changed=False,review='pending')

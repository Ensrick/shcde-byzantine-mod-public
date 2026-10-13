"""Restore the original wrist's masked surface and fit both original cuff layers."""
from pathlib import Path
import sys,json,bpy,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'design_r100'))
import cuff_layers as c
from fit_cuff import skin_world_matrix
from fit_opening import ordered_loop,ray_radius
from glove_profile import section,hull

STATION=.006
FIXED_BASE=-.110

def apply(clearance=.0015):
 w,d=c.axis();diag=json.loads((H/'boundary_components.json').read_text(encoding='utf-8'));basis=np.array(diag['basis']);z=np.load(H/'surface_inventory.npz')
 hand=bpy.data.objects[c.common.HAND];mask=next(m for m in hand.modifiers if m.type=='MASK');group=hand.vertex_groups[mask.vertex_group]
 assert mask.show_render and mask.show_viewport and not mask.invert_vertex_group
 mask.show_viewport=False;bpy.context.view_layer.update();e=hand.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=e.to_mesh()
 world=np.array([list(e.matrix_world@v.co) for v in mesh.vertices]);mesh.calc_loop_triangles();tri=np.array([list(p.vertices) for p in mesh.loop_triangles],np.int32)
 assert len(world)==len(hand.data.vertices)
 t,radial=c.inside(world);local_ids=set(np.flatnonzero((t>-.095)&(t<.18)&(radial<.095)))
 local_tri=np.array([p for p in tri if all(int(i) in local_ids for i in p)],np.int32)
 points=section(world,local_tri,w,d,STATION);assert len(points)>15
 profile=hull(((points-w)@basis)[:,1:]);center=(profile.min(0)+profile.max(0))/2
 e.to_mesh_clear();mask.show_viewport=True
 old_mask={v.index:next((q.weight for q in v.groups if q.group==group.index),0) for v in hand.data.vertices}
 restore=[int(i) for i in local_ids if old_mask[int(i)]<1]
 group.add(restore,1,'REPLACE');bpy.context.view_layer.update()
 # Original raw coordinates, UVs and deform weights are unchanged. Only the
 # local original wrist visibility group is extended; no tube is synthesized.
 parts={};original={};final={}
 ob=bpy.data.objects[c.a.TORSO];original[ob.name]=np.array([v.co[:] for v in ob.data.vertices],np.float32)
 ids,poses,t=c.raw_selection(ob);tip=float(t.max());old_rad=(poses-w)@basis
 # Center of the actual original inner fabric edge, rather than the bone.
 full=np.load(H/'full_edges.npz');full_report=json.loads((H/'full_edges.json').read_text(encoding='utf-8'))
 inner=[p for p in full_report['suit']['components'] if p['radial_bounds'][1]<.06 and p['axis_t_bounds'][0]>-.05];assert len(inner)==1
 inner_points=(full['suit_weldworld'][inner[0]['vertices']]-w)@basis;old_center=inner_points[:,1:].mean(0)
 for i,pos,station in zip(ids,poses,t):
  if station<=-.09:continue
  fade=np.clip((station+.09)/.07,0,1);fade=fade*fade*(3-2*fade)
  new_t=-.09+(station+.09)*(.082)/(tip+.09)
  delta=basis@np.r_[new_t-station,(center-old_center)*fade]
  skin=skin_world_matrix(ob,ob.data.vertices[int(i)]);assert np.max(np.abs((skin@np.append(original[ob.name][int(i)],1))[:3]-pos))<2e-6
  ob.data.vertices[int(i)].co=(np.linalg.inv(skin)@np.append(pos+delta,1))[:3]
 ob.data.update();bpy.context.view_layer.update()
 name=c.ARMOR[1];ob=bpy.data.objects[name];original[name]=np.array([v.co[:] for v in ob.data.vertices],np.float32)
 source=z['bracer_world'];tri=z['bracer_tri'];raw=z['bracer_raw'];boundary=z['bracer_weldworld'][diag['components']['bracer'][1]['vertices']]
 old_loop=(boundary-w)@basis;old_center=old_loop[:,1:].mean(0)
 mapping={};coords=[];rawsets=[];index={}
 for i in np.unique(tri):
  key=tuple(np.round(source[i],5))
  if key not in mapping:mapping[key]=len(coords);coords.append(source[i]);rawsets.append(set())
  k=mapping[key];index[int(i)]=k;rawsets[k].add(int(raw[i]))
 coords=np.array(coords);values=(coords-w)@basis;adj={i:set() for i in range(len(coords))}
 for face in tri:
  p=[index[int(i)] for i in face]
  for a,b in zip(p,np.roll(p,-1)):
   if a!=b:adj[a].add(b);adj[b].add(a)
 targets={}
 for point in boundary:
  i=mapping[tuple(np.round(point,5))];xy=((point-w)@basis)[1:]-old_center;ray=xy/np.linalg.norm(xy)
  radius=ray_radius(profile,center,ray)+clearance
  targets[i]=w+basis@np.r_[STATION,center+ray*radius]-coords[i]
 free=[i for i in range(len(coords)) if values[i,0]>FIXED_BASE and i not in targets];lookup={i:k for k,i in enumerate(free)}
 matrix=np.zeros((len(free),len(free)));rhs=np.zeros((len(free),3))
 for i,k in lookup.items():
  for j in adj[i]:
   weight=1/max(np.linalg.norm(coords[i]-coords[j]),.001);matrix[k,k]+=weight
   if j in lookup:matrix[k,lookup[j]]-=weight
   elif j in targets:rhs[k]+=weight*targets[j]
 solved=np.linalg.solve(matrix,rhs);displacements=dict(targets);displacements.update({i:solved[k] for i,k in lookup.items()})
 for i,delta in displacements.items():
  for raw_id in rawsets[i]:
   skin=skin_world_matrix(ob,ob.data.vertices[raw_id]);assert np.max(np.abs((skin@np.append(original[name][raw_id],1))[:3]-coords[i]))<2e-6
   ob.data.vertices[raw_id].co=(np.linalg.inv(skin)@np.append(coords[i]+delta,1))[:3]
 ob.data.update();bpy.context.view_layer.update()
 for name in c.ARMOR:
  final[name]=np.array([v.co[:] for v in bpy.data.objects[name].data.vertices],np.float32);ids=np.flatnonzero(np.any(final[name]!=original[name],axis=1));fixed=np.setdiff1d(np.arange(len(final[name])),ids)
  assert np.array_equal(final[name][fixed],original[name][fixed])
  parts[name]={'changed_vertex_ids':ids.tolist(),'original_positions':original[name][ids].tolist(),'final_positions':final[name][ids].tolist(),'unchanged_vertices':len(fixed)}
 receipt={'operation':'Restore only original masked right wrist/forearm faces in existing hand mesh; fit existing outer cuff to the complete original wrist section, and align inner fabric beneath it. No added mesh, no joint or hand-coordinate deformation.','cuff_station_m':STATION,'outer_clearance_m':clearance,'hand_profile_points':len(points),'hand_radial_center':center.tolist(),'restored_mask_vertices':restore,'old_mask_weights':{str(i):old_mask[i] for i in restore},'mask_group':group.name,'parts':parts}
 (H/'real_wrist_mesh_delta.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');return receipt,original,final

"""Fit the existing visible cuff rim to the intact glove, not nominal bone radius."""
from pathlib import Path
import sys,json,bpy,numpy as np
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'design_r100'));import cuff_layers as c
from fit_cuff import skin_world_matrix
from glove_profile import section,hull

STATION=.010
CLEARANCE=.0025
FIXED_BASE=-.110

def ray_radius(poly,center,ray):
 radii=[]
 for p,q in zip(poly,np.roll(poly,-1,axis=0)):
  matrix=np.column_stack([ray,-(q-p)])
  if abs(np.linalg.det(matrix))<1e-12:continue
  t,s=np.linalg.solve(matrix,p-center)
  if t>0 and 0<=s<=1:radii.append(t)
 assert radii,'Wrist-profile ray must intersect the actual hand section'
 return max(radii)

def apply():
 z=np.load(H/'surface_inventory.npz');diag=json.loads((H/'boundary_components.json').read_text(encoding='utf-8'))
 w,d=c.axis();basis=np.array(diag['basis']);q,u=c.common.hand()
 points=section(q,u,w,d,STATION);assert len(points)>15
 profile=hull(((points-w)@basis)[:,1:]);center=(profile.min(0)+profile.max(0))/2
 parts={};original={};final={}
 # Underlying fabric ends beneath the fitted armor lip; this is not the outer opening.
 ob=bpy.data.objects[c.a.TORSO];original[ob.name]=np.array([v.co[:] for v in ob.data.vertices],np.float32)
 ids,world,t=c.raw_selection(ob);tip=float(t.max());deltas={}
 for i,pos,station in zip(ids,world,t):
  if station<=-.070:continue
  desired=pos+d*((-.070+(station+.070)*(.066)/(tip+.070))-station)
  matrix=skin_world_matrix(ob,ob.data.vertices[int(i)]);assert np.max(np.abs((matrix@np.append(original[ob.name][int(i)],1))[:3]-pos))<2e-6
  ob.data.vertices[int(i)].co=(np.linalg.inv(matrix)@np.append(desired,1))[:3]
 ob.data.update();bpy.context.view_layer.update()
 # The actual distal boundary is a nonplanar 32-vertex mask-cut ring. Fit that
 # original ring and smoothly distribute its displacement over adjacent armor.
 name=c.ARMOR[1];ob=bpy.data.objects[name];original[name]=np.array([v.co[:] for v in ob.data.vertices],np.float32)
 source=z['bracer_world'];tri=z['bracer_tri'];raw=z['bracer_raw'];boundary=z['bracer_weldworld'][diag['components']['bracer'][1]['vertices']]
 local=(source-w)@basis;loop=(boundary-w)@basis;old_center=loop[:,1:].mean(0)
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
  i=mapping[tuple(np.round(point,5))];xy=((point-w)@basis)[1:]-old_center
  ray=xy/np.linalg.norm(xy);radius=max(ray_radius(profile,center,ray)+CLEARANCE,1/np.sqrt((ray[0]/.033)**2+(ray[1]/.030)**2))
  target=w+basis@np.r_[STATION,center+ray*radius];targets[i]=target-coords[i]
 assert len(targets)==32
 free=[i for i in range(len(coords)) if values[i,0]>FIXED_BASE and i not in targets]
 lookup={i:k for k,i in enumerate(free)};matrix=np.zeros((len(free),len(free)));rhs=np.zeros((len(free),3))
 for i,k in lookup.items():
  for j in adj[i]:
   weight=1/max(np.linalg.norm(coords[i]-coords[j]),.001)
   matrix[k,k]+=weight
   if j in lookup:matrix[k,lookup[j]]-=weight
   elif j in targets:rhs[k]+=weight*targets[j]
 solved=np.linalg.solve(matrix,rhs);displacements=dict(targets);displacements.update({i:solved[k] for i,k in lookup.items()})
 changed=[];max_reconstruction=0
 for i,delta in displacements.items():
  for raw_id in rawsets[i]:
   skin=skin_world_matrix(ob,ob.data.vertices[raw_id]);old=(skin@np.append(original[name][raw_id],1))[:3]
   max_reconstruction=max(max_reconstruction,float(np.max(np.abs(old-coords[i]))))
   assert np.max(np.abs(old-coords[i]))<2e-6
   ob.data.vertices[raw_id].co=(np.linalg.inv(skin)@np.append(coords[i]+delta,1))[:3];changed.append(raw_id)
 ob.data.update();bpy.context.view_layer.update()
 for name in c.ARMOR:
  final[name]=np.array([v.co[:] for v in bpy.data.objects[name].data.vertices],np.float32)
  ids=np.flatnonzero(np.any(final[name]!=original[name],axis=1));fixed=np.setdiff1d(np.arange(len(final[name])),ids)
  assert np.array_equal(final[name][fixed],original[name][fixed])
  parts[name]={'changed_vertex_ids':ids.tolist(),'original_positions':original[name][ids].tolist(),'final_positions':final[name][ids].tolist(),'unchanged_vertices':len(fixed)}
 receipt={'operation':'Fit original 32-point outer cuff opening to actual intact glove cross-section with 2.5 mm clearance; harmonic local-coordinate blend to fixed proximal bracer. Inner suit ends under armor lip. No added lining, hand or rig edit.','station_m':STATION,'clearance_m':CLEARANCE,'fixed_proximal_base_m':FIXED_BASE,'hand_section_points':len(points),'hand_radial_center':center.tolist(),'original_cuff_radial_center':old_center.tolist(),'actual_boundary_vertices':len(targets),'linear_skin_reconstruction_error_m':max_reconstruction,'parts':parts}
 (H/'mesh_delta.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
 return receipt,original,final

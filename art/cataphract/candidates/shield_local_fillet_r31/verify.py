"""Reopen all libraries; prove small-region scope and sampled fillet."""
import bpy,sys,json,numpy as np
from pathlib import Path
R=Path(__file__).resolve().parents[4];sys.path[:0]=[str(Path(__file__).parent),str(R/'art/cataphract/candidates/rear_trim_r7')]
import profile as p,common as c
OUT=p.OUT;rec=json.loads((OUT/'manifest.json').read_text());checks=[]
for v in rec['variants']:
 source=R/v['source_library'];assert c.sha(source)==v['source_library_sha256'];bpy.ops.wm.open_mainfile(filepath=str(source))
 flags={role:[s.material.get('team_colour') for s in bpy.data.objects[v['objects'][role]].material_slots] for role in ['board','paint']}
 protected=bpy.data.objects[v['objects']['board']].data
 original_grip=np.array([protected.vertices[i].co[:] for i in sorted({i for poly in protected.polygons if poly.material_index in [4,5] for i in poly.vertices})])
 candidate=R/v['library'];assert c.sha(candidate)==v['library_sha256'];bpy.ops.wm.open_mainfile(filepath=str(candidate));roles={}
 for role in ['board','paint']:
  o=bpy.data.objects[v['objects'][role]];m=o.data;attr=m.attributes['R31_Source_Local_Position'];assert attr.domain=='POINT' and attr.data_type=='FLOAT_VECTOR'
  assert [s.material.get('team_colour') for s in o.material_slots]==flags[role]
  original=np.array([x.vector[:] for x in attr.data]);saved=np.array([x.co[:] for x in m.vertices]);ids=sorted({i for poly in m.polygons if role=='paint' or poly.material_index in [0,1,2,3] for i in poly.vertices});error=0.;outside=0.;localized=0.;count=0
  for i in ids:
   co=original[i];expected,_=p.transform(co);error=max(error,float(np.linalg.norm(saved[i]-expected)))
   # R29 had an immediate linear flank at join. Outside this small band,
   # the new mesh must match that original pointed silhouette exactly.
   old=p.anchor+(co-p.anchor)*[p.scale,1,p.scale]
   if co[2]<p.join:
    w,_=p.source_width(max(p.low,co[2]));t=p.slope*(max(p.low,co[2])-p.low)
    old[0]=p.anchor[0] if w<=1e-10 else p.anchor[0]+(old[0]-p.anchor[0])*t/w
   drift=float(np.linalg.norm(saved[i]-old))
   if co[2]<=p.lower+1e-7 or co[2]>=p.upper-1e-7:outside=max(outside,drift);count+=1
   else:localized=max(localized,drift)
  assert error<1e-6 and outside<1e-6 and localized<.004,(error,outside,localized)
  roles[role]={'saved_mapping_error_m':error,'outside_band_r29_position_error_m':outside,'outside_band_vertices_checked':count,'localized_difference_from_r29_m':localized,'material_team_flags_exact':True}
 m=bpy.data.objects[v['objects']['board']].data;original=np.array([x.vector[:] for x in m.attributes['R31_Source_Local_Position'].data]);saved=np.array([x.co[:] for x in m.vertices]);grip_ids=sorted({i for poly in m.polygons if poly.material_index in [4,5] for i in poly.vertices});new_grip=saved[grip_ids]
 assert np.array_equal(original_grip,new_grip)
 edgeids=np.array(sorted({i for poly in m.polygons if poly.material_index in [1,3] for i in poly.vertices}));edge=[]
 for z in np.linspace(p.lower,p.upper,9):
  row=edgeids[np.abs(original[edgeids,2]-z)<2e-6];assert len(row)>2
  i=int(row[np.argmax(original[row,0])]);expected=p.scale*p.target(float(original[i,2]))[0];assert abs(saved[i,0]-p.anchor[0]-expected)<1e-6
  edge.append(saved[i,[0,2]])
 edge=np.array(edge);tangents=np.diff(edge,axis=0);tangents/=np.linalg.norm(tangents,axis=1)[:,None];turns=np.degrees(np.arccos(np.clip(np.sum(tangents[:-1]*tangents[1:],axis=1),-1,1)));assert max(turns)<4.
 checks.append({'key':v['key'],'roles':roles,'protected_grip_coordinates_exact':True,'fillet_sampled_rows':len(edge),'maximum_turn_between_fillet_segments_degrees':float(max(turns))});print('## localized fillet proof',v['key'],float(max(turns)),flush=True)
(OUT/'attribute_checks.json').write_text(json.dumps({'variants':checks,'scope':'Saved compact geometry, team eligibility and grip scope; not animation clearance or native masks.'},indent=2))

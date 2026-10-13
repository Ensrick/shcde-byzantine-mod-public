"""Visible native fist/shaft enclosure without inventing missing digit weight regions."""
import bpy,math,numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
import grip_enclosure as ge
def measure(rig,arms,prop):
 e=arms.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();names={g.index:g.name for g in arms.vertex_groups};vertices=[e.matrix_world@v.co for v in m.vertices];weights=[{g.group:g.weight for g in v.groups} for v in m.vertices];tris=[tuple(t.vertices) for t in m.loop_triangles]
 ids={i for i,w in enumerate(weights) if sum(value for g,value in w.items() if names[g]=='hand_r' or (names[g].endswith('_r') and names[g].startswith(('thumb','index','middle','ring','pinky'))))>=.99999};selected=[t for t in tris if all(i in ids for i in t)];assert len(ids)>100 and len(selected)>100
 dominant={}
 for i in ids:
  n=names[max(weights[i],key=weights[i].get)];dominant[n]=dominant.get(n,0)+1
 tree=BVHTree.FromPolygons(vertices,selected,all_triangles=True);shaft=ge.Shaft(prop,(0,0,0),(0,0,1),.07);co=np.array([tuple(v) for v in vertices]);inside=[i for i in ids if abs(shaft.axial(co[[i]])[0])<=.07];assert len(inside)>100;sd=shaft.signed_distance(co[inside]);covered,window,_=ge.coverage(shaft,tree,.003,.002)
 wrist=rig.matrix_world@rig.pose.bones['hand_r'].head;wrist_ids=[i for i,w in enumerate(weights) if sum(value for g,value in w.items() if names[g]=='lowerarm_r')>.85 or (i in ids and (vertices[i]-wrist).length<.035)];ws=[i for i in wrist_ids if abs(shaft.axial(co[[i]])[0])<=.07];wrist_gap=float(shaft.signed_distance(co[ws]).min()) if ws else None
 e.to_mesh_clear();gap=float(sd.min());overlap=max(0,-gap)
 return {'visible_pure_fist_vertices':len(ids),'visible_pure_fist_triangles':len(selected),'fist_vertices_in_grip_span':len(inside),'dominant_group_counts':dominant,'minimum_surface_gap_m':gap,'maximum_fist_vertex_overlap_m':overlap,'wrap_coverage_deg':covered,'open_window_deg':window,'wrist_minimum_gap_m':wrist_gap,'shaft_radius_m':[shaft.flat_radius_m,shaft.vertex_radius_m],'criteria':{'contact':-.002<=gap<=.003,'vertex_overlap':overlap<=.002,'wrap_coverage':covered>=200,'wrist_clear':wrist_gap is None or wrist_gap>=0},'limits':['Actual visible evaluated fist/shaft skin with nonzero named hand-weight selections. No separate per-digit pad coverage: current source has missing phalanx-dominant regions.','Signed vertex distances and surface ray samples; no continuous/volumetric/clinical grasp certification. Original hand geometry and poses remain protected; visual grip review separate.']}

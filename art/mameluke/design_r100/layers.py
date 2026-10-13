from pathlib import Path
import json,sys,numpy as np,bpy
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import cuff as c
c.open_source();w,d=c.axis();hv,ht=c.hand();hand_bvh=BVHTree.FromPolygons(hv.tolist(),ht.tolist(),all_triangles=True)
rows=[]
for ob in bpy.context.scene.objects:
 if ob.type not in ['MESH','CURVE'] or ob.hide_render:continue
 e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
 try:
  m.calc_loop_triangles()
  if not m.loop_triangles:continue
  v=np.array([list(e.matrix_world@q.co) for q in m.vertices]);tri=np.array([list(t.vertices) for t in m.loop_triangles],np.int32)
  used=np.unique(tri);distance=np.linalg.norm(v[used]-w,axis=1)
  close=used[distance<.13]
  if len(close)<3:continue
  near={int(i) for i in close};ct=np.array([t for t in tri if any(int(i) in near for i in t)],np.int32)
  pairs=BVHTree.FromPolygons(v.tolist(),ct.tolist(),all_triangles=True).overlap(hand_bvh)
  count=c.crossing_pairs(v,ct,hv,ht,pairs)
  projected=(v[close]-w)@d;radial=np.linalg.norm((v[close]-w)-projected[:,None]*d,axis=1)
  row={'object':ob.name,'type':ob.type,'raw_vertices':len(ob.data.vertices) if ob.type=='MESH' else None,'near_wrist_vertices':len(close),'near_wrist_faces':len(ct),'hand_crossing_pairs':count,'min_distance_m':float(distance.min()),'axial_range_m':[float(projected.min()),float(projected.max())],'radial_range_m':[float(radial.min()),float(radial.max())],'parent':ob.parent.name if ob.parent else None,'parent_bone':ob.parent_bone,'modifiers':[{'name':x.name,'type':x.type,'show_render':x.show_render} for x in ob.modifiers],'materials':[x.name for x in ob.data.materials if x]}
  rows.append(row)
 finally:e.to_mesh_clear()
ids,v,t=c.raw_selection();radial=np.linalg.norm((v[ids]-w)-t[ids,None]*d,axis=1)
report={'source_sha256':c.S['scene_sha256'],'weighted_selection_radial_range_m':[float(radial.min()),float(radial.max())],'actual_near_wrist_layers':rows}
(H/'layer_inventory.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2),flush=True)

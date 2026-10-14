from pathlib import Path
import sys,json,bpy,numpy as np
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'design_r103'));import cuff_fit as f
sys.path.insert(0,str(H.parent/'design_r70'));import grip_contacts
HAND=f.c.common.HAND
def mesh(ob):return f.mesh(ob)
def saber_contacts(x):
 v,t=mesh(x['w']);tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True);bounds=(v.min(0),v.max(0));r=x['r'];hand=np.array((r.matrix_world@r.pose.bones['hand_r'].matrix).translation);answer=[]
 for ob in bpy.context.scene.objects:
  if ob.type!='MESH' or ob.hide_render or ob==x['w']:continue
  q,u=mesh(ob)
  if len(u)==0 or np.any(q.max(0)<bounds[0]) or np.any(q.min(0)>bounds[1]):continue
  pairs=tree.overlap(BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True));points=grip_contacts.points(v,t,q,u,pairs)
  if len(points):
   intentional=ob.name==HAND and np.all(np.linalg.norm(points-hand,axis=1)<.14)
   answer.append({'object':ob.name,'surface_crossing_points':len(points),'intentional_original_hand_grip':bool(intentional),'closest_to_hand_m':float(np.linalg.norm(points-hand,axis=1).min()),'furthest_from_hand_m':float(np.linalg.norm(points-hand,axis=1).max())})
 return answer
def install_cuff_scope():
 delta=json.loads((H.parent/'design_r103/mesh_delta_final.json').read_text(encoding='utf-8'));scope={}
 for n,part in delta['parts'].items():
  m=bpy.data.objects[n].data;ids=set(part['changed_vertex_ids']);scope[n]={p.index for p in m.polygons if any(i in ids for i in p.vertices)};assert scope[n];att=m.attributes.new('R106_RAW_FACE','INT','FACE');att.data.foreach_set('value',np.arange(len(m.polygons),dtype=np.int32));m.update()
 bpy.context.view_layer.update();return scope
def cuff_contacts(scope):
 q,u=mesh(bpy.data.objects[HAND]);hand=BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True);answer={}
 for n in scope:
  e=bpy.data.objects[n].evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
  try:
   v=np.array([list(e.matrix_world@p.co) for p in m.vertices]);ids=np.empty(len(m.polygons),np.int32);m.attributes['R106_RAW_FACE'].data.foreach_get('value',ids);m.calc_loop_triangles();t=np.array([list(p.vertices) for p in m.loop_triangles if int(ids[p.polygon_index]) in scope[n]],np.int32);assert len(t)>20
   pairs=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True).overlap(hand);answer[n]={'triangles':len(t),'hand_triangles':len(u),'crossings':f.c.common.crossing_pairs(v,t,q,u,pairs)}
  finally:e.to_mesh_clear()
 return answer
def remove_cuff_scope(scope):
 for n in scope:
  m=bpy.data.objects[n].data;m.attributes.remove(m.attributes['R106_RAW_FACE']);m.update()
 bpy.context.view_layer.update()

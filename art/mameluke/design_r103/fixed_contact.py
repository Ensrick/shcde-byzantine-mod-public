"""Actual altered original faces, complete hand, provenance through belt masks."""
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
import cuff_fit as f

def contact(scope):
 objects=[bpy.data.objects[n] for n in scope];attrs=[]
 try:
  for ob in objects:
   assert 'R103_TEST_FACE_ID' not in ob.data.attributes
   attr=ob.data.attributes.new('R103_TEST_FACE_ID','INT','FACE');attr.data.foreach_set('value',np.arange(len(ob.data.polygons),dtype=np.int32));attrs.append((ob,attr));ob.data.update()
  bpy.context.view_layer.update();q,u=f.mesh(bpy.data.objects[f.c.common.HAND]);tree=BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True);rows={}
  for ob in objects:
   e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
   try:
    v=np.array([list(e.matrix_world@p.co) for p in m.vertices]);raw=np.empty(len(m.polygons),np.int32);m.attributes['R103_TEST_FACE_ID'].data.foreach_get('value',raw);m.calc_loop_triangles();tri=np.array([list(p.vertices) for p in m.loop_triangles if int(raw[p.polygon_index]) in scope[ob.name]],np.int32);assert len(tri)>20
    pairs=BVHTree.FromPolygons(v.tolist(),tri.tolist(),all_triangles=True).overlap(tree);rows[ob.name]={'triangles':len(tri),'full_hand_triangles':len(u),'crossings':f.c.common.crossing_pairs(v,tri,q,u,pairs)}
   finally:e.to_mesh_clear()
  return rows
 finally:
  for ob,attr in attrs:ob.data.attributes.remove(attr);ob.data.update()
  bpy.context.view_layer.update()

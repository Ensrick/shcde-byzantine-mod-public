"""Actual two-layer cuff, spatially scoped; preserve Mask vertex provenance."""
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
import cuff as common
H=common.H;a=common.a;S=common.S
ARMOR=[a.TORSO,'Mameluke_R88_Cataphract_R83_Full_Original_boots']
open_source=common.open_source
axis=common.axis
structure=common.structure

def inside(v):
 w,d=axis();t=(v-w)@d;radial=np.linalg.norm((v-w)-t[:,None]*d,axis=1)
 return t,radial

def surface(ob):
 e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
 try:
  mapping={g.index:g.name for g in ob.vertex_groups};v=np.array([list(e.matrix_world@q.co) for q in m.vertices]);t,radial=inside(v)
  selected={q.index for q in m.vertices if common.weights(q,mapping,{'lowerarm_r','hand_r'})>.8 and t[q.index]>-.105 and radial[q.index]<.095}
  m.calc_loop_triangles();tri=np.array([list(p.vertices) for p in m.loop_triangles if all(i in selected for i in p.vertices)],np.int32)
  assert len(tri)>10,('Nonempty actual local cuff required',ob.name,len(tri))
  return v,tri
 finally:e.to_mesh_clear()

def raw_selection(ob):
 # Preserve exact raw IDs through the donor-glove Mask before the Armature.
 assert 'R100_TEMP_RAW_ID' not in ob.data.attributes
 attribute=ob.data.attributes.new('R100_TEMP_RAW_ID','INT','POINT')
 attribute.data.foreach_set('value',np.arange(len(ob.data.vertices),dtype=np.int32));ob.data.update();bpy.context.view_layer.update()
 e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
 try:
  original=np.empty(len(m.vertices),np.int32);m.attributes['R100_TEMP_RAW_ID'].data.foreach_get('value',original)
  world=np.array([list(e.matrix_world@v.co) for v in m.vertices]);t,radial=inside(world)
  mapping={g.index:g.name for g in ob.vertex_groups}
  kept=[v.index for v in m.vertices if common.weights(v,mapping,{'lowerarm_r','hand_r'})>.8 and t[v.index]>-.105 and radial[v.index]<.095]
  ids=original[kept].copy();world=world[kept].copy();t=t[kept].copy()
 finally:
  e.to_mesh_clear();ob.data.attributes.remove(attribute);ob.data.update();bpy.context.view_layer.update()
 assert len(ids)>10 and len(set(ids))==len(ids)
 return ids,world,t

def contact():
 q,u=common.hand();bvh=BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True);row={'frame':bpy.context.scene.frame_current+bpy.context.scene.frame_subframe,'hand_triangles':len(u),'layers':{}}
 for name in ARMOR:
  v,t=surface(bpy.data.objects[name]);pairs=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True).overlap(bvh)
  axial,_=inside(v);used=np.unique(t)
  row['layers'][name]={'cuff_triangles':len(t),'crossing_pairs':common.crossing_pairs(v,t,q,u,pairs),'distal_cuff_m':float(axial[used].max())}
 row['crossing_pairs']=sum(r['crossing_pairs'] for r in row['layers'].values())
 return row

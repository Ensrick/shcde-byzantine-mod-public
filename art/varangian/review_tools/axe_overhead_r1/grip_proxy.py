"""Exact displayed mask subset with original rest coordinates and native skinning."""
import bpy
from contextlib import contextmanager
from mathutils import Vector
@contextmanager
def displayed_hand(source):
 tag='AXE_R1_DIAGNOSTIC_ORIGINAL_ID';assert tag not in source.data.attributes
 a=source.data.attributes.new(tag,'INT','POINT');a.data.foreach_set('value',list(range(len(source.data.vertices))))
 bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();e=source.evaluated_get(dg);m=e.to_mesh(preserve_all_data_layers=True,depsgraph=dg)
 try:
  mapping=[v.value for v in m.attributes[tag].data];assert len(mapping)==len(m.vertices) and len(set(mapping))==len(mapping)
  expected=[source.matrix_world@v.co for v in m.vertices];faces=[tuple(p.vertices) for p in m.polygons];edges=[tuple(q.vertices) for q in m.edges]
 finally:e.to_mesh_clear();source.data.attributes.remove(a);bpy.context.view_layer.update()
 mesh=bpy.data.meshes.new('AXE_R1_GRIP_DIAGNOSTIC_ONLY');mesh.from_pydata([source.data.vertices[i].co for i in mapping],edges,faces);mesh.update();obj=bpy.data.objects.new('AXE_R1_GRIP_DIAGNOSTIC_ONLY',mesh);bpy.context.scene.collection.objects.link(obj);obj.matrix_world=source.matrix_world.copy();obj.hide_render=True
 try:
  for g in source.vertex_groups:assert obj.vertex_groups.new(name=g.name).index==g.index
  native=next(q for q in source.modifiers if q.type=='ARMATURE');deforming=set(native.object.data.bones.keys())
  for i,original in enumerate(mapping):
   for weight in source.data.vertices[original].groups:
    if source.vertex_groups[weight.group].name in deforming:obj.vertex_groups[weight.group].add([i],weight.weight,'REPLACE')
  skin=obj.modifiers.new('Exact native source Armature','ARMATURE')
  for k in ['object','use_vertex_groups','use_bone_envelopes','use_deform_preserve_volume','vertex_group','invert_vertex_group']:setattr(skin,k,getattr(native,k))
  bpy.context.view_layer.update();ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());sm=ev.to_mesh()
  try:
   actual=[obj.matrix_world@v.co for v in sm.vertices];assert len(actual)==len(expected);error=max((a-b).length for a,b in zip(actual,expected));assert error<1e-6,error
  finally:ev.to_mesh_clear()
  yield obj,{'source_data_vertices':len(source.data.vertices),'actual_display_vertices':len(mapping),'visible_faces':len(faces),'world_geometry_equivalence_error_m':error,'original_rest_and_weights_preserved':True,'source_mask_unchanged':True,'diagnostic_only':True}
 finally:
  bpy.data.objects.remove(obj,do_unlink=True);bpy.data.meshes.remove(mesh);assert tag not in source.data.attributes;bpy.context.view_layer.update()

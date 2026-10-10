"""Reopen actual sole-proxy ownership, geometry closure and source transforms."""
import bpy,bmesh,json,sys,hashlib,numpy as np
from pathlib import Path
folder=Path(bpy.data.filepath).parent
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cl=next(m for m in cloth.modifiers if m.type=='CLOTH')
guard=bpy.data.objects['R14 thin helmet guard'];actual=bpy.data.objects['R14 unified collision Lord_Helmet_Cylinder.001'];original=bpy.data.objects['Lord_Helmet_Cylinder.001']
active=[ob for ob in cl.collision_settings.collection.objects if any(m.type=='COLLISION' and m.show_viewport for m in ob.modifiers)]
assert len(active)==28 and actual not in active and guard in active
normals=[ob.name for ob in active if ob.collision.use_normal];assert normals==['R14 thin helmet guard']
assert guard.hide_render and guard.parent==original.parent and guard.parent_bone==original.parent_bone=='Head'
assert abs(guard.collision.thickness_outer-.002)<1e-8 and abs(bpy.data.objects['R14 unified collision CC0_Head_Only'].collision.thickness_outer-.003)<1e-8
assert not cl.collision_settings.vertex_group_object_collisions and not cl.collision_settings.vertex_group_self_collisions
for ob in active:
 assert ob.hide_render and not ob.collision.use_culling
 if ob.name.startswith('R14 unified collision '):
  source=bpy.data.objects[ob.name.removeprefix('R14 unified collision ')]
  assert source.collision is None or source.collision.as_pointer()!=ob.collision.as_pointer()
bm=bmesh.new();bm.from_mesh(guard.data);bm.transform(guard.matrix_world)
assert all(len(e.link_faces)==2 for e in bm.edges) and bm.calc_volume(signed=True)>0
volume=bm.calc_volume(signed=True);bm.free()
for ob in bpy.context.scene.objects:
 for m in ob.modifiers:
  if m.type=='CLOTH':m.show_viewport=False
matrix_error=0
for frame in [120,150,160,180,190,200,220,280,444]:
 bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
 matrix_error=max(matrix_error,float(np.abs(np.array(guard.matrix_world)-np.array(original.matrix_world)).max()))
assert matrix_error<1e-6
record=dict(setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),active_colliders_including_floor=28,sole_helmet_proxy=True,actual_helmet_collider_active=False,
 normal_objects=normals,guard_closed=True,guard_volume_m3=volume,guard_vertices=len(guard.data.vertices),guard_faces=len(guard.data.polygons),maximum_guard_source_matrix_error=matrix_error,
 pass_ownership=True,scope='Actual saved active modifiers/collection/private ownership/no exclusions, physical proxy closure and9 source-parent transforms. Original visible helmet remains audited by cloth contact gates. Not cloth/body/visual acceptance.')
(folder/'guard_only_scene_audit.json').write_text(json.dumps(record,indent=2));print('## Sole helmet proxy ownership verified',matrix_error,flush=True)

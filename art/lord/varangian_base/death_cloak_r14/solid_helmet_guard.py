"""Invisible closed thin walls following the donor's exact helmet surface."""
import bpy,bmesh,numpy as np
def add_solid_guard(collection):
 source=bpy.data.objects['Lord_Helmet_Cylinder.001'];assert source.parent_type=='BONE' and source.parent_bone=='Head' and not list(source.modifiers)
 assert 'R14 thin helmet guard' not in bpy.data.objects
 scale=float(np.linalg.svd(np.array(source.matrix_world.to_3x3()),compute_uv=False).max())
 mesh=source.data.copy();mesh.name='R14 welded helmet collision surface'
 bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000001/scale)
 bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
 proxy=source.copy();proxy.data=mesh;proxy.name='R14 thin helmet guard';collection.objects.link(proxy);proxy.hide_render=True;proxy.hide_viewport=False;proxy.hide_set(False);proxy.display_type='WIRE'
 solid=proxy.modifiers.new('R14 actual2mm helmet wall','SOLIDIFY');solid.thickness=.002/scale;solid.offset=0;solid.use_rim=True;solid.use_even_offset=False
 bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
 thick=bpy.data.meshes.new_from_object(proxy.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg)
 proxy.modifiers.remove(solid);proxy.data=thick
 bm=bmesh.new();bm.from_mesh(thick);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 assert all(len(e.link_faces)==2 for e in bm.edges) and bm.calc_volume(signed=True)>0
 if proxy.matrix_world.determinant()<0:bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
 bm.to_mesh(thick);bm.free();thick.update()
 proxy.modifiers.new('R14 outward thin-wall collision','COLLISION');proxy.collision.thickness_outer=.002;proxy.collision.thickness_inner=.001;proxy.collision.cloth_friction=.05
 proxy.collision.use_culling=False;proxy.collision.use_normal=True
 return proxy,scale

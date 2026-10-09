"""Closed invisible guard on the existing rigid Head-parented helmet part."""
import bpy,bmesh
def add_helmet_guard(collection):
 source=bpy.data.objects['Lord_Helmet_Cylinder.001']
 assert source.parent_type=='BONE' and source.parent_bone=='Head' and not list(source.modifiers)
 assert 'R14 closed helmet guard' not in bpy.data.objects
 bm=bmesh.new()
 for v in source.data.vertices:bm.verts.new(v.co)
 bm.verts.ensure_lookup_table();result=bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False)
 interior=[v for v in bm.verts if not v.link_faces]
 if interior:bmesh.ops.delete(bm,geom=interior,context='VERTS')
 bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.normal_update()
 assert all(len(e.link_faces)==2 for e in bm.edges) and bm.calc_volume(signed=True)>0
 mesh=bpy.data.meshes.new('R14 closed helmet guard mesh');bm.to_mesh(mesh);bm.free();mesh.update()
 proxy=source.copy();proxy.data=mesh;proxy.name='R14 closed helmet guard';collection.objects.link(proxy)
 proxy.hide_render=True;proxy.hide_viewport=False;proxy.hide_set(False);proxy.display_type='WIRE'
 proxy.modifiers.new('R14 closed outward helmet collision','COLLISION')
 proxy.collision.thickness_outer=.002;proxy.collision.thickness_inner=.001;proxy.collision.cloth_friction=.05
 proxy.collision.use_culling=False;proxy.collision.use_normal=True
 return proxy

"""Reopen source/candidate and protect everything outside cloth scope."""
import bpy,json,hashlib,sys,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(H.parent/'design_r15'),str(R/'art/tools')]
import preservation as pv,gear_kit as gk
definitions=(H.parent/'design_r23/verify.py').read_text().split("src=Path(m['source'])")[0];exec(compile(definitions,str(H.parent/'design_r23/verify.py'),'exec'))
def surface(o):
 return {'faces':[(tuple(p.vertices),p.material_index,p.use_smooth) for p in o.data.polygons],'uv':{u.name:[tuple(x.uv) for x in u.data] for u in o.data.uv_layers},'skin':[[(g.group,g.weight) for g in v.groups] for v in o.data.vertices]}
def modifiers():
 return {o.name:[(x.name,x.type,getattr(x,'vertex_group',None),getattr(x,'invert_vertex_group',None),x.show_render,x.show_viewport) for x in o.modifiers] for o in bpy.context.scene.objects}
src=Path(m['source']);assert sha(src)==m['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.view_layer.update()
geo=pv.geometry_snapshot();ns=normals();pose=pv.poses();rest={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'};mods=modifiers();world={o.name:o.matrix_world.copy() for o in bpy.context.scene.objects};flags={o.name:(o.hide_render,o.hide_viewport,o.hide_get()) for o in bpy.context.scene.objects};bindings={o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.context.scene.objects if o.type=='MESH'};mats={x.name:graph(x) for x in bpy.data.materials if x.use_nodes}
wrap=bpy.data.objects[m['wrap_object']];before_surface=surface(wrap);F=Matrix(m['head_frame']);Fi=F.inverted();zs=[(Fi@wrap.matrix_world@v.co).z for v in wrap.data.vertices]
dst=Path(m['candidate']);assert sha(dst)==m['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(dst));bpy.context.view_layer.update();ng=pv.geometry_snapshot();nn=normals();assert set(ng)==set(geo) and pose==pv.poses() and mods==modifiers();assert rest=={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
for n,g in geo.items():
 if n!=m['wrap_object']:assert g==ng[n] and ns[n]==nn[n],n
for n,w in world.items():assert gk.matrix_error(w,bpy.data.objects[n].matrix_world)<1e-6 and flags[n]==(bpy.data.objects[n].hide_render,bpy.data.objects[n].hide_viewport,bpy.data.objects[n].hide_get()),n
for n,g in mats.items():assert graph(bpy.data.materials[n])==g,n
for n,b in bindings.items():assert [s.material.name if s.material else None for s in bpy.data.objects[n].material_slots]==([m['changed_material']]+b[1:] if n in (m['wrap_object'],m['sash_object']) else b),n
wrap=bpy.data.objects[m['wrap_object']];assert surface(wrap)==before_surface
zerror=max(abs((Fi@wrap.matrix_world@v.co).z-z-m['lowering_m']) for v,z in zip(wrap.data.vertices,zs));assert zerror<1e-6
mat=wrap.material_slots[0].material;assert mat==bpy.data.objects[m['sash_object']].material_slots[0].material;assert tuple(mat.node_tree.nodes['SHCDE_Team_Color'].outputs[0].default_value)==tuple(bpy.data.materials[m['original_material']].node_tree.nodes['SHCDE_Team_Color'].outputs[0].default_value)
tex=mat.node_tree.nodes['AI woven cloth R27'];assert tex.image.packed_file and hashlib.sha256(tex.image.packed_file.data).hexdigest()==m['texture_sha256'];assert tex.image.colorspace_settings.name=='Non-Color' and tex.projection=='BOX'
selected=set(json.loads((H.parent/'design_r13/probe.json').read_text())['selected_vertices']);helm=bpy.data.objects[m['helmet_object']];nasal=BVHTree.FromPolygons([helm.matrix_world@v.co for v in helm.data.vertices],[list(p.vertices) for p in helm.data.polygons if set(p.vertices)<=selected]);head=gk.world_bvh(bpy.data.objects['CC0_Head_Only']);eyes=gk.world_bvh(bpy.data.objects['CC0_Eyes']);wb=gk.world_bvh(wrap)
fit={'wrap_head':len(wb.overlap(head)),'wrap_eyes':len(wb.overlap(eyes)),'nasal_head':len(nasal.overlap(head)),'helmet_eyes':len(gk.world_bvh(helm).overlap(eyes))};assert all(v==0 for v in fit.values()),fit
wrap.data.calc_loop_triangles();min_area=min(((wrap.data.vertices[t.vertices[1]].co-wrap.data.vertices[t.vertices[0]].co).cross(wrap.data.vertices[t.vertices[2]].co-wrap.data.vertices[t.vertices[0]].co)).length*.5 for t in wrap.data.loop_triangles);assert min_area>1e-12
result={'candidate_sha256':m['candidate_sha256'],'reopened':True,'unchanged_mesh_uv_skin_normals':len(geo)-1,'wrap_topology_uv_skin_preserved':True,'all_rig_pose_rest_transforms_flags_modifiers_preserved':True,'original_shader_graphs_exact':len(mats),'shared_sash_turban_material':True,'packed_original_AI_texture_sha256_verified':True,'lowering_max_error_m':zerror,'static_fit_triangle_contacts':fit,'minimum_wrap_triangle_area':min_area,'coverage':'Static fit and preservation; actual appearance requires multi-view author review, full animation/deployment not covered.'}
(H/'verified.json').write_text(json.dumps(result,indent=2));print('## R27 verified',json.dumps(result),flush=True)

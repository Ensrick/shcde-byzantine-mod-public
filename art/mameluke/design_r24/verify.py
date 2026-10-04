"""Preserve original assembly; check the added wrap against face/eyes."""
import bpy,json,hashlib,sys,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(H.parent/'design_r15'),str(R/'art/tools')]
import preservation as pv,gear_kit as gk
# Reuse only definitions, never the prior round's executable assertions.
definitions=(H.parent/'design_r23/verify.py').read_text().split('src=Path(m[\'source\'])')[0]
exec(compile(definitions,str(H.parent/'design_r23/verify.py'),'exec'))
src=Path(m['source']);assert sha(src)==m['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.view_layer.update();geo=pv.geometry_snapshot();pose=pv.poses();ns=normals();world={o.name:o.matrix_world.copy() for o in bpy.context.scene.objects};rest={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'};flags={o.name:(o.hide_render,o.hide_viewport,o.hide_get()) for o in bpy.context.scene.objects};bindings={o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.context.scene.objects if o.type=='MESH'};mats={x.name:graph(x) for x in bpy.data.materials if x.use_nodes}
dst=Path(m['candidate']);assert sha(dst)==m['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(dst));bpy.context.view_layer.update();newgeo=pv.geometry_snapshot();newnorm=normals();assert set(newgeo)-set(geo)=={m['added_object']};assert pose==pv.poses();assert rest=={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
for n,g in geo.items():assert newgeo[n]==g and newnorm[n]==ns[n],n
for n,w in world.items():
 o=bpy.data.objects[n];assert gk.matrix_error(o.matrix_world,w)<1e-6 and flags[n]==(o.hide_render,o.hide_viewport,o.hide_get()),n
for n,b in bindings.items():assert [s.material.name if s.material else None for s in bpy.data.objects[n].material_slots]==b,n
for n,g in mats.items():assert graph(bpy.data.materials[n])==g,n
wrap=bpy.data.objects[m['added_object']];assert wrap.parent.name==m['parent'] and wrap.parent_bone=='Head';F=Matrix(m['head_frame']);Fi=F.inverted();pts=[Fi@wrap.matrix_world@v.co for v in wrap.data.vertices];assert min(p.z for p in pts)>=m['head_local_band_z'][0]-1e-6
tree=gk.world_bvh(wrap);counts={name:len(tree.overlap(gk.world_bvh(bpy.data.objects[name]))) for name in ['CC0_Head_Only','CC0_Eyes']};assert all(x==0 for x in counts.values()),counts
wrap.data.calc_loop_triangles();areas=[((wrap.data.vertices[t.vertices[1]].co-wrap.data.vertices[t.vertices[0]].co).cross(wrap.data.vertices[t.vertices[2]].co-wrap.data.vertices[t.vertices[0]].co)).length*.5 for t in wrap.data.loop_triangles];assert min(areas)>1e-12
result={'candidate_sha256':m['candidate_sha256'],'saved_scene_reopened':True,'original_geometry_uv_weights_exact':len(geo),'original_custom_normals_exact':True,'original_rig_poses_rest_exact':True,'original_transforms_exact':len(world),'original_shader_graphs_exact':len(mats),'added_wrap_vertices':len(pts),'added_wrap_triangles':len(areas),'minimum_triangle_area_m2':min(areas),'face_eye_triangle_crossings':counts,'helmet_and_nasal_unchanged':True,'sash_and_approved_boots_preserved':True,'parent_bone':'Head','coverage':'Static protected-assembly and wrap/face/eye checks; complete motion fit not certified. Source license unresolved; local review only.','author_review':'pending'}
(H/'verified.json').write_text(json.dumps(result,indent=2));print('## R24 saved verification',json.dumps(result),flush=True)

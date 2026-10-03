"""Extend only R22 cross ends to the coloured face borders, preserving every B."""
import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_cross_border_r23'
sys.path.insert(0,str(R/'art/cataphract/candidates/rear_trim_r7'));import common as c
src=json.loads((R/'art/cataphract/review/shield_cross_center_r22/manifest.json').read_text())
source_checks=json.loads((R/'art/cataphract/review/shield_cross_center_r22/saved_checks.json').read_text())
def snapshot():
 return {'meshes':{o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'},'states':{o.name:c.state(o) for o in bpy.context.scene.objects},'rigs':{o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'},'materials':{m.name:c.material_hash(m) for m in bpy.data.materials}}
def clip(poly,fun):
 out=[]
 for a,b in zip(poly,poly[1:]+poly[:1]):
  fa,fb=fun(a),fun(b);ina,inb=fa>=-1e-10,fb>=-1e-10
  if ina:out.append(a)
  if ina!=inb:out.append(a+(b-a)*(fa/(fa-fb)))
 return out
OUT.mkdir(parents=True,exist_ok=True);variants=[];checks=[]
for v,ch in zip(src['variants'],source_checks['variants']):
 source=R/v['scene'];assert c.sha(source)==v['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.preferences.filepaths.save_version=0
 before=snapshot();board=bpy.data.objects[v['board_object']];old=bpy.data.objects[v['paint_object']];me=board.data;me.calc_loop_triangles();uv=me.uv_layers.active
 slot=0 if v['shape']=='long_kite' else 1;ids={i for p in me.polygons if p.material_index==slot for i in p.vertices};co=np.array([me.vertices[i].co[:] for i in ids])
 cx=ch['center_x'];center=ch['center_z'];w=ch['cross_width_m'];half=ch['cross_horizontal_half_span_m'];margin=ch['top_bottom_edge_margin_m'];lo=float(co[:,2].min());hi=float(co[:,2].max())
 rect=lambda a,b,z0,z1:np.array([[a,z0],[b,z0],[b,z1],[a,z1]])
 # Four additions only; existing cross centre and all glyph geometry stay exact.
 polygons=[rect(cx-1,cx-half,center-w/2,center+w/2),rect(cx+half,cx+1,center-w/2,center+w/2),rect(cx-w/2,cx+w/2,hi-margin,hi+.1),rect(cx-w/2,cx+w/2,lo-.1,lo+margin)]
 original=old.data;vs=[list(x.co) for x in original.vertices];fs=[tuple(p.vertices) for p in original.polygons]
 loop_uv=[list(x.uv) for x in original.uv_layers.active.data];loop_normals=[list(x.vector) for x in original.corner_normals];base_vertices=len(vs);base_faces=len(fs);added=[0]*4
 for tri in me.loop_triangles:
  if tri.material_index!=slot or tri.normal.y>-.2:continue
  patch_src=[np.r_[np.array(me.vertices[i].co),np.array(uv.data[l].uv),np.array(me.corner_normals[l].vector)] for i,l in zip(tri.vertices,tri.loops)]
  for index,poly in enumerate(polygons):
   patch=patch_src
   for a,b in zip(poly,np.roll(poly,-1,axis=0)):
    patch=clip(patch,lambda p:(b[0]-a[0])*(p[2]-a[1])-(b[1]-a[1])*(p[0]-a[0]))
    if len(patch)<3:break
   if len(patch)<3:continue
   offset=len(vs);normals=[]
   for p in patch:
    n=Vector(p[5:8]).normalized();vs.append(list(Vector(p[:3])+n*.0003));normals.append(list(n))
   for j in range(1,len(patch)-1):
    if (Vector(vs[offset+j])-Vector(vs[offset])).cross(Vector(vs[offset+j+1])-Vector(vs[offset])).length<1e-10:continue
    fs.append((offset,offset+j,offset+j+1));added[index]+=1
    for k in [0,j,j+1]:loop_uv.append(patch[k][3:5].tolist());loop_normals.append(normals[k])
 assert all(n>0 for n in added),added
 name=f"Cataphract_{v['shape']}_Cross_Bs_R23";mesh=bpy.data.meshes.new(name+'_Mesh');mesh.from_pydata(vs,[],fs);mesh.update();mesh.materials.append(old.material_slots[0].material)
 layer=mesh.uv_layers.new(name=uv.name)
 for i,data in enumerate(layer.data):data.uv=loop_uv[i]
 for p in mesh.polygons:p.use_smooth=True
 mesh.normals_split_custom_set(loop_normals)
 error=max((mesh.corner_normals[i].vector-Vector(n)).length for i,n in enumerate(loop_normals));assert error<.002,error
 assert all(mesh.vertices[i].co==original.vertices[i].co for i in range(base_vertices))
 assert all(tuple(mesh.polygons[i].vertices)==tuple(original.polygons[i].vertices) for i in range(base_faces))
 layer=mesh.uv_layers.active
 uv_error=max((layer.data[i].uv-original.uv_layers.active.data[i].uv).length for i in range(len(original.loops)))
 assert uv_error==0,('Original paint UV drift',uv_error)
 ob=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(ob);ob.parent=old.parent;ob.matrix_parent_inverse=old.matrix_parent_inverse.copy();ob.matrix_basis=old.matrix_basis.copy();ob['team_colour']=False;ob['appearance_only']=True;ob['pattern_variant']='cross_bs';ob['layout_revision']='R23 border-to-border cross; R22 glyphs exact'
 old.hide_render=True;old.hide_viewport=True;after=snapshot()
 for group in ['meshes','rigs','materials']:assert all(after[group][n]==h for n,h in before[group].items()),group
 for n,state in before['states'].items():
  expected=dict(state)
  if n==old.name:expected['hide_render']=expected['hide_viewport']=True
  assert after['states'][n]==expected,n
 dest=OUT/f"_work/cataphract_{v['shape']}_cross_bs_r23.blend";dest.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
 variants.append({**v,'scene':str(dest.relative_to(R)),'scene_sha256':c.sha(dest),'paint_object':name,'source_scene':v['scene'],'source_scene_sha256':v['scene_sha256'],'old_paint_object':old.name})
 checks.append({**ch,'source_scene':v['scene'],'source_scene_sha256':v['scene_sha256'],'paint_mesh_sha256':c.mesh_hash(ob),'r22_original_paint_vertex_face_uv_prefix_preserved':True,'original_paint_vertex_count':base_vertices,'original_paint_face_count':base_faces,'cross_extensions_triangles_left_right_top_bottom':added,'cross_ends_clipped_to_front_face_boundary':True,'custom_normal_max_error':error,'original_meshes_materials_rigs_preserved':True})
 print('## cross extended to borders',v['shape'],added,flush=True)
(OUT/'manifest.json').write_text(json.dumps({'variants':variants,'scope':'Only four R22 cross ends extended to front-face perimeter; raised centre and all four Bs preserved exactly.','author_review':'pending','installed':False},indent=2))
(OUT/'saved_checks.json').write_text(json.dumps({'variants':checks,'coverage':'Static 3D paint extension and source object/geometry/material/rig preservation; not animation, atlas or game verification.'},indent=2))

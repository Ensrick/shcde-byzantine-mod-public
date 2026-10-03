"""Recenter only the four-B emblems; retain both approved shield assemblies."""
import bpy, sys, json, numpy as np, xml.etree.ElementTree as ET
from pathlib import Path
from mathutils import Matrix, Vector
R=Path(__file__).resolve().parents[4]
OUT=R/'art/cataphract/review/shield_cross_center_r22'
sys.path.insert(0,str(R/'art/cataphract/candidates/rear_trim_r7'))
import common as c
SVG=R/'art/hoplite/shield_icon_candidate/patterns_round3/tetragrammatic_cross.svg'
assert c.sha(SVG)=='c56b55e64165d06cd43cf11010109a6414ae7c00b7a14c61fea9b86e72a681d0'

def snapshot():
 return {'meshes':{o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'},
  'states':{o.name:c.state(o) for o in bpy.context.scene.objects},
  'rigs':{o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'},
  'materials':{m.name:c.material_hash(m) for m in bpy.data.materials}}

def clip(poly,fun):
 out=[]
 for a,b in zip(poly,poly[1:]+poly[:1]):
  fa,fb=fun(a),fun(b);ina,inb=fa>=-1e-10,fb>=-1e-10
  if ina:out.append(a)
  if ina!=inb:out.append(a+(b-a)*(fa/(fa-fb)))
 return out

OUT.mkdir(parents=True,exist_ok=True);variants=[];results=[]
for shape,review,slot in [('long_kite','shield_no_boss_r20',0),('almond_kite','shield_almond_r21',1)]:
 src_rec=json.loads((R/'art/cataphract/review'/review/'manifest.json').read_text())
 v=next(v for v in src_rec['variants'] if v['pattern']=='cross_bs')
 source=R/v['scene'];assert c.sha(source)==v['scene_sha256']
 bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.preferences.filepaths.save_version=0
 before=snapshot();board=bpy.data.objects[v['board_object']];old=bpy.data.objects[v['paint_object']]
 me=board.data;me.calc_loop_triangles();uv=me.uv_layers.active
 ids={i for p in me.polygons if p.material_index==slot for i in p.vertices}
 co=np.array([me.vertices[i].co[:] for i in ids]);cx=float((co[:,0].min()+co[:,0].max())/2)
 low,high=float(co[:,2].min()),float(co[:,2].max());mid=(low+high)/2
 # Move intersection into the broad central field. Equal +/- offsets in both
 # axes place glyph bounding-box centres on the corners of a true square.
 center=mid+.115;offset=.108;w=.050;horizontal=.185;edge_margin=.070
 rect=lambda x0,x1,z0,z1:np.array([[x0,z0],[x1,z0],[x1,z1],[x0,z1]])
 polygons=[rect(cx-horizontal,cx+horizontal,center-w/2,center+w/2),
  rect(cx-w/2,cx+w/2,center+w/2,high-edge_margin),
  rect(cx-w/2,cx+w/2,low+edge_margin,center-w/2)]
 glyph_bounds=[]
 elements=list(ET.parse(SVG).getroot().iter('{http://www.w3.org/2000/svg}polygon'))
 glyph_parts={}
 for e in elements[2:]:
  coords=np.array([[float(n) for n in p.split(',')] for p in e.attrib['points'].split()])
  original=np.column_stack((coords[:,0]/1024*1.23-.3075,(.5-coords[:,1]/1024)*1.107))
  origin=(original.min(axis=0)+original.max(axis=0))/2
  sx=1 if origin[0]>0 else -1;sz=1 if origin[1]>0 else -1
  glyph_parts.setdefault((sx,sz),[]).append(original)
 # SVG glyphs are many convex scanline patches, not one polygon per B.
 # Translate each complete glyph as a group, preserving its original outline.
 for (sx,sz),parts in glyph_parts.items():
  all_points=np.concatenate(parts);origin=(all_points.min(axis=0)+all_points.max(axis=0))/2
  target=np.array([cx+sx*offset,center+sz*offset])
  moved=[(part-origin)*.90+target for part in parts];polygons.extend(moved)
  glyph=np.concatenate(moved)
  assert np.max(np.abs((glyph.min(axis=0)+glyph.max(axis=0))/2-target))<1e-9
  glyph_bounds.append({'center_xz_m':target.tolist(),'min_xz_m':glyph.min(axis=0).tolist(),'max_xz_m':glyph.max(axis=0).tolist()})
 assert len(glyph_bounds)==4
 vs=[];fs=[];uvs=[];normals=[];surface_distances=[];normal_count=0
 for tri in me.loop_triangles:
  if tri.material_index!=slot or tri.normal.y>-.2:continue
  normal_count+=1
  src=[np.r_[np.array(me.vertices[i].co),np.array(uv.data[l].uv),np.array(me.corner_normals[l].vector)] for i,l in zip(tri.vertices,tri.loops)]
  for poly in polygons:
   if max(p[0] for p in src)<poly[:,0].min() or min(p[0] for p in src)>poly[:,0].max() or max(p[2] for p in src)<poly[:,1].min() or min(p[2] for p in src)>poly[:,1].max():continue
   sign=1 if sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,np.roll(poly,-1,axis=0)))>0 else -1
   patch=src
   for a,b in zip(poly,np.roll(poly,-1,axis=0)):
    patch=clip(patch,lambda p:sign*((b[0]-a[0])*(p[2]-a[1])-(b[1]-a[1])*(p[0]-a[0])))
    if len(patch)<3:break
   if len(patch)<3:continue
   start=len(vs)
   for p in patch:
    n=Vector(p[5:8]).normalized();point=Vector(p[:3])+n*.0003
    vs.append(list(point));normals.append(list(n));uvs.append(p[3:5].tolist())
    surface_distances.append((point-Vector(p[:3])).length)
   for j in range(1,len(patch)-1):
    if (Vector(vs[start+j])-Vector(vs[start])).cross(Vector(vs[start+j+1])-Vector(vs[start])).length>1e-10:fs.append((start,start+j,start+j+1))
 assert len(fs)>100 and max(abs(d-.0003) for d in surface_distances)<1e-7
 name=f'Cataphract_{shape}_Cross_Bs_R22';mesh=bpy.data.meshes.new(name+'_Mesh')
 mesh.from_pydata(vs,[],fs);mesh.update();mesh.materials.append(old.material_slots[0].material)
 layer=mesh.uv_layers.new(name=uv.name)
 for p in mesh.polygons:
  p.use_smooth=True
  for l in p.loop_indices:layer.data[l].uv=uvs[mesh.loops[l].vertex_index]
 mesh.normals_split_custom_set_from_vertices(normals)
 # Blender quantizes encoded custom normals; <.002 vector error is <.12 deg.
 error=max((mesh.corner_normals[i].vector-Vector(normals[l.vertex_index])).length for i,l in enumerate(mesh.loops));assert error<.002,error
 ob=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(ob)
 ob.parent=old.parent;ob.matrix_parent_inverse=old.matrix_parent_inverse.copy();ob.matrix_basis=old.matrix_basis.copy()
 ob['team_colour']=False;ob['appearance_only']=True;ob['pattern_variant']='cross_bs';ob['layout_revision']='R22 square glyph centres / raised cross'
 assert not ob.material_slots[0].material.get('team_colour')
 old.hide_render=True;old.hide_viewport=True
 after=snapshot()
 assert after['meshes'].keys()-before['meshes'].keys()=={name}
 for group in ['meshes','rigs','materials']:
  assert all(after[group][n]==h for n,h in before[group].items()),group
 for n,s in before['states'].items():
  expected=dict(s)
  if n==old.name:expected['hide_render']=expected['hide_viewport']=True
  assert after['states'][n]==expected,n
 dest=OUT/f'_work/cataphract_{shape}_cross_bs_r22.blend';dest.parent.mkdir(parents=True,exist_ok=True)
 bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
 result={'shape':shape,'source_scene':v['scene'],'source_scene_sha256':v['scene_sha256'],'board_mesh_sha256':c.mesh_hash(board),'paint_mesh_sha256':c.mesh_hash(ob),'material_sha256':c.material_hash(ob.material_slots[0].material),'center_x':cx,'center_z':center,'previous_center_z':mid,'vertical_raise_m':.115,'glyph_corner_offset_m':offset,'glyph_bounds':glyph_bounds,'uniform_glyph_scale':.90,'cross_width_m':w,'cross_horizontal_half_span_m':horizontal,'top_bottom_edge_margin_m':edge_margin,'paint_triangles':len(fs),'custom_normal_max_error':error,'original_meshes_materials_rigs_preserved':True,'only_old_paint_visibility_changed':True}
 variants.append({'shape':shape,'pattern':'cross_bs','color':'gold','scene':str(dest.relative_to(R)),'scene_sha256':c.sha(dest),'board_object':board.name,'paint_object':name,'source_scene':v['scene'],'source_scene_sha256':v['scene_sha256'],'old_paint_object':old.name,'center_x':cx,'center_z':mid})
 results.append(result);print('## raised cross built',shape,len(fs),flush=True)
(OUT/'manifest.json').write_text(json.dumps({'variants':variants,'source_svg':str(SVG.relative_to(R)),'source_svg_sha256':c.sha(SVG),'scope':'Only cross/four-B paint layout, two shield shapes. Existing assembly, boss masking, surface shaders, textures and other designs unchanged.','author_review':'pending','installed':False},indent=2))
(OUT/'saved_checks.json').write_text(json.dumps({'variants':results,'coverage':'3D paint fit and complete before/after source-object preservation at saved static pose; not action clearance, atlas or game verification.'},indent=2))

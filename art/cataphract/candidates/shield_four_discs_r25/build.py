"""Reduce only the R24 four-disc design on both boss-free kite shields."""
import bpy,sys,json,numpy as np,xml.etree.ElementTree as ET
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_four_discs_r25'
sys.path.insert(0,str(R/'art/cataphract/candidates/rear_trim_r7'));import common as c
SVG=R/'art/hoplite/shield_icon_candidate/patterns_round3/four_discs_cross.svg'
assert c.sha(SVG)=='b711724565579007a3b6b795641a9f547a4aad6e354a4f599a113e3936e466ed'
rec=json.loads((R/'art/cataphract/review/shield_four_discs_r24/manifest.json').read_text());source_checks=json.loads((R/'art/cataphract/review/shield_four_discs_r24/saved_checks.json').read_text())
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
for v,ch in zip(rec['variants'],source_checks['variants']):
 source=R/v['scene'];assert c.sha(source)==v['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.preferences.filepaths.save_version=0
 before=snapshot();board=bpy.data.objects[v['board_object']];old=bpy.data.objects[v['paint_object']];me=board.data;me.calc_loop_triangles();uv=me.uv_layers.active
 cx=ch['center_x'];center=ch['center_z'];offset=.118;w=.050;disc_scale=.60;slot=0 if v['shape']=='long_kite' else 1
 rect=lambda a,b,z0,z1:np.array([[a,z0],[b,z0],[b,z1],[a,z1]])
 polygons=[rect(cx-1,cx+1,center-w/2,center+w/2),rect(cx-w/2,cx+w/2,center+w/2,center+2),rect(cx-w/2,cx+w/2,center-2,center-w/2)]
 bounds=[]
 for e in list(ET.parse(SVG).getroot().iter('{http://www.w3.org/2000/svg}polygon'))[2:]:
  coords=np.array([[float(n) for n in p.split(',')] for p in e.attrib['points'].split()]);disc=np.column_stack((coords[:,0]/1024*1.23-.3075,(.5-coords[:,1]/1024)*1.107));origin=(disc.min(axis=0)+disc.max(axis=0))/2
  sx=1 if origin[0]>0 else -1;sz=1 if origin[1]>0 else -1;target=np.array([cx+sx*offset,center+sz*offset]);disc=(disc-origin)*disc_scale+target
  assert len(disc)==28 and np.max(np.abs(disc.max(axis=0)-disc.min(axis=0)-.1176*disc_scale))<1e-6
  polygons.append(disc);bounds.append({'center_xz_m':target.tolist(),'min_xz_m':disc.min(axis=0).tolist(),'max_xz_m':disc.max(axis=0).tolist()})
 assert len(bounds)==4
 vs=[];fs=[];uvs=[];normals=[];areas=[0.]*len(polygons)
 for tri in me.loop_triangles:
  if tri.material_index!=slot or tri.normal.y>-.2:continue
  src=[np.r_[np.array(me.vertices[i].co),np.array(uv.data[l].uv),np.array(me.corner_normals[l].vector)] for i,l in zip(tri.vertices,tri.loops)]
  for index,poly in enumerate(polygons):
   if max(p[0] for p in src)<poly[:,0].min() or min(p[0] for p in src)>poly[:,0].max() or max(p[2] for p in src)<poly[:,1].min() or min(p[2] for p in src)>poly[:,1].max():continue
   sign=1 if sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,np.roll(poly,-1,axis=0)))>0 else -1;patch=src
   for a,b in zip(poly,np.roll(poly,-1,axis=0)):
    patch=clip(patch,lambda p:sign*((b[0]-a[0])*(p[2]-a[1])-(b[1]-a[1])*(p[0]-a[0])))
    if len(patch)<3:break
   if len(patch)<3:continue
   start=len(vs)
   for p in patch:
    n=Vector(p[5:8]).normalized();vs.append(list(Vector(p[:3])+n*.0003));normals.append(list(n));uvs.append(p[3:5].tolist())
   for j in range(1,len(patch)-1):
    if (Vector(vs[start+j])-Vector(vs[start])).cross(Vector(vs[start+j+1])-Vector(vs[start])).length<1e-10:continue
    fs.append((start,start+j,start+j+1));a,b,d=[patch[k][[0,2]] for k in [0,j,j+1]];areas[index]+=abs((b[0]-a[0])*(d[1]-a[1])-(b[1]-a[1])*(d[0]-a[0]))/2
 # All four discs must fit completely; reject cropped circles at the taper.
 for i in range(3,7):
  poly=polygons[i];area=abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,np.roll(poly,-1,axis=0))))/2
  assert abs(areas[i]-area)<1e-7,(i,areas[i],area)
 name=f"Cataphract_{v['shape']}_Four_Discs_R25";mesh=bpy.data.meshes.new(name+'_Mesh');mesh.from_pydata(vs,[],fs);mesh.update();mesh.materials.append(old.material_slots[0].material);layer=mesh.uv_layers.new(name=uv.name)
 for p in mesh.polygons:
  p.use_smooth=True
  for l in p.loop_indices:layer.data[l].uv=uvs[mesh.loops[l].vertex_index]
 mesh.normals_split_custom_set_from_vertices(normals)
 error=max((mesh.corner_normals[i].vector-Vector(normals[l.vertex_index])).length for i,l in enumerate(mesh.loops))
 # Encoded loop normals on tiny clipped fan triangles are quantized by Blender.
 # Limit angular deviation from the interpolated donor to a quarter degree.
 assert error<2*np.sin(np.deg2rad(.25)/2),error
 ob=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(ob);ob.parent=old.parent;ob.matrix_parent_inverse=old.matrix_parent_inverse.copy();ob.matrix_basis=old.matrix_basis.copy();ob['team_colour']=False;ob['appearance_only']=True;ob['pattern_variant']='four_discs';old.hide_render=True;old.hide_viewport=True
 after=snapshot()
 for group in ['meshes','rigs','materials']:assert all(after[group][n]==h for n,h in before[group].items()),group
 for n,s in before['states'].items():
  expected=dict(s)
  if n==old.name:expected['hide_render']=expected['hide_viewport']=True
  assert after['states'][n]==expected,n
 dest=OUT/f"_work/cataphract_{v['shape']}_four_discs_r25.blend";dest.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
 variants.append({**v,'pattern':'four_discs','scene':str(dest.relative_to(R)),'scene_sha256':c.sha(dest),'paint_object':name,'source_scene':v['scene'],'source_scene_sha256':v['scene_sha256'],'old_paint_object':old.name})
 checks.append({'shape':v['shape'],'board_mesh_sha256':c.mesh_hash(board),'paint_mesh_sha256':c.mesh_hash(ob),'material_sha256':c.material_hash(ob.material_slots[0].material),'center_x':cx,'center_z':center,'glyph_corner_offset_m':offset,'glyph_bounds':bounds,'disc_radius_m':.0588*disc_scale,'disc_uniform_scale_from_r24':disc_scale,'previous_cross_width_m':.084,'disc_outline_vertices':28,'four_complete_discs_area_verified':True,'cross_width_m':w,'paint_triangles':len(fs),'custom_normal_max_error':error,'original_meshes_materials_rigs_preserved':True,'boss_removed':True});print('## four-disc shield built',v['shape'],flush=True)
(OUT/'manifest.json').write_text(json.dumps({'variants':variants,'source_svg':str(SVG.relative_to(R)),'source_svg_sha256':c.sha(SVG),'scope':'Disc-only reduction: 40 percent smaller discs and 50mm cross, unchanged square layout and border coverage. B designs and other equipment unchanged.','author_review':'pending','installed':False},indent=2))
(OUT/'saved_checks.json').write_text(json.dumps({'variants':checks,'coverage':'Static 3D equipment/paint and original-object preservation; not animation, atlas or game verification.'},indent=2))

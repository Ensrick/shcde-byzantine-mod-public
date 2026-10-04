"""Original gear, exact R29 flanks; refine only a short shoulder fillet."""
import bpy,bmesh,sys,json,numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from mathutils.geometry import barycentric_transform
R=Path(__file__).resolve().parents[4];sys.path[:0]=[str(Path(__file__).parent),str(R/'art/cataphract/candidates/rear_trim_r7')]
import profile as p,common as c
OUT=p.OUT;catalog=json.loads((R/'art/cataphract/shields/catalog.json').read_text());variants=[];checks=[]
def sampler(mesh):
 mesh.calc_loop_triangles();groups={}
 for tri in mesh.loop_triangles:
  mat=mesh.polygons[tri.polygon_index].material_index
  v=[mesh.vertices[i].co.copy() for i in tri.vertices]
  normals=[mesh.corner_normals[i].vector.copy() for i in tri.loops]
  uvs={u.name:[Vector((*u.data[i].uv,0)) for i in tri.loops] for u in mesh.uv_layers}
  groups.setdefault(mat,[]).append((v,normals,uvs))
 result={}
 for mat,tris in groups.items():
  points=[x for v,_,_ in tris for x in v];bvh=BVHTree.FromPolygons(points,[(3*i,3*i+1,3*i+2) for i in range(len(tris))],all_triangles=True)
  result[mat]=(bvh,tris)
 return result
def sample(bank,mat,co,actual_uv):
 bvh,tris=bank[mat];hits=bvh.find_nearest_range(co,.0001);assert hits,(mat,tuple(co))
 # UV seams can share the identical physical point. Select the coincident
 # source triangle by its UV island, never by arbitrary BVH tie order.
 best=None
 for hit,_,i,distance in hits:
  verts,normals,uvs=tris[i]
  uv={name:barycentric_transform(co,*verts,*uv) for name,uv in uvs.items()}
  error=max((actual_uv[name]-Vector(value[:2])).length for name,value in uv.items())
  if best is None or error<best[0]:best=(error,barycentric_transform(co,*verts,*normals).normalized(),uv)
 return best[1],best[2]
def protected_signature(mesh):
 return c.digest([{'material':poly.material_index,'co':[list(mesh.vertices[i].co) for i in poly.vertices],
  'weights':[[[g.group,g.weight] for g in mesh.vertices[i].groups] for i in poly.vertices],
  'uv':{u.name:[list(u.data[i].uv) for i in poly.loop_indices] for u in mesh.uv_layers}}
  for poly in mesh.polygons if poly.material_index in [4,5]])
for v in catalog['entries']:
 if v['shape']!='almond_kite':continue
 source=R/v['library'];assert c.sha(source)==v['library_sha256'];bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.preferences.filepaths.save_version=0
 print('## preparing localized fillet',v['key'],flush=True)
 objects={role:bpy.data.objects[name] for role,name in v['objects'].items()};states={role:c.state(o) for role,o in objects.items()}
 grip=protected_signature(objects['board'].data);role_checks={}
 for role in ['board','paint']:
  o=objects[role];m=o.data;bank=sampler(m);old_count=len(m.vertices)
  selected={i for poly in m.polygons if role=='paint' or poly.material_index in [0,1,2,3] for i in poly.vertices}
  protected={i for poly in m.polygons if role=='board' and poly.material_index in [4,5] for i in poly.vertices};assert not selected&protected
  source_co=np.array([x.co[:] for x in m.vertices]);bm=bmesh.new();bm.from_mesh(m)
  cuts=np.linspace(p.lower,p.upper,9)
  for z in cuts:
   faces=[f for f in bm.faces if role=='paint' or f.material_index in [0,1,2,3]]
   edges={e for f in faces for e in f.edges};verts={x for f in faces for x in f.verts}
   bmesh.ops.bisect_plane(bm,geom=list(verts)+list(edges)+faces,dist=1e-7,plane_co=(0,0,float(z)),plane_no=(0,0,1),clear_inner=False,clear_outer=False)
  bm.to_mesh(m);bm.free();m.update();selected={i for poly in m.polygons if role=='paint' or poly.material_index in [0,1,2,3] for i in poly.vertices}
  old=np.array([x.co[:] for x in m.vertices]);assert len(old)>old_count
  # Refinement adds only coplanar samples; verify UV interpolation against
  # original triangles before shaping, then retain those UVs unchanged.
  normals=[];max_uv=0.
  loop_mats={i:poly.material_index for poly in m.polygons for i in poly.loop_indices}
  for loop in m.loops:
   n,uv=sample(bank,loop_mats[loop.index],Vector(old[loop.vertex_index]),{u.name:u.data[loop.index].uv.copy() for u in m.uv_layers});normals.append(n)
   for name,expected in uv.items():max_uv=max(max_uv,(m.uv_layers[name].data[loop.index].uv-Vector(expected[:2])).length)
  assert max_uv<2e-5,(role,max_uv)
  attr=m.attributes.new('R31_Source_Local_Position','FLOAT_VECTOR','POINT')
  for i,item in enumerate(attr.data):item.vector=old[i].tolist()
  jac={}
  for i in selected:q,j=p.transform(old[i]);m.vertices[i].co=q.tolist();jac[i]=j
  for i,loop in enumerate(m.loops):
   if loop.vertex_index in jac:normals[i]=Vector((np.linalg.inv(jac[loop.vertex_index]).T@np.array(normals[i])).tolist()).normalized()
  m.update();m.normals_split_custom_set(normals);m.update()
  # Every original source vertex still exists at its required mapped location.
  mapped=np.array([x.co[:] for x in m.vertices]);max_original=0.;kd=KDTree(len(mapped))
  for index,co in enumerate(mapped):kd.insert(co,index)
  kd.balance()
  for i,co in enumerate(source_co):
   expected=p.transform(co)[0] if i not in protected else co
   max_original=max(max_original,kd.find(expected)[2])
  assert max_original<1e-6,max_original
  role_checks[role]={'vertices_before_after':[old_count,len(m.vertices)],'uv_interpolation_error':max_uv,'original_vertex_expected_position_error_m':max_original}
 assert protected_signature(objects['board'].data)==grip
 adapted=[]
 for mat in {s.material for o in [objects['board'],objects['paint']] for s in o.material_slots if s.material}:
  if not mat.use_nodes:continue
  nt=mat.node_tree
  for node in list(nt.nodes):
   if node.type!='TEX_COORD' or node.object is None:continue
   dest=[l.to_socket for l in nt.links if l.from_node==node and l.from_socket.name=='Object']
   if not dest:continue
   attr=nt.nodes.new('ShaderNodeAttribute');attr.name='R31_Pre_Edit_Local_Coordinates';attr.attribute_name='R31_Source_Local_Position'
   for socket in dest:nt.links.new(attr.outputs['Vector'],socket)
   adapted.append(mat.name)
 for role,o in objects.items():assert c.state(o)==states[role]
 dest=OUT/'_work'/f"{v['key'].split('/')[1]}.blend";dest.parent.mkdir(exist_ok=True);bpy.data.libraries.write(str(dest),set(objects.values()),fake_user=True,compress=True)
 variants.append({'key':v['key'],'objects':v['objects'],'library':str(dest.relative_to(R)),'library_sha256':c.sha(dest),'source_library':v['library'],'source_library_sha256':v['library_sha256'],'boss_removed':v['boss_removed']})
 checks.append({'key':v['key'],'roles':role_checks,'grip_coordinates_uv_weights_exact':True,'object_transforms_preserved':True,'cuts_source_z':cuts.tolist(),'coordinate_adapters':adapted})
 assert c.sha(source)==v['library_sha256'];print('## local fillet saved',v['key'],role_checks,flush=True)
assert len(variants)==7 and all(c.sha(R/v['library'])==v['library_sha256'] for v in catalog['entries'])
(OUT/'manifest.json').write_text(json.dumps({'face_scale':p.scale,'anchor':p.anchor.tolist(),'fillet_source_z':[p.lower,p.upper],'fillet_source_height_m':2*p.half_band,'baseline_outline':'R29 exactly outside corner band','variants':variants,'author_review':'pending localized corner review','installed':False,'scope':'Compact tangent fillet only; R29 straight lower sides and sharp tip, original upper cap, grip and all seven designs retained.'},indent=2))
(OUT/'saved_checks.json').write_text(json.dumps({'variants':checks,'coverage':'Static geometry and source-surface interpolation; not motion clearance.'},indent=2))

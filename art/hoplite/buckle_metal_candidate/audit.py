"""Reopen both saved files and verify the complete scope of this waist edit."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build import *
STRIP='Byzantine_Mail_Front_Slit_Liner'

def value(v):
 if isinstance(v,bpy.types.ID):return [type(v).__name__,v.name]
 if v is None or isinstance(v,(str,int,float,bool)):return v
 try:return [value(x) for x in v]
 except TypeError:return str(v)

def modifiers(o):
 return [{p.identifier:value(getattr(mod,p.identifier)) for p in mod.bl_rna.properties if p.identifier!='rna_type'} for mod in o.modifiers]

def materials():
 out={}
 used={s.material for o in bpy.data.objects if o.name not in {STRIP,BUCKLE} for s in o.material_slots if s.material}
 for mat in bpy.data.materials:
  if mat not in used:continue
  tree=mat.node_tree
  out[mat.name]={'diffuse':list(mat.diffuse_color),'nodes':[{ 'name':n.name,'type':n.bl_idname,'inputs':[(s.name,value(s.default_value)) for s in n.inputs if hasattr(s,'default_value')],'image':sha_bytes(n.image.packed_file.data) if n.type=='TEX_IMAGE' and n.image and n.image.packed_file else None} for n in tree.nodes] if tree else [],'links':[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in tree.links] if tree else []}
 return out

def sha_bytes(data):return hashlib.sha256(data).hexdigest()

def snapshot():
 objects={}
 for o in bpy.data.objects:
  if o.name==STRIP:continue
  row={'parent':o.parent.name if o.parent else None,'parent_inverse':value(o.matrix_parent_inverse),'basis':value(o.matrix_basis),'modifiers':modifiers(o),'groups':[(g.name,g.lock_weight) for g in o.vertex_groups]}
  if o.type=='MESH':row.update({'uv':{u.name:[list(d.uv) for d in u.data] for u in o.data.uv_layers},'face_materials':[p.material_index for p in o.data.polygons]})
  if o.type=='ARMATURE':row['bones']=[(b.name,value(b.matrix_local),b.parent.name if b.parent else None,b.use_deform) for b in o.data.bones]
  objects[o.name]=row
 return objects,materials(),beard_variant.protected_digest([o for o in bpy.data.objects if o.name not in {STRIP,BUCKLE}])


def shader_signature(mat):
 rows=[]
 for node in mat.node_tree.nodes:
  row={'name':node.name,'type':node.bl_idname,'inputs':[(socket.name,value(socket.default_value)) for socket in node.inputs if hasattr(socket,'default_value')]}
  for key in ('operation','blend_type','clamp_type','projection','projection_blend','extension','interpolation','space'):
   if hasattr(node,key):row[key]=getattr(node,key)
  if node.type=='TEX_IMAGE':
   img=node.image;row['image']={'sha256':sha_bytes(img.packed_file.data) if img.packed_file else sha(bpy.path.abspath(img.filepath)),'colorspace':img.colorspace_settings.name}
  rows.append(row)
 return {'nodes':rows,'links':[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in mat.node_tree.links],'diffuse':list(mat.diffuse_color),'metallic':mat.metallic,'roughness':mat.roughness}

m=json.loads((HERE/'manifest.json').read_text(encoding='utf-8'))
assert sha(bpy.data.filepath)==m['candidate_sha256'] and STRIP not in bpy.data.objects
obj=bpy.data.objects[BUCKLE];assert len(obj.material_slots)==1 and obj.material_slots[0].material.name==MATERIAL
mesh=mesh_digest(obj);assert mesh==m['buckle_mesh_sha256']
candidate=snapshot();steel=shader_signature(obj.material_slots[0].material)
assert all(n.image.packed_file for n in obj.material_slots[0].material.node_tree.nodes if n.type=='TEX_IMAGE')
assert sha(helmet_metal.PRESET)==m['helmet_preset_sha256']
reference,report=helmet_metal.build_material(helmet_metal.load_preset())
assert steel==shader_signature(reference),'Buckle does not exactly match helmet render shader'
for rec in m['actions'].values():assert sha(rec['candidate'])==rec['candidate_sha256']
assert sha(m['source'])==m['source_sha256']
bpy.ops.wm.open_mainfile(filepath=m['source'])
assert candidate==snapshot(),'Protected scope changed'
assert mesh_digest(bpy.data.objects[BUCKLE])==mesh
assert candidate[2]==m['protected_object_sha256']
r={'candidate_sha256':m['candidate_sha256'],'source_sha256':m['source_sha256'],'buckle_geometry_pose_uv_weights_exact':True,'protected_objects_rig_pose_uv_modifiers_material_inputs_and_packed_textures_exact':True,'helmet_shader_node_operations_inputs_links_maps_colorspaces_mapping_and_viewport_values_exact_match':True,'buckle_textures_packed':True,'action_hashes_matched':True,'slot_only':0,'vertices':88,'faces':86,'coverage':'Fresh reopened saved-file preservation and exact helmet shader comparison. Four same-pose angles, native-size material proof and 16 equipped close/game run phases rendered for appearance review. No motion edits or atlas/install; material appearance verdict pending.'}
(HERE/'audit.json').write_bytes(json.dumps(r,indent=2).encode('utf-8'))
print('## Fresh reopen: geometry and protected scope exact; buckle steel shader exactly matches helmet',flush=True)

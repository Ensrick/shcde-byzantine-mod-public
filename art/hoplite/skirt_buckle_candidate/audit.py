"""Reopen both saved files and verify the complete scope of this waist edit."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build import *

def value(v):
 if isinstance(v,bpy.types.ID):return [type(v).__name__,v.name]
 if v is None or isinstance(v,(str,int,float,bool)):return v
 try:return [value(x) for x in v]
 except TypeError:return str(v)

def modifiers(o):
 return [{p.identifier:value(getattr(mod,p.identifier)) for p in mod.bl_rna.properties if p.identifier!='rna_type'} for mod in o.modifiers]

def materials():
 out={}
 used={s.material for o in bpy.data.objects if o.name!=STRIP for s in o.material_slots if s.material}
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

m=json.loads((HERE/'manifest.json').read_text(encoding='utf-8'))
assert sha(bpy.data.filepath)==m['candidate_sha256'] and STRIP not in bpy.data.objects
candidate=snapshot();obj=bpy.data.objects[BUCKLE]
coords=[list(v.co) for v in obj.data.vertices];topology=[list(p.vertices) for p in obj.data.polygons]
weights=[[(g.group,g.weight) for g in v.groups] for v in obj.data.vertices]
assert len(coords)==88 and len(topology)==86
for rec in m['actions'].values():assert sha(rec['candidate'])==rec['candidate_sha256']
assert sha(m['source'])==m['source_sha256']
bpy.ops.wm.open_mainfile(filepath=m['source'])
source=snapshot();obj=bpy.data.objects[BUCKLE]
if candidate!=source:
 for section,a,b in zip(('objects','materials','digest'),candidate,source):
  if isinstance(a,dict):
   for key in sorted(set(a)|set(b)):
    if a.get(key)!=b.get(key):print('## DIFFERENCE',section,key,repr(a.get(key))[:1200],repr(b.get(key))[:1200],flush=True)
  elif a!=b:print('## DIFFERENCE',section,a,b,flush=True)
assert candidate==source,'Protected geometry/pose, UV, modifiers, rig or materials changed'
assert candidate[2]==m['protected_object_sha256']
assert topology==[list(p.vertices) for p in obj.data.polygons]
assert weights==[[(g.group,g.weight) for g in v.groups] for v in obj.data.vertices]
errors=[]
for new,old in zip(coords,obj.data.vertices):
 assert new[1:]==list(old.co)[1:],'Buckle placement/depth/height changed'
 errors.append(abs(new[0]-(m['buckle']['center_x']+.75*(old.co.x-m['buckle']['center_x']))))
assert max(errors)<1e-7
report={'candidate_sha256':m['candidate_sha256'],'source_sha256':m['source_sha256'],'removed_strip':True,'protected_other_objects_and_rig_pose_exact':True,'all_remaining_uv_modifiers_material_nodes_packed_textures_and_rig_rest_bones_exact':True,'buckle':{'vertices':88,'faces':86,'weights_topology_materials_exact':True,'width_scale':.75,'x_transform_max_error_m':max(errors),'y_z_exact':True},'action_files_hash_matched':True,'coverage':'Fresh saved-file scope comparison. All 16 equipped run phases rendered at close and game cameras; four-angle waist fit stills. Appearance review pending; no universal or all-motion clearance claim.'}
(HERE/'audit.json').write_bytes(json.dumps(report,indent=2).encode('utf-8'))
print('## Fresh reopen: strip absent, 25% narrower buckle, all protected scope exact',flush=True)

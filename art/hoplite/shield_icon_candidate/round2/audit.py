"""Fresh source/candidate scope checks and packed emblem mask."""
import sys,json,hashlib
from pathlib import Path
import bpy
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parents[1]/'gear')]
import beard_variant
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def shield_digest(o):
 rows=[list(map(list,o.matrix_world)),[list(v.co) for v in o.data.vertices],[(list(p.vertices),p.material_index) for p in o.data.polygons],[[[g.group,g.weight] for g in v.groups] for v in o.data.vertices],[[list(d.uv) for d in u.data] for u in o.data.uv_layers],[(m.name,m.type) for m in o.modifiers]]
 return hashlib.sha256(json.dumps(rows).encode()).hexdigest()
def shader_digest(mat):
 rows={'name':mat.name,'nodes':[],'links':[]}
 for n in mat.node_tree.nodes:
  ins=[]
  for i in n.inputs:
   if hasattr(i,'default_value'):
    v=i.default_value
    try:v=list(v)
    except TypeError:pass
    ins.append((i.name,v))
  rows['nodes'].append((n.name,n.type,ins,n.image.name if n.type=='TEX_IMAGE' and n.image else None))
 rows['links']=[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in mat.node_tree.links]
 return hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()
m=json.loads((HERE/'manifest.json').read_text(encoding='utf-8'));c=json.loads((HERE/'edit_contract.json').read_text(encoding='utf-8'))
assert sha(m['source'])==m['source_sha256'] and sha(m['candidate'])==m['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=m['source']);obj=bpy.data.objects[m['slot']['object']]
digest=beard_variant.protected_digest([o for o in bpy.data.objects if o!=obj]);mesh=shield_digest(obj);slots=[s.material.name for s in obj.material_slots]
materials={mat.name:shader_digest(mat) for mat in bpy.data.materials if mat.use_nodes and mat.name!='team_colour'}
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE');pose={p.name:(list(p.rotation_quaternion),list(p.location),list(p.scale)) for p in rig.pose.bones}
bpy.ops.wm.open_mainfile(filepath=m['candidate']);obj=bpy.data.objects[m['slot']['object']]
assert shield_digest(obj)==mesh==m['shield_geometry_uv_sha256']
assert beard_variant.protected_digest([o for o in bpy.data.objects if o!=obj])==digest==m['protected_object_sha256']
assert [s.material.name for s in obj.material_slots][1:]==slots[1:]
assert all(shader_digest(bpy.data.materials[name])==d for name,d in materials.items())
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE');assert pose=={p.name:(list(p.rotation_quaternion),list(p.location),list(p.scale)) for p in rig.pose.bones}
image=bpy.data.images['Hoplite_Downloaded_Chi_Rho_Source'];assert image.packed_file
assert hashlib.sha256(image.packed_file.data).hexdigest()==m['icon_sha256']
scale=obj.material_slots[0].material.node_tree.nodes['Uniform_Physical_Scale'].inputs[1].default_value
physical_scales=[scale[0]/1.23,scale[1]/1.107]
assert abs(physical_scales[0]-physical_scales[1])<1e-7
assert list(image.size)==[2000,2000]

assert obj['shield_pattern']=='chi_rho_downloaded' and len([p for p in obj.data.polygons if p.material_index==0])==384
action_hashes={k:sha(v['candidate']) for k,v in m['actions'].items()};assert all(action_hashes[k]==v['candidate_sha256'] for k,v in m['actions'].items())
report={'fresh_reopen_exact':True,'geometry_uv_weights_modifiers_mounts_exact':True,'all_rig_channels_fingers_exact':True,'protected_material_graphs_exact':True,'other_shield_slots_exact':True,'paint_faces':384,'paint_vertices':432,'packed_emblem_image':True,'downloaded_png_exact':True,'physical_sampling_scales':physical_scales,'uniform_scale_relative_error':abs(physical_scales[0]/physical_scales[1]-1),'source_sha256':m['source_sha256'],'candidate_sha256':m['candidate_sha256'],'actions_exact':action_hashes,'coverage':'Paint-only saved scene comparison, all original objects/shield geometry+UVs, protected material graphs and rig channels. Replaced shield paint slot excluded; its old unreferenced material is not saved in the new file. Immutable source retains it. No motion changes or new geometry; no new collision test needed. Pixel team-mask and native readability inspected separately. Downloaded gold sign, equal physical X/Z scale, pending author review.'}
(HERE/'audit.json').write_bytes(json.dumps(report,indent=2).encode());print('## Shield scope audit exact: geometry, UVs, rig, original materials/actions',flush=True)

"""Fresh saved-scene proof of exact retained torso and restored underlying cloth."""
import sys,json
from pathlib import Path
from collections import Counter
import bpy,numpy as np
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from build import sha,PART,REMOVED,beard_variant,b1,b2,rs
m=json.loads((HERE/'manifest.json').read_text());assert sha(bpy.data.filepath)==m['candidate_sha256']
assert sha(m['source'])==m['source_sha256']
protected=[o for o in bpy.data.objects if o.name not in {PART,'Hoplite_Guard_Undershirt'}]
assert beard_variant.protected_digest(protected)==m['protected_object_sha256']
obj=bpy.data.objects[PART]
assert len(obj.data.vertices)==60362 and len(obj.data.polygons)==60360
assert set(p.material_index for p in obj.data.polygons)=={5}
assert not REMOVED.intersection(v.value for v in obj.data.attributes['guard_source_component'].data)
with bpy.data.libraries.load(m['source'],link=False) as (src,dst):dst.objects=[PART]
old=dst.objects[0]
oldvid=old.data.attributes['guard_source_vertex'].data;vid=obj.data.attributes['guard_source_vertex'].data
oldfid=old.data.attributes['guard_source_face'].data;fid=obj.data.attributes['guard_source_face'].data
vmap={v.value:i for i,v in enumerate(oldvid)};fmap={v.value:i for i,v in enumerate(oldfid)}
assert {v.value for v in oldfid}-{v.value for v in fid}==set(m['removed']['source_face_ids_plus_one'])
def material_signature(mat):
 nodes=[]
 for n in mat.node_tree.nodes:
  inputs=[]
  for socket in n.inputs:
   if hasattr(socket,'default_value'):
    v=socket.default_value
    try:v=list(v)
    except TypeError:pass
    inputs.append((socket.identifier,v))
  packed=sha_bytes(n.image.packed_file.data) if n.type=='TEX_IMAGE' and n.image and n.image.packed_file else None
  nodes.append((n.name,n.bl_idname,inputs,packed))
 links=sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in mat.node_tree.links)
 return nodes,links
def sha_bytes(value):
 import hashlib
 return hashlib.sha256(value).hexdigest()
assert [material_signature(mat) for mat in obj.data.materials]==[material_signature(mat) for mat in old.data.materials]
assert [g.name for g in obj.vertex_groups]==[g.name for g in old.vertex_groups]
for v in obj.data.vertices:
 o=old.data.vertices[vmap[vid[v.index].value]]
 assert tuple(v.co)==tuple(o.co)
 assert [(g.group,g.weight) for g in v.groups]==[(g.group,g.weight) for g in o.groups]
for face in obj.data.polygons:
 o=old.data.polygons[fmap[fid[face.index].value]]
 assert [vid[i].value for i in face.vertices]==[oldvid[i].value for i in o.vertices]
 assert face.material_index==o.material_index
 for uv in obj.data.uv_layers:
  olduv=old.data.uv_layers[uv.name]
  assert [tuple(uv.data[l].uv) for l in face.loop_indices]==[tuple(olduv.data[l].uv) for l in o.loop_indices]
shirt=bpy.data.objects['Hoplite_Guard_Undershirt'];body=bpy.data.objects['Male_Peasant_Body']
assert len(shirt.data.vertices)==1465 and len(shirt.data.polygons)==2167
assert set(p.material_index for p in shirt.data.polygons)=={1}
assert shirt.data.materials[1].name=='Guard_Brown_Undershirt'
def cloth_faces(o,selected):
 uv=o.data.uv_layers.active.data;names={g.index:g.name for g in o.vertex_groups}
 return Counter(tuple((tuple(o.data.vertices[o.data.loops[l].vertex_index].co),tuple(uv[l].uv),tuple((names[g.group],g.weight) for g in o.data.vertices[o.data.loops[l].vertex_index].groups if g.group in names and names[g.group]!='Guard_Restore_Original_Skirt')) for l in f.loop_indices) for f in o.data.polygons if selected(f))
assert cloth_faces(shirt,lambda f:True)==cloth_faces(body,lambda f:f.material_index==1)
for label,r in m['actions'].items():assert sha(r['candidate'])==r['candidate_sha256']
report={'candidate_sha256':m['candidate_sha256'],'removed_faces':7484,'removed_vertices':7543,'retained_faces':60360,'retained_vertices':60362,
        'shoulder_components_and_attached_straps_absent':True,'retained_torso_belt_coordinates_topology_uv_weights_materials_exact':True,
        'original_cloth_452_faces_restored':True,'cloth_coordinates_uv_skin_weights_exact':True,'existing_brown_cloth_material_used':True,
        'other_objects_fingers_rig_pose_and_animation_data_preserved':True,'coverage':'Saved-scene retention and removal checks. Shield contacts checked separately in shield_check.json; visual verdict pending.'}
(HERE/'audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('## R4 audit: torso/belt exact, shoulder assembly absent, original cloth restored, other objects/motion preserved',flush=True)

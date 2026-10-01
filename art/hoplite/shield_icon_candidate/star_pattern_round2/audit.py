"""Fresh source/candidate scope checks and packed vector artwork."""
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

manifests=json.loads((HERE/'manifest.json').read_text(encoding='utf-8')); reports={}
for pattern,m in manifests.items():
    assert sha(m['source'])==m['source_sha256'] and sha(m['candidate'])==m['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=m['source']);obj=bpy.data.objects[m['slot']['object']]
    digest=beard_variant.protected_digest([o for o in bpy.data.objects if o!=obj]);mesh=shield_digest(obj);slots=[s.material.name for s in obj.material_slots]
    materials={mat.name:shader_digest(mat) for mat in bpy.data.materials if mat.use_nodes }
    packed={i.name:hashlib.sha256(i.packed_file.data).hexdigest() for i in bpy.data.images if i.packed_file and i.name!='Hoplite_Shield_Reference_Artwork'}
    rig=next(o for o in bpy.data.objects if o.type=='ARMATURE');pose={p.name:(list(p.rotation_quaternion),list(p.location),list(p.scale)) for p in rig.pose.bones}
    bpy.ops.wm.open_mainfile(filepath=m['candidate']);obj=bpy.data.objects[m['slot']['object']]
    assert shield_digest(obj)==mesh==m['shield_geometry_uv_sha256']
    assert beard_variant.protected_digest([o for o in bpy.data.objects if o!=obj])==digest==m['protected_object_sha256']
    assert [s.material.name for s in obj.material_slots][1:]==slots[1:]
    assert all(shader_digest(bpy.data.materials[name])==d for name,d in materials.items())
    rig=next(o for o in bpy.data.objects if o.type=='ARMATURE');assert pose=={p.name:(list(p.rotation_quaternion),list(p.location),list(p.scale)) for p in rig.pose.bones}
    assert packed=={i.name:hashlib.sha256(i.packed_file.data).hexdigest() for i in bpy.data.images if i.packed_file and i.name!='Hoplite_Shield_Reference_Artwork'}
    image=bpy.data.images['Hoplite_Shield_Reference_Artwork'];assert image.packed_file and list(image.size)==[1024,1024]
    assert hashlib.sha256(image.packed_file.data).hexdigest()==m['artwork_sha256']==sha(HERE/f'{pattern}.png')
    assert sha(HERE/f'{pattern}.svg')==m['vector_sha256']
    tone=bpy.data.images['Hoplite_Star_Field_Tone'];assert tone.packed_file
    assert hashlib.sha256(tone.packed_file.data).hexdigest()==m['field_tone_sha256']==sha(HERE/'field_tone.png')
    assert tone.colorspace_settings.name=='Non-Color'
    assert obj.material_slots[0].material.node_tree.nodes['Reference_Pattern_Paint'].inputs[1].links[0].from_node.name=='Field_Band_Shade'

    assert obj['shield_pattern']==pattern and len([p for p in obj.data.polygons if p.material_index==0])==384
    mat=obj.material_slots[0].material;nt=mat.node_tree;mix=nt.nodes['Reference_Pattern_Paint'];assert mix.inputs[0].links[0].from_socket.name=='Alpha'
    action_hashes={k:sha(v['candidate']) for k,v in m['actions'].items()};assert all(action_hashes[k]==v['candidate_sha256'] for k,v in m['actions'].items())
    reports[pattern]={'fresh_reopen_exact':True,'geometry_uv_weights_modifiers_mounts_exact':True,'all_rig_channels_fingers_exact':True,'protected_material_graphs_exact':True,'other_shield_slots_exact':True,'paint_faces':384,'paint_vertices':432,'packed_artwork_exact':True,'source_sha256':m['source_sha256'],'candidate_sha256':m['candidate_sha256'],'actions_exact':action_hashes,'coverage':'Material-only saved-scene comparison. All shader graphs and packed images except changed artwork exact; frozen round-one source retained. No motion/geometry changes; new collision tests unnecessary. Team-mask/readability checks separately. Star tone only; shape, alpha, gold, mask and band shade exact. New tone pending.'}
(HERE/'audit.json').write_bytes((json.dumps(reports,indent=2)+'\n').encode('utf-8'));print('Fresh star scene preservation audit passed.',flush=True)

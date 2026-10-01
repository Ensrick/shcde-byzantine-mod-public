"""Exact source comparisons for restoring the pre-donor torso assembly."""
import json,sys,hashlib
from pathlib import Path
import bpy
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'actions'),str(HERE.parent/'gear')]
import b1_common,b2_common,b3_common,beard_variant
REMOVE={'Hoplite_Guard_Torso','Hoplite_Guard_Undershirt'}
RESTORE={'Byzantine_Quilted_Cuirass','Male_Peasant_Body','Shared_Humanoid_Rectangular_Buckle','Byzantine_Mail_Front_Slit_Liner'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def packed(mat):
 if not mat:return None
 rows=[]
 for n in mat.node_tree.nodes:
  sockets=[]
  for s in n.inputs:
   if hasattr(s,'default_value'):
    v=s.default_value
    try:v=list(v)
    except TypeError:pass
    sockets.append((s.identifier,v))
  image=hashlib.sha256(n.image.packed_file.data).hexdigest() if n.type=='TEX_IMAGE' and n.image and n.image.packed_file else None
  rows.append((n.name,n.bl_idname,sockets,image))
 return rows,sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in mat.node_tree.links)
def signature(o):
 rows={'coordinates':[list(v.co) for v in o.data.vertices], 'faces':[(list(f.vertices),f.material_index) for f in o.data.polygons],
       'uvs':[(uv.name,[list(v.uv) for v in uv.data]) for uv in o.data.uv_layers],
       'weights':[[(o.vertex_groups[g.group].name,g.weight) for g in v.groups] for v in o.data.vertices],
       'materials':[packed(s.material) for s in o.material_slots],
       'matrix_basis':list(map(list,o.matrix_basis)), 'parent_inverse':list(map(list,o.matrix_parent_inverse)),
       'parent_type':o.parent_type,'parent_bone':o.parent_bone,
       'modifiers':[(m.name,m.type,getattr(m,'vertex_group',None),getattr(m,'invert_vertex_group',None),getattr(m,'use_deform_preserve_volume',None)) for m in o.modifiers]}
 return hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()
def original_matches(path):
 actual={n:bpy.data.objects[n] for n in RESTORE}
 with bpy.data.libraries.load(str(path),link=False) as (src,dst):dst.objects=sorted(RESTORE)
 report={}
 for n,source in zip(sorted(RESTORE),dst.objects):
  o=actual[n]
  assert signature(o)==signature(source),n
  assert o.hide_render==source.hide_render and o.hide_viewport==source.hide_viewport,n
  report[n]={'vertices':len(o.data.vertices),'faces':len(o.data.polygons),'restored_signature':signature(o),'source_exact':True,'render_visible':not o.hide_render}
 for o in dst.objects:bpy.data.objects.remove(o,do_unlink=True)
 return report

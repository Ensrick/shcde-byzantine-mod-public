"""Independent source/candidate material-node and texture preservation check."""
import bpy,json,hashlib,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parent))
import b1_common as b1
def hash_material(m):
 nodes=[]
 for n in m.node_tree.nodes if m.use_nodes else []:
  ins={}
  for s in n.inputs:
   if hasattr(s,'default_value'):
    v=s.default_value
    try:v=list(v)
    except TypeError:v=str(v) if not isinstance(v,(float,int,bool,str)) else v
    ins[s.name]=v
  image=None
  if hasattr(n,'image') and n.image:
   im=n.image
   raw=bytes(im.packed_file.data) if im.packed_file else Path(bpy.path.abspath(im.filepath)).read_bytes()
   image={'sha256':hashlib.sha256(raw).hexdigest(),'colorspace':im.colorspace_settings.name}
  nodes.append(dict(name=n.name,type=n.type,inputs=ins,image=image,operation=getattr(n,'operation',None),blend=getattr(n,'blend_type',None)))
 links=sorted((l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in m.node_tree.links) if m.use_nodes else []
 d=dict(nodes=nodes,links=links,diffuse=list(m.diffuse_color),roughness=m.roughness,metallic=m.metallic)
 return hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
record=json.loads((HERE/'forward_build.json').read_text())
bpy.ops.wm.open_mainfile(filepath=record['base'])
names=sorted({slot.material.name for n in record['protected_geometry'] for slot in bpy.data.objects[n].material_slots if slot.material})
original={n:hash_material(bpy.data.materials[n]) for n in names}
results={}
for kind in ['forward','back_arrow']:
 d=json.loads((HERE/(kind+'_build.json')).read_text());bpy.ops.wm.open_mainfile(filepath=d['candidate'])
 saved={n:hash_material(bpy.data.materials[n]) for n in names};assert saved==original,(kind,[n for n in names if saved[n]!=original[n]])
 results[kind]={'material_count':len(names),'original_nodes_inputs_links_textures_unchanged':True,'fingerprint':saved}
(HERE/'material_audit.json').write_text(json.dumps(results,indent=2))
print('MATERIALS_PRESERVED',len(names),'both candidates',flush=True)

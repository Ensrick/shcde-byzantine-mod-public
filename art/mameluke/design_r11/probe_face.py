import bpy,json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent
m=json.loads((H.parent/'design_r10/manifest.json').read_text());p=Path(m['candidate'])
assert hashlib.sha256(p.read_bytes()).hexdigest()==m['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p))
out={}
for name in ('CC0_Head_Only','CC0_Eyes','CC0_Eyebrows'):
 o=bpy.data.objects[name];rows=[]
 for slot in o.material_slots:
  mat=slot.material;nt=mat.node_tree
  rows.append({'name':mat.name,'use_nodes':mat.use_nodes,'diffuse_color':list(mat.diffuse_color),'links':[[l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name] for l in nt.links] if nt else [],
   'images':[{'node':n.name,'image':n.image.name if n.image else None,'packed':bool(n.image.packed_file) if n.image else False} for n in nt.nodes if n.type=='TEX_IMAGE'] if nt else []})
 out[name]={'uv_layers':[l.name for l in o.data.uv_layers], 'materials':rows}
(H/'face_probe.json').write_text(json.dumps(out,indent=2));print('## face inputs',json.dumps(out),flush=True)

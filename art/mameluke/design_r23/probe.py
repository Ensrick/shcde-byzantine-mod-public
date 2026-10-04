import bpy,json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent
m=json.loads((H.parent/'design_r22/manifest.json').read_text());p=Path(m['candidate'])
assert hashlib.sha256(p.read_bytes()).hexdigest()==m['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p))
out=[]
for o in bpy.context.scene.objects:
 if o.type=='MESH' and ('Sash' in o.name or 'Wrap' in o.name):
  mats=[]
  for s in o.material_slots:
   mat=s.material
   if not mat:continue
   nodes=[]
   if mat.use_nodes:
    for n in mat.node_tree.nodes:
     nodes.append({'name':n.name,'type':n.bl_idname,'inputs':[(i.name,list(i.default_value) if hasattr(i.default_value,'__len__') else i.default_value) for i in n.inputs if hasattr(i,'default_value')],'outputs':[(i.name,list(i.default_value) if hasattr(i.default_value,'__len__') else i.default_value) for i in n.outputs if hasattr(i,'default_value')]})
   mats.append({'name':mat.name,'users':mat.users,'nodes':nodes,'links':[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in mat.node_tree.links]})
  out.append({'object':o.name,'visible':not o.hide_render,'vertices':len(o.data.vertices),'faces':len(o.data.polygons),'materials':mats})
(H/'probe.json').write_text(json.dumps(out,indent=2));print('## sash probe',json.dumps(out),flush=True)

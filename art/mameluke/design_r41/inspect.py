"""Inspect native sword segmentation and approved trim shaders without editing."""
import bpy,json
from pathlib import Path
H=Path(__file__).resolve().parent
m=json.loads((H.parent/'design_r40/manifest.json').read_text())
bpy.ops.wm.open_mainfile(filepath=m['candidate'])
names=['Mameluke_Sabre_Roll_Corrected_R10','Mameluke_R38_Matching_Sabre_Scabbard','Mameluke_R38_Scabbard_Suspension_Ring_1','Mameluke_Dark_Metal_Lamellar_R8','Cataphract_R10_Hind_Leather_Hem']
result={}
for name in names:
 o=bpy.data.objects[name];result[name]={'bounds':[[min(v.co[k] for v in o.data.vertices) for k in range(3)],[max(v.co[k] for v in o.data.vertices) for k in range(3)]], 'materials':[]}
 for s in o.material_slots:
  mat=s.material;nodes=[]
  for n in mat.node_tree.nodes:
   nodes.append({'name':n.name,'type':n.type,'operation':getattr(n,'operation',None),'image':n.image.name if n.type=='TEX_IMAGE' and n.image else None,'inputs':[(i.name,list(i.default_value) if hasattr(i.default_value,'__len__') and not isinstance(i.default_value,str) else i.default_value) for i in n.inputs if hasattr(i,'default_value')],'links':[(l.from_node.name,l.from_socket.name,l.to_socket.name) for l in mat.node_tree.links if l.to_node==n]})
  result[name]['materials'].append({'name':mat.name,'nodes':nodes})
(H/'inspection.json').write_text(json.dumps(result,indent=2))
print('## R41 inspected native sword and trim',flush=True)

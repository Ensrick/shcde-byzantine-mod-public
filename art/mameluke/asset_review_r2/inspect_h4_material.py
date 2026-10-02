import bpy,json
from pathlib import Path
H=Path(__file__).resolve().parent
p=next(r for r in json.loads((H.parent/'asset_review_r1/inventory.json').read_text()) if r['id']=='H4')['models'][0]
for o in list(bpy.data.objects):bpy.data.objects.remove(o,do_unlink=True)
bpy.ops.import_scene.gltf(filepath=p)
for o in bpy.data.objects:
 if o.type!='MESH':continue
 print('## OBJECT',o.name,'MODIFIERS',[(m.name,m.type) for m in o.modifiers],flush=True)
 for slot in o.material_slots:
  mat=slot.material
  print('## MATERIAL',mat.name,[(n.name,n.type) for n in mat.node_tree.nodes],flush=True)
  print('## LINKS',[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in mat.node_tree.links],flush=True)

"""Read actual equipped armor and its shader/UV regions; no scene mutation/save."""
from pathlib import Path
import json,hashlib,bpy,numpy as np
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text());assert hashlib.sha256(Path(I['source_scene']).read_bytes()).hexdigest()==I['source_sha256']
bpy.ops.wm.open_mainfile(filepath=I['source_scene']);bpy.context.scene.frame_set(1)
rows=[]
for o in bpy.context.scene.objects:
 if o.type!='MESH' or o.hide_render or not any(t in o.name.lower() for t in ['armor','lamellar','scale','torso','shoulder']):continue
 mats=[]
 for m in o.data.materials:
  if not m:continue
  mats.append(dict(name=m.name,nodes=[dict(name=n.name,type=n.type,image=n.image.name if n.type=='TEX_IMAGE' and n.image else None) for n in m.node_tree.nodes] if m.use_nodes else [],links=[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in m.node_tree.links] if m.use_nodes else []))
 rows.append(dict(object=o.name,vertices=len(o.data.vertices),faces=len(o.data.polygons),materials=mats,modifiers=[(m.name,m.type) for m in o.modifiers]))
(H/'inventory.json').write_text(json.dumps(rows,indent=2));print('## visible armor inventory',[(r['object'],r['vertices'],[m['name'] for m in r['materials']]) for r in rows],flush=True)

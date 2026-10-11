from pathlib import Path
import bpy,json
H=Path(__file__).resolve().parent;R=H.parents[3]
rec=json.loads((R/'art/cataphract/review/scale_movement_r92/walk_scene_receipt.json').read_text(encoding='utf8'));bpy.ops.wm.open_mainfile(filepath=str(R/rec['scene']))
out=[]
for m in bpy.data.materials:
 if not (m.get('team_colour') or m.get('team_color_region')) or not m.node_tree:continue
 if not any(o.type=='MESH' and not o.hide_render and not o.hide_get() and any(s.material==m for s in o.material_slots) for o in bpy.context.scene.objects):continue
 rows=[]
 for n in m.node_tree.nodes:
  rows.append({'node':n.name,'type':n.type,'inputs':{i.name:list(i.default_value) if hasattr(i.default_value,'__len__') else i.default_value for i in n.inputs if not i.is_linked and hasattr(i,'default_value')},'links':[(l.from_node.name,l.from_socket.name,l.to_socket.name) for l in m.node_tree.links if l.to_node==n]})
 out.append({'material':m.name,'nodes':rows})
(H/'team_nodes.json').write_text(json.dumps(out,indent=2,default=str)+'\n');print('## Team shader graphs inventoried',flush=True)

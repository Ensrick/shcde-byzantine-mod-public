from pathlib import Path
import bpy,sys,json
H=Path(__file__).resolve().parent;R=H.parents[3];r=json.loads((H/'contract.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(R/r['source_scene']));bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
rows=[]
for o in bpy.context.scene.objects:
 if o.type!='MESH' or o.hide_render:continue
 if any(k in o.name for k in ['Armor','Lamellar','Trim','Lining','Closure']):
  rows.append({'object':o.name,'vertices':len(o.data.vertices),'faces':len(o.data.polygons),'uv':[l.name for l in o.data.uv_layers],'materials':[s.material.name if s.material else None for s in o.material_slots],'images':[{ 'name':n.name,'image':n.image.name,'path':n.image.filepath} for s in o.material_slots if s.material and s.material.use_nodes for n in s.material.node_tree.nodes if n.type=='TEX_IMAGE']})
(H/'_work/material_probe.json').write_text(json.dumps(rows,indent=2));print([(r['object'],r['vertices'],r['materials']) for r in rows],flush=True)

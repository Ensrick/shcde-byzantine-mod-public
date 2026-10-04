import bpy,json,sys
from pathlib import Path
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/deeper_team_r36';OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(R/'art/cataphract/review/shield_carry_r35/_work/cataphract_shield_carry_r35.blend'))
report=[]
for m in bpy.data.materials:
 users=[o.name for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and any(s.material==m for s in o.material_slots)]
 if not users:continue
 if not m.get('team_colour') and not any('team' in n.name.lower() or 'tint' in n.name.lower() for n in (m.node_tree.nodes if m.use_nodes else [])):continue
 item={'name':m.name,'properties':dict(m.items()),'objects':users,'diffuse':list(m.diffuse_color),'use_nodes':m.use_nodes,'nodes':[],'links':[]}
 for n in (m.node_tree.nodes if m.use_nodes else []):
  if n.type in ['RGB','MIX_RGB','MIX','MAP_RANGE','ATTRIBUTE','OUTPUT_MATERIAL','BSDF_PRINCIPLED'] or 'team' in n.name.lower():
   item['nodes'].append({'name':n.name,'type':n.type,'inputs':{s.name:(list(s.default_value) if hasattr(s.default_value,'__len__') else s.default_value) for s in n.inputs if hasattr(s,'default_value')},'outputs':{s.name:(list(s.default_value) if hasattr(s.default_value,'__len__') else s.default_value) for s in n.outputs if hasattr(s,'default_value')},'attribute':getattr(n,'attribute_name',None)})
 item['links']=[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in m.node_tree.links] if m.use_nodes else []
 report.append(item)
(OUT/'material_inventory.json').write_text(json.dumps(report,indent=2,default=lambda x:list(x) if hasattr(x,'__iter__') else str(x)))
print('## team inventory',[(m['name'],m['properties'],m['objects']) for m in report],flush=True)

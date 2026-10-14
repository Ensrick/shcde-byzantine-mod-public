"""Copy exact scalar material controls before another Blender scene can unload."""
from pathlib import Path
import bpy,sys,json
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path.insert(0,str(H.parent/'relaxed_idle_r109'));import native as n
case=n.read(H/'case.json');rows=[]
for key in ['almond_kite/chevrons_gold','sentinel_round/chi_rho','long_kite/chevrons_gold']:
 v=next(x for x in case['shields'] if x['key']==key);bpy.ops.wm.open_mainfile(filepath=str(R/v['library']))
 mats={m.name:m for o in bpy.data.objects if o.type=='MESH' for m in o.data.materials if m};out={}
 for name,m in mats.items():
  if not m.node_tree:continue
  nodes=[]
  for node in m.node_tree.nodes:
   if node.type in ['BSDF_PRINCIPLED','RGB','MIX_RGB','VALTORGB']:
    controls={}
    for socket in node.inputs:
     value=getattr(socket,'default_value',None)
     if value is not None:controls[socket.name]={'value':list(value) if hasattr(value,'__len__') else value,'linked':socket.is_linked,'source':[(x.from_node.name,x.from_socket.name)for x in socket.links]}
    nodes.append({'name':node.name,'type':node.type,'inputs':controls,'outputs':[list(x.default_value) for x in node.outputs if hasattr(getattr(x,'default_value',None),'__len__')]})
  out[name]={'team':bool(m.get('team_colour')),'nodes':nodes}
 rows.append({'key':key,'materials':out})
(H/'paint_probe.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8')
print('## R114 immediate scalar gold artwork controls inventoried',flush=True)
